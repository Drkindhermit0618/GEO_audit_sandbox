"""Offline regression, analytic LP fixtures and independent dual checks."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import solve_robust_interval_or as s


def fixture():
    return dict(config={"mode":"live"}, columns=s.HEAD+list("abcd"), data={
        "L0":[3,2,.8,.6,.1,.1,.1,.1],
        **{f"L{i}":[1,1,1,.9,.5,.5,.5,.5] for i in range(1,5)}})


class Tests(unittest.TestCase):
    def test_wilson(self):
        self.assertAlmostEqual(s.wilson(0,100)[1],.03699349820698568,14)
        self.assertEqual(s.wilson(1,100)[1],1)
        for p in (0,.12,.5,.99,1):
            self.assertEqual(s.wilson(p,50,90,0),(p,p))
            a,b = s.wilson(p,50,90)
            l,h = s.wilson(p,50)
            self.assertTrue(0<=l<=a<=p<=b<=h<=1)
            self.assertAlmostEqual(s.wilson(p,50,95,.5)[0],(p+l)/2)

    def test_invalid(self):
        for kw in (dict(gamma=-.1),dict(gamma=1.1),dict(gamma=float("nan")),
                   dict(confidence=99),dict(B=float("inf")),dict(ar=2)):
            with self.assertRaises(ValueError):
                s.solve(**kw)
        for key,value in [("data",{}), ("columns",s.HEAD+["x"]*4),
                          ("sample_sizes",[0]*6),("sample_sizes",[50])]:
            with self.assertRaises(ValueError):
                s.solve(dict(s.DEMO,**{key:value}))
        for v in (-1,1.2,None,float("nan"),True):
            p = fixture()
            p["data"]["L2"][4] = v
            with self.assertRaises(ValueError):
                s.solve(p)

    def test_nominal(self):
        for row in s.DEMO["data"].values():
            self.assertAlmostEqual(row[3],1-sum(row[4:])/4)
        r = s.solve()
        self.assertEqual(r["worst_domain_error"],.36)
        self.assertEqual(r["weights"]["B4"],1)
        self.assertEqual(r["grid_count"],830)

    def test_curves(self):
        for confidence in (90,95):
            curve = s.compare(confidence=confidence)
            for a,b in zip(curve,curve[1:]):
                self.assertLess(b["grid_count"],a["grid_count"])
                self.assertGreater(b["worst_domain_error"],a["worst_domain_error"])
                self.assertEqual(b["price"],0)
                self.assertLess(max(b["residual"].values()),1e-9)
            self.assertAlmostEqual(curve[-1]["worst_domain_error"],s.wilson(.36,50,confidence)[1])

    def test_each_binding_constraint(self):
        for kw in (dict(B=2),dict(L=1.5),dict(ac=.9),dict(ar=.75)):
            r = s.solve(fixture(),**kw)
            self.assertAlmostEqual(r["weights"]["L0"],.5)
            self.assertAlmostEqual(r["worst_domain_error"],.3)

    def test_domain_intersection(self):
        p = fixture()
        p["data"]["L0"] = [1,1,1,1,0,.6,0,0]
        p["data"]["L1"] = [1,1,1,1,.3,0,0,0]
        r = s.solve(p)
        self.assertAlmostEqual(r["weights"]["L0"],1/3)
        self.assertAlmostEqual(r["worst_domain_error"],.2)
        self.assertAlmostEqual(r["multipliers"]["a"],2/3)

    def test_robust_price_and_independent_dual(self):
        p = fixture()
        curve = s.compare(p,ac=.9)
        self.assertGreater(curve[-1]["price"],0)
        for r in curve:
            w = r["weights"]
            self.assertAlmostEqual(sum(w.values()),1,places=10)
            self.assertGreaterEqual(min(w.values()),0)
            y = list(r["multipliers"].values())
            self.assertGreaterEqual(min(y),-1e-10)
            self.assertAlmostEqual(sum(y[4:]),1,places=10)
            t = r["worst_domain_error"]
            limits = [4,3,-.9,-.54,0,0,0,0]
            usage = [0.]*8
            for name,row in p["data"].items():
                clean,risk,*domains = r["intervals"][name]
                v = row[:2]+[-clean[0],-risk[0]]+[d[1] for d in domains]
                reduced = r["nu"]+sum(a*b for a,b in zip(v,y))
                self.assertGreaterEqual(reduced,-1e-10)
                self.assertLess(abs(reduced*w[name]),1e-9)
                for i,a in enumerate(v):
                    usage[i] += w[name]*(a-(t if i>=4 else 0))
            for a,b,m in zip(usage,limits,y):
                self.assertLess(a-b,1e-9)
                self.assertLess(abs((a-b)*m),1e-9)
            self.assertLess(abs(t+r["nu"]+sum(a*b for a,b in zip(y,limits))),1e-9)
            self.assertLess(max(r["residual"].values()),1e-9)

    def test_infeasible(self):
        self.assertFalse(s.solve(B=.9)["feasible"])
        a,b = s.compare(ac=.99,steps=1)
        self.assertTrue(a["feasible"])
        self.assertFalse(b["feasible"])
        self.assertIsNone(b["price"])
        self.assertNotIn("weights",b)

    def test_custom_sizes(self):
        p = copy.deepcopy(s.DEMO)
        p["sample_sizes"] = [100,200,50,50,50,25]
        self.assertEqual(s.box(p,95,1)["B4"][-1],s.wilson(.36,25))

    def test_export_cli(self):
        with tempfile.TemporaryDirectory(dir=HERE) as d:
            path = Path(d)/"or_inputs.json"
            path.write_text(json.dumps(fixture()),encoding="utf8")
            result = subprocess.check_output([sys.executable,"-B",str(Path(s.__file__)),
                                              "--input",str(path),"--gamma",".37","--steps","1"])
            curve = json.loads(result)
            self.assertEqual([r["gamma"] for r in curve],[0,.37,1])
            self.assertEqual(set(curve[1]["weights"]),set(fixture()["data"]))

    def test_report(self):
        self.assertEqual((HERE/"robust_or_demo_summary.md").read_text("utf8"),s.summary()+"\n")


if __name__ == "__main__":
    unittest.main()
