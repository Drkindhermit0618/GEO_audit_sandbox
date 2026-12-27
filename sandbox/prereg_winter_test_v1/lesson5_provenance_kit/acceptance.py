"""PRE_COLLECTION_AUDIT / SYNTHETIC_REHEARSAL"""
from snapshot import ROOT, snapshot, events
from cli import OUT, present, SCOPE
import sys
import os
import hashlib
import json
import re
import tempfile
import subprocess
from pathlib import Path
from contextlib import redirect_stdout, redirect_stderr

LOG = ROOT/"lesson5_provenance_verification.log"
REPORT = ROOT/"REPORT_FOR_GEMINI_LESSON5_PROVENANCE.md"
parent = ROOT.parent
baseline = json.loads((ROOT/"baseline.json").read_bytes())["files"]
python = [sys.executable, "-B", "-X", "utf8"]


def run(args, cwd=ROOT, expected=0):
    print("cwd", cwd, "command", subprocess.list2cmdline(args))
    r = subprocess.run(args, cwd=cwd, capture_output=True, encoding="utf8")
    print("stdout:", r.stdout, "stderr:", r.stderr, "exit:", r.returncode, sep="\n")
    assert r.returncode == expected
    return r.stdout + r.stderr


def compare(stage, old, new):
    for k in old:
        a,b = old[k],new[k]
        diff = [sorted(a.keys()-b.keys()),sorted(b.keys()-a.keys()),
                sorted(x for x in a.keys() & b.keys() if a[x]!=b[x])]
        print(stage,k,len(b),[len(x) for x in diff],diff)
        assert not any(diff)


def audit_files():
    for p in sorted(ROOT.rglob("*")):
        if p.is_dir():
            assert p in (ROOT/"example", OUT), p
        elif p != LOG:
            assert p.suffix != ".pyc" and present(p)
            data = p.read_bytes()
            print(p.relative_to(ROOT).as_posix(),len(data),hashlib.sha256(data).hexdigest(),
                  "first:",data.decode().splitlines()[0])


def parent_run():
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        dest = Path(temp)/parent.name
        for k,h in {**baseline["protected"], **baseline["parent"]}.items():
            rel = Path(k)
            if rel.parts[0] == parent.name:
                if len(rel.parts)!=2 or rel.suffix != ".py" and rel.name not in {
                        "authoring_template_100.csv", "mock_fixture.json"}:
                    continue
            elif not (k.startswith("materials/") or k in {
                    "dryrun/clean_dev_v1/cases.jsonl","runs/dev_inputs.json"}):
                continue
            src = parent.parent/rel
            target = Path(temp)/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(src.read_bytes())
            assert hashlib.sha256(target.read_bytes()).hexdigest()==h
        output = run(python+["-c","import random,runpy;random.seed(0);runpy.run_path('verify_p1.py',run_name='__main__')"],dest)
        assert "Ran 33 tests" in output and "skipped" not in output and "socket.events: 0" in output


def accept():
    assert __debug__ and sys.version_info[:2]==(3,12) and sys.implementation.name=="cpython"
    assert sys.flags.utf8_mode and sys.dont_write_bytecode and os.environ["PYTHONHASHSEED"]=="0"
    print(SCOPE,sys.version,sys.argv,"PYTHONHASHSEED=0")
    before = snapshot(parent)
    compare("development->pre",baseline,before)
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        os.environ.update(TMP=tmp,TEMP=tmp,TMPDIR=tmp)
        tests = run(python+["test_provenance_audit.py"])
        n = int(re.search(r"Ran (\d+) tests",tests)[1])
        assert n>=40 and "skipped" not in tests and "hardlink REAL" in tests
        parent_run()
        build = python+["cli.py","build"]
        run(build+(["--force"] if OUT.exists() else []))
        run(build,expected=2)
        run(build+["--force"])
        run(python+["cli.py","verify"])
        original = {p:p.read_bytes() for p in OUT.iterdir()}
        assert len(original)==5
        rollback = python+["rollback.py"]
        run(rollback+["--dry-run"])
        assert all(p.read_bytes()==v for p,v in original.items())
        run(rollback)
        assert not any(OUT.iterdir())
        run(build)
        for p,v in original.items():
            b=p.read_bytes()
            print("restoration",p.name,hashlib.sha256(v).hexdigest(),hashlib.sha256(b).hexdigest(),v==b)
            assert v==b
        run(python+["cli.py","verify"])
    after = snapshot(parent)
    compare("pre->post",before,after)
    compare("development->post",baseline,after)
    assert not events
    print("socket_events=0 api_calls=0 ¥0.00")
    print("tests",n,"symlink", "REAL" if "symlink REAL" in tests else "WinError 1314 SIMULATED")
    audit_files()


if __name__=="__main__":
    assert subprocess.check_output(["git","rev-parse","--abbrev-ref","HEAD"]).strip()==b"exp/winter100-dev"
    present(LOG)
    with LOG.open("a", encoding="utf8",newline="\n") as log, redirect_stdout(log), redirect_stderr(log):
        try:
            print("git rev-parse --abbrev-ref HEAD stdout=exp/winter100-dev stderr='' exit=0")
            print(subprocess.list2cmdline(python+sys.argv))
            accept()
        except BaseException:
            import traceback
            traceback.print_exc()
            print("acceptance failed exit=1")
            raise
        print("acceptance PASS exit=0")
    data=LOG.read_bytes()
    print(LOG,len(data),data.decode().splitlines()[0])
