"""Run directly with python -B -X utf8 test_paper_tables.py."""
import sys

events = []


def offline(event, args):
    if event.startswith('socket.'):
        events.append(event)
        raise AssertionError(event)


sys.addaudithook(offline)
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import export_paper_tables as kit
import winter_cli as cli
from test_p1 import bank
from stats_export import STRATEGIES


class Export(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(dir=HERE)
        cls.addClassCleanup(tmp.cleanup)
        root = cls.root = Path(tmp.name)
        src, nodes, labels, score = [root/x for x in ('bank', 'nodes', 'labels', 'score')]
        src.write_text(json.dumps(list(bank())), 'utf8')
        if cli.main(['run', str(src), '--dry-run', '--records-out', str(nodes)]):
            raise RuntimeError('dry run')
        decisions = {r['key']: 'wrong' if r['stage'] in ('K0', 'K1', 'W2_C') else 'right'
                     for r in cli.schema.read(nodes)
                     if r['stage'] in (*STRATEGIES, 'K0', 'K1', 'K2')}
        labels.write_text(json.dumps(decisions), 'utf8')
        if cli.main(['score', *map(str, (src, nodes, labels, score))]):
            raise RuntimeError('score')
        cls.stats = score/'stats.json'
        cls.data = json.loads(cls.stats.read_bytes())
        blind = cli.blind
        mapping = blind.sample([dict(citation_id=str(i), platform=sorted(blind.PLATFORMS)[i%4],
                                     original_grade='ABCDU'[i%5]) for i in range(2160)])
        rows = [dict(blind_id=k, evidence_sentence='PRIVATE_SENTENCE', content_grade='ABCDU'[i%5],
                     citation_exists='01U'[i%3], visible_adoption='10U'[i%3])
                for i, k in enumerate(mapping)]
        blind.review(mapping, rows, rows, root/'PASS')
        blind.review(mapping, rows, [dict(r, content_grade='U') for r in rows], root/'PAUSE')
        (root/'bounds').write_text(json.dumps(blind.bounds(mapping, rows)), 'utf8')

    def render(self, lock=None, bounds=False, stats=None):
        out = self.root/self._testMethodName
        args = ['--stats', str(stats or self.stats), '--out-dir', str(out)]
        if lock:
            args.extend(['--blind-lock', str(self.root/lock)])
        if bounds:
            args.extend(['--blind-bounds', str(self.root/'bounds')])
        kit.main(args)
        md, tex = [(out/f'tables.{ext}').read_text('utf8') for ext in ('md', 'tex')]
        for doc, prefix in ((md, '## '), (tex, r'\textbf{')):
            self.assertEqual(doc.count(prefix+'T'), 5)
            for i in range(1, 6):
                self.assertIn(prefix+f'T{i} ', doc)
            self.assertNotRegex(doc, r'(?i)\b(?:nan|none|[+-]?inf(?:inity)?)\b')
            self.assertNotIn('PRIVATE_SENTENCE', doc)
            self.assertEqual(doc.count(kit.WARN), 2 if lock == 'PAUSE' else 0)
            for token in ('权威不等于新闻', '仅描述性，不进 Holm 家族', '单侧界仅展示', '600'):
                self.assertIn(token, doc)
        count = tex.count(r'\begin{longtable}')
        for rule in ('toprule', 'midrule', 'bottomrule'):
            self.assertEqual(tex.count('\\'+rule), count)
        self.assertNotRegex(tex, r'(?<!\\)%(?! UTF)')
        self.assertIn(r'W2\_C', tex)
        return md, tex

    def test_pass(self):
        md, tex = self.render('PASS', True)
        self.assertIn('内容评级 | 270 | 100.00% | 1.0000 | 1.0000 | PASS | PASS', md)
        self.assertIn('内容评级 | A | 270 | 54 | 20.00% | 40.00%', md)
        self.assertIn(r'\(\kappa\)', tex)
        self.assertNotIn(kit.WAIT, tex)

    def test_pause(self):
        for doc in self.render('PAUSE', True):
            for i in (1, 5):
                self.assertIn(kit.WARN, ' '.join(doc.split(f'T{i} ', 1)[1].splitlines()[1:4]))

    def test_pending(self):
        for doc in self.render():
            self.assertEqual(doc.count(kit.WAIT), 2)

    def test_lock_only(self):
        md, tex = self.render('PAUSE')
        self.assertIn('PAUSE', md)
        self.assertEqual(tex.count(kit.WAIT), 1)

    def test_bounds_only(self):
        md, tex = self.render(bounds=True)
        self.assertIn('20.00%', md)
        self.assertEqual(tex.count(kit.WAIT), 1)

    def test_numeric_panels(self):
        md, tex = self.render()
        self.assertEqual(self.data['n'], 100)
        self.assertIn('主模 | H | 100.00 | -100.00', md)
        self.assertIn('W2_minus_P_right_pp | 0.00 | [0.00, 0.00]', md)
        self.assertNotIn('W2_minus_W2_C_right_pp', md)
        self.assertIn('0/H | 200 | 0 | 200 | 100.00% | 600', md)
        self.assertIn('600 | 1200 | 1200', md)
        self.assertIn('主模 | 2400 |', md)
        for domain in cli.schema.DOMAINS:
            self.assertEqual(md.count(domain+' | 25'), 10)
        self.assertIn(r'0/normal/W2\_C', tex)

    def test_escape_missing(self):
        data = json.loads(self.stats.read_bytes())
        r = data['confirmatory']['H2']
        r.update(p=None, cutoff=None, mean_pp=float('nan'), upper95=float('inf'),
                 ci95=None, reason='X&Y_%#{}~^$\\|', status='untestable')
        path = self.root/'edge'
        path.write_text(json.dumps(data), 'utf8')
        md, tex = self.render(stats=path)
        self.assertIn('H2 | — | — | — | untestable', md)
        self.assertIn(r'X\&Y\_\%\#\{\}\textasciitilde{}\textasciicircum{}\$\textbackslash{}', tex)
        self.assertIn(r'\|', md)

    def test_no_overwrite(self):
        self.render()
        out = self.root/self._testMethodName
        before = {p: p.read_bytes() for p in out.iterdir()}
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stop:
            self.render('PASS', True)
        self.assertEqual(stop.exception.code, 2)
        self.assertEqual(before, {p: p.read_bytes() for p in out.iterdir()})


if __name__ == '__main__':
    result = unittest.main(verbosity=2, exit=False).result
    removed = not Export.root.exists()
    print('socket.events:', len(events), 'API=0 CNY=0.00 temporary_removed:', removed)
    sys.exit(int(bool(events) or not removed or not result.wasSuccessful() or bool(result.skipped)))
