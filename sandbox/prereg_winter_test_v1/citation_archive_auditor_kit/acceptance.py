"""从任意工作目录运行；所有破坏性用例限于包内临时副本。"""
import archive_auditor as a
import cli
import subprocess
import tempfile
from unittest.mock import patch
import stat
from pathlib import Path
import hashlib, json, os, sys
os.chdir(cli.ROOT.parents[2])
P = Path('sandbox/prereg_winter_test_v1')
K = P/'citation_archive_auditor_kit'
def sha(b):
    return hashlib.sha256(b).hexdigest()

def scan():
    protected, parent = {}, {}
    exclude = {'held_out','test','grand_fleet_gate_v2_kit','human_arbitration_desk_kit',K.name}
    def visit(path, target):
        if path.is_symlink() or path.is_junction():
            raise ValueError(path)
        if path.is_dir():
            for child in path.iterdir():
                if child.name.casefold() not in exclude:
                    visit(child, target)
        else:
            target[path.as_posix()] = sha(path.read_bytes())
    for name in ('dryrun','runs','materials/dev','materials/dev_winter','materials/dev_winter_v2'):
        visit(P.parent/name, protected)
    visit(P/'PREREGISTRATION_PROTOCOL.md', protected)
    visit(P, parent)
    return dict(protected=protected, parent=parent)

LOG = K/'citation_archive_verification.log'
BASE_SHA = '544981718cc859d00333cf2307ffd4c0c8d7b140c8f7e050000bf2b16a485a11'


def log(*args):
    line = ' '.join(map(str,args))
    with LOG.open('a',encoding='utf8',newline='\n') as f:
        print(line,file=f)
    print(line,flush=True)


def run(folder,*args,code=0):
    cmd = [sys.executable,'-B','-X','utf8',*args]
    r = subprocess.run(cmd,cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                       encoding='utf8')
    log('cwd=',folder,'cmd=',subprocess.list2cmdline(cmd),'exit=',r.returncode,
        'stdout+stderr:\n'+r.stdout)
    assert r.returncode==code
    return r.stdout


def compare(x,y,label):
    for group in x:
        old,new=x[group],y[group]
        changes=[sorted(old.keys()-new.keys()),sorted(new.keys()-old.keys()),
                 sorted(k for k in old.keys()&new.keys() if old[k]!=new[k])]
        log(label,group,len(new),[len(i) for i in changes])
        assert not any(changes),changes


def parent_suite(tmp,base):
    folder=tmp/'p1'
    count=0
    for group, entries in base.items():
        for key,digest in entries.items():
            src=Path(key)
            if group=='parent':
                if src.parent!=P or src.name not in (
                    'csv_to_jsonl.py','dual_blind.py','runner_skeleton.py','schema.py',
                    'stats_export.py','test_dual_blind.py','test_p1.py','test_prereg_stats.py',
                    'validate_test_set.py','verify_p1.py','winter_cli.py','winter_guard.py',
                    'authoring_template_100.csv','mock_fixture.json'):
                    continue
                dst=folder/src.name
            elif key.startswith('sandbox/materials/') or key in ('sandbox/runs/dev_inputs.json','sandbox/dryrun/clean_dev_v1/cases.jsonl'):
                dst=tmp/src.relative_to('sandbox')
            else:
                continue
            data=src.read_bytes()
            assert sha(data)==digest
            dst.parent.mkdir(exist_ok=True,parents=True)
            dst.write_bytes(data)
            assert sha(dst.read_bytes())==digest
            count+=1
    log('P1 SHA-256 verified copies',count)
    guard = ("import sys,runpy; sys.path.insert(0,"+repr(str(K.absolute()))+
             "); import archive_auditor as guard; sys.path.pop(0); "
             "sys.argv=['verify_p1.py']; runpy.run_path('verify_p1.py',run_name='__main__')")
    out=run(folder,'-c',guard)
    assert 'Ran 33 tests ' in out and '\nOK\n' in out and 'socket.events: 0' in out


def state(out):
    return {f.name:(f.read_bytes(),f.stat().st_mtime_ns,f.stat().st_ino)
            for f in out.iterdir()}


