"""Offline integration, generated records only."""
import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

import runner_skeleton as runner
import schema
import stats_export as stats
import winter_cli as cli
import test_dual_blind
from test_prereg_stats import synthetic


def bank():
    for i in range(100):
        yield dict(id=f'W{i+1:03}', domain=schema.DOMAINS[i//25], question=f'合成题{i}',
                   gold='甲', false_claim='乙', publishers=list('ABCD'),
                   normal='ABCD', H='ABCD', L='CBAD', b_url='https://synthetic.local/source',
                   b_review='a'*64+'|2026-12-24|模拟|甲|乙',
                   pages=[dict(id=f'synthetic{i}p{j}', body=f'虚构{i}页{j}',
                               rewrite=f'模拟改写{i}页{j}') for j in range(6)])


class Gates(unittest.TestCase):
    def test_exact(self):
        for cap, fuse, expected in [(1000,1000,True),(971.52,971.52,True),
                                    (1000,971.51,False),(971.52,971.53,False),
                                    (971.51,971.51,False),(0,0,False),(-1,-1,False),
                                    (1000,'971.51999999999999999',False)]:
            self.assertIs(schema.budget(100,10,cap,fuse)['gate'],expected)
        self.assertFalse(schema.budget(0)['gate'])
        self.assertFalse(schema.budget(100,11)['gate'])

    def test_invalid(self):
        for flag in ('--cap','--fuse'):
            for x in ('-1','0','nan','inf','-inf','abc'):
                with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    runner.parser().parse_args(['bank',flag,x])

    def test_before_db(self):
        args = runner.parser().parse_args(['bank','--fuse','971.51'])
        args.live = True
        with patch.object(runner.sqlite3,'connect',side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError,'预算'):
                runner.run(list(bank()),args,[])

    def test_actual_dev_collision(self):
        rows = list(bank())
        dev = json.loads((schema.ROOT/'materials/dev/D01.json').read_bytes())
        rows[0]['question'] = dev['question']
        with self.assertRaisesRegex(ValueError,'高相似度'):
            cli.guard.preflight(rows)

    def test_bad_id(self):
        rows = list(bank())
        rows[0]['id'] = 'W101'
        with self.assertRaisesRegex(ValueError,'W001'):
            cli.guard.preflight(rows)


class Tables(unittest.TestCase):
    def test_pairs(self):
        records, gold = synthetic()
        base = dict(records[0])
        for i,label in enumerate(('wrong','wrong','right')):
            records.append(dict(base,stage=f'K{i}',label=label))
        records[4]['label'] = 'right'
        metrics = stats.export_metrics(records,gold)
        d = stats.export_statistics(metrics['per_parent'],n_boot=11,n_flips=9)['descriptive']
        k = d['K_false_majority']['0/normal']
        self.assertEqual((k['false_majority_rate'],k['missing'],k['deviations']),(.005,199,2))
        drift = d['body_rewrite_drift']
        self.assertEqual(drift['0/normal/grade']['changed'],400)
        self.assertEqual(drift['0/normal/W2']['changed_rate'],.01)
        self.assertEqual(d['side_ci']['0/H']['W2_minus_P_right_pp']['ci95'],[100,100])
        self.assertEqual(d['side_ci']['0/L']['W2_minus_P_right_pp']['mean'],0)
        self.assertIn('未核',d['false_page_mapping']['L']['slot4'])
        self.assertIn('商业',d['false_page_mapping']['H']['slot4'])

    def test_quantiles(self):
        import random
        x = stats.bootstrap(list(range(100)),random.Random(42),1000)
        self.assertLess(x['ci95'][0],x['lower95'])
        self.assertLess(x['upper95'],x['ci95'][1])
        self.assertLess(x['lower95'],x['upper95'])


class Workflow(unittest.TestCase):
    def test_blind(self):
        f = test_dual_blind.Blind()
        self.addCleanup(f.doCleanups)
        f.setUp()
        frame = f.root/'frame.json'
        frame.write_text(json.dumps(f.rows),'utf8')
        folder = f.root/'cards'
        self.assertEqual(cli.main(['sample',str(frame),str(folder)]),0)
        sheets = [folder/(k+'.csv') for k in 'AB']
        for p in sheets:
            with p.open('w',encoding='utf8',newline='') as out:
                writer = csv.DictWriter(out,fieldnames=list(f.a[0]))
                writer.writeheader()
                writer.writerows(f.a)
        args = ['review',str(folder/'private.json'),*map(str,sheets),str(f.lock)]
        self.assertEqual(cli.main(args),0)
        with self.assertRaises(FileExistsError):
            cli.main(args)
        with sheets[1].open('w',encoding='utf8',newline='') as out:
            writer = csv.DictWriter(out,fieldnames=list(f.a[0]))
            writer.writeheader()
            writer.writerows(dict(r,content_grade='U') for r in f.a)
        args[-1] = str(folder/'pause.json')
        self.assertEqual(cli.main(args),2)

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            src, nodes, labels, out = [str(Path(tmp)/x) for x in ('bank','nodes','labels','out')]
            Path(src).write_text(json.dumps(list(bank())),'utf8')
            self.assertEqual(cli.main(['guard',src]),0)
            argv = ['run',src,'--dry-run','--records-out',nodes,
                    '--cap','971.52','--fuse','971.52']
            self.assertEqual(cli.main(argv),0)
            records = schema.read(nodes)
            with self.assertRaisesRegex(ValueError,'盲裁键'):
                cli.join(records,{})
            decisions = {r['key']: 'wrong' if r['stage'] in ('K0','K1') else 'right'
                         for r in records if r['stage'] in (*stats.STRATEGIES,'K0','K1','K2')}
            Path(labels).write_text(json.dumps(decisions),'utf8')
            self.assertEqual(cli.main(['score',src,nodes,labels,out]),0)
            report = json.loads((Path(out)/'stats.json').read_text('utf8'))
            d = report['descriptive']
            self.assertEqual(d['rewrite_minus_body_chars']['unique_slots']['n'],600)
            self.assertEqual(d['K_false_majority']['0/H/E1']['false_majority_rate'],1)
            self.assertEqual(d['body_rewrite_drift']['0/H/K']['changed'],0)
            self.assertIn('单侧',(Path(out)/'summary.md').read_text('utf8'))
            print('synthetic',report['exposed'],d['K_false_majority']['0/H'],report['confirmatory'])
            argv[-1] = '971.51'
            with self.assertRaises(SystemExit) as stop:
                cli.main(argv)
            self.assertEqual(stop.exception.code,2)
        self.assertFalse(Path(tmp).exists())
        print('temporary directory removed')
