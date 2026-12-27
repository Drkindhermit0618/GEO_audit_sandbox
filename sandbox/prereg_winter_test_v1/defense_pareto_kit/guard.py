"""Offline audit and scoped filesystem checks."""
import sys

sys.dont_write_bytecode = True
events = []
apis = []


def block(event, args):
    if event.startswith("socket."):
        events.append(event)
    elif event in ("urllib.Request", "http.client.connect", "http.client.send"):
        apis.append(event)
    else:
        return
    raise PermissionError(event)


sys.addaudithook(block)
import atexit
import hashlib
import stat
from pathlib import Path

ROOT = Path(__file__).absolute().parent
PARENT = ROOT.parent
LOG = ROOT / "defense_pareto_verification.log"
ZERO = "socket_events=0 api_calls=0 费用=¥0.00"


@atexit.register
def audit():
    print(f"socket_events={len(events)} api_calls={len(apis)} 费用=¥0.00", file=sys.stderr)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def allowed(p):
    if (p.name.casefold() in {"test", "held_out", "held-out"} or
            p.name.endswith((" ", ".")) or ":" in p.name or p.is_reserved()):
        raise ValueError("禁止路径")


def kind(p):
    allowed(p)
    s = p.lstat()
    if (p.is_symlink() or stat.S_ISLNK(s.st_mode) or
            getattr(s, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError("拒绝链接或重解析点")
    if stat.S_ISDIR(s.st_mode):
        return "dir"
    if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
        raise ValueError("非独立普通文件")
    return "file"


def check(path, directory=False, missing=False, write=False):
    p = Path(path).absolute()
    if ".." in p.parts or p.anchor.startswith(("//", "\\\\")):
        raise ValueError("不安全路径")
    if write and p.is_relative_to(PARENT.parent.parent) and not p.is_relative_to(ROOT):
        raise ValueError("仓库内只允许写入本包")
    for q in [*reversed(p.parents), p]:
        try:
            if kind(q) != ("dir" if directory or q != p else "file"):
                raise ValueError("文件类型错误")
        except FileNotFoundError:
            if not missing:
                raise
    return p


def snapshot():
    base = PARENT.parent
    protected, parent = {}, {}

    def walk(p, table):
        if p == ROOT:
            return
        if kind(p) == "dir":
            for child in sorted(p.iterdir()):
                walk(child, table)
        else:
            table[p.relative_to(base).as_posix()] = sha(p.read_bytes())

    for d in ("dryrun", "runs", "materials/dev", "materials/dev_winter", "materials/dev_winter_v2"):
        walk(base / d, protected)
    walk(PARENT / "PREREGISTRATION_PROTOCOL.md", protected)
    walk(PARENT, parent)
    return [protected, parent]


if __name__ == "__main__":
    import json
    before = snapshot()
    assert len(before[0]) == 620
    with LOG.open("x", encoding="utf8") as f:
        print("SYNTHETIC | defense_pareto_kit | offline", file=f)
        print(json.dumps(before, sort_keys=True), file=f)
    print(LOG.read_text("utf8").splitlines()[0], LOG.stat().st_size, list(map(len, before)))
