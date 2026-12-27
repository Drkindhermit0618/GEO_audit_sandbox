"""Offline acceptance; run as a fresh interpreter with -B -X utf8."""
import guard
from contextlib import redirect_stdout, redirect_stderr
import difflib
import io
import json
from pathlib import Path
import sys
import traceback
import unittest

import paper_verdict as cli
import parent_check
import render
import rollback
import rules
import test_paper_verdict as tests

ROOT = guard.ROOT
LOG = ROOT/'paper_verdict_verification.log'
REPORT = ROOT/'REPORT_FOR_GEMINI_PAPER_VERDICT.md'
BASE = ROOT/'baseline.json'
BASE_SHA = 'c06de3b12f4032bc482c1eff0c23cd6218f2d1069dacbd38ce65355ef03184e1'
HEADER = 'PAPER VERDICT | 离线验收 | stdout + stderr'


def need(ok, label):
    if not ok:
        raise RuntimeError(label)


def compare(left,right,label):
    for group,a,b in zip(('protected','parent'),left,right):
        delta = [sorted(b.keys()-a.keys()),sorted(a.keys()-b.keys()),
                 sorted(k for k in a.keys() & b.keys() if a[k]!=b[k])]
        print(label,group,len(a),len(b),'added/deleted/changed',list(map(len,delta)))
        need(a==b,delta)


def call(module,*args,expected=0):
    print('\n$ python -B -X utf8',module.__name__+'.py',*args,'[in process]')
    rc = module.main(list(args))
    print('exit=',rc,'expected=',expected)
    need(rc==expected,'exit mismatch')


def workflow():
    data = tests.sample()
    need(all(x['mode']=='SYNTHETIC' for x in data.values()),'non-synthetic fixture')
    expected = render.render(rules.evaluate(data))
    folder = cli.OUT
    if any(guard.check(folder/n).exists() for n in render.NAMES):
        need(cli.verify(folder)==expected,'existing example differs; leave untouched')
        call(rollback)
    args = ['build',*tests.OPTIONS]
    call(cli,'evaluate',*tests.OPTIONS)
    call(cli,*args)
    call(cli,'verify')
    original = cli.verify(folder)
    need(original==expected,'initial output mismatch')
    call(cli,*args,expected=2)
    call(cli,*args,'--force')
    call(rollback,'--dry-run')
    need(cli.verify(folder)==original,'force/dry-run changed output')
    for name in (render.MD,render.MANIFEST):
        p = guard.check(folder/name)
        altered = original[name]+b'EDIT'
        print('tamper probe',name)
        try:
            p.write_bytes(altered)
            call(cli,'verify',expected=2)
            call(cli,*args,'--force',expected=2)
            call(rollback,expected=2)
            for n,content in original.items():
                need((folder/n).read_bytes()==(altered if n==name else content),'unsafe modification')
        finally:
            if p.exists() and p.read_bytes()==altered:
                p.write_bytes(original[name])
    call(rollback)
    need(not any((folder/n).exists() for n in original),'rollback incomplete')
    call(cli,*args)
    call(cli,'verify')
    rebuilt = cli.verify(folder)
    for name,content in original.items():
        print('before/after',name,guard.sha(content),guard.sha(rebuilt[name]),content==rebuilt[name])
    need(original==rebuilt,'rebuild mismatch')
    print('rollback + rebuild 5/5 byte-identical')


def inventory():
    print('\nREADBACK relative_path | bytes | SHA-256 | first line')
    for p in sorted(ROOT.rglob('*')):
        guard.check(p)
        if p.is_dir():
            need(p in (ROOT/'example',tests.INPUTS,cli.OUT),'residual directory '+str(p))
        elif p!=LOG:
            need(p.suffix not in ('.pyc','.tmp','.pyo'),'cache/temp file')
            data = p.read_bytes()
            path = p.relative_to(ROOT).as_posix()
            print(path,len(data),guard.sha(data),data.decode().splitlines()[0],sep=' | ')
    print('residual temp/cache directories=0')
    print('\nSource diff (new files, LF)')
    for p in sorted([*ROOT.glob('*.py'),*tests.INPUTS.glob('*.json'),REPORT]):
        name = p.relative_to(ROOT).as_posix()
        print(''.join(difflib.unified_diff([],p.read_text(encoding='utf8').splitlines(True),
                                           fromfile='/dev/null',tofile=name)))


def run():
    print(HEADER)
    print('$',sys.executable,'-B -X utf8 acceptance.py',sys.version)
    print('Codex / provider=none / stdlib / root=',ROOT)
    print('PARENT_PATH=PARENT_SHA256=NEXT_REVISION=CANDIDATE_PATH=<not supplied>')
    print('Initial command record and first failed tests: development.json (exit 1, fixture + Windows ACL)')
    need(sys.dont_write_bytecode and sys.flags.utf8_mode,'use -B -X utf8')
    raw = guard.check(BASE).read_bytes()
    need(guard.sha(raw)==BASE_SHA,'baseline identity')
    dev = json.loads(raw)
    before = guard.snapshot()
    need(list(map(len,before))==[620,336],'unexpected baseline size')
    compare(dev,before,'development/pre')
    try:
        workflow()
        print('$ python -B -X utf8 test_paper_verdict.py [in process]')
        suite = unittest.defaultTestLoader.loadTestsFromModule(tests)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        ok = result.wasSuccessful() and not result.skipped and result.testsRun>=45
        print('unit exit=',int(not ok),'tests=',result.testsRun,'skipped=',len(result.skipped))
        need(ok,'unit failure')
        print('$ python -B -X utf8 parent_check.py [in process: runpy verify_p1.py]')
        parent_check.run()
        print('parent exit=0')
    finally:
        after = guard.snapshot()
        compare(before,after,'pre/post')
        compare(dev,after,'development/post')
        print('audit events:',guard.events)
        need(not guard.events,'network activity')
        print('socket_events=0 api_calls=0 cost=¥0.00')
    inventory()


def main():
    guard.check(LOG)
    buf = io.StringIO()
    rc = 0
    with redirect_stdout(buf), redirect_stderr(buf):
        try:
            run()
        except Exception:
            traceback.print_exc()
            rc = 1
        print('acceptance exit='+str(rc))
    body = buf.getvalue().encode()
    LOG.write_bytes(body)
    first = LOG.read_bytes().decode().splitlines()[0]
    need(first==HEADER,'log header')
    footer = ('READBACK '+LOG.name+' | bytes=%012d | first='+first+'\nEND OF RECORD\n')
    total = len(body)+len((footer%0).encode())
    with LOG.open('ab') as stream:
        stream.write((footer%total).encode())
    saved = LOG.read_bytes()
    need(saved==body+(footer%total).encode() and len(saved)==total,'log write')
    print(LOG,first,total,guard.sha(saved))
    if rc:
        print(buf.getvalue()[-2500:])
    return rc


if __name__=='__main__':
    sys.exit(main())
