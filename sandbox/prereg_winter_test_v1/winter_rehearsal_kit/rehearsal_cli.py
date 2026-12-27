"""寒假离线总检与合成穿行。Python 3.12，建议 -B -X utf8。"""
import sys
sys.dont_write_bytecode = True
events = []


def offline(name, args):
    if name.startswith("socket."):
        events.append(name)
        raise PermissionError(name)


sys.addaudithook(offline)
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile

KIT = Path(__file__).absolute().parent
ROOT = KIT.parent
BOX = ROOT.parent
BASE = KIT / "baseline.json"
POOLS = ("materials/dev", "materials/dev_winter", "materials/dev_winter_v2", "dryrun", "runs")
PROTOCOL = ROOT.name + "/PREREGISTRATION_PROTOCOL.md"
EXPECTED = dict(platform_citations=9, paper_tables=8, authoring_qa=10, winter_collab=14,
                model_adapter=16, snapshot_archive=13, release_package=12, blind_hint=11)


def need(condition, message):
    if not condition:
        raise ValueError(message)


def safe(path):
    need(".." not in path.parts, "拒绝路径穿越")
    path = path.absolute()
    for p in (*reversed(path.parents), path):
        need(":" not in p.name and not p.name.endswith((" ", ".")), "路径别名")
        try:
            info = p.lstat()
        except FileNotFoundError:
            continue
        need(not (stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024),
             f"链接或重解析点 {p}")
    return path


def target(path, force):
    p = safe(path)
    need(p.is_relative_to(KIT) or not p.is_relative_to(BOX.parent), "仓库内仅允许写本工具包")
    need(p.suffix in (".json", ".md") and p != BASE and
         p.name.casefold() != "report_for_gemini_winter_rehearsal.md", "保留路径或扩展名")
    if p.exists():
        need(force and p.is_file() and p.stat().st_nlink == 1, f"拒绝覆盖 {p}")
    return p


def write(path, data, force=False):
    p = target(path, force)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w" if force else "x", encoding="utf8", newline="\n") as f:
        f.write(data)
    need(p.read_text("utf8") == data, f"回读失败 {p}")


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def snapshot(full=True):
    result = {}

    def walk(folder):
        for p in sorted(folder.iterdir()):
            if p == KIT:
                continue
            safe(p)
            if p.is_dir():
                walk(p)
            else:
                result[p.relative_to(BOX).as_posix()] = digest(p)
    for folder in (*(BOX / n for n in POOLS if full), ROOT):
        walk(safe(folder))
    return result


def compare(actual, ref, full=True):
    need(isinstance(ref, dict) and all(isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v)
                                       for v in ref.values()), "基线格式错误")
    parent = {k for k in actual if k.startswith(ROOT.name + "/")}
    protected = actual.keys() - parent | ({PROTOCOL} & parent)
    if not full:
        ref = {k: v for k, v in ref.items() if k.startswith(ROOT.name + "/")}
    keys = protected if len(ref) == 620 else actual.keys()
    changes = sorted(k for k in keys | ref.keys() if k not in keys or ref.get(k) != actual[k])
    return dict(protected=len(protected) if full else "不读取开发池，仅核对父目录", parent=len(parent), changes=changes,
                ok=(not full or len(protected) == 620) and not changes)


def dumps(x):
    return json.dumps(x, ensure_ascii=False, indent=2) + "\n"


BOOT = """
import sys
hits=[]
def guard(event, args):
    if event.startswith('socket.'):
        hits.append(event)
        raise PermissionError(event)
sys.addaudithook(guard)
import runpy, json, os
sys.argv.pop(0)
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
try:
    runpy.run_path(sys.argv[0], run_name='__main__')
finally:
    print('AUDIT:'+json.dumps(hits), file=sys.stderr)
"""


def invoke(script, args, cwd, tmp):
    cmd = [sys.executable, "-B", "-X", "utf8", "-c", BOOT, str(script), *map(str, args)]
    env = dict(os.environ, TEMP=str(tmp), TMP=str(tmp), TMPDIR=str(tmp), PYTHONHASHSEED="0")
    for k in list(env):
        if "API_KEY" in k or k == "WINTER_AUTH":
            env.pop(k)
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, encoding="utf8", timeout=600)
    audit = re.findall("^AUDIT:(.*)$", p.stderr, re.M)
    hits = json.loads(audit[-1]) if audit else ["审计缺失"]
    return dict(command=cmd, cwd=str(cwd), stdout=p.stdout, stderr=p.stderr, exit_code=p.returncode,
                socket_events=len(hits), ok=p.returncode == 0 and not hits)


