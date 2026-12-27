"""离线回归；破坏性用例均在本包的临时副本操作。"""
from guard import scan,sha,events
import os,sys,subprocess,tempfile,json,stat,re
from pathlib import Path
from unittest.mock import patch
import cli
from cli import ROOT,EX,OUT,SAMPLES

BASE=json.loads((ROOT/'baseline.json').read_bytes())
SB=ROOT.parent.parent
LOG=ROOT/'winter_intake_verification.log'

def log(*items):
    s=' '.join(map(str,items))
    print(s)
    with LOG.open('a',encoding='utf8',newline='\n') as stream:
        print(s,file=stream)

def compare(title,a,b):
    for group,x in a.items():
        y=b[group]
        diff=[len(x.keys()-y.keys()),len(y.keys()-x.keys()),sum(x[k]!=y[k] for k in x.keys()&y.keys())]
        log(title,group,len(x),diff)
        assert diff==[0,0,0]
    assert len(a['protected'])==620

def run(folder,command,expected=0):
    args=[sys.executable,'-B','-X','utf8',*command.split()]
    env=dict(os.environ,TEMP=str(TMP),TMP=str(TMP),TMPDIR=str(TMP),PYTHONPATH=os.pathsep.join((str(TMP),str(ROOT))))
    r=subprocess.run(args,cwd=folder,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    output=r.stdout.decode('utf8').replace('\r\n','\n')
    log(folder,'>',subprocess.list2cmdline(args),'\n'+output,'exit=',r.returncode)
    assert r.returncode==expected,command
    return output

def parent():
    folder=TMP/ROOT.parent.name
    names=('csv_to_jsonl dual_blind runner_skeleton schema stats_export test_dual_blind '
           'test_p1 test_prereg_stats validate_test_set verify_p1 winter_cli winter_guard').split()
    paths=[ROOT.parent.name+'/'+n for n in [*(x+'.py' for x in names),'mock_fixture.json','authoring_template_100.csv']]
    paths+=['runs/dev_inputs.json','dryrun/clean_dev_v1/cases.jsonl']
    paths+=[f'materials/{d}/D{i:02}.json' for d,n in [('dev',10),('dev_winter',100),('dev_winter_v2',100)] for i in range(1,n+1)]
    hashes=BASE['protected']|BASE['parent']
    for name in paths:
        data=(SB/name).read_bytes()
        assert sha(data)==hashes[name]
        dest=TMP/name
        dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_bytes(data)
        assert sha(dest.read_bytes())==hashes[name]
    log('parent SHA-256 verified before/after copy',len(paths))
    out=run(folder,'verify_p1.py')
    assert 'Ran 33 tests ' in out and '\nOK\n' in out and 'socket.events: 0' in out and 'skipped' not in out

def snapshot(out):
    return {p.name:p.read_bytes() for p in out.iterdir()}

def exercise():
    work=TMP/'copy'
    out=work/'example'/'out'
    out.mkdir(parents=True)
    for name in ('cli.py','guard.py','intake_validator.py','rollback.py',*('example/'+k for k in SAMPLES)):
        (work/name).write_bytes((ROOT/name).read_bytes())
    def call(command,code=0):
        return run(work,command,code)
    build='cli.py build'
    force=build+' --force'
    verify='cli.py verify'
    roll='rollback.py'
    dry=roll+' --dry-run'
    call(build)
    call(build,2)
    call(force)
    call(verify)
    orig=snapshot(out)
    assert orig==cli.render() and len(orig)==5
    extras={'note.txt':b'keep','other.bin':bytes(range(20))}
    for name,data in extras.items():
        (out/name).write_bytes(data)
    def refuse(reason=''):
        before=snapshot(out)
        for cmd in (verify,force,roll,dry):
            assert reason in call(cmd,2)
            assert snapshot(out)==before
    for name,data in orig.items():
        p=out/name
        log('tamper',name)
        with p.open('ab') as stream:
            stream.write(b'!')
        refuse()
        log('missing',name)
        p.unlink()
        refuse()
        p.write_bytes(data)
    log('40/40 tampered/missing refusals unchanged')
    p=out/next(iter(orig))
    alias=work/'alias'
    os.link(p,alias)
    assert p.lstat().st_nlink==2
    refuse('hardlink')
    alias.unlink()
    log('hardlink REAL')
    target=work/'target'
    p.rename(target)
    try:
        p.symlink_to(target)
    except OSError as e:
        log(repr(e),str(e))
        if getattr(e,'winerror',None)!=1314:
            raise
        target.rename(p)
        real=Path.lstat
        def fake(path):
            if path==p:
                return os.stat_result((stat.S_IFLNK|0o777,*tuple(real(path))[1:]))
            return real(path)
        before=snapshot(out)
        with patch.object(Path,'lstat',fake),patch.object(cli,'OUT',out):
            for action,force_arg,dry_arg in [('verify',False,False),('build',True,False),('rollback',False,False),('rollback',False,True)]:
                try:
                    cli.operate(action,force_arg,dry_arg)
                except ValueError as err:
                    assert str(err)=='symlink'
                else:
                    raise AssertionError(action)
        assert before==snapshot(out)
        log('symlink WinError 1314 SIMULATED')
    else:
        refuse('symlink')
        p.unlink()
        target.rename(p)
        log('symlink REAL')
    call(dry)
    assert snapshot(out)==orig|extras
    call(roll)
    assert snapshot(out)==extras
    call(build)
    assert snapshot(out)==orig|extras
    for name,data in orig.items():
        restored=(out/name).read_bytes()
        log('rollback/rebuild',name,sha(data),sha(restored),data==restored)
        assert sha(data)==sha(restored)
    log('5/5 byte-identical; note.txt other.bin preserved')

if __name__=='__main__':
    log('PRE_COLLECTION_INTAKE / SYNTHETIC_REHEARSAL',sys.version,sys.flags)
    before=scan(SB)
    compare('开发前→验收前',BASE,before)
    try:
        with tempfile.TemporaryDirectory(dir=ROOT,prefix='check-') as temp:
            TMP=Path(temp)
            # 在父脚本执行前安装与本包相同的审计钩子。
            (TMP/'sitecustomize.py').write_text('import guard\n',encoding='utf8')
            tests=run(ROOT,'test_intake_validator.py')
            assert int(re.search(r'Ran (\d+) tests',tests)[1])>=45 and '\nOK\n' in tests and 'skipped' not in tests
            parent()
            exercise()
            if not OUT.exists() or not any(OUT.iterdir()):
                run(ROOT,'cli.py build')
            run(ROOT,'cli.py verify')
            assert not list(ROOT.rglob('*.pyc'))
    finally:
        after=scan(SB)
        compare('验收前→验收后',before,after)
        compare('开发前→验收后',BASE,after)
    assert not events and not list(ROOT.glob('check-*'))
    log('socket_events=0 api_calls=0 ¥0.00 pyc=0 temp=0 ACCEPTED')
