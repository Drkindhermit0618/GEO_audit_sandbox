"""离线总检。基线为相对 sandbox 的 POSIX 路径到 SHA-256 的 JSON 对象。"""
import sys

events = []


def offline(event, args):
    if event.startswith("socket."):
        events.append(event)
        raise RuntimeError(event)


sys.addaudithook(offline)

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

KIT = Path(__file__).resolve().parent
ROOT = KIT.parent
BOX = ROOT.parent
PROTOCOL = ROOT / "PREREGISTRATION_PROTOCOL.md"
PIN = "4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8"
POOLS = ("materials/dev", "materials/dev_winter", "materials/dev_winter_v2", "dryrun", "runs")
SUITES = (
    ("verify_p1.py", 33),
    ("platform_citations_kit/test_citations_kit.py", 9),
    ("paper_tables_kit/test_paper_tables.py", 8),
    ("authoring_qa_kit/test_authoring_qa.py", 10),
    ("winter_collab_kit/test_winter_collab.py", 14),
    ("model_adapter_kit/test_model_adapter.py", 16),
    ("snapshot_archive_kit/test_snapshot_archive.py", 13),
    ("release_package_kit/test_release_package.py", 12),
)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def tree(folder):
    for p in folder.iterdir():
        if p.is_symlink() or getattr(p.lstat(), "st_file_attributes", 0) & 1024:
            raise ValueError(f"拒绝链接：{p}")
        if p.is_dir():
            yield p, None
            yield from tree(p)
        else:
            yield p, digest(p)


def protected():
    files = {PROTOCOL.relative_to(BOX).as_posix(): digest(PROTOCOL)}
    for name in POOLS:
        folder = BOX / name
        if folder.resolve(strict=True) != folder:
            raise ValueError(name)
        files.update((p.relative_to(BOX).as_posix(), h) for p, h in tree(folder) if h)
    return files


def inventory():
    return {p.relative_to(ROOT).as_posix(): h for p, h in tree(ROOT)}


def changes(a, b):
    return sorted(k for k in a.keys() | b.keys() if k not in a or k not in b or a[k] != b[k])


def run_suite(path, expected, tmp):
    script = ROOT / path
    cmd = [sys.executable, "-B", "-X", "utf8", script.name]
    env = dict(os.environ, TEMP=tmp, TMP=tmp, TMPDIR=tmp, PYTHONHASHSEED="0")
    for key in ("OPENAI_API_KEY", "DEEPSEEK_API_KEY"):
        env.pop(key, None)
    start = time.monotonic()
    try:
        proc = subprocess.run(cmd, cwd=script.parent, env=env, timeout=300,
                              capture_output=True, encoding="utf8", errors="replace")
        code, out, err = proc.returncode, proc.stdout, proc.stderr
    except (OSError, subprocess.TimeoutExpired) as exc:
        code, out, err = None, "", str(exc)
    elapsed = round(time.monotonic() - start, 3)
    runs = re.findall(r"^Ran (\d+) tests? in ", err, re.M)
    status = re.findall(r"^(OK|FAILED)(?: \(([^)]*)\))?\s*$", err, re.M)
    counts = dict(re.findall(r"([a-z ]+)=(\d+)", status[-1][1])) if status else {}
    counts = {k.strip(): int(v) for k, v in counts.items()}
    total = int(runs[-1]) if runs else 0
    skipped = counts.get("skipped", 0)
    failed = sum(counts.values()) - skipped
    passed = max(0, total - skipped - failed)
    sockets = [int(n) for n in re.findall(r"socket\.events:\s*(\d+)", out)]
    ok = (code == 0 and runs == [str(expected)] and status == [("OK", "")]
          and bool(sockets) and not any(sockets))
    return dict(path=path, expected=expected, passed=passed, skipped=skipped,
                failed=failed, seconds=elapsed, exit_code=code, ok=ok,
                socket_events=sum(sockets), socket_reported=bool(sockets),
                cwd=str(script.parent), command=cmd, stdout=out, stderr=err)


def check(baseline):
    before = protected()
    original = inventory()
    mismatch = changes(before, baseline) if baseline is not None else []
    with tempfile.TemporaryDirectory(dir=KIT) as tmp:
        suites = [run_suite(path, n, tmp) for path, n in SUITES]
    after = protected()
    delta = changes(before, after)
    residue = changes(original, inventory())
    key = PROTOCOL.relative_to(BOX).as_posix()
    pin_ok = before.get(key) == after.get(key) == PIN
    totals = {k: sum(row[k] for row in suites) for k in ("passed", "skipped", "failed", "socket_events")}
    totals["socket_events"] += len(events)
    same = sum(after.get(k) == v for k, v in before.items())
    ok = (all(row["ok"] for row in suites) and totals["passed"] == 115
          and not events and pin_ok and same == len(before) == 620
          and not (mismatch or delta or residue))
    return dict(ok=ok, suites=suites, **totals, protected_count=len(before),
                unchanged=same, protocol_ok=pin_ok, protected_changes=delta,
                baseline_checked=baseline is not None, baseline_changes=mismatch,
                parent_changes=residue, fingerprints=before)


def dashboard(r):
    lines = ["# 寒假全套健康看板", "", "结论：" + ("通过" if r["ok"] else "未通过"),
             "", "|套件|通过|跳过|失败|秒|退出码|状态|", "|---|---:|---:|---:|---:|---:|---|"]
    for s in r["suites"]:
        lines.append("|{path}|{passed}|{skipped}|{failed}|{seconds}|{exit_code}|".format(**s)
                     + ("通过|" if s["ok"] else "异常|"))
    lines += ["", "共 {} 项：通过 {passed}，跳过 {skipped}，失败 {failed}；socket 事件 {socket_events}。"
              .format(r["passed"] + r["skipped"] + r["failed"], **r),
              "", "保护文件 {unchanged}/620 前后一致（初始 {protected_count}）；协议固定指纹：".format(**r)
              + ("一致" if r["protocol_ok"] else "异常"),
              "", "外部基线：" + ("未提供" if not r["baseline_checked"] else
                                 "不一致" if r["baseline_changes"] else "一致")]
    for label, field in (("基线差异", "baseline_changes"), ("保护文件变化", "protected_changes"),
                         ("父目录变化或残留", "parent_changes")):
        lines += ["", label + "：" + ("、".join(r[field]) or "无")]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for flag in ("out-md", "out-json", "baseline-json"):
        parser.add_argument("--" + flag, type=Path)
    args = parser.parse_args(argv)
    try:
        outputs = [p for p in (args.out_md, args.out_json) if p is not None]
        if (any(os.path.lexists(p) or not p.parent.is_dir() for p in outputs)
                or len({p.resolve() for p in outputs}) != len(outputs)):
            print("拒绝覆盖、重复路径或输出目录不存在", file=sys.stderr)
            return 2
        baseline = None
        if args.baseline_json is not None:
            baseline = json.loads(args.baseline_json.read_bytes())
            if not isinstance(baseline, dict):
                raise ValueError("基线必须是路径到 SHA-256 的字典")
        result = check(baseline)
        md = dashboard(result)
        print(md)
        for p in outputs:
            data = md if p == args.out_md else json.dumps(result, ensure_ascii=False, indent=2)
            with p.open("x", encoding="utf8") as f:
                f.write(data)
        return int(not result["ok"])
    except FileExistsError as exc:
        print(exc, file=sys.stderr)
        return 2
    except (OSError, ValueError, RuntimeError) as exc:
        print(exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
