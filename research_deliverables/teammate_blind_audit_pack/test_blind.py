import csv
import tempfile
import unittest
from pathlib import Path
from collections import Counter

import score_blind_audit as s


class MockAudit(unittest.TestCase):
    def test_kappa(self):
        self.assertEqual(s.metrics(['aa','ab','ba','bb']),[4,2,'50.00%','0.0000'])
        self.assertEqual(s.metrics(['aa'])[-1],'—')
        self.assertEqual(s.metrics(['ab','ba'])[-1],'-1.0000')
        self.assertEqual(s.metrics(['aa','bb'])[-1],'1.0000')

    def test_mock(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            packs = {}
            for i,who in enumerate(s.WHO):
                pub = ('Q'+str(i//2),'领域','问题','答案','平台','摘要','链接')
                packs[who] = [[(pub,('否','未判','A','照用'))]*2]
                row = list(pub)+['是' if i==0 else '否','是','A','照用']
                s.write(path/(who+'.csv'),[s.HEAD,row,list(pub)+['','','A','照用']])
            table = s.score(path,packs,path/'out')
            self.assertEqual(table[1][3:6],[2,1,'50.00%'])
            self.assertEqual(table[2][-2:],[0,0])
            self.assertEqual(table[3][3],4)
            with (path/'out/differences.csv').open(encoding='utf-8-sig') as f:
                self.assertEqual(list(csv.reader(f))[1][-3:],['是','是','否'])
            for bad in [[], [row[:-1]+['']], [row,['错行']], [row,row,row]]:
                s.write(path/(who+'.csv'),[s.HEAD]+bad)
                with self.assertRaises(ValueError):
                    s.score(path,packs,path/'bad')

    def test_snapshot(self):
        packs = s.load()
        counts = Counter()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            for who,groups in packs.items():
                self.assertEqual(len(groups),40)
                counts.update((g[0][0][0],g[0][0][4]) for g in groups)
                name = who+'.csv'
                with (s.HERE/name).open(encoding='utf-8-sig',newline='') as f:
                    rows = list(csv.reader(f))
                self.assertEqual(rows,[s.HEAD]+[list(p)+['']*4 for g in groups for p,_ in g])
                for row in rows[1:]:
                    row[-4:] = ['不确定','是','B','无法判断']
                s.write(path/name,rows)
            self.assertEqual((len(counts),set(counts.values())),(80,{2}))
            table = s.score(path,packs,path/'out')
            self.assertEqual([r[3] for r in table[1:5]],[80,80,1048,1048])
            print('distinct questions',len({q for q,p in counts}))


if __name__ == '__main__':
    unittest.main()
