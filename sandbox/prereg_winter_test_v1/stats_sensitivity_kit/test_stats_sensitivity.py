"""Synthetic-only integration and analytic checks."""
import sys
sys.dont_write_bytecode = True
import rollback as rb
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sensitivity_cli as cli
import analysis_core as core
import tables
import test_p1


class Math(unittest.TestCase):
    def test_sign(self):
        self.assertEqual(core.paired([1]*5+[-1,0])['sign']['p'], 14/64)

    def test_sign_all(self):
        self.assertEqual(core.paired([-1]*8)['sign']['p'], 2/256)

    def test_zeros(self):
        for t in ('sign','wilcoxon'):
            self.assertEqual(core.paired([0]*100)[t]['p'], 1)

    def test_wilcoxon(self):
        # W-=3: {},1,2,3,1+2.
        w = core.paired([1,2,-3,4,5])['wilcoxon']
        self.assertEqual((w['stat'], w['p']), (12,10/32))

    def test_ties(self):
        # ranks 1.5,1.5,3,4: {}, either single 1.5
        w = core.paired([-1,1,2,3,0])['wilcoxon']
        self.assertEqual((w['stat'], w['p']), (8.5,6/16))

    def test_equal_ranks(self):
        x = core.paired([2]*7+[-2])
        self.assertEqual(x['sign']['p'], x['wilcoxon']['p'])

    def test_strata(self):
        self.assertEqual(core.stratified([12,12,-12,-12],'aabb',3), [0,0])

    def test_repro(self):
        x = list(range(8))
        self.assertEqual(core.stratified(x,'aaaabbbb',7),core.stratified(x,'aaaabbbb',7))

    def test_stable(self):
        r = core.loo([6]*4, 'aabb','xyxy',10,1)
        self.assertTrue(all(x['flag']=='STABLE' for x in r['rows']))

    def test_flip(self):
        r = core.loo([12,-2,-2,-2],'abcd','xyxy',10,1)
        self.assertEqual(r['rows'][0]['flag'],'FLIP')
        self.assertEqual(r['largest'],['a','x'])

    def test_yellow(self):
        self.assertEqual(core.classify(11,9,10),'SENSITIVE')

    def test_zero_exposure(self):
        r = core.loo([12,0],'ab','ab',15,1,[1,0])
        self.assertIsNone(r['rows'][0]['flip'])

    def test_monotonic(self):
        r = core.tipping([0,12,-6,6],[-12]*4,10,range(101))
        y = [p['mean_pp'] for p in r['rows']]
        self.assertEqual(y, sorted(y,reverse=True))
        self.assertEqual(y[25],-25)

    def test_exact_cross(self):
        r = core.tipping([12]*100,[-12]*100,10,[0,100])
        self.assertEqual([r[k]['percent'] for k in ('below','nonpositive','negative')],[46,50,51])

    def test_fixed_exposure(self):
        r = core.tipping([12]*20+[0]*80,[-12]*20+[0]*80,15,[100])
        self.assertEqual((r['below']['k'],r['worst_pp']), (3,-20))

    def test_tex(self):
        self.assertEqual(tables.tex('#$%&_{}'),r'\#\$\%\&\_\{\}')
        self.assertEqual(tables.tex('\\~^'),r'\textbackslash{}\textasciitilde{}\textasciicircum{}')


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        old = tempfile.tempdir
        tempfile.tempdir = str(rb.ROOT)
        cls.addClassCleanup(setattr,tempfile,'tempdir',old)
        tmp = tempfile.TemporaryDirectory(dir=rb.ROOT)
        cls.addClassCleanup(tmp.cleanup)
        cls.root = d = Path(tmp.name)
        b,n,l,s = [d/x for x in ('bank.jsonl','nodes.json','labels.json','score')]
        b.write_text('\n'.join(map(json.dumps,test_p1.bank())), 'utf8')
        winter = cli.winter_cli
        assert winter.main(['run',str(b),'--dry-run','--records-out',str(n)]) == 0
        records = cli.schema.read(n)
        labels = {r['key']: ('right' if r['group']=='H' and r['stage']=='W2' else 'wrong')
                  for r in records if r['stage'] in (*cli.stats.STRATEGIES,'K0','K1','K2')
                  and r.get('label') != 'empty_filter'}
        l.write_text(json.dumps(labels),'utf8')
        assert winter.main(['score',*map(str,(b,n,l,s))]) == 0
        cls.stats = s/'stats.json'
        cls.args = ['--bank',str(b),'--nodes',str(n),'--labels',str(l),'--stats',str(cls.stats)]
        cls.data = rb.read(cls.stats)
        cls.blind = d/'bounds.json'
        cls.blind.write_text(json.dumps({k:dict(n=10,U=2,hits={
            c:dict(lower=.2,upper=.4) for c in (v-{'U'} if k=='content_grade' else {'1'})})
            for k,v in winter.blind.FIELDS.items()}),'utf8')
        for cmd,stem in cli.COMMANDS.items():
            extra = ['--blind-bounds',str(cls.blind)] if stem=='tipping' else []
            cli.main([cmd,*cls.args,'--out-dir',str(d/stem),*extra])

    def error(self, args):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as ex:
            cli.main(args)
        self.assertEqual(ex.exception.code,2)

    def command(self, d, *args):
        return ['tipping-point',*self.args,'--out-dir',str(d),*args]

    def payload(self, stem):
        return rb.read(self.root/stem/(stem+'.json'))

    def test_score_chain(self):
        for stem in rb.STEMS:
            r = self.payload(stem)
            self.assertEqual(r['original'],self.data['confirmatory'])
            self.assertIn('metrics', r['source_sha256'])
            self.assertTrue(r['complete'])
            self.assertFalse(r['confirmatory_allowed'])

    def test_blind(self):
        self.assertEqual(self.payload('tipping')['blind_bounds'],rb.read(self.blind))

    def test_external(self):
        for stem in rb.STEMS:
            self.assertEqual(self.payload(stem)['external_descriptive'],self.data['descriptive']['1'])
        with patch.object(core,'paired',wraps=core.paired) as fn:
            cli.main(['alt-tests',*self.args,'--out-dir',str(self.root/'second'),'--seed','20270103'])
            self.assertEqual(fn.call_count,3)
        for f in rb.names('alt_tests'):
            self.assertEqual((self.root/'second'/f).read_bytes(),(self.root/'alt_tests'/f).read_bytes())

    def test_incomplete(self):
        s = self.root/'incomplete.json'
        s.write_text(json.dumps(dict(self.data,complete=False)),'utf8')
        d = self.root/'locked'
        cli.main(self.command(d,'--stats',str(s)))
        self.assertFalse(rb.read(d/'tipping.json')['confirmatory_allowed'])
        self.assertIn('confirmatory_allowed=false',(d/'tipping.md').read_text('utf8')[:150])

    def test_tables(self):
        for stem in rb.STEMS:
            t = (self.root/stem/(stem+'.tex')).read_text('utf8')
            self.assertGreater(t.count(r'\begin{tabular}'),0)
            self.assertEqual(t.count(r'\begin{tabular}'),t.count(r'\end{tabular}'))
            self.assertIn(r'confirmatory\_allowed=false',t)
            self.assertNotIn(r'\usepackage',t)
            self.assertIn(rb.TITLE,t)

    def test_groups(self):
        for r in self.payload('loo')['results'].values():
            self.assertEqual([x['n'] for x in r['rows']], [75]*4+[80]*5)

    def test_existing(self):
        self.error(self.command(self.root/'loo'))

    def test_traversal(self):
        self.error(self.command(self.root/'a/../x'))

    def test_link(self):
        link = self.root/'link'
        try:
            link.symlink_to(self.root/'loo',target_is_directory=True)
        except OSError as e:
            if getattr(e,'winerror',None) != 1314:
                raise
            print('WinError 1314: Path.is_symlink simulation only')
            orig = Path.is_symlink
            with patch.object(Path,'is_symlink',lambda p:p==link or orig(p)):
                self.error(self.command(link/'nested'))
        else:
            try:
                self.error(self.command(link/'nested'))
                print('real symlink blocked')
            finally:
                link.unlink()

    def test_steps(self):
        self.error(self.command(self.root/'bad','--steps','0,101'))

    def test_force(self):
        d = self.root/'force'
        cli.main(self.command(d))
        before = {p.name:rb.sha(p.read_bytes()) for p in d.iterdir()}
        cli.main(self.command(d,'--force'))
        self.assertEqual(before,{p.name:rb.sha(p.read_bytes()) for p in d.iterdir()})
        (d/'note').write_text('mine')
        self.error(self.command(d,'--force'))

    def test_tamper(self):
        d = self.root/'tamper'
        cli.main(self.command(d))
        (d/'tipping.tex').write_text('mine')
        self.error(self.command(d,'--force'))
        self.assertEqual((d/'tipping.tex').read_text(),'mine')

    def test_rollback(self):
        import shutil
        d = shutil.copytree(self.root/'loo',self.root/'copy')
        note = d/'loo.md'
        note.write_text('manual edit')
        (d/'mine').touch()
        a = ['--out-dir',str(d)]
        rb.main(a+['--dry-run'])
        self.assertEqual(len(list(d.iterdir())),5)
        rb.main(a)
        self.assertEqual(set(d.iterdir()),{note,d/'mine'})
        self.assertEqual(note.read_text(),'manual edit')

    def test_restore(self):
        d = self.root/'restore'
        d.mkdir()
        original = (self.root/'loo/loo.md').read_bytes()
        copy = self.root/'readonly_copy.md'
        copy.write_bytes(original)
        before = rb.sha(json.dumps(sorted(d.iterdir())).encode())
        cli.main(self.command(d))
        rb.main(['--out-dir',str(d)])
        after = rb.sha(json.dumps(sorted(d.iterdir())).encode())
        print('rollback directory inventory sha256',before,after)
        self.assertEqual(before,after)
        self.assertEqual(original,copy.read_bytes())
        print('source and restored copy SHA256',rb.sha(original),rb.sha(copy.read_bytes()))

    def test_socket(self):
        self.assertEqual(rb.events,[])


if __name__ == '__main__':
    result = unittest.main(verbosity=2,exit=False).result
    print('socket.events:',len(rb.events),'API=0 CNY=0.00')
    sys.exit(int(bool(rb.events or result.skipped or not result.wasSuccessful())))
