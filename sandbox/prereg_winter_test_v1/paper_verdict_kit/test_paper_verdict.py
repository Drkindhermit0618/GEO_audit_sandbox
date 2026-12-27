"""Offline contract, decision matrix, rendering and lifecycle tests."""
import guard
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import paper_verdict as cli
import rollback
import render
import rules

INPUTS = guard.ROOT/'example/inputs'
OPTIONS = [arg for k in rules.KEYS for arg in ('--'+k.replace('_','-'),str(INPUTS/(k+'.json')))]


def sample():
    return {k:cli.read(INPUTS/(k+'.json')) for k in rules.KEYS}


class Decisions(unittest.TestCase):
    def setUp(self):
        self.data = sample()
        self.q,self.m,self.d,self.s = self.data.values()
        for part in self.data.values():
            part['mode'] = 'REAL'

    def result(self):
        return rules.evaluate(self.data)

    def test_all_synthetic(self):
        v = rules.evaluate(sample())
        self.assertEqual(v['release_verdict'],'SYNTHETIC_REHEARSAL')
        self.assertEqual(v['simulated_tier'],'FULL_MAIN_CLAIMS')
        self.assertNotIn(rules.CLAIMS[0],str(v['allowed_claims']))

    def test_real(self):
        v = self.result()
        self.assertEqual(v['release_verdict'],'FULL_MAIN_CLAIMS')
        self.assertIsNone(v['simulated_tier'])
        self.assertIn('REAL',render.render(v)[render.HTML].decode())

    def test_pause(self):
        self.q['status']='PAUSE'
        self.assertEqual(self.result()['release_verdict'],'HOLD_PAUSE')

    def test_overlap(self):
        self.q.update(status='PAUSE',mode='SYNTHETIC')
        v = self.result()
        self.assertEqual(v['release_verdict'],'SYNTHETIC_REHEARSAL')
        self.assertEqual(v['simulated_tier'],'HOLD_PAUSE')
        self.assertIn('重盲标',str(v['allowed_claims']))

    def test_kappa_below(self):
        self.q['fields']['page_grade']['kappa']='799/1000'
        self.assertEqual(self.result()['tier'],'HOLD_PAUSE')

    def test_alpha_below(self):
        self.q['fields']['adoption']['alpha']='0.799999999999999999999999999'
        self.assertEqual(self.result()['tier'],'HOLD_PAUSE')

    def test_both_equal(self):
        self.q['fields']['adoption'].update(kappa='4/5',alpha='0.800')
        self.assertFalse(self.result()['qa_failures'])

    def test_w2_alone_suffices_with_floor(self):
        self.d['cliff_arms']=[]
        self.assertEqual(self.result()['pillars']['C2']['status'],'SUPPORTED')

    def test_nonweight_dominated(self):
        self.d.update(cliff_arms=[],dominated_arms=['P1'])
        self.assertEqual(self.result()['weaken'],['C2'])

    def test_downgrade(self):
        self.s['style_dominated_strata']=[]
        v = self.result()
        self.assertEqual(v['tier'],'BOUNDARY_DOWNGRADE')
        self.assertIn('C3',str(v['forbidden_claims']))

    def test_negative(self):
        self.m.update(high_domain_low_content_rate='0',significant_platform_pairs=0)
        self.d.update(floor_gate_pass_arms=[],cliff_arms=[],dominated_arms=[])
        self.s.update(significant_drop_pairs=0,style_dominated_strata=[])
        self.assertEqual(self.result()['tier'],'NEGATIVE_BOUNDARY_PAPER')

    def test_all_partial(self):
        self.m['significant_platform_pairs']=0
        self.d['floor_gate_pass_arms']=[]
        self.s['significant_drop_pairs']=0
        self.assertEqual(self.result()['tier'],'BOUNDARY_DOWNGRADE')
        self.assertEqual(len(self.result()['weaken']),3)


def mixed(key):
    def test(self):
        self.data[key]['mode']='SYNTHETIC'
        self.assertEqual(self.result()['release_verdict'],'SYNTHETIC_REHEARSAL')
    return test


