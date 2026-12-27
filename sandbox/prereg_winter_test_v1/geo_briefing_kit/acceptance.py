import sys
events=[]
def guard(event,args):
    if event.startswith('socket.'):
        events.append(event)
        raise PermissionError(event)
sys.addaudithook(guard)
from pathlib import Path
import hashlib,json
K=Path('sandbox/prereg_winter_test_v1/geo_briefing_kit').absolute()
D=K.parent
B=D.parent
def files(p):
    for q in p.iterdir():
        if q==K: continue
        assert not q.is_symlink() and not getattr(q.lstat(),'st_file_attributes',0)&1024
        if q.is_dir(): yield from files(q)
        else: yield q
def hashes(paths,root):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
def snapshot():
    protected=[D/'PREREGISTRATION_PROTOCOL.md']
    for sub in ('materials/dev','materials/dev_winter','materials/dev_winter_v2','dryrun','runs'):
        protected.extend(files(B/sub))
    return dict(protected=hashes(protected,B),parent=hashes(files(D),D))

import os
import tempfile
import runpy
import re
import contextlib
import io

if sys.argv[1] == "parent":
    original = tempfile.TemporaryDirectory
    tempfile.tempdir = str(K)
    def redirected(*args, **kw):
        kw["dir"] = str(K)
        return original(*args, **kw)
    tempfile.TemporaryDirectory = redirected
    os.chdir(D)
    sys.path.insert(0, str(D))
    output = io.StringIO()
    print("verify_p1.py: TemporaryDirectory ->", K)
    with contextlib.redirect_stderr(output):
        try:
            runpy.run_path("verify_p1.py", run_name="__main__")
        except SystemExit as exc:
            status = exc.code
    print(output.getvalue())
    assert status == 0 and "Ran 33 tests" in output.getvalue() and not events
else:
    old = json.loads((K/"before.json").read_bytes())
    fresh = snapshot()
    for name, a in old.items():
        b = fresh[name]
        delta = dict(added=sorted(b.keys()-a.keys()), deleted=sorted(a.keys()-b.keys()),
                     changed=sorted(k for k in a.keys() & b.keys() if a[k]!=b[k]))
        print(name, len(a),len(b),delta)
        assert not any(delta.values())
    assert len(old["protected"]) == 620
    assert old["protected"] == json.loads((D/"suite_master_check_kit/example/master_report.json").read_bytes())["after"]["protected"]
    dirs = [p.name for p in K.iterdir() if p.is_dir()]
    print("kit directories", dirs)
    assert dirs == ["example"]
print("socket=%d API=0 ¥0.00" % len(events))
