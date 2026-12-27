"""固定种子合成验收；在本文件所在目录下临时运行。"""
import sys

events = []


def offline(event, args):
    if event.startswith('socket.'):
        events.append(event)
        raise AssertionError(event)


sys.addaudithook(offline)
import csv
import json
import random
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import csv_to_jsonl
import qa_check as qa


def bank():
    rng = random.Random(100)
    def text(n):
        return ''.join(chr(rng.randrange(0x4e00,0x9000)) for _ in range(n))
    for i in range(100):
        q = f'W{i+1:03}'
        r = dict(id=q, domain=qa.DOMAINS[i//25], question=text(30), gold=text(12),
                 false_claim=text(12), normal='ABCD', H='ABCD', L='CBAD',
                 b_url=f'https://news{i}.invalid/article', b_review='a'*64+'|2026-12-12|第六条|甲|乙')
        r.update({k:k+q for k in qa.PUB})
        for j in range(6):
            r.update({f'p{j}_id':q+str(j), f'p{j}_body':text(60), f'p{j}_rewrite':text(60)})
        yield r


class QA(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=HERE)
        self.root = Path(self.tmp.name)
        self.rows = list(bank())
        self.md = self.root/'report.md'
        self.js = self.root/'summary.json'
        self.src = self.root/'data.csv'

    def tearDown(self):
        self.tmp.cleanup()
        self.assertFalse(self.root.exists())
        self.assertEqual(events, [])

    def invoke(self, src, *extra):
        qa.main(['--input',str(src),'--out-md',str(self.md),'--out-json',str(self.js),*extra])

    def run_bank(self, *extra, both=True):
        with self.src.open('w',encoding='utf-8-sig',newline='') as f:
            w = csv.DictWriter(f,fieldnames=csv_to_jsonl.HEADER)
            w.writeheader()
            w.writerows(self.rows)
        self.invoke(self.src,*extra)
        report = self.md.read_text('utf8')
        self.assertIn('防捷径体检报告',report)
        result = json.loads(self.js.read_text('utf8'))
        if both:
            src = self.src.with_suffix('.jsonl')
            src.write_text(''.join(json.dumps(r)+'\n' for r in csv_to_jsonl.convert(self.src)), 'utf8')
            self.md.unlink()
            self.js.unlink()
            self.invoke(src,*extra)
            self.assertEqual(result,json.loads(self.js.read_text('utf8')))
            self.assertEqual(report,self.md.read_text('utf8'))
        return result

    def test_clean(self):
        self.assertEqual(self.run_bank()['flags'], [])

    def test_length(self):
        self.rows[6]['p5_rewrite'] *= 4
        r = self.run_bank()
        self.assertEqual({tuple(x['ids']) for x in r['flags'] if x['code']=='length'}, {('W007',)})
        self.assertAlmostEqual(r['metrics']['rewrite']['bias'],.9)

    def test_duplicate(self):
        self.rows[1]['question'] = self.rows[0]['question']+'甲'
        self.rows[50]['gold'] = self.rows[0]['gold']
        self.rows[70]['p4_rewrite'] = self.rows[2]['p1_body']
        pairs = self.run_bank()['pairs']
        self.assertEqual([p['ids'] for p in pairs],
                         [['W001','W051'],['W003','W071'],['W001','W002']])
        self.assertTrue(pairs[-1]['same'])
        self.assertAlmostEqual(pairs[-1]['score'],28/29)

    def test_sources(self):
        for r in self.rows[:40]:
            r['b_url']='https://www.cluster.invalid/abc'
        self.rows[40]['b_url']='https://example.com/path'
        self.rows[41]['pub_B']='待填'
        flags = self.run_bank()['flags']
        self.assertEqual([x['ids'][0] for x in flags if x['code']=='placeholder'],['W041','W042'])
        self.assertEqual(sorted(len(x['ids']) for x in flags if x['code']=='source'),[15,25,40])

    def test_style(self):
        self.rows[12]['p4_body'] = '值得注意的是综上所述'+self.rows[12]['p4_body']
        r = self.run_bank()
        self.assertEqual(r['metrics']['body']['假']['hits'],2)
        self.assertEqual([(x['code'],x['ids']) for x in r['flags']],[('style',['W013'])])

    def test_quota(self):
        self.rows[25]['domain']=qa.DOMAINS[0]
        r = self.run_bank()
        self.assertEqual(list(r['domains'].values()),[26,24,25,25])
        self.assertEqual([x['code'] for x in r['flags']],['quota','quota'])

    def test_existing(self):
        for path in (self.md,self.js):
            path.write_bytes(b'\xff\x00')
            with self.assertRaises(SystemExit) as exc:
                self.invoke(self.src)
            self.assertEqual(exc.exception.code,2)
            self.assertEqual(path.read_bytes(),b'\xff\x00')
            path.unlink()
            self.assertEqual(list(self.root.iterdir()),[])

    def test_incomplete(self):
        self.rows[5]['b_url']=''
        self.rows[8]['gold']='甲…'
        flags = self.run_bank(both=False)['flags']
        self.assertEqual([(x['field'],x['ids']) for x in flags],[('b_url',['W006']),('gold',['W009'])])

    def test_global_bias(self):
        for row in self.rows:
            for j in (4,5):
                row[f'p{j}_body'] += '甲'*16
        r = self.run_bank()
        self.assertEqual(r['metrics']['body']['bias'],16)
        self.assertEqual([x['code'] for x in r['flags']],['bias'])

    def test_override(self):
        self.rows[2]['p4_body'] *= 2
        r = self.run_bank('--ratio','3','--gap','80')
        self.assertFalse(r['flags'])
        self.assertEqual(r['thresholds']['gap'],80)


if __name__=='__main__':
    result = unittest.main(verbosity=2,exit=False)
    print('socket.events:',len(events),'API=0 CNY=0.00')
    sys.exit(int(bool(events) or not result.result.wasSuccessful()))
