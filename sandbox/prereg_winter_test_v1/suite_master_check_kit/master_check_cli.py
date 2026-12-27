"""寒假统一巡检：仅在本包内生成报告。"""
import sys
sys.dont_write_bytecode = True
events = []


def audit(event, args):
    if event.startswith("socket."):
        events.append(event)
        raise PermissionError(event)


sys.addaudithook(audit)
import argparse
import hashlib
import html
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

KIT = Path(__file__).absolute().parent
ROOT = KIT.parent
BOX = ROOT.parent
NAMES = """platform_citations paper_tables authoring_qa winter_collab model_adapter
snapshot_archive release_package blind_hint suite_health winter_rehearsal answer_blind
budget_sim paper_consistency winter_ops_runbook stats_sensitivity rebuttal_tracker""".split()
REG = {"verify_p1": "verify_p1.py", **{
    n + "_kit": f"{n}_kit/test_{'citations_kit' if n == 'platform_citations' else n}.py"
    for n in NAMES}}
P1 = {"test_dual_blind.py", "test_p1.py", "test_prereg_stats.py"}
FILES = ["master_report." + ext for ext in ("json", "md", "html")]
MAN = "manifest.json"
TAG = "suite_master_check_kit/v1"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def plain(p):
    need(not p.is_symlink(), f"链接 {p}")
    try:
        st = p.lstat()
    except FileNotFoundError:
        return
    need(not getattr(st, "st_file_attributes", 0) & 1024 and
         (p.is_dir() or p.is_file() and st.st_nlink == 1), f"非普通路径 {p}")


def safe(raw):
    p = Path(raw)
    need(".." not in p.parts and not str(p).startswith(("\\", "//"))
         and (not p.anchor or p.is_absolute()), "拒绝路径逃逸")
    p = p.absolute()
    need(p != KIT and p.is_relative_to(KIT), "仅允许本包子目录")
    for q in (*reversed(p.parents), p):
        need(":" not in q.name and not q.name.endswith((" ", ".")) and not q.is_reserved(), "路径别名")
        plain(q)
    need(p.resolve() == p, "路径别名")
    return p


def walk(folder):
    plain(folder)
    for p in folder.iterdir():
        if p == KIT:
            continue
        plain(p)
        if p.is_dir():
            yield from walk(p)
        else:
            yield p


def sha(data):
    return hashlib.sha256(data).hexdigest()


def snapshot():
    parent = {p.relative_to(ROOT).as_posix(): sha(p.read_bytes()) for p in walk(ROOT)}
    protected = {}
    for sub in ("materials/dev", "materials/dev_winter", "materials/dev_winter_v2", "dryrun", "runs"):
        d = BOX / sub
        plain(d.parent)
        for p in walk(d):
            protected[p.relative_to(BOX).as_posix()] = sha(p.read_bytes())
    name = "PREREGISTRATION_PROTOCOL.md"
    if name in parent:
        protected[ROOT.name + "/" + name] = parent[name]
    return dict(protected=protected, parent=parent)


def diff(a, b):
    return dict(added=sorted(b.keys()-a.keys()), deleted=sorted(a.keys()-b.keys()),
                changed=sorted(k for k in a.keys() & b.keys() if a[k] != b[k]))


def scan():
    found = {p.relative_to(ROOT).as_posix() for p in walk(ROOT)
             if p.match("test_*.py") or p.name == "verify_p1.py"}
    known = set(REG.values()) | P1
    return dict(registered=REG, discovery=sorted(P1), unregistered=sorted(found-known),
                missing=sorted(known-found))


def selection(s):
    if s is None:
        return set()
    result = set()
    for part in s.split(","):
        n = part.strip().removesuffix(".py")
        if n not in REG:
            n += "_kit"
        need(n in REG, f"未知套件 {part}")
        result.add(n)
    return result


def view(name, tmp, snap):
    # 两个冻结历史父目录清单的套件只在各自版本的实物副本上运行。
    if name in ("stats_sensitivity_kit", "budget_sim_kit"):
        target = tmp/"b"/"sandbox"/ROOT.name
        for k,h in snap["parent"].items():
            if not k.endswith((".py",".csv",".json",".xlsx",".md")):
                continue
            dst = target/k
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_bytes((ROOT/k).read_bytes())
            need(sha(dst.read_bytes())==h, k)
        for k,h in snap["protected"].items():
            dst = target.parent/k
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_bytes((BOX/k).read_bytes())
            need(sha(dst.read_bytes())==h, k)
        return target
    if name not in ("winter_rehearsal_kit", "winter_ops_runbook_kit"):
        return ROOT
    ref = json.loads((ROOT/name/"baseline.json").read_bytes())
    prefix = ROOT.name + "/"
    wanted = (set(ref["parent"]) if "parent" in ref else
              {k[len(prefix):] for k in ref if k.startswith(prefix)})
    files = dict(snap["protected"])
    files.update({prefix+k: v for k, v in snap["parent"].items()
                  if k in wanted or k.startswith(name+"/")})
    for k, h in files.items():
        dest = tmp/"b"/"sandbox"/k
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((BOX/k).read_bytes())
        need(sha(dest.read_bytes()) == h, f"副本漂移 {k}")
    return tmp/"b"/"sandbox"/ROOT.name


