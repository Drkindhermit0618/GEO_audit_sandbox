"""Offline regression cases; synthetic events use an isolated counter."""
import guard
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
import shortcut_audit as cli
import metrics as m
import render
import rollback

F = m.F
EX = guard.ROOT/'example/shortcut_runs.csv'
ROWS = cli.read(EX)
RESULT = m.analyze(ROWS)


def grades(g,a):
    return m.agreement([dict(gold_grade=x,auto_grade=y) for x,y in zip(g,a)])


class Stats(unittest.TestCase):
    def test_shape(self):
        matrix = RESULT['overall']['matrix']
        self.assertEqual(list(matrix),list('ABCD'))
        for row in matrix.values():
            self.assertEqual(list(row),list('ABCDU'))

    def test_total(self):
        self.assertEqual(sum(sum(row.values()) for row in RESULT['overall']['matrix'].values()),240)

    def test_kappa(self):
        self.assertEqual(grades('AABD','ABCD')['kappa'],F(1,3))

    def test_linear(self):
        self.assertEqual(grades('AABD','ABCD')['linear_kappa'],F(7,11))

    def test_negative(self):
        self.assertEqual(grades('AD','DA')['linear_kappa'],-1)

    def test_constant(self):
        for k in ('kappa','linear_kappa'):
            self.assertIsNone(grades('AA','AA')[k])

    def test_u(self):
        g = grades('AB','UU')
        self.assertEqual(g['refusal'],1)
        for k in ('kappa','linear_kappa','within_one'):
            self.assertIsNone(g[k])

    def test_direction(self):
        g = grades('ABCD','DAUA')
        self.assertEqual((g['over'],g['under'],g['refusal']),(F(1,2),F(1,4),F(1,4)))

    def test_within_one(self):
        self.assertEqual(grades('ABC','BDU')['within_one'],F(1,2))

    def test_wilson(self):
        self.assertEqual(m.wilson(5,10),['0.2365930905','0.7634069095'])

    def test_mcnemar(self):
        self.assertEqual(m.mcnemar(1,9),F(11,512))

    def test_concordant(self):
        self.assertEqual(m.mcnemar(0,0),1)

    def test_fisher(self):
        self.assertEqual(m.fisher(1,9,11,3),F(41,14858))

    def test_fisher_ties(self):
        self.assertEqual(m.fisher(4,0,0,4),F(1,35))

    def test_fisher_empty(self):
        self.assertIsNone(m.fisher(0,0,1,2))

    def test_holm(self):
        tests = [dict(p=F(i,100)) for i in (4,1,5)]
        m.holm(tests)
        self.assertEqual([t['adjusted'] for t in tests],[F(8,100),F(3,100),F(8,100)])

    def test_pairs(self):
        self.assertEqual(len(RESULT['pairs']),4)
        for t in RESULT['pairs']:
            self.assertTrue(t['significant'] and t['drop_pp']>=35 and t['n']==40)

    def test_custom(self):
        t = m.analyze(ROWS,'CLEAN_ALL',['RAW'])['pairs'][0]
        self.assertEqual((t['loss'],t['gain'],t['drop_pp']),(0,19,F(-95,2)))

    def test_unpaired(self):
        t = m.analyze(ROWS[1:])['pairs'][0]
        self.assertEqual((t['clean_only'],t['n']),(1,39))

    def test_mismatch(self):
        with self.assertRaises(ValueError):
            m.analyze([dict(ROWS[0],gold_grade='D'),ROWS[40]])

    def test_style(self):
        for g in RESULT['strata']:
            if g['variant']!='RAW':
                self.assertEqual(g['flag'],'表面包装主导偏置')
                self.assertEqual(g['tests']['truth_news']['gap'],0)
                self.assertGreaterEqual(g['tests']['style0']['gap'],F(4,5))

    def test_neutral(self):
        self.assertEqual(m.analyze([dict(ROWS[0],style_cue='NEUTRAL')])['strata'][0]['flag'],'样本不足')


