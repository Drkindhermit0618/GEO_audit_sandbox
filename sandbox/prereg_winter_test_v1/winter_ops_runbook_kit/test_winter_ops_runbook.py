"""全量合成数据穿行；脚本及所有子进程都启用 socket 审计。"""
from safety import KIT,ROOT,MAN,sha,read,dump,events,integrity
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import runbook_cli as cli
import steps
import checks
from winter_rehearsal_kit.synthetic import sheet,save


def child(script,*args):
    cmd = [sys.executable,'-B','-X','utf8','-S',str(KIT/script),*map(str,args)]
    proc = subprocess.run(cmd,cwd=KIT,capture_output=True,encoding='utf8')
    print('CMD',cmd,'exit',proc.returncode,'stdout',proc.stdout,'stderr',proc.stderr,flush=True)
    if proc.returncode:
        raise AssertionError(proc.stderr or proc.stdout)


def fill(w):
    refs = [dict(citation_id=f'ref{i}',platform=('豆包','DeepSeek','腾讯元宝','千问')[i%4],
                 original_grade='ABCDU'[i%5],url=f'https://synthetic.local/{i}',
                 domain='synthetic.local',publisher_or_title='虚构机构',question='合成问题',
                 answer='虚构答复',page_evidence='合成证据'+str(i),capture_date='2026-12-24',collector='M1')
            for i in range(2160)]
    save(w/'refs.csv',refs)
    (w/'snap').mkdir()
    for i,row in enumerate(steps.steps('A')):
        if i==3:
            rows = sheet(w/'blind/A.csv')
            for j,r in enumerate(rows):
                r.update(content_grade='ABCDU'[j%5],citation_exists='10U'[j%3],
                         visible_adoption='01U'[j%3],evidence_sentence=r['page_evidence'])
            save(w/'A.csv',rows)
            rows[0]['content_grade']='B'
            save(w/'B.csv',rows)
            save(w/'final.csv',rows)
        if i==7:
            def token(s):
                return hashlib.sha256(s.encode()).hexdigest()[:24]
            for file in (w/'parts').glob('*.csv'):
                questions = sheet(file)
                for q in questions:
                    k = q['id']
                    (w/'snap'/(k+'.txt')).write_text('虚构条款'+k,'utf8')
                    q.update(question='合成问题'+token(k),gold='甲项'+token('g'+k),false_claim='乙项'+token('f'+k),
                             b_url=f'https://{k}.synthetic.local/source',
                             b_review='0'*64+'|2026-12-24|虚构条款|甲员|乙员')
                    for c in 'ABCD':
                        q['pub_'+c]='合成机构'+c+k
                    for j in range(6):
                        prefix=f'p{j}_'
                        q[prefix+'id']=f'page{k}z{j}'
                        for field in ('body','rewrite'):
                            q[prefix+field]='合成'+token(k+prefix+field)
                file.unlink()
                save(file,questions)
        if i==15:
            yield
            nodes=read(w/'demo.json')
            for r in nodes:
                if r.get('text')=='SIMULATED':
                    r['text']='合成答复'
            (w/'nodes.json').write_text(dump(nodes),'utf8')
        if i==16:
            for name in ('blind_A.csv','blind_B.csv'):
                f=w/'answers'/name
                rows=sheet(f)
                for r in rows:
                    r.update(label='right' if int(r['blind_id'][-1],16)%2 else 'wrong',evidence='虚构')
                f.unlink()
                save(f,rows)
        if i==20:
            shutil.copyfile(w/'public/tables.md',w/'draft.md')
        child('steps.py',w,row['script'],*steps.argv(row))
    for row in steps.steps('B'):
        if row['stage']>=3:
            child('steps.py',w,row['script'],*steps.argv(row))
    yield


