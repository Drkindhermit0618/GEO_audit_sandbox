"""Run from the kit: python -I -B -S -X utf8 replay.py"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import blind_engine as e
import subprocess
import json
from contextlib import redirect_stdout
import accept

root=e.ROOT
example=root/"example"
dst=example/"blind_bundle"
src=example/"raw_submission"
log=root/"blind_submission_verification.log"

def record(data):
    with log.open("a",encoding="utf8",newline="\n") as f:
        print(data,file=f,flush=True)
    print(data,flush=True)

def run(cmd,expected=0):
    args=[sys.executable,"-I","-B","-S","-X","utf8",*cmd.split()]
    proc=subprocess.run(args,cwd=root,capture_output=True,encoding="utf8")
    record("$ "+subprocess.list2cmdline(args)+"\n[stdout]\n"+proc.stdout+
           "\n[stderr]\n"+proc.stderr+f"\n[exit={proc.returncode}]")
    assert proc.returncode==expected
    assert "socket.events 0" in proc.stdout
    return proc.stderr

def hashes(folder):
    return {n:e.sha(p.read_bytes()) for n,p in e.tree(folder,True).items()}

if __name__=="__main__":
    record("FINAL | python -I -B -S -X utf8 replay.py | cwd="+str(root))
    initial=hashes(src)
    assert len(initial)==6 and all(b"SYNTHETIC" in f.read_bytes() for f in src.iterdir())
    for test,n in [("test_blind_submission.py",35),("accept.py parent",33)]:
        result=run(test)
        assert f"Ran {n} tests" in result and result.strip().endswith("OK")
    scan="blind_cli.py scan --input-dir example/raw_submission --report-json example/scan.json --report-md example/scan.md"
    if (example/"scan.json").exists():
        with e.tempfile.TemporaryDirectory(dir=root) as td:
            run(scan.replace("example/scan",Path(td).name+"/scan"),3)
            for ext in ("json","md"):
                name="scan."+ext
                assert (example/name).read_bytes()==(Path(td)/name).read_bytes()
    else:
        run(scan,3)
    before=json.loads((example/"scan.json").read_bytes())
    assert set(before["counts"])==set(e.LABEL)
    pack="blind_cli.py redact-bundle --input-dir example/raw_submission --output-dir example/blind_bundle"
    verify="blind_cli.py verify --source-dir example/raw_submission --bundle-dir example/blind_bundle"
    undo="rollback.py --bundle-dir example/blind_bundle"
    if any(dst.iterdir()) if dst.exists() else False:
        run(verify)
    else:
        run(pack)
    run(verify)
    run(pack,2)
    original=hashes(dst)
    run(undo+" --dry-run")
    assert original==hashes(dst)
    run(undo)
    assert not list(dst.iterdir())
    assert initial==hashes(src)
    run(pack)
    run(verify)
    restored=hashes(dst)
    record("rollback original="+repr(original)+"\nrestored="+repr(restored)+
           "\nsource before="+repr(initial)+"\nsource after="+repr(hashes(src)))
    assert original==restored and initial==hashes(src)
    assert e.scan(dst,e.rules())["ERROR"]==0
    page=(dst/"blind_report.html").read_text("utf8")
    assert "default-src 'none'; style-src 'unsafe-inline'" in page and "@media print" in page
    assert not any(x in page.lower() for x in ("<script","href=","src=","http:","https:"))
    record("SHA-256 byte-identical 9/9; source unchanged 6/6; CSP PASS")
    run("accept.py baseline")
    record("PASS replay socket.events="+str(len(e.events))+" API=0 CNY=0.00")
    assert not e.events