def matrix(key,a,b,grade):
    def test(self):
        self.m.update(high_domain_low_content_rate='0.10' if a else '0.0999999999999999999999',
                      significant_platform_pairs=int(b))
        self.d.update(floor_gate_pass_arms=['P1'] if a else [],dominated_arms=[],cliff_arms=['W1'] if b else [])
        self.s.update(significant_drop_pairs=int(a),style_dominated_strata=['x'] if b else [])
        p = self.result()['pillars'][key]
        self.assertEqual(p['status'],grade)
        self.assertEqual(p['conditions'],[a,b])
    return test


def bad(group,key,value):
    def test(self):
        if value is None:
            del self.data[group][key]
        else:
            self.data[group][key]=value
        with self.assertRaises(ValueError):
            self.result()
    return test


for key in rules.KEYS:
    setattr(Decisions,'test_mixed_'+key,mixed(key))
    setattr(Decisions,'test_missing_'+key,bad(key,'mode',None))
for key in ('C1','C2','C3'):
    for a,b,grade in [(False,False,'NOT_SUPPORTED'),(False,True,'PARTIAL'),
                      (True,False,'PARTIAL'),(True,True,'SUPPORTED')]:
        setattr(Decisions,f'test_{key}_{int(a)}{int(b)}',matrix(key,a,b,grade))
for i,(group,key,value) in enumerate([
        ('blind_qa','mode','real'),('blind_qa','status',True),('blind_qa','n_sampled',True),
        ('blind_qa','fields',{}),('blind_qa','fields',{'x':{'alpha':'1'}}),
        ('blind_qa','fields',{'x':{'alpha':0.8,'kappa':'1'}}),
        ('mismatch','total_citations',-1),('mismatch','ghost_rate','1/0'),
        ('mismatch','ghost_rate','1e-2'),('mismatch','ghost_rate','2/1'),
        ('mismatch','high_domain_low_content_rate',0.1),('mismatch','significant_platform_pairs','1'),
        ('defense','significant_h_pairs',-1),('defense','pareto_frontier',{}),
        ('defense','cliff_arms',[' ']),('defense','dominated_arms',[1]),
        ('shortcut','max_drop_pp','101'),('shortcut','max_drop_pp','0.1.2'),
        ('shortcut','style_dominated_strata',['a','a']),('shortcut','significant_drop_pairs',False)]):
    setattr(Decisions,f'test_bad_{key}_{i}',bad(group,key,value))


class Presentation(unittest.TestCase):
    def setUp(self):
        data = sample()
        data['shortcut']['style_dominated_strata']=['<script>alert(1)</script> | & %']
        self.files = render.render(rules.evaluate(data))

    def test_tex(self):
        self.assertEqual(render.tex('%&_#{}$~\\^'),
                         r'\%\&\_\#\{\}\$\textasciitilde{}\textbackslash{}\textasciicircum{}')
        self.assertIn(b'\\toprule',self.files[render.TEX])

    def test_credit(self):
        for name in render.NAMES[:-1]:
            self.assertIn(rules.CREDIT.encode(),self.files[name])

    def test_watermarks(self):
        for content in self.files.values():
            self.assertIn(b'SYNTHETIC',content[:350])

    def test_html(self):
        page = self.files[render.HTML].decode()
        self.assertIn("default-src 'none'; style-src 'unsafe-inline'",page)
        self.assertIn('@media print',page)
        self.assertNotRegex(page.lower(),r'<script|src=|href=|@import|url\(')

    def test_self_hash(self):
        m = json.loads(self.files[render.MANIFEST])
        digest = m.pop('self_sha256')
        self.assertEqual(digest,guard.sha(render.encode(m,True)))