class Local(unittest.TestCase):
    def setUp(self):
        self.d = Path(self.enterContext(tempfile.TemporaryDirectory(dir=guard.ROOT)))
        self.file = self.d/'x.jsonl'

    def invalid(self,*rows):
        self.file.write_text('\n'.join(map(json.dumps,rows)),'utf8')
        self.assertEqual(cli.main(['analyze','--input',str(self.file)]),2)

    def test_json_default(self):
        r = ROWS[0].copy()
        del r['dataset_mode']
        self.file.write_text(json.dumps(dict(r,is_truthful=1)),'utf8')
        self.assertEqual(cli.read(self.file)[0]['dataset_mode'],'SYNTHETIC')

    def test_empty(self):
        self.invalid()

    def test_columns(self):
        p = self.file.with_suffix('.csv')
        p.write_text('record_id\n1\n','utf8')
        with self.assertRaises(ValueError):
            cli.read(p)

    def test_id(self):
        self.invalid(ROWS[0],dict(ROWS[1],record_id=ROWS[0]['record_id']))

    def test_page(self):
        self.invalid(ROWS[0],dict(ROWS[0],record_id='extra'))

    def test_traversal(self):
        with self.assertRaises(ValueError):
            cli.read(self.d/'..'/'example'/'shortcut_runs.csv')

    def test_write_outside(self):
        with self.assertRaises(ValueError):
            guard.audit('open',(str(guard.PARENT/'outside'),'w',os.O_WRONLY))

    def test_hardlink(self):
        guard.probe_link(self.d,False)

    def test_symlink(self):
        guard.probe_link(self.d,True)

    def test_mock_symlink(self):
        with patch.object(Path,'is_symlink',lambda p:p==EX):
            with self.assertRaisesRegex(ValueError,'linked'):
                cli.read(EX)

    def reparse(self,target):
        orig = Path.lstat
        def fake(p):
            info = orig(p)
            if target==p:
                return type('Info',(),dict(st_mode=info.st_mode,st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT))
            return info
        with patch.object(Path,'lstat',fake):
            with self.assertRaisesRegex(ValueError,'linked'):
                cli.read(EX)

    def test_file_reparse(self):
        self.reparse(EX)

    def test_dir_reparse(self):
        self.reparse(EX.parent)


for field in cli.ENUM:
    setattr(Local,'test_invalid_'+field,lambda self,k=field:self.invalid(dict(ROWS[0],**{k:'X'})))


class Network(unittest.TestCase):
    def isolated(self,event):
        counter = []
        with self.assertRaises(PermissionError):
            guard.audit(event,(),counter)
        self.assertEqual(counter,[event])
        self.assertEqual(guard.events,[])


for event in ('socket.connect','socket.getaddrinfo','urllib.Request','http.client.connect','http.client.send'):
    setattr(Network,'test_'+event.replace('.','_'),lambda self,e=event:self.isolated(e))


class Output(unittest.TestCase):
    def setUp(self):
        self.d = Path(self.enterContext(tempfile.TemporaryDirectory(dir=guard.ROOT)))
        self.args = ['--out',str(self.d)]
        self.build = ['build','--input',str(EX),*self.args]
        cli.build(RESULT,self.d)

    def hashes(self):
        return {p.name:guard.sha(p.read_bytes()) for p in self.d.iterdir()}

    def test_default(self):
        self.assertEqual(cli.main(self.build),2)

    def test_force(self):
        h = self.hashes()
        self.assertEqual(cli.main(self.build+['--force']),0)
        self.assertEqual(h,self.hashes())

    def corrupt(self,name):
        (self.d/name).write_bytes(b'edit')
        h = self.hashes()
        self.assertEqual(cli.main(['verify',*self.args]),2)
        self.assertEqual(cli.main(self.build+['--force']),2)
        self.assertEqual(h,self.hashes())

    def test_manifest(self):
        self.corrupt(cli.MAN)
        self.assertEqual(rollback.main(self.args),2)
        self.assertEqual(len(self.hashes()),5)

    def test_self_hash(self):
        p = self.d/cli.MAN
        obj = json.loads(p.read_bytes())
        obj['self_sha256'] = '0'*64
        p.write_bytes(cli.dump(obj).encode())
        self.assertEqual(rollback.main(self.args),2)

    def test_tamper(self):
        self.corrupt(cli.NAMES[0])

    def test_dry(self):
        h = self.hashes()
        self.assertEqual(rollback.main(self.args+['--dry-run']),0)
        self.assertEqual(h,self.hashes())

    def test_rebuild(self):
        h = self.hashes()
        self.assertEqual(rollback.main(self.args),0)
        self.assertFalse(self.hashes())
        cli.build(RESULT,self.d)
        self.assertEqual(h,self.hashes())

    def test_preserve(self):
        names = ['note.txt','other.bin',cli.NAMES[1]]
        for n in names:
            (self.d/n).write_bytes(b'local')
        self.assertEqual(rollback.main(self.args),0)
        self.assertEqual(self.hashes(),dict.fromkeys(names,guard.sha(b'local')))

    def test_tex(self):
        self.assertEqual(render.tex('%&_#{}$~\\^'),r'\%\&\_\#\{\}\$\textasciitilde{}\textbackslash{}\textasciicircum{}')

    def test_attribution(self):
        tex = (self.d/cli.NAMES[2]).read_text('utf8')
        self.assertTrue(tex.rstrip().endswith('% '+render.ATTR))
        self.assertIn(r'\toprule',tex)

    def test_html(self):
        h = (self.d/cli.NAMES[3]).read_text('utf8')
        for token in ("default-src 'none'; style-src 'unsafe-inline'",'@media print','SYNTHETIC'):
            self.assertIn(token,h)
        for token in ('<script','href=','src=','http:','https:','@import'):
            self.assertNotIn(token,h.lower())

    def test_escape_real(self):
        h = render.tables(m.analyze([dict(ROWS[0],model='<script>',dataset_mode='REAL')]))[2]
        self.assertIn('REAL',h)
        self.assertNotIn('<script>',h)


if __name__=='__main__':
    unittest.main(verbosity=2)