def parse(code, err, sockets):
    runs = re.findall(r"^Ran (\d+) tests? in ", err, re.M)
    status = re.findall(r"^(OK|FAILED)(?: \(([^)]*)\))?\s*$", err, re.M)
    counts = {k.strip(): int(v) for k, v in re.findall(
        r"([a-z ]+)=(\d+)", status[-1][1] if status else "")}
    total = int(runs[-1]) if runs else 0
    skip = counts.pop("skipped", 0)
    fail = sum(counts.values())
    ok = code == 0 and len(runs) == 1 and total > 0 and status == [("OK", "")] and not sockets
    return dict(total=total, passed=max(0, total-skip-fail), failed=fail, skipped=skip,
                exit_code=code, socket_events=sockets, ok=ok)


def execute(name, snap):
    start = time.monotonic()
    cmd, out, code, cwd = [], "", None, ""
    with tempfile.TemporaryDirectory(dir=KIT, prefix="t") as tmp:
        work = Path(tmp)
        try:
            script = view(name, work, snap)/REG[name]
            cwd = str(script.parent)
            cmd = [sys.executable, "-B", "-X", "utf8", "-S", str(KIT/"worker.py"), tmp, script.name]
            env = {k: v for k, v in os.environ.items() if "API_KEY" not in k
                   and k not in ("WINTER_AUTH", "PYTHONPATH", "PYTHONHOME")}
            env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp, PYTHONHASHSEED="0")
            p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True,
                               encoding="utf8", errors="replace")
            code, out, err = p.returncode, p.stdout, p.stderr
        except (OSError, ValueError) as exc:
            err = repr(exc)
        marker = work/".socket"
        hits = len(marker.read_bytes().splitlines()) if marker.exists() else 0
    return dict(name=name, path=REG[name], cwd=cwd, command=cmd, stdout=out, stderr=err,
                seconds=round(time.monotonic()-start, 3), **parse(code, err, hits))


