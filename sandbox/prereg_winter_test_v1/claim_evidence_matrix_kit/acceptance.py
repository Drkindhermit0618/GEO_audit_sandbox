"""Run from the kit; output is the merged acceptance stream."""
import offline
import sys
import subprocess
import tempfile
import stat
import re
from unittest.mock import patch
import cli
from claim_auditor import BASE, SCOPE, audit

from pathlib import Path
import hashlib,json,os
root=BASE.parents[2]
parent=root/'sandbox/prereg_winter_test_v1'
kit=parent/'claim_evidence_matrix_kit'
skip={'claim_evidence_matrix_kit','winter_intake_validator_kit','outcome_downgrade_kit','held_out'}
def files(p):
    if p.is_symlink() or p.is_junction(): raise ValueError(p)
    if p.is_file():
        yield p
        return
    for f in sorted(p.iterdir()):
        if f.name.lower() in skip or (p.name.lower()=='materials' and f.name.lower()=='test'): continue
        yield from files(f)
def snap():
    def group(paths):
        return {f.relative_to(root).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for p in paths for f in files(p)}
    return dict(protected=group([root/'sandbox'/n for n in ('dryrun','runs','materials/dev','materials/dev_winter','materials/dev_winter_v2')]+[parent/'PREREGISTRATION_PROTOCOL.md']),existing=group([parent]))

assert kit == BASE
before=json.loads((BASE/'baseline.json').read_bytes())
assert len(before['protected']) == 620

def compare(phase, a, b):
    for key,x in a.items():
        y=b[key]
        diff=[len(x.keys()-y.keys()),len(y.keys()-x.keys()),sum(x[k]!=y[k] for k in x.keys() & y.keys())]
        print(phase,key,len(x),diff)
        assert not any(diff)

def call(cwd, command, expected=0):
    cmd=[sys.executable,'-B','-X','utf8',*command.split()]
    env=dict(os.environ,TMP=str(cwd),TEMP=str(cwd),TMPDIR=str(cwd))
    r=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,encoding='utf8')
    print(cwd,cmd,'exit',r.returncode,'stdout:',r.stdout,'stderr:',r.stderr,flush=True)
    assert r.returncode==expected
    return r.stdout+r.stderr

def regression(tmp):
    work=tmp/'prereg_winter_test_v1'
    count=0
    for key, sha in (before['existing'] | before['protected']).items():
        src=root/key
        if src.parent==parent:
            if not (src.suffix=='.py' and not src.name.startswith(('restore','rollback')) or
                    src.name in ('mock_fixture.json','authoring_template_100.csv')):
                continue
        elif not (key in ('sandbox/runs/dev_inputs.json','sandbox/dryrun/clean_dev_v1/cases.jsonl')
                  or re.fullmatch(r'sandbox/materials/dev(?:_winter(?:_v2)?)?/D[0-9]+\.json',key)):
            continue
        blob=src.read_bytes()
        assert cli.digest(blob)==sha
        dst=tmp/src.relative_to(root/'sandbox')
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes(blob)
        assert cli.digest(dst.read_bytes())==sha
        count+=1
    print('SHA checked copies',count)
    runner=work/'offline_parent.py'
    runner.write_text("import sys, runpy\n"+(BASE/'offline.py').read_text('utf8')+
                      "\nrunpy.run_path('verify_p1.py',run_name='__main__')\n",encoding='utf8')
    log=call(work,'offline_parent.py')
    assert 'Ran 33 tests' in log and 'socket.events: 0' in log and 'skipped' not in log

def trials(tmp):
    for name in ['cli.py','rollback.py','offline.py','claim_auditor.py','example/ledger.json','example/sentences.md']:
        dst=tmp/name
        dst.parent.mkdir(exist_ok=True)
        dst.write_bytes((BASE/name).read_bytes())
    paper=tmp/'paper.tex'
    paper.write_text(r'引用=采纳。误差 0.1\%。',encoding='utf8')
    assert len(audit(paper))==2
    call(tmp,'claim_auditor.py paper.tex',1)
    out=tmp/'example/out'
    build='cli.py build'
    ops=['cli.py verify',build+' --force','rollback.py','rollback.py --dry-run']
    call(tmp,build)
    for name in ('note.txt','other.bin'):
        (out/name).write_bytes(b'keep')
    def state():
        return {p.name:(p.readlink() if p.is_symlink() else p.read_bytes()) for p in out.iterdir()}
    original=state()
    assert all(original[k]==v for k,v in cli.bundle().items())
    call(tmp,build,2)
    for cmd in ops[0],ops[1],ops[3]:
        call(tmp,cmd)
        assert state()==original
    def reject(kind):
        snapshot=state()
        print('challenge',p.name,kind)
        for cmd in ops:
            log=call(tmp,cmd,2)
            assert state()==snapshot and 'REFUSED:' in log
            if kind in ('hardlink','symlink'):
                assert kind in log
    for name in cli.bundle():
        p=out/name
        with p.open('ab') as f:
            f.write(b'X')
        reject('append')
        p.unlink()
        reject('missing')
        p.write_bytes(original[name])
    alias=tmp/'alias'
    os.link(p,alias)
    reject('hardlink')
    alias.unlink()
    print('hardlink REAL')
    p.rename(alias)
    try:
        p.symlink_to(alias)
    except OSError as exc:
        if getattr(exc,'winerror',None)!=1314:
            raise
        print(repr(exc))
        alias.rename(p)
        real=Path.lstat
        def simulated(path):
            if path==cli.OUT/name:
                return os.stat_result((stat.S_IFLNK,)+(0,)*9)
            return real(path)
        with patch.object(Path,'lstat',simulated):
            for args in [('verify',),('build',True),('rollback',),('rollback',False,True)]:
                try:
                    cli.run(*args)
                except ValueError as e:
                    assert 'symlink' in str(e)
                    print(args,e,'refused')
                else:
                    raise AssertionError(args)
        print('symlink WinError 1314 SIMULATED')
    else:
        reject('symlink')
        p.unlink()
        alias.rename(p)
        print('symlink REAL')
    call(tmp,ops[2])
    assert state()=={'note.txt':b'keep','other.bin':b'keep'}
    call(tmp,build)
    assert state()==original
    for name in cli.bundle():
        a,b=cli.digest(original[name]),cli.digest((out/name).read_bytes())
        print('rollback/rebuild',name,a,b,a==b)
        assert a==b

def main():
    print(SCOPE,sys.version,'PYTHONHASHSEED=0')
    pre=snap()
    compare('development->pre',before,pre)
    log=call(BASE,'-m unittest -v test_claim_audit')
    assert int(re.search(r'Ran (\d+) tests',log)[1])>=45 and 'skipped' not in log
    for fn in regression,trials:
        with tempfile.TemporaryDirectory(dir=BASE,prefix='check-') as temp:
            fn(Path(temp))
        assert not Path(temp).exists()
    if not cli.OUT.exists():
        call(BASE,'cli.py build')
    call(BASE,'cli.py verify')
    post=snap()
    compare('pre->post',pre,post)
    compare('development->post',before,post)
    assert not offline.events and not list(BASE.rglob('*.pyc')) and not list(BASE.glob('check-*'))
    print('socket_events=0 api_calls=0 ¥0.00 pyc=0 temporary=0')

if __name__=='__main__':
    main()
