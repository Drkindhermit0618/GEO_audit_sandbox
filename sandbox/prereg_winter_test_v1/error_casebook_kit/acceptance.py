import sys
events=[]
def offline(e,a):
    if e.startswith("socket."):
        events.append(e)
        raise RuntimeError(e)
sys.addaudithook(offline)
from pathlib import Path
import hashlib,json,os
K=Path("sandbox/prereg_winter_test_v1/error_casebook_kit").absolute()
P=K.parent
S=P.parent
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def tree(root,dirs):
    result={}
    for d in dirs:
        for base,children,files in os.walk(d):
            if Path(base)==P and K.name in children: children.remove(K.name)
            for name in children+files:
                path=Path(base)/name
                assert not path.is_symlink() and not getattr(path.lstat(),'st_file_attributes',0)&1024
                assert "heldout" not in name.lower().replace("-","").replace("_","")
            for name in files:
                f=Path(base)/name
                result[f.relative_to(root).as_posix()]=sha(f)
    return result
def snapshot():
    a=tree(S,[S/x for x in ("dryrun","runs","materials/dev","materials/dev_winter","materials/dev_winter_v2")])
    f=P/"PREREGISTRATION_PROTOCOL.md"
    a[f.relative_to(S).as_posix()]=sha(f)
    return [a,tree(P,[P])]

import subprocess
LOG=K/"error_casebook_verification.log"


def append(msg):
    with LOG.open("a",encoding="utf8",newline="\n") as f:
        f.write(msg+"\n")
    assert LOG.read_bytes().splitlines()[0]


def run(args, cwd=Path.cwd()):
    cmd=[sys.executable,"-B","-X","utf8",*map(str,args)]
    result=subprocess.run(cmd,cwd=cwd,capture_output=True,encoding="utf8")
    append(f"cwd={cwd}\n$ {subprocess.list2cmdline(cmd)}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}\nexit={result.returncode}")
    print(args[0],result.returncode)
    if result.returncode:
        print(result.stdout,result.stderr)
        raise SystemExit(result.returncode)
    return result.stdout+result.stderr


def compare():
    before=json.loads((K/"baseline.json").read_bytes())
    for label,a,b in zip(["protected","parent"],before,snapshot()):
        delta=[sorted(b.keys()-a.keys()), sorted(a.keys()-b.keys()),
               sorted(k for k in a.keys() & b.keys() if a[k]!=b[k])]
        line=f"{label} {len(a)}/{len(b)} added/deleted/changed={list(map(len,delta))} {delta}"
        append(line)
        print(line)
        assert not any(delta)
    dirs=[d for d in K.rglob("*") if d.is_dir() and d != K/"example"]
    append(f"remaining temporary directories={dirs}; socket={len(events)} API=0 ¥0.00")
    assert not events and not dirs


def suite():
    example=K/"example"
    cli=K/"casebook_cli.py"
    run([cli,"build","--input",example/"records.json","--out",example,"--force"])
    run([cli,"verify","--out",example])
    out=run([K/"test_error_casebook.py"])
    print([x for x in out.splitlines() if "1314" in x or "链接拒绝" in x or "Ran " in x])
    parent=run(["-c", """import sys,runpy,tempfile
from pathlib import Path
base=Path("error_casebook_kit").absolute()
tempfile.tempdir=str(base)
original=tempfile.TemporaryDirectory
def inside(*args,**kw):
    kw["dir"]=str(base)
    return original(*args,**kw)
tempfile.TemporaryDirectory=inside
runpy.run_path("verify_p1.py",run_name="__main__")"""],P)
    assert "Ran 33 tests" in parent
    compare()


def inventory():
    compare()
    for p in sorted(K.rglob("*")):
        if p.is_file() and p!=LOG:
            data=p.read_bytes()
            line=f"{p.relative_to(K)} bytes={len(data)} SHA256={sha(p)} first={data.decode('utf8').splitlines()[0]}"
            print(line)
            append(line)
    append("exit=0；全部受管产物重算一致，保护范围无差异。")
    data=LOG.read_bytes()
    print(LOG,len(data),sha(LOG),data.decode().splitlines()[0])


if __name__=="__main__":
    assert Path.cwd()==S.parent
    if sys.argv[1]=="suite":
        suite()
    else:
        inventory()
