"""Regression tests for the offline pilot, including independent boundary checks."""
import unittest
from fractions import Fraction
import run_live_deepseek_or_frontier as m


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.p, cls.costs = m.read()

    def test_source(self):
        m.check_geometry(self.p,self.costs)
        self.assertEqual(sum(r["n"] for r in self.rows.values()),2000)
        self.assertEqual(sum(self.costs.values()),Fraction("11.718415"))

    def test_flip(self):
        root,num,scan = m.crossing(self.rows)
        self.assertEqual(root,Fraction(7,39))
        self.assertLess(abs(num-root),1e-9)
        self.assertEqual(len(scan),101)
        self.assertGreater(scan[17][1],0)
        self.assertLess(scan[18][1],0)
        self.assertAlmostEqual(scan[50][1],-.125)

    def test_frontier(self):
        self.assertEqual(m.frontier(self.costs),[(Fraction(".619935"),Fraction(".08"),1,0,0,0,0)])
        pts = m.frontier(self.costs,.95,3)
        self.assertEqual(len(pts),2)
        self.assertEqual(pts[0][1],Fraction(".1"))
        self.assertGreater(pts[1][0],pts[0][0])
        self.assertGreater(pts[0][1],pts[1][1])
        self.assertFalse(m.frontier(self.costs,.96,3))

    def test_grid(self):
        feasible = mixed = 0
        for B,L,ar in m.GRID:
            cap = min(B,L)
            a,b = m.boundary(ar)
            pts = m.frontier(self.costs,ar,cap)
            self.assertEqual(bool(pts),cap>=a)
            if not pts:
                continue
            feasible += 1
            mixed += max(pts[-1][2:]) < 1
            self.assertEqual(pts[-1][1]==Fraction(".08"),cap>=b)
            for c,e,*w in pts:
                self.assertEqual(sum(w),1)
                self.assertGreaterEqual(min(w),0)
                vals = [m.lp.dot(w,col) for col in zip(*self.p["data"].values())]
                self.assertLessEqual(max(vals[:2]),cap+1e-10)
                self.assertGreaterEqual(vals[3],ar-1e-10)
                self.assertAlmostEqual(max(vals[4:]),float(e))
        self.assertEqual((feasible,mixed),(49,33))

    def test_continuous_edges(self):
        for ar in (.94,.95,.96):
            a,b = m.boundary(ar)
            for cap,ok in ((a-1e-6,False),(a,True),((a+b)/2,True),(b,True)):
                r = m.lp.solve(self.p,B=cap,L=cap,ar=ar)
                self.assertEqual(r["feasible"],ok)
                if ok:
                    self.assertLess(max(r["residual"].values()),1e-9)
                    self.assertAlmostEqual(r["worst_domain_error"],.08+.04*(b-cap)/4.0225)

    def test_wilson(self):
        prev = 0
        for g in m.GAMMAS:
            r = m.lp.solve(self.p,gamma=g)
            self.assertAlmostEqual(r["weights"]["L0"],1)
            self.assertGreater(r["worst_domain_error"],prev)
            prev = r["worst_domain_error"]
            self.assertEqual(m.lp.solve(self.p,gamma=g,ar=.95)["feasible"],g==0)
        self.assertAlmostEqual(prev,.1884,places=4)


if __name__ == "__main__":
    unittest.main()
