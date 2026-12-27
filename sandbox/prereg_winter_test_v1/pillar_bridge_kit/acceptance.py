"""Execute in a fresh interpreter: python -B -X utf8 acceptance.py."""
import guard
from contextlib import redirect_stdout, redirect_stderr
import io
import json
import sys
import traceback
import unittest

import bridge
import parent_check
import rollback
import test_pillar_bridge as tests

ROOT = guard.ROOT
BASE = ROOT/'baseline.json'
DIGEST = 'a43af3463cca6831737f5ca7893686b840009eb38310fe4413b6847d02118bf1'
LOG = ROOT/'pillar_bridge_verification.log'
REPORT = ROOT/'REPORT_FOR_GEMINI_PILLAR_BRIDGE.md'
HEADER = 'PILLAR BRIDGE | 离线验收记录'
MARK = '=== BEGIN ACCEPTANCE ==='


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def compare(a,b,phase):
    for key,x,y in zip(('protected','parent'),a,b):
        delta = [sorted(y.keys()-x.keys()),sorted(x.keys()-y.keys()),
                 sorted(k for k in x.keys() & y.keys() if x[k]!=y[k])]
        print(phase,key,len(x),len(y),'added/deleted/changed',list(map(len,delta)))
        need(x==y,delta)


def call(module,*args,expected=0):
    print('$ python -B -X utf8',module.__name__+'.py',*args,'[in-process]')
    code = module.main(list(args))
    print('exit=',code,'expected=',expected)
    need(code==expected,'unexpected exit')


def workflow():
    out = bridge.OUT
    dest = bridge.targets(out)
    expected = bridge.generate(bridge.a.DEFAULT)
    need(all(x['mode']=='SYNTHETIC' for x in bridge.a.decode(expected[bridge.PROV])['inputs'].values()),
         'only synthetic fixtures allowed')
    if any(p.exists() for p in dest.values()):
        need(bridge.verify(out)==expected,'existing example differs')
        call(rollback)
    call(bridge,'adapt')
    call(bridge,'build')
    call(bridge,'verify')
    first = bridge.verify(out)
    need(first==expected,'render drift')
    call(bridge,'build',expected=2)
    call(bridge,'build','--force')
    for name in (bridge.render.MD,bridge.MAN):
        p = dest[name]
        modified = first[name]+b'EDIT'
        print('tamper',name)
        try:
            p.write_bytes(modified)
            call(bridge,'verify',expected=2)
            call(bridge,'build','--force',expected=2)
            call(rollback,expected=2)
            need({k:f.read_bytes() for k,f in dest.items()}=={**first,name:modified},'unsafe deletion')
        finally:
            if p.exists() and p.read_bytes()==modified:
                p.write_bytes(first[name])
    call(rollback,'--dry-run')
    need(bridge.verify(out)==first,'dry-run changed files')
    call(rollback)
    need(not any(p.exists() for p in dest.values()),'rollback incomplete')
    call(bridge,'build')
    call(bridge,'verify')
    second = bridge.verify(out)
    for name,raw in first.items():
        left,right = guard.sha(raw),guard.sha(second[name])
        print('rollback/rebuild',name,left,right,'byte_equal=',raw==second[name])
        need(left==right and raw==second[name],name)
    print('rollback/rebuild 6/6 byte-identical')


def run():
    need(sys.dont_write_bytecode and sys.flags.utf8_mode and __debug__,'require -B -X utf8')
    raw = BASE.read_bytes()
    need(guard.sha(raw)==DIGEST,'baseline digest')
    base = json.loads(raw)
    need(len(base[0])==620,'protection scope')
    print('baseline',DIGEST,'worker=Codex provider=local CPython',sys.version)
    print('PARENT_PATH=',guard.PARENT,'PARENT_SHA256=<未指定单文件> NEXT_REVISION=<未指定> CANDIDATE_PATH=<未指定>')
    before = guard.snapshot()
    compare(base,before,'dev -> before')
    try:
        workflow()
        print('$ python -B -X utf8 test_pillar_bridge.py [in-process]')
        result = unittest.TextTestRunner(verbosity=2,stream=sys.stdout).run(
            unittest.defaultTestLoader.loadTestsFromModule(tests))
        ok = result.testsRun>=45 and result.wasSuccessful() and not result.skipped
        print('tests',result.testsRun,'skips',len(result.skipped),'exit=',int(not ok))
        need(ok,'unit tests')
        print('$ python -B -X utf8 parent_check.py [runpy]')
        parent_check.run()
        print('parent exit=0')
    finally:
        after = guard.snapshot()
        compare(before,after,'before -> after')
        compare(base,after,'dev -> after')
        extra = [p for p in ROOT.rglob('*') if (p.is_dir() and p not in
                 (ROOT/'example',bridge.OUT)) or p.suffix in ('.pyc','.tmp')]
        print('temporary/cache=',extra)
        need(not extra,'residue')
        print('socket_events=',len(guard.events),'api_calls=0 cost=¥0.00')
        need(not guard.events,'network audit')
    for p in sorted(ROOT.rglob('*')):
        if p==LOG or p.is_dir():
            continue
        body = guard.check(p).read_bytes()
        print('READBACK',p.relative_to(ROOT).as_posix(),len(body),guard.sha(body),
              'first=',repr(body.decode('utf8').splitlines()[0]))
    print('VERDICT PASS | synthetic workflow only')


def main():
    buf = io.StringIO()
    code = 0
    with redirect_stdout(buf),redirect_stderr(buf):
        print('$ python -B -X utf8 acceptance.py')
        try:
            run()
        except BaseException:
            traceback.print_exc()
            code = 1
        print('acceptance exit=',code)
    previous = LOG.read_text(encoding='utf8') if LOG.exists() else HEADER+'\n'
    prefix = previous.split('\n'+MARK+'\n')[0].rstrip()
    content = prefix+'\n'+MARK+'\n'+buf.getvalue()
    line = 'READBACK '+LOG.name+' first='+HEADER+' bytes='
    size = len((content+line+'0000000000\n').encode())
    raw = (content+line+f'{size:010d}\n').encode()
    LOG.write_bytes(raw)
    saved = LOG.read_bytes()
    need(saved==raw and len(saved)==size and saved.decode().splitlines()[0]==HEADER,'log readback')
    print(saved.decode().split(MARK)[-1].splitlines()[-4:])
    print(LOG,len(saved),guard.sha(saved))
    return code


if __name__=='__main__':
    sys.exit(main())
