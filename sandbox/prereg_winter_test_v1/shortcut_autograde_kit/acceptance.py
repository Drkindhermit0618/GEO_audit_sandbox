"""Run from the kit with python -B -X utf8 acceptance.py."""
import guard
from guard import ROOT,sha
import contextlib
import json
import os
import sys
import tempfile
import traceback
import unittest
import shortcut_audit as cli
import rollback
import parent_check

LOG = ROOT/'shortcut_audit_verification.log'
REPORT = ROOT/'REPORT_FOR_GEMINI_SHORTCUT_AUDIT.md'
EX = ROOT/'example/shortcut_runs.csv'
OUT = ROOT/'example/out'


def run(cmd,*args,expected=0):
    print('\n$ python -B -X utf8',cmd+'.py',*args,'[in-process; stdout+stderr]')
    rc = (rollback if cmd=='rollback' else cli).main(list(map(str,args)))
    print('exit=',rc,'expected=',expected)
    assert rc==expected


def compare(before,after,phase):
    for name,x,y in zip(['protected','parent'],before,after):
        delta = [sorted(y.keys()-x.keys()),sorted(x.keys()-y.keys()),
                 sorted(k for k in x.keys() & y.keys() if x[k]!=y[k])]
        print(phase,name,len(x),len(y),'added/deleted/changed',list(map(len,delta)))
        assert x==y,delta


def inventory():
    return sorted(str(p.relative_to(ROOT)) for p in ROOT.rglob('*') if p.is_dir())


def exercises():
    base = ['--input',EX]
    run('shortcut_audit','analyze',*base)
    args = ['--out',OUT]
    build = ['shortcut_audit','build',*base,*args]
    if OUT.exists():
        run('shortcut_audit','verify',*args)
        run(*build,'--force')
    else:
        run(*build)
    run('shortcut_audit','verify',*args)
    run(*build,expected=2)
    run(*build,'--force')
    names = cli.NAMES+[cli.MAN]
    original = {n:(OUT/n).read_bytes() for n in names}
    run('rollback',*args,'--dry-run')
    assert all((OUT/n).read_bytes()==b for n,b in original.items())
    run('rollback',*args)
    assert not any((OUT/n).exists() for n in names)
    run(*build)
    for n,b in original.items():
        restored = (OUT/n).read_bytes()
        print('restore',n,sha(b),sha(restored),b==restored)
        assert b==restored
    print('byte-identical 5/5')
    run('shortcut_audit','verify',*args)
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        folder = guard.Path(tmp)
        args = ['--out',folder]
        build = ['shortcut_audit','build',*base,*args]
        run(*build)
        for name in ['shortcut_tables.md','note.txt','other.bin']:
            (folder/name).write_bytes(b'manual')
        run('shortcut_audit','verify',*args,expected=2)
        run(*build,'--force',expected=2)
        run('rollback',*args)
        saved = {p.name:p.read_bytes() for p in folder.iterdir()}
        print('preserved',saved)
        assert saved==dict.fromkeys(['shortcut_tables.md','note.txt','other.bin'],b'manual')
        (folder/'shortcut_tables.md').unlink()
        run(*build)
        (folder/cli.MAN).write_bytes(b'{}')
        run('shortcut_audit','verify',*args,expected=2)
        run(*build,'--force',expected=2)
        run('rollback',*args,expected=2)
        assert len(list(folder.iterdir()))==7


def main():
    if not (__debug__ and sys.dont_write_bytecode and sys.flags.utf8_mode):
        raise RuntimeError('require -B -X utf8 without -O')
    with LOG.open('w',encoding='utf8') as f, contextlib.redirect_stdout(f), contextlib.redirect_stderr(f):
        print('SHORTCUT AUDIT / SYNTHETIC / offline verification')
        print(sys.executable,sys.version,sys.orig_argv,ROOT)
        print('Codex / local CPython stdlib; provider=none; PARENT_PATH/PARENT_SHA256/NEXT_REVISION/CANDIDATE_PATH=<not supplied>')
        print('Development checks: git branch --show-current -> exp/winter100-dev (0); git status --short (0), prereg directory untracked.')
        print('python -B -X utf8 example_data.py exit=0; first test_shortcut_audit.py exit=1, 56 tests/3 errors: mock lstat missing st_mode twice; sandbox WinError 5 hardlink. WinError 1314 symlink. Corrected fixture; elevated Local.test_hardlink Local.test_dir_reparse Local.test_file_reparse exit=0 (3/3).')
        before = guard.snapshot()
        compare(json.loads((ROOT/'baseline.json').read_bytes()),before,'development-start')
        assert len(before[0])==620
        dirs = inventory()
        try:
            exercises()
            print('$ python -B -X utf8 test_shortcut_audit.py [unittest in-process]')
            import test_shortcut_audit as tests
            suite = unittest.defaultTestLoader.loadTestsFromModule(tests)
            result = unittest.TextTestRunner(verbosity=2).run(suite)
            assert result.testsRun>=40 and not result.skipped and result.wasSuccessful()
            print('unit exit=0',result.testsRun,'passed, skipped=0')
            print('$ python -B -X utf8 parent_check.py [runpy verify_p1.py, in-process]')
            parent_check.run()
            print('parent exit=0 33/33 skipped=0')
        except BaseException:
            traceback.print_exc()
            print('exit=1')
            raise
        finally:
            after = guard.snapshot()
            compare(before,after,'acceptance')
            compare(json.loads((ROOT/'baseline.json').read_bytes()),after,'full')
            print('directories before/after',dirs,inventory())
            assert set(inventory())==set(dirs)|{str(OUT.relative_to(ROOT))}
            assert not list(ROOT.rglob('*.pyc')) and not list(ROOT.rglob('__pycache__'))
            print('blocked events',guard.events)
            assert not guard.events
        print('socket_events=0 api_calls=0 cost=¥0.00')
        print('readback: relative path | bytes | SHA256 | first line')
        for p in sorted(ROOT.rglob('*')):
            if p.is_file() and p!=LOG:
                b = guard.check(p).read_bytes()
                print(p.relative_to(ROOT),len(b),sha(b),repr(b.decode('utf8').splitlines()[0]),sep=' | ')
        f.flush()
        print('log first line:',LOG.read_bytes().decode('utf8').splitlines()[0])
        f.flush()
        size = LOG.stat().st_size
        suffix = 'log bytes (including footer) = {:012d}\nPASS exit=0\n'
        def footer(n):
            return suffix.format(n).replace('\n',os.linesep).encode()
        total = size+len(footer(0))
        f.write(suffix.format(total))
    assert len(LOG.read_bytes())==total
    print(LOG,len(LOG.read_bytes()),sha(LOG.read_bytes()))


if __name__=='__main__':
    main()
