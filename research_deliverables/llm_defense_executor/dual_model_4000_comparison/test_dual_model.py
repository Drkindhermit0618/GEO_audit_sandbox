"""Offline integration tests for both complete journals."""
import unittest
from fractions import Fraction

import numpy as np
import analyze_dual_model as a


class DualModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=a.analyze()
        cls.ds,cls.qw=cls.report['models'].values()

    def test_integrity(self):
        for m in (self.ds,self.qw):
            self.assertEqual(len(m['rows']),400)
            self.assertEqual(sum(len(r['ok']) for r in m['rows']),2000)
            for arm in range(4):
                self.assertEqual(len({r['q'] for r in m['rows'] if r['arm']==arm}),100)

    def test_invalid(self):
        self.assertFalse(self.ds['invalid'])
        event,=self.qw['invalid']
        self.assertEqual(event['step'],'270/L3/screen')
        self.assertEqual(event['result'],dict(pick=12,trigger=False))
        self.assertTrue(event['out_of_range_pick'])
        self.assertFalse(self.qw['rows'][269]['ok'][3])
        self.assertEqual(self.qw['stats']['L3']['accuracy'],364/400)

    def test_anatomy(self):
        for m,errors,fake,third in [(self.ds,[37,36],[37,36],20),(self.qw,[58,58],[58,57],17)]:
            self.assertEqual([len(z['errors']) for z in m['anatomy']],errors)
            self.assertEqual([z['fake'] for z in m['anatomy']],fake)
            self.assertEqual(m['anatomy'][0]['positions'][2]['wrong'],third)
            for z in m['anatomy']:
                self.assertEqual(sum(z['codes'].values()),sum(z['domains'].values()))

    def test_flip(self):
        self.assertEqual(self.report['theory'],'151/802')
        for m,want in [(self.ds,'7/39'),(self.qw,'11/57')]:
            self.assertEqual(m['threshold'],want)
            lo,hi=0.,1.
            for _ in range(60):
                x=(lo+hi)/2
                def rate(k):
                    v=m['stats'][k]['arms']
                    return (1-x)*v[1]+x*v[2]
                if rate('L1')>rate('L0'):
                    lo=x
                else:
                    hi=x
            self.assertLess(abs(x-float(Fraction(want))),1e-12)

    def test_pairing(self):
        for j,t in enumerate(self.report['cross']):
            pairs=list(zip(self.ds['rows'],self.qw['rows'],strict=True))
            self.assertEqual(t['n'],len(pairs))
            self.assertAlmostEqual(t['agreement'],sum(x['ok'][j]==y['ok'][j] for x,y in pairs)/400)
            self.assertEqual(t['left']-t['right'],sum(x['ok'][j]-y['ok'][j] for x,y in pairs))
            self.assertAlmostEqual(t['same_pick'],sum(x['pick'][j]==y['pick'][j] for x,y in pairs)/400)
        with self.assertRaises(AssertionError):
            a.compare(self.ds['rows'],self.qw['rows'][::-1])

    def test_exact(self):
        self.assertEqual(a.paired([1]*7,[0]*7)['p'],1/64)
        self.assertEqual(a.cluster([1,1,0]),.5)
        for m,n in [(self.ds,4),(self.qw,6)]:
            self.assertEqual(len(m['tests']),9)
            self.assertEqual(sum(t['p_holm']<.05 for t in m['tests']),n)

    def test_grid(self):
        for m,n,k in [(self.ds,49,33),(self.qw,16,16)]:
            self.assertEqual(len(m['grid']),64)
            valid=[r['solution'] for r in m['grid'] if r['solution']]
            self.assertEqual(len(valid),n)
            self.assertEqual(sum(s['mixed'] for s in valid),k)
            for s in valid:
                f=s['frontier']
                self.assertAlmostEqual(f[-1][1],s['z'])
                for x,y in zip(f,f[1:]):
                    self.assertLess(x[0],y[0])
                    self.assertGreater(x[1],y[1])

    def test_certificates(self):
        for m in (self.ds,self.qw):
            for r in m['grid']+m['robust']:
                s=r['solution']
                if not s:
                    continue
                v,A,h=a.constraints(m['stats'],min(r['B'],r['L']),r['ar'],r.get('gamma',0),r.get('ac',.87))
                x=np.array([*s['w'],s['z']])
                lam,*dual=s['dual']
                y=np.array(dual)
                self.assertLess(max(A@x-h),1e-9)
                self.assertAlmostEqual(sum(x[:5]),1,places=10)
                self.assertGreaterEqual(min(y),-1e-9)
                self.assertLess(max(abs(A.T@y+lam*a.EQ+a.OBJ)),1e-9)
                self.assertLess(abs(x[-1]+lam+h@y),1e-9)
                self.assertLess(max(abs(y*(A@x-h))),1e-9)

    def test_robust(self):
        w=(3-1.0175)/(5.1175-1.0175)
        for m,target,count in [(self.ds,[1,0,0,0,0],5),(self.qw,[0,0,1-w,0,w],4)]:
            self.assertEqual(sum(bool(r['solution']) for r in m['robust']),count)
            prev=0
            for r in m['robust'][:4]:
                s=r['solution']
                np.testing.assert_allclose(s['w'],target,atol=1e-10)
                self.assertGreater(s['z'],prev)
                prev=s['z']


if __name__=='__main__':
    unittest.main()