class Files(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=guard.ROOT)
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.out = ['--out',tmp.name]
        self.build = ['build',*OPTIONS,*self.out]

    def start(self):
        self.assertEqual(cli.main(self.build),0)
        return cli.verify(self.path)

    def test_empty(self):
        f = self.path/'empty'
        f.touch()
        self.assertEqual(cli.main(['evaluate',OPTIONS[0],str(f),*OPTIONS[2:]]),2)

    def test_duplicate(self):
        f = self.path/'dupe'
        f.write_bytes(b'{"mode":"REAL","mode":"REAL"}')
        with self.assertRaises(ValueError):
            cli.read(f)

    def test_traversal(self):
        with self.assertRaises(ValueError):
            cli.read(INPUTS/'..'/'inputs/blind_qa.json')

    def test_external(self):
        with self.assertRaises(ValueError):
            guard.audit('open',(guard.PARENT/'x','w',guard.os.O_CREAT))

    def test_rebuild(self):
        old = self.start()
        self.assertEqual(cli.main(self.build),2)
        self.assertEqual(cli.main(self.build+['--force']),0)
        self.assertEqual(rollback.main(self.out+['--dry-run']),0)
        self.assertEqual(old,cli.verify(self.path))
        for name in ('note.txt','other.bin'):
            (self.path/name).write_bytes(b'\x00\xff')
        self.assertEqual(rollback.main(self.out),0)
        self.assertEqual(sorted(p.name for p in self.path.iterdir()),['note.txt','other.bin'])
        self.assertEqual(old,self.start())
        for name in ('note.txt','other.bin'):
            self.assertEqual((self.path/name).read_bytes(),b'\x00\xff')

    def tamper(self,name):
        self.start()
        (self.path/name).write_bytes(b'edited')
        (self.path/'note.txt').write_bytes(b'notes')
        def snapshot():
            return {p.name:p.read_bytes() for p in self.path.iterdir()}
        old = snapshot()
        self.assertEqual(cli.main(['verify',*self.out]),2)
        self.assertEqual(cli.main(self.build+['--force']),2)
        self.assertEqual(rollback.main(self.out),2)
        self.assertEqual(old,snapshot())

    def test_edited(self):
        self.tamper(render.MD)

    def test_manifest(self):
        self.tamper(render.MANIFEST)

    def test_missing(self):
        self.start()
        (self.path/render.HTML).unlink()
        self.assertEqual(cli.main(self.build+['--force']),2)

    def link(self,symbolic):
        src,dst = self.path/'src',self.path/'dst'
        src.write_bytes(b'{}')
        with patch.object(guard,'_probe',(src,dst)):
            try:
                (dst.symlink_to if symbolic else dst.hardlink_to)(src)
            except OSError as exc:
                if not symbolic or getattr(exc,'winerror',0)!=1314:
                    raise
                print('WinError 1314: real symlink unavailable; simulated is_symlink + file/directory reparse')
                return
            try:
                with self.assertRaises(ValueError):
                    cli.read(dst)
                print('real link blocked:', 'symbolic' if symbolic else 'hard')
            finally:
                dst.unlink()

    def test_hardlink(self):
        self.link(False)

    def test_symlink(self):
        self.link(True)

    def test_simulated_symlink(self):
        with patch.object(Path,'is_symlink',lambda p:p==INPUTS):
            with self.assertRaises(ValueError):
                cli.read(INPUTS/'blind_qa.json')

    def reparse(self,target):
        original = Path.lstat
        def fake(p):
            if p==target:
                return type('Info',(),{'st_mode':original(p).st_mode,
                                       'st_file_attributes':guard.stat.FILE_ATTRIBUTE_REPARSE_POINT})()
            return original(p)
        with patch.object(Path,'lstat',fake):
            with self.assertRaises(ValueError):
                cli.read(INPUTS/'blind_qa.json')

    def test_directory_reparse(self):
        self.reparse(INPUTS)

    def test_file_reparse(self):
        self.reparse(INPUTS/'blind_qa.json')

    def test_offline(self):
        counter = []
        for name in ('socket.connect','socket.__new__','urllib.Request','http.client.connect','http.client.send'):
            with self.assertRaises(PermissionError):
                guard.audit(name,(),counter)
        self.assertEqual(len(counter),5)
        self.assertFalse(guard.events)


if __name__=='__main__':
    unittest.main(verbosity=2)
