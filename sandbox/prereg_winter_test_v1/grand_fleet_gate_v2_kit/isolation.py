"""Single writer. CPython tripwire for trusted, pinned scripts, not an OS jail."""
import sys, os, stat, hashlib, json, subprocess, tempfile
from pathlib import Path
from contextlib import contextmanager

ROOT = Path(__file__).absolute().parent
HOME = ROOT.parent
BOX = HOME.parent
PIN = '65d79b420a5ae5883d67e08c411bd498009d4c8abb034cc08c6e0f45c443b5c6'
events = []
import threading
permits = threading.local()
probe = marker = None
limit = ROOT


def need(ok, msg='invalid evidence'):
    if not ok:
        raise ValueError(msg)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def baseline():
    raw = check(ROOT/'baseline.json').read_bytes()
    need(sha(raw)==PIN, 'baseline digest')
    return json.loads(raw)


def plain(p):
    try:
        s = p.lstat()
    except FileNotFoundError:
        return
    need(not getattr(s,'st_file_attributes',0)&1024 and not p.is_symlink(), 'link '+str(p))
    need(stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode) and s.st_nlink==1, 'non-private '+str(p))


def check(raw, base=ROOT):
    p = Path(os.fsdecode(raw))
    need('..' not in p.parts and not str(p).startswith(('//','\\\\')) and
         not (p.drive and not p.root), 'ambiguous path')
    p = p.absolute()
    p.relative_to(base)
    for n in [*reversed(p.parents[:len(p.parts)-len(base.parts)]),p]:
        if n.name:
            need(n.name.lower() not in ('test','held_out') and not n.is_reserved()
                 and ':' not in n.name and not n.name.endswith((' ','.')), 'excluded path')
            plain(n)
    return p


def audit(e,a,counter=events):
    if e.startswith('socket.') or e.startswith(('urllib.','http.client.')):
        counter.append(e)
        if marker and counter is events:
            with marker.open('a') as f:
                print(e,file=f)
        raise PermissionError(e)
    if e=='subprocess.Popen' and getattr(permits,'ticket',None)==a:
        permits.ticket = None
        return
    if e in ('subprocess.Popen','os.system','os.exec','os.spawn','os.posix_spawn','os.startfile','os.fork','os.forkpty'):
        raise PermissionError(e)
    if e in ('os.link','os.symlink'):
        if not marker and probe!=tuple(map(Path,a[:2])):
            raise PermissionError(e)
        for x in a[:2]:
            check(x,limit)
    if e in ('open','os.listdir','os.scandir') and a and a[0] is not None and not isinstance(a[0],int):
        if {'test','held_out'} & {s.lower() for s in Path(os.fsdecode(a[0])).parts}:
            raise PermissionError('sealed')
        if e=='open' and a[2] & (os.O_CREAT|os.O_TRUNC|os.O_WRONLY|os.O_RDWR|os.O_APPEND):
            check(a[0],limit)
    if e in ('os.mkdir','os.rename','os.remove','os.rmdir','os.truncate','os.chmod','os.utime','os.chown'):
        for x in a[:2 if e=='os.rename' else 1]:
            p = Path(x).absolute()
            if e=='os.remove' and (marker or probe and p==probe[1]):
                check(p.parent,limit)
            else:
                check(p,limit)


need(sys.implementation.name=='cpython' and sys.version_info[:2]==(3,12) and
     sys.flags.utf8_mode and sys.dont_write_bytecode and not sys.flags.optimize and
     os.getenv('PYTHONHASHSEED')=='0','require CPython 3.12 -B -X utf8 PYTHONHASHSEED=0')
sys.addaudithook(audit)
check(ROOT,Path(ROOT.anchor))
launch = subprocess.run


@contextmanager
def local(tmp):
    old = tempfile.tempdir, tempfile.TemporaryDirectory
    class Local(old[1]):
        def __init__(self,suffix=None,prefix=None,dir=None,*args,**kw):
            if dir is None or not Path(dir).absolute().is_relative_to(tmp):
                dir = tmp
            super().__init__(suffix,prefix,dir,*args,**kw)
    tempfile.tempdir, tempfile.TemporaryDirectory = str(tmp),Local
    try:
        yield
    finally:
        tempfile.tempdir,tempfile.TemporaryDirectory = old