def mirror(root, inventory, health):
    for name in inventory:
        src = BOX / name
        if not health and (not src.is_relative_to(ROOT) or
                           (src.suffix != ".py" and src.name not in ("config_template.json", "authoring_template_100.csv"))):
            continue
        if src.is_relative_to(ROOT) and src.suffix not in (".py", ".csv", ".json", ".xlsx", ".md"):
            continue
        dst = root / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        need(digest(dst) == inventory[name], "副本漂移 " + name)
    return root / ROOT.name


def health(tmp, before, report):
    root = mirror(tmp, before, True)
    suites = [(root / "verify_p1.py", 33)]
    for name, count in EXPECTED.items():
        script, = (root / (name + "_kit")).glob("test_*.py")
        suites.append((script, count))
    for script, expected in suites:
        row = invoke(script, [], script.parent, tmp)
        runs = re.findall(r"^Ran (\d+) tests? in ", row["stderr"], re.M)
        row.update(path=script.relative_to(root).as_posix(), expected=expected,
                   total=int(runs[0]) if runs else 0)
        row["ok"] &= runs == [str(expected)] and bool(re.search("^OK$", row["stderr"], re.M))
        report["steps"].append(row)
    report["passed"] = sum(r["total"] for r in report["steps"] if r["ok"])


def markdown(data):
    lines = ["# " + data["title"], "", "结果：" + ("通过" if data["ok"] else "失败"),
             f"保护文件 {data['before']['protected']}；父目录 {data['before']['parent']}；"
             f"socket 事件 {data['socket_events']}；API 0；费用 ¥0.00",
             "前后核验：" + dumps([data["before"], data["after"]]), "## 逐段核验"]
    for row in data["steps"]:
        lines += ["- " + row.get("path", "") + "：" + ("通过" if row["ok"] else "失败")
                  + f"；退出 {row['exit_code']}；" + str(row.get("total", row.get("fields", ""))),
                  "  " + subprocess.list2cmdline(row["command"][6:]),
                  "  " + str(row.get("artifacts", ""))]
    return "\n".join(lines + ["<!-- winter_rehearsal_kit -->"] + ["", "## 接口契约核查发现", *data["findings"], data.get("error", "")]) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="mode", required=True)
    for mode in ("verify-protected", "health-check", "e2e-rehearsal"):
        sub = subs.add_parser(mode)
        sub.add_argument("--force", action="store_true")
        if mode == "verify-protected":
            group = sub.add_mutually_exclusive_group()
            group.add_argument("--baseline", type=Path, default=BASE)
            group.add_argument("--generate", "--write-baseline", type=Path)
        else:
            sub.add_argument("--output-dir", type=Path, default=KIT)
    a = parser.parse_args(argv)
    try:
        safe(KIT)
        if a.mode == "verify-protected":
            if a.generate:
                target(a.generate, a.force)
                snap = snapshot()
                need(compare(snap, snap)["ok"], "保护文件数量不符")
                write(a.generate, dumps(snap), a.force)
            ref = safe(a.generate or a.baseline)
            need(ref.suffix == ".json" and not ref.is_relative_to(BOX / "materials"), "基线路径非法")
            check = compare(snapshot(), json.loads(ref.read_bytes()))
            print(dumps(check))
            return int(not check["ok"] or bool(events))
        is_health = a.mode == "health-check"
        stem = "health_summary" if is_health else "e2e_summary"
        js, md = [target(a.output_dir / (stem + ext), a.force) for ext in (".json", ".md")]
        before = snapshot(is_health)
        ref = json.loads(safe(BASE).read_bytes())
        data = dict(title="离线总检" if is_health else "合成穿行", steps=[], findings=[],
                    before=compare(before, ref, is_health), api_calls=0, cost_cny="0.00")
        try:
            need(data["before"]["ok"], "基线不符，停止执行")
            with tempfile.TemporaryDirectory(prefix="wr-") as folder:
                if is_health:
                    health(Path(folder), before, data)
                else:
                    from synthetic import rehearse
                    rehearse(Path(folder), before, data, sys.modules[__name__])
            need(not Path(folder).exists(), "临时目录残留")
        except Exception as exc:
            data["error"] = repr(exc)
        data["after"] = compare(snapshot(is_health), ref, is_health)
        data["socket_events"] = len(events) + sum(r["socket_events"] for r in data["steps"])
        data["ok"] = ("error" not in data and data["after"]["ok"] and not data["socket_events"]
                      and all(r["ok"] for r in data["steps"]))
        data["kit"] = KIT.name
        write(js, dumps(data), a.force)
        write(md, markdown(data), a.force)
        print(markdown(data) if not data["ok"] else f"通过 {js} {md} socket=0 API=0 ¥0.00")
        return int(not data["ok"])
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