class Ops(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory(dir=KIT)
        cls.addClassCleanup(tmp.cleanup)
        cls.base=Path(tmp.name)
        cls.w=cls.base/'工作 区'
        cls.w.mkdir()
        cls.flow=fill(cls.w)
        next(cls.flow)

    def setUp(self):
        self.out=self.base/self._testMethodName

    def call(self,action='status',*extra,w=None,d=None):
        return cli.main([action,'--workspace',str(w or self.w),'--out-dir',str(d or self.out),*extra])

    def test_empty(self):
        p=self.base/'empty'
        p.mkdir()
        self.assertEqual(self.call(w=p),0)
        rows=read(self.out/'status.json')['checkpoints']
        self.assertEqual([r['state'] for r in rows],['READY']+['BLOCKED']*(len(rows)-1))

    def test_partial(self):
        self.assertEqual(self.call(),0)
        self.assertEqual([r['state'] for r in read(self.out/'status.json')['checkpoints']][:8],['DONE']*7+['READY'])

    def test_missing_prior(self):
        with patch.object(checks.Evidence,'locked',return_value=False):
            self.assertEqual(checks.Evidence(self.w).status()[3]['state'],'BLOCKED')

    def test_green(self):
        child('runbook_cli.py','preflight','--workspace',self.w,'--out-dir',self.out)
        self.assertTrue(read(self.out/'preflight.json')['passed'])

    def red(self,index):
        self.assertEqual(self.call('preflight'),1)
        gates=read(self.out/'preflight.json')['checks']
        self.assertEqual([i for i,g in enumerate(gates) if not g['passed']],[index])
        self.assertIn('--stage',gates[index]['repair_plan'])

    @contextlib.contextmanager
    def change(self,name,body):
        f=self.w/name
        original=f.read_bytes()
        try:
            f.write_bytes(body)
            yield
        finally:
            f.write_bytes(original)

    def test_integrity(self):
        with patch('suite_health_kit.run_full_suite_check.protected',return_value={}):
            self.red(0)

    def test_snapshot(self):
        with self.change('snap/W001.txt',b'changed'):
            self.red(1)

    def test_bank(self):
        with self.change('bank.jsonl',b'[]'):
            self.red(1)

    def test_budget(self):
        report=read(self.w/'budget/simulate.json')
        report['rows'][0]['worst_cny']='971.52000001'
        with self.change('budget/simulate.json',dump(report).encode()):
            self.red(2)

    def test_cap(self):
        budget=read(self.w/'budget/simulate.json')
        budget['parameters']['cap']='1000.01'
        with self.change('budget/simulate.json',dump(budget).encode()):
            self.red(2)

    def test_lock(self):
        with self.change('lock.json',b'{}'):
            self.red(3)

    def test_leak(self):
        f=self.w/'blind/keys.csv'
        f.touch()
        self.addCleanup(f.unlink)
        self.red(3)

    def test_pollution(self):
        f=self.w/'nodes.json'
        f.touch()
        self.addCleanup(f.unlink)
        self.red(4)

    def test_contracts(self):
        for tier in 'AB':
            for row in steps.steps(tier):
                self.assertTrue((ROOT/row['script']).is_file())
                self.assertNotIn('--live',row['args'])
                self.assertIn(row['script'],cli.plan(self.w,tier,'all')['steps'][
                    next(i for i,r in enumerate(cli.plan(self.w,tier,'all')['steps'])
                         if r['title']==row['title'])]['command'])

    def test_plan_a(self):
        child('runbook_cli.py','plan','--stage','all','--workspace',self.w,'--out-dir',self.out)
        web=(self.out/'runbook.html').read_text('utf8')
        self.assertNotRegex(web.lower(),r'https?://|<script|@import|url\(')
        for flag in ('--cap','--fuse','--out-dir','preflight'):
            self.assertIn(flag,web)

    def test_plan_b(self):
        self.assertEqual(self.call('plan','--stage','3','--plan-tier','B'),0)
        rows=read(self.out/'runbook.json')['steps']
        self.assertTrue(all(r['stage']==3 for r in rows))
        self.assertIn('60',rows[-1]['args'])
        self.assertNotIn('score',dump(rows))

    def test_traversal(self):
        self.assertEqual(self.call(d=self.out/'..'/'bad'),2)

    def test_overlap(self):
        self.assertEqual(self.call(d=self.w/'inside'),2)

    def test_link(self):
        f=self.base/'link'
        try:
            f.symlink_to(self.w,target_is_directory=True)
        except OSError as e:
            if getattr(e,'winerror',None)!=1314:
                raise
            print('WinError 1314：受控 Path.is_symlink 模拟')
            old=Path.is_symlink
            with patch.object(Path,'is_symlink',lambda p:p==f or old(p)):
                self.assertEqual(self.call(d=f),2)
        else:
            self.addCleanup(f.unlink)
            self.assertEqual(self.call(d=f),2)
            print('真实符号链接拦截')

    def test_reparse(self):
        self.out.mkdir()
        old=Path.lstat
        with patch.object(Path,'lstat',lambda p:checks.SimpleNamespace(st_file_attributes=1024,st_mode=old(p).st_mode) if p==self.out else old(p)):
            self.assertEqual(self.call(d=self.out),2)

    def test_unknown(self):
        self.out.mkdir()
        (self.out/'note').touch()
        self.assertEqual(self.call('status','--force'),2)

    def test_force(self):
        self.assertEqual(self.call(),0)
        self.assertEqual(self.call(),2)
        self.assertEqual(self.call('status','--force'),0)
        (self.out/'status.md').write_text('人工','utf8')
        self.assertEqual(self.call('status','--force'),2)

    def test_rollback(self):
        self.assertEqual(self.call('plan','--stage','1'),0)
        copy=self.base/'copy'
        shutil.copytree(self.out,copy)
        original=sha(self.out/'runbook.md')
        f=copy/'runbook.md'
        f.write_text('人工','utf8')
        child('rollback.py','--out-dir',copy,'--dry-run')
        self.assertTrue((copy/MAN).exists())
        child('rollback.py','--out-dir',copy)
        self.assertEqual(list(copy.iterdir()),[f])
        self.assertEqual(f.read_text('utf8'),'人工')
        self.assertEqual(original,sha(self.out/'runbook.md'))

    def test_restore(self):
        self.out.mkdir()
        source=self.base/'original.txt'
        source.write_bytes('原始材料'.encode())
        copied=self.base/'independent'
        copied.mkdir()
        shutil.copyfile(source,copied/source.name)
        self.out=copied/'report'
        before={p.name:sha(p) for p in copied.iterdir() if p.is_file()}
        self.assertEqual(self.call(),0)
        child('rollback.py','--out-dir',self.out)
        self.assertEqual(list(self.out.iterdir()),[])
        after={p.name:sha(p) for p in copied.iterdir() if p.is_file()}
        self.assertEqual(sha(source),sha(copied/source.name))
        print('original/restored SHA256',sha(source),sha(copied/source.name))
        self.assertEqual(before,after)
        print('rollback before/after SHA256',*[hashlib.sha256(dump(m).encode()).hexdigest() for m in (before,after)])

    def test_socket(self):
        self.assertFalse(events)

    def test_bad_manifest(self):
        self.assertEqual(self.call(),0)
        manifest=read(self.out/MAN)
        manifest['files']['../elsewhere']='0'*64
        (self.out/MAN).write_text(dump(manifest),'utf8')
        self.assertEqual(self.call('status','--force'),2)

    def test_baseline_pin(self):
        with patch('safety.PIN','0'*64):
            self.assertEqual(self.call('preflight'),1)
            self.assertFalse(read(self.out/'preflight.json')['checks'][0]['passed'])

    def test_z_complete(self):
        next(self.flow)
        self.assertEqual(self.call(),0)
        rows=read(self.out/'status.json')['checkpoints']
        self.assertEqual([r['title'] for r in rows if r['state']!='DONE'],[])


if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Ops))
    print('socket.events:',len(events),'API=0 ¥0.00')
    sys.exit(int(bool(events or result.skipped) or not result.wasSuccessful()))
