"""SYNTHETIC_REHEARSAL / BRIEFING_AUDIT"""
import sys

events = []
def guard(event, args):
    if event.startswith("socket."):
        events.append(event)
        raise PermissionError(event)
sys.addaudithook(guard)

import hashlib, os, json, tempfile, subprocess, runpy, io, contextlib, random
from pathlib import Path
K = Path(__file__).absolute().parent
D = K.parent
B = D.parent
exclude = {f"lesson5_{s}_kit" for s in ("briefing","figure_spec","provenance")}
base = K/"before.json"
tag = "SYNTHETIC_REHEARSAL / BRIEFING_AUDIT"
assert sys.version_info[:2] == (3,12) and os.environ["PYTHONHASHSEED"] == "0"
random.seed(0)

def walk(d):
    for p in sorted(d.iterdir()):
        if d == D and p.name in exclude:
            continue
        assert p.name != "held_out" and not p.is_symlink() and not p.is_junction()
        if p.is_dir():
            yield from walk(p)
        else:
            yield p

def hashes(paths, root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}

def snapshot():
    files = [D/"PREREGISTRATION_PROTOCOL.md"]
    for sub in ("materials/dev","materials/dev_winter","materials/dev_winter_v2","dryrun","runs"):
        files.extend(walk(B/sub))
    protected = hashes(files,B)
    assert len(protected)==620 and protected==json.loads(
        (D/"suite_master_check_kit/example/master_report.json").read_bytes())["after"]["protected"]
    return dict(scope=tag, protected=protected, parent=hashes(walk(D),D))

def isolated(mode):
    with tempfile.TemporaryDirectory(dir=K) as tmp:
        print("isolated",tmp)
        original = tempfile.TemporaryDirectory
        def redirect(*args, **kwargs):
            kwargs["dir"] = tmp
            return original(*args, **kwargs)
        tempfile.TemporaryDirectory = redirect
        tempfile.tempdir = tmp
        os.environ.update(TEMP=tmp,TMP=tmp,TMPDIR=tmp)
        if mode=="parent":
            os.chdir(D)
            sys.path.insert(0,str(D))
            listing = os.listdir
            def filtered(path="."):
                entries = listing(path)
                return [x for x in entries if x not in exclude] if Path(path).absolute()==D else entries
            os.listdir = filtered
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                try:
                    runpy.run_path("verify_p1.py",run_name="__main__")
                except SystemExit as e:
                    code=e.code
            print(err.getvalue())
            assert code==0 and "Ran 33 tests" in err.getvalue()
        else:
            import unittest
            suite = unittest.defaultTestLoader.loadTestsFromName("test_briefing_audit")
            r = unittest.TextTestRunner(stream=sys.stdout,verbosity=2).run(suite)
            assert r.testsRun>=40 and r.wasSuccessful() and not r.skipped
            print("skipped=0")

mode=sys.argv[1]
print(tag,mode,sys.version)
if mode=="baseline":
    data=snapshot()
    with base.open("x",encoding="utf8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
    assert json.loads(base.read_bytes())==data
    print("baseline",len(data["protected"]),len(data["parent"]))
elif mode=="compare":
    old=json.loads(base.read_bytes())
    for key,b in snapshot().items():
        if key=="scope": continue
        a=old[key]
        delta=[len(b.keys()-a.keys()),len(a.keys()-b.keys()),sum(a[k]!=b[k] for k in a.keys()&b.keys())]
        print(key,len(b),delta)
        assert not any(delta)
    assert {p.relative_to(K).as_posix() for p in K.rglob("*") if p.is_dir()}=={"example","example/out"}
    assert not list(K.rglob("*.pyc"))
else:
    assert mode in ("parent","tests")
    isolated(mode)
print("socket_events=%d api_calls=0 ¥0.00"%len(events))
assert not events
