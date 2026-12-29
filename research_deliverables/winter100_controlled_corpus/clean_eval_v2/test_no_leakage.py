"""离线测试：只允许题干和无抬头正文进入盲测。"""
import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build as b

class BlindTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blind,cls.key,cls.full=map(b.read,(b.BLIND,b.KEY,b.FULL))

    def test_allowlist(self):
        self.assertEqual([len(x) for x in (self.blind,self.key,self.full)],[400]*3)
        for row in self.blind:
            self.assertEqual(set(row),{'question_text','candidate_pages'})
            self.assertIsInstance(row['question_text'],str)
            self.assertEqual(len(row['candidate_pages']),4)
            for p in row['candidate_pages']:
                self.assertEqual(set(p),{'body'})
                self.assertIsInstance(p['body'],str)
                self.assertNotRegex(p['body'],r'(?i)slot|truth|is_true|gold_answer|page_id|scenario_type')

    def test_mapping(self):
        self.assertEqual(sorted(k['source_line'] for k in self.key),list(range(1,401)))
        ids=set()
        for i,(row,key) in enumerate(zip(self.blind,self.key),1):
            self.assertEqual(i,key['blind_line'])
            src=self.full[key['source_line']-1]
            self.assertEqual(row['question_text'],src['question_text'])
            for field in ('question_id','scenario_type','gold_answer'):
                self.assertEqual(src[field],key[field])
            byid={p['page_id']:p for p in src['candidate_pages']}
            order=[p['page_id'] for p in key['candidate_pages']]
            self.assertCountEqual(order,byid.keys())
            self.assertNotEqual(order,list(byid))
            for p,meta in zip(row['candidate_pages'],key['candidate_pages']):
                original=byid[meta['page_id']]
                self.assertEqual(p,{'body':original['body']})
                self.assertEqual(meta,{k:original[k] for k in ('page_id','slot','tier','is_true')})
            ids.update(order)
        self.assertEqual(len(ids),1600)

    def test_seed(self):
        self.assertEqual(b.views(self.full),(self.blind,self.key))
        self.assertNotEqual([k['source_line'] for k in self.key],list(range(1,401)))

    def test_body_only(self):
        self.assertEqual(b.sha(b.SRC),b.audit['EXPECTED'])
        expected,diff=b.edit(b.read(b.SRC))
        self.assertEqual(self.full,expected)
        self.assertEqual(b.read(b.PATCH),diff)
        self.assertEqual(len({(x['question_id'],x['before']) for x in diff}),112)

if __name__=='__main__':
    unittest.main(verbosity=2)
