import sys, os
events=[]
def offline(event,args):
    if event.startswith(('socket.','urllib.','http.client.')):
        events.append(event)
        raise RuntimeError(event)
sys.addaudithook(offline)
import json, hashlib, stat
from pathlib import Path
if not (sys.implementation.name=='cpython' and sys.version_info[:2]==(3,12)
        and sys.flags.utf8_mode and sys.dont_write_bytecode and not sys.flags.optimize
        and os.getenv('PYTHONHASHSEED')=='0'):
    raise SystemExit('Require CPython 3.12 PYTHONHASHSEED=0 -B -X utf8 without -O')
def sha(b):
    return hashlib.sha256(b).hexdigest()
def encode(obj):
    return (json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
skip={'claim_evidence_matrix_kit','winter_intake_validator_kit','outcome_downgrade_kit','held_out'}
def scan(root):
    result={}
    def visit(p):
        if p.name.lower() in skip or (p.name.lower()=='test' and p.parent.name.lower()=='materials'):
            return
        s=p.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s,'st_file_attributes',0)&1024:
            raise RuntimeError(p)
        if stat.S_ISDIR(s.st_mode):
            for f in p.iterdir():
                visit(f)
        else:
            result[p.relative_to(root).as_posix()]=sha(p.read_bytes())
    parent=root/'prereg_winter_test_v1'
    for item in ('dryrun','runs','materials/dev','materials/dev_winter','materials/dev_winter_v2'):
        visit(root/item)
    visit(parent/'PREREGISTRATION_PROTOCOL.md')
    protected=result
    result={}
    visit(parent)
    return dict(protected=protected,parent=result)

import atexit
@atexit.register
def check_events():
    if events:
        print('blocked network events',events,flush=True)
        os._exit(3)
