"""离线规则与渲染回归。"""
from downgrade_engine import BASE, decide, scenarios, EVENTS, SCOPE
from cli import products, sha, encode
import itertools
import json
import unittest

class Rules(unittest.TestCase):
    def test_typical(self):
        self.assertEqual([r['arxiv'] for r in scenarios()],
                         ['GO','DOWNGRADE_GO','DOWNGRADE_GO','HOLD','DOWNGRADE_GO'])

    def test_boundary(self):
        self.assertEqual(decide(**(BASE|dict(alpha=.8,kappa=.8)))['arxiv'],'GO')

    def test_flip(self):
        r = scenarios()[4]
        self.assertEqual(r['claims'][0]['detail'],'QUALIFIED_BOUND_SENSITIVE')
        self.assertIn('第五课 B',str(r['routes']))
        self.assertIn('错配方向无条件显著',r['forbidden'])
        self.assertEqual(r['claims'][1]['status'],'SUPPORTED')

    def test_touch(self):
        self.assertEqual(decide(**(BASE|dict(worst=0)))['arxiv'],'DOWNGRADE_GO')

    def test_hold_priority(self):
        r = decide(**(BASE|dict(real_holdout=False,worst=-.1,platforms=1)))
        self.assertEqual(r['arxiv'],'HOLD')
        self.assertNotIn('SUPPORTED',str(r['claims']))

    def test_manifest(self):
        f = products()
        m = json.loads(f.pop('downgrade_manifest.json'))
        self.assertEqual(m.pop('self_sha256'),sha(encode(m)))
        self.assertEqual(m['files'],{n:dict(bytes=len(b),sha256=sha(b)) for n,b in f.items()})

    def test_html(self):
        h = products()['downgrade_report.html'].decode()
        self.assertIn("default-src 'none'",h)
        self.assertNotRegex(h.lower(),r'<script|href=|src=|https?:')

    def test_scope(self):
        for b in products().values():
            self.assertIn(SCOPE,b.decode())
        self.assertFalse(EVENTS)

def combination(indices):
    def test(self):
        a,b,c = indices
        x = dict(p1=('strong','partial','null')[a],
                 p2=('strong_floor_gate','marginal','null_or_reversed')[b],
                 p3=('strong','weak','null')[c])
        r = decide(**(BASE|x))
        self.assertEqual(r['arxiv'],'DOWNGRADE_GO' if any(indices) else 'GO')
        self.assertEqual([k['status'] for k in r['claims']],
                         [('SUPPORTED','QUALIFIED','RETRACTED')[i] for i in indices])
        self.assertEqual('测量与失效边界论文' in str(r['routes']),a==0 and b!=0)
        self.assertTrue(r['allowed'] and r['forbidden'])
        self.assertEqual(r['mentor'].count('。'),1)
    return test

def gate(change,expected):
    def test(self):
        if expected:
            self.assertEqual(decide(**(BASE|change))['arxiv'],expected)
        else:
            with self.assertRaises(ValueError):
                decide(**(BASE|change))
    return test

for idx in itertools.product(range(3),repeat=3):
    setattr(Rules,'test_states_%d%d%d'%idx,combination(idx))
for key,value in [('n',269),('n',271),('kappa',.799),('alpha',.799),('real_holdout',False)]:
    setattr(Rules,f'test_hold_{key}_{value}',gate({key:value},'HOLD'))
for count in range(1,4):
    setattr(Rules,f'test_platforms_{count}',gate(dict(platforms=count),'DOWNGRADE_GO'))
for i,(key,value) in enumerate([('n',True),('platforms',0),('platforms',5),('platforms',1.0),
        ('kappa',float('nan')),('alpha',1.01),('u_share',-.01),('u_share',1.1),('best',-.2),
        ('threshold',float('inf')),('real_holdout',1),('p1',''),('p2','strong'),('p3',None)]):
    setattr(Rules,f'test_invalid_{key}_{i}',gate({key:value},None))

if __name__=='__main__':
    unittest.main(verbosity=2)
