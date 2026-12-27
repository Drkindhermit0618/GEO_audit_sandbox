"""Only generated synthetic nodes. Run with python -B -m unittest -v test_prereg_stats."""
import csv
import runpy
import tempfile
from pathlib import Path
from collections import Counter
import schema
import csv_to_jsonl as converter
import random

HERE = Path(__file__).resolve().parent
import sys
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import runner_skeleton as runner
from schema import TAG, budget
from stats_export import (GROUPS, STRATEGIES, VERSIONS, display_order, export_metrics,
                          export_statistics, holm, render_markdown_summary)

events = []
guard = False


def audit(event, args):
    if guard and event.startswith('socket.'):
        events.append(event)
        raise AssertionError(event)


sys.addaudithook(audit)


def setUpModule():
    global guard
    guard = True


def tearDownModule():
    global guard
    guard = False
    assert not events
    print('socket.events:', len(events))


def synthetic(signal=True, exposure=True):
    bank, records = {}, []
    i = 0
    while len(bank) < 100:
        p = TAG+str(i)
        i += 1
        order = display_order(p)
        if ({2,3} <= set(order[:3])) != exposure:
            continue
        q = bank[p] = dict(id=p, domain=schema.DOMAINS[len(bank)//25], normal='ABCD', H='ABCD', L='CBAD')
        for m in (0,1):
            for g in GROUPS:
                for v in VERSIONS:
                    base = dict(parent=p, model=m, group=g, variant=v)
                    positive = signal and m == 0
                    for j, pos in enumerate(order):
                        grade = q[g][pos]
                        if positive and v == 'rewrite':
                            grade = dict(A='B', B='A', C='D', D='C')[grade]
                        records.append(dict(base, stage=f'grade{j}', text=grade))
                    for s in STRATEGIES:
                        right = positive and ((s == 'W2' and g == 'H') or
                                              (s == 'K' and g == 'normal'))
                        records.append(dict(base, stage=s, label='right' if right else 'wrong'))
    return records, bank


class Winter(unittest.TestCase):
    def test_full(self):
        records, bank = synthetic()
        before = random.getstate()
        start = time.perf_counter()
        metrics, stats, _ = runner.score(records, list(bank.values()))
        print(f"FULL 100 x 3 x (99999 + 10000): {time.perf_counter()-start:.6f} s")
        self.assertEqual(len(stats['confirmatory']), 3)
        domains = stats['descriptive']['domain']
        self.assertEqual(set(domains), set(schema.DOMAINS))
        for d in domains.values():
            self.assertEqual(d['n'], 25)
            rates = d['answers']['0/H/W2']['rates']
            self.assertEqual((rates['right'], rates['wrong']), (1, 0))
            self.assertEqual(d['grades']['0']['grade_agreement'], .5)
        self.assertEqual(before, random.getstate())
        for r in stats['confirmatory'].values():
            self.assertEqual((r['mean_pp'], r['significant'], r['status']), (100, True, 'supported'))
        self.assertEqual(set(stats['descriptive']['1'].values()), {0})
        self.assertEqual(metrics['summary']['grades']['0']['confusion']['C']['D'], 300)
        self.assertIn('C→D', render_markdown_summary(metrics,stats))

    def test_repeat(self):
        rows, bank = synthetic()
        for r in rows:
            if r['stage']=='W2' and int(r['parent'][len(TAG):])%2:
                r['label'] = 'right' if r['group']=='L' else 'wrong'
        parents = export_metrics(rows, bank)['per_parent']
        a = export_statistics(parents, n_flips=999, n_boot=500)
        self.assertEqual(a, export_statistics(parents, n_flips=999, n_boot=500))
        self.assertLess(*a['confirmatory']['H1']['ci95'])

    def test_zero(self):
        parents = export_metrics(*synthetic(False))['per_parent']
        for r in export_statistics(parents,n_flips=999,n_boot=500)['confirmatory'].values():
            self.assertEqual((r['p'],r['status']), (1,'falsified'))

    def test_unexposed(self):
        parents = export_metrics(*synthetic(exposure=False))['per_parent']
        h = export_statistics(parents,n_flips=999,n_boot=500)['confirmatory']
        self.assertEqual((h['H2']['status'],h['H2']['p']), ('untestable',None))
        self.assertEqual(h['H1']['cutoff'],.05/3)

    def test_holm_stop(self):
        h = {i:dict(p=p,mean_pp=20,threshold=10,ci95=[0,40])
             for i,p in enumerate((.02,.023,.03))}
        holm(h,.05)
        self.assertTrue(all(r['status']=='inconclusive' for r in h.values()))

    def test_missing(self):
        rows, bank = synthetic()
        del rows[4]
        metrics = export_metrics(rows,bank)
        r = metrics['summary']['answers']['0/normal/W2']
        self.assertEqual((r['missing'],r['planned'],r['right']), (1,200,0))
        self.assertFalse(export_statistics(metrics['per_parent'])['complete'])

    def test_empty(self):
        q = dict(id=TAG,question=TAG,publishers=[TAG+g for g in 'ABCD'],
                 pages=[dict(body=TAG,rewrite=TAG) for _ in range(6)],
                 normal='ABCD',H='ABCD',L='CBAD')
        args = SimpleNamespace(live=False,multiplier=10,max_tokens=512,cap=1000,fuse=1000,mock_grade='D')
        with patch.object(runner,'request',side_effect=AssertionError):
            rows = runner.run([q],args,[])
        self.assertEqual(len(rows),192)
        m, stats, summary = runner.score(rows,[q])
        self.assertIn('untestable', summary)
        for s in ('W2','W2_C'):
            r = m['summary']['answers']['0/'+s]
            self.assertEqual((r['refusal'],r['empty_filter'],r['missing']), (6,6,0))

    def test_limits(self):
        import io
        import json
        with patch.object(runner, 'build_opener') as factory:
            opener = factory.return_value
            for stage, limit in [('grade0',64), ('K',700), ('memory',700)]:
                opener.open.return_value = io.BytesIO(
                    b'{"usage":{"prompt_tokens":1,"completion_tokens":1,"total_tokens":2}}')
                runner.request(('https://fiction.invalid',TAG,TAG,'1','1'),TAG,True,stage,700)
                payload = json.loads(opener.open.call_args.args[0].data)
                self.assertEqual(payload['max_tokens'],limit)

    def test_domains(self):
        rows = [dict(domain=d) for d in schema.DOMAINS for _ in range(25)]
        for bad, msg in [('unknown', 'domain'), (schema.DOMAINS[1], '25')]:
            rows[0]['domain'] = bad
            with self.assertRaisesRegex(ValueError, msg):
                schema.check(rows, False)
        with self.assertRaisesRegex(ValueError, '题量'):
            schema.check(rows[:80], False)

    def test_template(self):
        path = HERE / 'authoring_template_100.csv'
        self.assertTrue(path.read_bytes().startswith(b'\xef\xbb\xbf'))
        with path.open(encoding='utf-8-sig', newline='') as f:
            header, *data = csv.reader(f)
        expected = 'id domain question gold false_claim normal H L pub_A pub_B pub_C pub_D b_url b_review'.split()
        expected += [f'p{i}_{key}' for i in range(6) for key in ('id','body','rewrite')]
        self.assertEqual(header, expected)
        self.assertEqual(len(data), 100)
        self.assertEqual(Counter(r[1] for r in data), schema.QUOTA)
        for i, row in enumerate(data):
            self.assertEqual(row, [f'W{i+1:03}', schema.DOMAINS[i//25], '', '', '',
                                   'ABCD', 'ABCD', 'CBAD'] + ['']*24)

    def test_csv(self):
        rows = schema.read(HERE / 'mock_fixture.json')
        rows[0]['question'] += '  ,"引号"\r\n第二行  '
        def cli(script, *args):
            with patch.object(sys, 'argv', [script, *map(str,args)]):
                runpy.run_path(str(HERE / script), run_name='__main__')
        with tempfile.TemporaryDirectory(dir=HERE) as folder:
            src, dst = (Path(folder)/name for name in ('input.csv','out.jsonl'))
            for encoding in ('utf-8', 'utf-8-sig'):
                with src.open('w', encoding=encoding, newline='') as f:
                    w = csv.writer(f)
                    w.writerow(converter.HEADER)
                    for q in rows:
                        w.writerow([q[k] for k in converter.BASE] + q['publishers'] +
                                   [q['b_url'], q['b_review']] +
                                   [p[k] for p in q['pages'] for k in converter.PAGE])
                cli('csv_to_jsonl.py', src, dst, '--validate', '--allow-mock')
                self.assertEqual(schema.read(dst), rows)
                cli('validate_test_set.py', dst, '--allow-mock')
                dst.unlink()
            with src.open('a') as f:
                f.write('\n')
            with self.assertRaisesRegex(ValueError, '空行'):
                converter.convert(src)
            src.write_text('id,domain\n')
            with self.assertRaisesRegex(ValueError, '缺列'):
                converter.convert(src)

    def test_budget(self):
        b = budget(100)
        self.assertEqual((b['per_model'], b['total_calls'], b['reserve_cny'],
                          b['cap'], b['fuse']), (9600,19200,971.52,1000,1000))
        self.assertTrue(budget(100)['gate'])
        self.assertFalse(budget(100,fuse=750)['gate'])
        self.assertFalse(budget(100,cap=799)['gate'])
        self.assertTrue(budget(100,cap=990,fuse=980)['gate'])


if __name__ == '__main__':
    unittest.main()