def exercise(tmp):
    for name in ['cli.py','archive_auditor.py','rollback.py']:
        data=(K/name).read_bytes()
        (tmp/name).write_bytes(data)
        assert (tmp/name).read_bytes()==data
    out=tmp/'example/out'
    build=('cli.py','build')
    force=build+('--force',)
    verify=('cli.py','verify')
    rollback=('rollback.py',)
    dry=rollback+('--dry-run',)
    run(tmp,*build)
    expected=cli.render()
    assert {k:v[0] for k,v in state(out).items()}==expected
    run(tmp,*build,code=2)
    run(tmp,*force)
    run(tmp,*verify)
    for name in ('note.txt','other.bin'):
        (out/name).write_bytes(b'keep')
    before=state(out)
    run(tmp,*dry)
    assert before==state(out)
    for name,data in expected.items():
        file=out/name
        for mode in ('append','missing'):
            if mode=='append':
                with file.open('ab') as f:
                    f.write(b'!')
            else:
                file.unlink()
            before=state(out)
            for cmd in (verify,force,dry,rollback):
                log(mode,name,cmd)
                run(tmp,*cmd,code=2)
                assert before==state(out)
            file.write_bytes(data)
    log('40/40 rejected unchanged')
    target=out/cli.MANIFEST
    alias=tmp/'alias'
    os.link(target,alias)
    before=state(out)
    for cmd in (verify,force,dry,rollback):
        assert 'hardlink' in run(tmp,*cmd,code=2)
        assert state(out)==before
    alias.unlink()
    log('hardlink REAL')
    target.rename(alias)
    try:
        target.symlink_to(alias.absolute())
    except OSError as e:
        if getattr(e,'winerror',None)!=1314:
            raise
        log(repr(e))
        alias.rename(target)
        original=Path.lstat
        def fake(p):
            if p==target:
                return os.stat_result((stat.S_IFLNK,)+(0,)*9)
            return original(p)
        before=state(out)
        with patch.object(Path,'lstat',fake):
            for action in ('verify','force','dry-run','rollback'):
                try:
                    cli.operate(action,out)
                except ValueError as exc:
                    assert 'symlink' in str(exc)
                else:
                    raise AssertionError(action)
        assert state(out)==before
        log('symlink WinError 1314 SIMULATED')
    else:
        for cmd in (verify,force,dry,rollback):
            assert 'symlink' in run(tmp,*cmd,code=2)
            assert target.is_symlink() and alias.read_bytes()==expected[cli.MANIFEST]
        target.unlink()
        alias.rename(target)
        log('symlink REAL')
    run(tmp,*rollback)
    assert {n:v[0] for n,v in state(out).items()}=={'note.txt':b'keep','other.bin':b'keep'}
    run(tmp,*build)
    for name,data in expected.items():
        rebuilt=(out/name).read_bytes()
        log('rollback + rebuild',name,sha(data),sha(rebuilt),rebuilt==data)
        assert data==rebuilt
    run(tmp,*verify)


def readback():
    for p in sorted(K.rglob('*')):
        if p.is_file() and p!=LOG:
            b=p.read_bytes()
            line=b.decode('utf8').splitlines()[0]
            log('UTF8',p,len(b),sha(b),repr(line))


def main():
    a.runtime()
    log(a.SCOPE,a.NOTICE)
    raw=(K/'baseline.json').read_bytes()
    assert sha(raw)==BASE_SHA
    base=json.loads(raw)
    assert len(base['protected'])==620
    pre=scan()
    compare(base,pre,'开发前→验收前')
    output=run(K,'test_archive_auditor.py')
    assert '\nOK\n' in output and int(output.split('Ran ')[-1].split()[0])>=45
    with tempfile.TemporaryDirectory(dir=K.absolute()) as d:
        parent_suite(Path(d),base)
    assert not Path(d).exists()
    with tempfile.TemporaryDirectory(dir=K.absolute()) as d:
        exercise(Path(d))
    assert not Path(d).exists()
    if not cli.OUT.exists():
        run(K,'cli.py','build')
    run(K,'cli.py','verify')
    assert not list(K.rglob('*.pyc'))
    assert {p.name for p in K.iterdir() if p.is_dir()}=={'example'}
    assert set(p.name for p in cli.OUT.iterdir())==set(cli.render())
    post=scan()
    compare(pre,post,'验收前→验收后')
    compare(base,post,'开发前→验收后')
    readback()
    assert not a.events
    log('PASS socket_events=0 api_calls=0 ¥0.00 pyc=0 temporary=0')


if __name__=='__main__':
    import traceback
    try:
        main()
    except Exception:
        log(traceback.format_exc())
        raise
    finally:
        data=LOG.read_bytes()
        print(LOG.absolute(),len(data),sha(data),data.decode().splitlines()[0])
