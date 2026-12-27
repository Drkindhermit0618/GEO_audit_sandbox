import sys
events = []
def offline(event, args):
    if event.startswith('socket.'):
        events.append(event)
        raise RuntimeError(event)

sys.addaudithook(offline)
import os, json, hashlib, stat
from pathlib import Path
K = Path(__file__).resolve().parent
P = K.parent
S = P.parent
def files(root):
    for f in root.iterdir():
        if f == K or f.name.casefold() in ('held_out','test'):
            continue
        if f.is_symlink() or getattr(f.lstat(),'st_file_attributes',0) & 1024:
            raise ValueError(f)
        if f.is_dir():
            yield from files(f)
        else:
            yield f

def snapshot():
    protected = [P/'PREREGISTRATION_PROTOCOL.md']
    for d in ('dryrun','runs','materials/dev','materials/dev_winter','materials/dev_winter_v2'):
        group = list(files(S/d))
        print(d,len(group))
        protected.extend(group)
    return {name:{f.relative_to(S).as_posix():hashlib.sha256(f.read_bytes()).hexdigest()
                  for f in sorted(group)}
            for name,group in [('protected',protected),('parent',files(P))]}

import runpy, tempfile, functools
def compare():
    baseline=json.loads((K/"baseline.json").read_bytes())
    for key,after in snapshot().items():
        before=baseline[key]
        delta=[len(after.keys()-before.keys()),len(before.keys()-after.keys()),
               sum(after[n]!=before[n] for n in before.keys() & after.keys())]
        print(key,len(before),delta)
        assert delta==[0,0,0]
    dirs=[p.relative_to(K).as_posix() for p in K.rglob("*") if p.is_dir()]
    print("directories",dirs)
    assert set(dirs)=={"example","example/raw_submission","example/blind_bundle"}

if __name__=="__main__":
    try:
        if sys.argv[1]=="parent":
            os.chdir(P)
            sys.path.insert(0,str(P))
            with tempfile.TemporaryDirectory(dir=K) as t:
                original=tempfile.TemporaryDirectory
                def local(*args,**kw):
                    kw["dir"]=t
                    return original(*args,**kw)
                tempfile.TemporaryDirectory=local
                tempfile.tempdir=t
                sys.argv=["verify_p1.py"]
                runpy.run_path("verify_p1.py",run_name="__main__")
        else:
            compare()
    finally:
        print("socket.events",len(events),"API=0 CNY=0.00")
        assert not events
