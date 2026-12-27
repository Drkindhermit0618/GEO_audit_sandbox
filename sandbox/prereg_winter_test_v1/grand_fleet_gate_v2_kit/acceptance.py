"""Single-writer end-to-end offline acceptance, including fresh 37-suite scan."""
import os,sys,subprocess,tempfile
from unittest.mock import patch
from types import SimpleNamespace
import cli
import isolation as g
import fleet_v2_runner as f
from snapshot import require,sha

def call(command,expect=0):
    cmd=[sys.executable,'-B','-X','utf8','-S',*command.split()]
    env={k:v for k,v in os.environ.items() if k.upper() in
         ('PATH','SYSTEMROOT','WINDIR','SYSTEMDRIVE','USERPROFILE','COMSPEC','PYTHONHASHSEED')}
    env.update(TEMP=str(g.ROOT),TMP=str(g.ROOT),TMPDIR=str(g.ROOT))
    g.permits.ticket=(sys.executable,subprocess.list2cmdline(cmd),str(g.ROOT),env)
    print('$',subprocess.list2cmdline(cmd),flush=True)
    try:
        p=subprocess.run(cmd,executable=sys.executable,cwd=str(g.ROOT),env=env,
                         capture_output=True,encoding='utf8')
    finally:
        g.permits.ticket=None
    print('stdout:',p.stdout,'stderr:',p.stderr,'exit:',p.returncode,flush=True)
    require(p.returncode==expect,command)
    return p.stderr

COMMANDS=('cli.py verify','cli.py build --force','rollback.py --dry-run','rollback.py')

def contents():
    return {p.name:g.check(p).read_bytes() for p in cli.OUT.iterdir()}

def tamper(files):
    for name,b in files.items():
        p=cli.OUT/name
        for missing in (False,True):
            print('missing' if missing else 'append',name)
            if missing: p.unlink()
            else: p.write_bytes(b+b'!')
            try:
                before=contents()
                for command in COMMANDS:
                    call(command,2)
                    require(before==contents(),command)
            finally:
                p.write_bytes(b)
    print('40/40 rejected unchanged')

def links():
    p=cli.OUT/cli.NAMES[0]
    with tempfile.TemporaryDirectory(dir=g.ROOT) as t:
        q=g.Path(t)/'alias'
        for symbolic in (False,True):
            g.probe=p,q
            try:
                try:
                    (os.symlink if symbolic else os.link)(p,q)
                except OSError as e:
                    if not symbolic or getattr(e,'winerror',None)!=1314: raise
                    print(e)
                    original=g.Path.lstat
                    with patch.object(g.Path,'lstat',lambda x:SimpleNamespace(st_file_attributes=1024)
                                      if x==p else original(x)):
                        require(cli.main(['verify'])==2)
                    print('symlink WinError 1314 SIMULATED')
                else:
                    if symbolic:
                        try: g.check(q)
                        except ValueError: print('symlink REAL')
                        else: raise AssertionError('symlink')
                    else:
                        require(p.stat().st_nlink==2)
                        for c in COMMANDS: call(c,2)
                        print('hardlink REAL')
            finally:
                if os.path.lexists(q): q.unlink()
                g.probe=None

def products():
    if cli.state(cli.OUT):
        call('cli.py verify')
        call('rollback.py')
    call('cli.py build')
    files=cli.state(cli.OUT)
    require(len(files)==5)
    call('cli.py build',2)
    call('cli.py build --force')
    call('cli.py verify')
    require(files==cli.state(cli.OUT))
    tamper(files)
    links()
    require(files==cli.state(cli.OUT))
    extras={'note.txt':b'keep','other.bin':bytes(range(16))}
    created=[]
    try:
        for name,b in extras.items():
            p=cli.OUT/name
            with p.open('xb') as out: out.write(b)
            created.append(p)
        before=contents()
        call('rollback.py --dry-run')
        require(before==contents())
        call('rollback.py')
        require(contents()==extras)
        print('preserved note.txt other.bin')
        call('cli.py build')
        call('cli.py verify')
        for n,b in files.items():
            new=(cli.OUT/n).read_bytes()
            print('rebuilt',n,sha(b),sha(new),b==new)
            require(b==new and sha(b)==sha(new))
    finally:
        for p in created: p.unlink()

def main():
    require(not sys.argv[1:],'no arguments')
    before=f.preflight()
    try:
        f.scan()
        result=f.parse(call('test_fleet_v2_gate.py'))
        require(result['passed']==result['total']>=45)
        products()
        require(not g.events)
        require(not any(p.is_dir() and p.name!='example' for p in g.ROOT.iterdir()),'temp residue')
        require(not list(g.ROOT.rglob('*.pyc')))
        print('PASS',result,'socket_events=0 api_calls=0 ¥0.00')
    finally:
        f.finish(before)

if __name__=='__main__':
    main()
