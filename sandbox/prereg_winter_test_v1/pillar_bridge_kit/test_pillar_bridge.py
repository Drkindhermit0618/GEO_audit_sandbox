"""Offline bridge integration tests. No subprocess or live network probe."""
import guard
import os
import sys
import stat
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import adapters as a
import bridge as b
import rollback


class Bridge(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=guard.ROOT)
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.out = self.d/'out'
        self.src = self.d/'input.json'
        self.args = ['--out',str(self.out)]

    def build(self):
        self.assertEqual(b.main(['build',*self.args]),0)
        return b.verify(self.out)

    def test_direct(self):
        r = b.adapt(a.DEFAULT)
        self.assertEqual(r['verdict'],a.rules.evaluate(r['inputs']))
        for k,p in a.DEFAULT.items():
            self.assertEqual(r['sources'][k],dict(path=p.relative_to(guard.PARENT).as_posix(),
                bytes=p.stat().st_size,sha256=guard.sha(p.read_bytes())))

    def test_mismatch(self):
        self.assertEqual(a.adapt_mismatch(a.DEFAULT['mismatch'])[0],dict(mode='SYNTHETIC',
            total_citations=270,significant_platform_pairs=3,
            high_domain_low_content_rate='73/228',ghost_rate='16/39'))

    def test_defense(self):
        self.assertEqual(a.adapt_defense(a.DEFAULT['defense'])[0],dict(mode='SYNTHETIC',
            floor_gate_pass_arms=['K','RobustRAG','T'],cliff_arms=['K'],dominated_arms=['W2'],
            pareto_frontier=['K','RobustRAG','T'],significant_h_pairs=3))

    def test_shortcut(self):
        s,_ = a.adapt_shortcut(a.DEFAULT['shortcut'])
        self.assertEqual((s['max_drop_pp'],s['significant_drop_pairs'],len(s['style_dominated_strata'])),
                         ('95/2',4,4))

    def test_paper(self):
        q,_ = a.adapt_blind_qa(a.ENGINE/'example/inputs/blind_qa.json')
        self.assertEqual(q['fields']['page_grade']['alpha'],'17/20')

    def test_nested(self):
        self.src.write_bytes(b'{"mode":"REAL","result":{"status":"PASS","fields":{"a":{"n":270,"kappa":0.8,"alpha":1}}}}')
        q,_ = a.adapt_blind_qa(self.src)
        self.assertEqual((q['n_sampled'],q['fields']['a']['kappa']),(270,'4/5'))

    def real(self, change=None):
        paths = {}
        for key,p in a.DEFAULT.items():
            raw = p.read_bytes().replace(b'SYNTHETIC',b'REAL')
            if key=='blind_qa' and change:
                raw = raw.replace(*change)
            paths[key] = self.d/(key+'.json')
            paths[key].write_bytes(raw)
        return b.adapt(paths)['verdict']

    def test_real(self):
        v = self.real()
        self.assertEqual(v['release_verdict'],'FULL_MAIN_CLAIMS')
        self.assertIn(b'<header>REAL',a.render.render(v)[a.render.HTML])

    def test_pause(self):
        self.assertEqual(self.real((b'PASS',b'PAUSE'))['release_verdict'],'HOLD_PAUSE')

    def test_kappa(self):
        self.assertEqual(self.real((b'4/5',b'0.799999999999999999'))['release_verdict'],'HOLD_PAUSE')

    def test_mixed(self):
        self.assertEqual(self.real((b'REAL',b'SYNTHETIC'))['release_verdict'],'SYNTHETIC_REHEARSAL')

    def test_html(self):
        html = b.generate(a.DEFAULT)[a.render.HTML].decode()
        for token in ("default-src 'none'; style-src 'unsafe-inline'",'@media print','<header>SYNTHETIC'):
            self.assertIn(token,html)
        self.assertNotRegex(html.lower(),r'<script|href=|src=|https?://')

    def test_tex(self):
        doc = b.generate(a.DEFAULT)[a.render.TEX].decode()
        self.assertIn('% '+a.rules.CREDIT,doc)
        self.assertIn(r'Model\_Alpha',doc)
        self.assertEqual(a.render.tex('%&#$'),r'\%\&\#\$')

    def test_manifest(self):
        files = self.build()
        obj = a.decode(files.pop(b.MAN))
        self.assertEqual(obj.pop('self_sha256'),guard.sha(a.render.encode(obj,True)))
        self.assertEqual(obj['files'],{n:dict(bytes=len(v),sha256=guard.sha(v)) for n,v in files.items()})

    def test_force(self):
        original = self.build()
        self.assertEqual(b.main(['build',*self.args]),2)
        self.assertEqual(b.main(['build','--force',*self.args]),0)
        self.assertEqual(b.verify(self.out),original)

    def test_rollback(self):
        original = self.build()
        note = self.out/'other.bin'
        note.write_bytes(b'\x00')
        self.assertEqual(rollback.main(['--dry-run',*self.args]),0)
        self.assertEqual(b.verify(self.out),original)
        self.assertEqual(rollback.main(self.args),0)
        self.assertEqual(list(self.out.iterdir()),[note])
        self.assertEqual(self.build(),original)
        self.assertEqual(note.read_bytes(),b'\x00')

    def test_drift(self):
        self.src.write_bytes(a.DEFAULT['blind_qa'].read_bytes())
        b.build(self.out,dict(a.DEFAULT,blind_qa=self.src),False)
        self.src.write_bytes(self.src.read_bytes()+b' ')
        self.assertEqual(b.main(['verify',*self.args]),2)

    def test_traversal(self):
        self.assertRaises(ValueError,guard.check,self.d/'..'/'x')

    def test_write(self):
        self.assertRaises(ValueError,sys.audit,'open',str(guard.PARENT/'blocked'),None,os.O_WRONLY)

    def test_read(self):
        self.assertRaises(ValueError,a.adapt_mismatch,guard.PARENT.parent/'fake.json')

    def test_hard(self):
        self.link(False)

    def test_sym(self):
        self.link(True)

    def link(self,sym):
        self.src.write_bytes(b'{}')
        dest = self.d/'link.json'
        with patch.object(guard,'_probe',(self.src,dest)):
            try:
                (os.symlink if sym else os.link)(self.src,dest)
            except OSError as e:
                if not sym or getattr(e,'winerror',0)!=1314:
                    raise
                print('WinError 1314: simulated symlink + file/directory reparse')
                self.test_mock_symlink()
                return
            try:
                self.assertRaises(ValueError,guard.check,dest)
                if not sym:
                    self.assertRaises(ValueError,guard.check,self.src)
                print('real link blocked; symlink=',sym)
            finally:
                dest.unlink()

    def test_mock_symlink(self):
        original = Path.is_symlink
        with patch.object(Path,'is_symlink',lambda p:p==self.d or original(p)):
            self.assertRaises(ValueError,guard.check,self.src)

    def reparse(self,target):
        old = Path.lstat
        self.src.write_bytes(b'{}')
        with patch.object(Path,'lstat',lambda p:SimpleNamespace(st_mode=old(p).st_mode,st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
                          if p==target else old(p)):
            self.assertRaises(ValueError,guard.check,self.src)

    def test_file_reparse(self):
        self.reparse(self.src)

    def test_directory_reparse(self):
        self.reparse(self.d)


def tamper(name):
    def test(self):
        expected = self.build()
        expected['note.txt'] = b'extra'
        expected[name] += b'EDIT'
        for n in (name,'note.txt'):
            (self.out/n).write_bytes(expected[n])
        for fn,args in ((b.main,['verify']),(b.main,['build','--force']),
                        (rollback.main,[]),(rollback.main,['--dry-run'])):
            self.assertEqual(fn([*args,*self.args]),2)
            self.assertEqual({p.name:p.read_bytes() for p in self.out.iterdir()},expected)
    return test


def reject(role,old,new):
    def test(self):
        raw = a.DEFAULT[role].read_bytes()
        self.assertIn(old,raw)
        self.src.write_bytes(raw.replace(old,new) if old else new)
        self.assertEqual(b.main(['adapt','--'+role.replace('_','-'),str(self.src)]),2)
    return test


def network(event):
    def test(self):
        isolated = []
        self.assertRaises(PermissionError,guard.audit,event,(),isolated)
        self.assertEqual(isolated,[event] if event not in ('subprocess.Popen','os.system') else [])
        self.assertFalse(guard.events)
    return test


for n in b.NAMES:
    setattr(Bridge,'test_tamper_'+n.replace('.','_'),tamper(n))
for n in ('socket.__new__','socket.connect','socket.getaddrinfo','urllib.Request',
          'http.client.connect','http.client.send','subprocess.Popen','os.system'):
    setattr(Bridge,'test_block_'+n.replace('.','_'),network(n))
for role,keys in dict(mismatch=['groups','high_low','known','significant','dataset_mode'],
                      defense=['cliffs','gate','pareto','adjusted_exact','dataset_mode'],
                      shortcut=['pairs','drop_pp','flag','mode','strata'],
                      blind_qa=['mode','fields','status','alpha','kappa','n_sampled']).items():
    for k in keys:
        setattr(Bridge,'test_missing_'+role+'_'+k,reject(role,('"'+k+'"').encode(),b'"missing"'))
for i,value in enumerate((b'"1/0"',b'0.8',b'NaN',b'false',b'null',b'"2"',b'"1e-1"',b'""')):
    setattr(Bridge,'test_bad_score_'+str(i),reject('blind_qa',b'"4/5"',value))
for name,old,new in [('empty',b'',b''),('duplicate',b'"status"',b'"status":"PASS","status"'),
                     ('bad_mode',b'SYNTHETIC',b'FAKE'),('bool_n',b'270',b'true')]:
    setattr(Bridge,'test_'+name,reject('blind_qa',old,new))
Bridge.test_inexact_drop = reject('shortcut',b'"95/2"',b'"47.500000000000001"')


if __name__=='__main__':
    unittest.main(verbosity=2)