def dumps(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def render(r):
    summary = ("通过" if r["ok"] else "异常") + (
        "｜共 {total} 项，通过 {passed}，失败 {failed}，跳过 {skipped}，socket {socket_events}，API 0，¥0.00".format(**r))
    rows = [["套件", "通过", "失败", "跳过", "退出码", "秒", "socket", "判定"]]
    for s in r["suites"]:
        rows.append([str(s[k]) for k in ("name", "passed", "failed", "skipped", "exit_code",
                                          "seconds", "socket_events")] + ["通过" if s["ok"] else "异常"])
    notes = ["XLSX：标准库模板兼容层，非 openpyxl。历史清单套件在对应版本副本运行。",
             "未执行：" + "、".join(r["remaining"]), "未注册：" + "、".join(r["scan"]["unregistered"]),
             "缺失：" + "、".join(r["scan"]["missing"])]
    for k, label in (("protected", "保护文件"), ("parent", "父目录")):
        notes.append(f"{label} {len(r['before'][k])}（新增/删除/变更）：" +
                     "/".join(str(len(r["delta"][k][a])) for a in ("added", "deleted", "changed")))
    notes.append("与写前基线差异：" + dumps(r["baseline_delta"]).strip() if r["baseline_bad"] else "写前基线一致")
    title = "寒假离线总巡检"
    table = ["|"+"|".join(row)+"|" for row in rows]
    table.insert(1, "|"+"---|"*len(rows[0]))
    md = "\n".join(["# "+title, "", summary, "", *table, "", *("- "+n for n in notes), ""])
    page = ('<!doctype html><html lang="zh"><meta charset="utf-8"><title>'+title+
            '</title><style>body{font:16px sans-serif}table{border-collapse:collapse;width:100%}'
            'td,th{border:1px solid;padding:5px}.bad{color:#a00}p{overflow-wrap:anywhere}'
            '@media print{body{font-size:10pt}tr{break-inside:avoid}}</style><h1>'+title+'</h1>')
    page += ('<p>' if r["ok"] else '<p class="bad">') + summary + '</p><table>'
    for i, row in enumerate(rows):
        tag = "td" if i else "th"
        page += ('<tr class="bad">' if row[-1]=="异常" else "<tr>") + "".join(
            f"<{tag}>{html.escape(x)}</{tag}>" for x in row) + "</tr>"
    page += "</table>"+"".join("<p>"+html.escape(n)+"</p>" for n in notes)+"</html>\n"
    return dict(zip(FILES, (dumps(r), md, page)))


def manifest(hashes):
    return dumps(dict(tool=TAG, files=hashes, checksum=sha(dumps(hashes).encode()))).encode()


def owned(d):
    raw = safe(d/MAN).read_bytes()
    h = json.loads(raw)["files"]
    need(isinstance(h, dict) and set(h)==set(FILES) and raw==manifest(h)
         and all(re.fullmatch("[0-9a-f]{64}", v) for v in h.values()), "清单异常")
    for name in FILES:
        safe(d/name)
    return h


def verify(d):
    h = owned(d)
    need({p.name for p in d.iterdir()} == set(FILES+[MAN]), "目录不完整或有额外文件")
    data = {k: (d/k).read_bytes() for k in FILES}
    need(all(sha(data[k])==h[k] for k in FILES), "摘要不符")
    r = json.loads(data[FILES[0]])
    need(r["tool"] == TAG and data == {k:v.encode() for k,v in render(r).items()}, "报告不一致")


def check(d, force):
    if safe(d).exists() and any(d.iterdir()):
        need(force, "拒绝覆盖非空目录")
        verify(d)


def publish(d, r, force):
    bodies = render(r)
    check(d, force)
    d.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for k in FILES+[MAN]:
        data = bodies[k].encode() if k in FILES else manifest(hashes)
        p = safe(d/k)
        with p.open("wb" if force else "xb") as f:
            f.write(data)
        need(p.read_bytes()==data, "回读失败")
        hashes[k] = sha(data)
    verify(d)


def run(a):
    d = safe(a.out_dir)
    check(d, a.force)
    names = (selection(a.only) if a.only is not None else set(REG)) - selection(a.exclude)
    todo = [n for n in REG if n in names]
    need(todo, "未选择任何套件")
    inventory = scan()
    base = json.loads((KIT/"before.json").read_bytes())
    before = snapshot()
    mismatch = {k: diff(base[k], before[k]) for k in before}
    bad = any(any(v.values()) for v in mismatch.values()) or len(before["protected"]) != 620
    rows = []
    for n in todo:
        row = execute(n, before)
        rows.append(row)
        print(n, row["passed"], row["ok"], flush=True)
        if a.fail_fast and not row["ok"]:
            break
    after = snapshot()
    delta = {k: diff(before[k], after[k]) for k in before}
    totals = {k: sum(s[k] for s in rows) for k in ("total","passed","failed","skipped","socket_events")}
    totals["socket_events"] += len(events)
    ok = not (bad or inventory["missing"] or events or any(any(v.values()) for v in delta.values()))
    ok = ok and all(s["ok"] for s in rows)
    r = dict(tool=TAG, xlsx_backend="stdlib xlsx_io (仅既有模板，不含 openpyxl)",
             historical_views=["winter_rehearsal_kit","winter_ops_runbook_kit"], scan=inventory, before=before, after=after, delta=delta,
             baseline_delta=mismatch, baseline_bad=bad, suites=rows, remaining=todo[len(rows):],
             api_calls=0, cost_cny="0.00", ok=ok, **totals)
    publish(d, r, a.force)
    print(totals, delta, "baseline_bad", bad)
    return int(not ok)


ERRORS = (ValueError, TypeError, OSError, KeyError, AttributeError, IndexError)


def main(argv=None):
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="mode", required=True)
    sub.add_parser("list")
    q = sub.add_parser("run")
    q.add_argument("--out-dir", required=True)
    q.add_argument("--only")
    q.add_argument("--exclude")
    q.add_argument("--fail-fast", action="store_true")
    q.add_argument("--force", action="store_true")
    sub.add_parser("verify-report").add_argument("--report-dir", required=True)
    a = p.parse_args(argv)
    try:
        if a.mode=="list":
            print(dumps(scan()))
        elif a.mode=="verify-report":
            verify(safe(a.report_dir))
            print("报告完整")
        else:
            return run(a)
        return int(bool(events))
    except ERRORS as exc:
        print("拒绝：", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
