import sys
events = []
api_events = []
def offline(event, args):
    if event in {"urllib.Request","http.client.connect","http.client.send"}:
        api_events.append(event)
        raise PermissionError(event)
    if event.startswith("socket."):
        events.append(event)
        raise PermissionError(event)
sys.addaudithook(offline)
sys.dont_write_bytecode = True

import hashlib
import json
import os
import stat
from pathlib import Path

ROOT = Path(__file__).absolute().parent
PARENT = ROOT.parent
LOG = ROOT / "domain_mismatch_verification.log"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def check(path, directory=False, missing=False):
    p = Path(path)
    if not str(path).strip() or ".." in p.parts or str(path).startswith(("//", "\\\\")):
        raise ValueError("unsafe path")
    p = p.absolute()
    for q in [*reversed(p.parents), p]:
        if q.name.casefold().rstrip(" .") in {"held_out","held-out","test"} or ":" in q.name or q.name.endswith((" ", ".")):
            raise ValueError("restricted path")
        try:
            s = q.lstat()
        except FileNotFoundError:
            if missing:
                continue
            raise
        if q.is_symlink() or getattr(s, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("link/reparse point")
        if not (stat.S_ISDIR if directory or q != p else stat.S_ISREG)(s.st_mode):
            raise ValueError("wrong file type")
    return p

def snapshot():
    protected, parent = {}, {}
    def visit(p, target):
        if p == ROOT:
            return
        if p.name.lower() in {"test","held_out","held-out"}:
            raise ValueError("sealed subtree")
        s = p.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s,"st_file_attributes",0) & 1024:
            raise ValueError("link")
        if stat.S_ISDIR(s.st_mode):
            for f in sorted(p.iterdir()):
                visit(f, target)
        else:
            target[p.relative_to(PARENT.parent).as_posix()] = sha(p.read_bytes())
    for d in ("dryrun","runs","materials/dev","materials/dev_winter","materials/dev_winter_v2"):
        visit(PARENT.parent/d, protected)
    visit(PARENT/"PREREGISTRATION_PROTOCOL.md", protected)
    visit(PARENT, parent)
    return [protected,parent]

if __name__ == "__main__":
    before = snapshot()
    print(list(map(len,before)))
    with LOG.open("x",encoding="utf8") as f:
        f.write("SYNTHETIC | domain_mismatch_kit | offline\n"+json.dumps(before,sort_keys=True)+"\n")
    print(LOG.read_text("utf8").splitlines()[0], LOG.stat().st_size)