def approved(script):
    p = check(script,limit)
    h = sha(p.read_bytes())
    need(any(Path(k).name==p.name and v==h for k,v in baseline()['parent'].items()
             if k.endswith('.py') and (p.name.startswith('test_') or p.name in
             ('verify_p1.py','cli.py','smoke.py','rollback.py','steps.py','budget_sim_cli.py','rehearsal_cli.py',
              'runbook_cli.py','qa_check.py','snapshot_tool.py','csv_to_jsonl.py','openai_adapter.py','winter_cli.py',
              'hint_and_arb.py','export_paper_tables.py','release_audit.py',
              'run_full_suite_check.py','collab_tool.py','citations_to_frame.py'))), 'unlisted '+str(p))
    return p


def spawn(script,tmp,cwd,args=(),boot=False,**kw):
    tmp = check(tmp,limit)
    cwd = check(cwd,tmp)
    script = approved(check(script,tmp))
    need('--live' not in args and (script.name!='openai_adapter.py' or '--dry-run' in args))
    env = {k:v for k,v in os.environ.items() if k.upper() in
           ('SYSTEMROOT','WINDIR','SYSTEMDRIVE','COMSPEC','PATH','USERPROFILE','HOMEDRIVE','HOMEPATH')}
    env.update(TEMP=str(tmp),TMP=str(tmp),TMPDIR=str(tmp),PYTHONHASHSEED='0',
               PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1')
    cmd = [sys.executable,'-B','-X','utf8','-S',str(ROOT/'isolation.py'),str(tmp),
           str(int(boot)),str(script),*map(str,args)]
    line = subprocess.list2cmdline(cmd)
    permits.ticket = (sys.executable,line,str(cwd),env)
    if not marker:
        print('$',line,'cwd=',cwd,file=sys.stderr,flush=True)
    try:
        return launch(cmd,executable=sys.executable,cwd=str(cwd),env=env,**kw)
    finally:
        permits.ticket = None


def good_worker(p):
    return sha(p.read_bytes())==baseline()['parent'][HOME.name+'/suite_master_check_kit/worker.py']


def nested(cmd,**kw):
    cwd = Path(kw.pop('cwd',Path.cwd()))
    kw.pop('env',None)
    need(not set(kw)-{'capture_output','encoding','errors','timeout','text'} and
         cmd[:4]==[sys.executable,'-B','-X','utf8'],'child flags')
    rest = cmd[4:]
    if rest[0]=='-S':
        rest = rest[1:]
    if Path(rest[0]).name=='worker.py':
        worker = check(rest[0],limit)
        need(good_worker(worker) and len(rest)==3 and rest[2] in ('cli.py','smoke.py','verify_p1.py','test_paper_tables.py'))
        rest = rest[2:]
    boot = rest[0]=='-c'
    if boot:
        # Never execute caller-supplied code. Reproduce the rehearsal AUDIT trailer.
        rest = rest[2:]
    return spawn(cwd/rest[0],limit,cwd,rest[1:],boot,**kw)


if __name__=='__main__':
    import runpy
    limit = check(sys.argv[1])
    marker = limit/'.events'
    boot = sys.argv[2]=='1'
    entry = approved(sys.argv[3])
    subprocess.run = nested
    sys.path[0] = str(entry.parent)
    sys.path.extend([str(entry.parent.parent),str(limit/HOME.name)])
    sys.argv = sys.argv[3:]
    with local(limit):
        if entry.name in ('test_citations_kit.py','test_winter_collab.py','collab_tool.py','citations_to_frame.py'):
            adapter = check(HOME/'suite_master_check_kit/xlsx_io.py',HOME)
            need(sha(adapter.read_bytes())==baseline()['parent'][adapter.relative_to(BOX).as_posix()])
            import types
            mod = sys.modules['xlsx_io'] = types.ModuleType('xlsx_io')
            exec(compile(adapter.read_bytes(),str(adapter),'exec'),mod.__dict__)
            mod.install()
        try:
            runpy.run_path(str(entry),run_name='__main__')
        finally:
            if boot:
                print('AUDIT:'+json.dumps(events),file=sys.stderr)


