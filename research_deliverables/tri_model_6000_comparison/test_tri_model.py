"""Offline regression for paired replay and constrained allocations."""
import json
import unittest
from fractions import Fraction
import analyze_tri_model as tri


class Tri(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = tri.analyze()
        cls.models = list(cls.report["models"].values())

    def test_files(self):
        self.assertEqual(json.loads(json.dumps(self.report)),
                         tri.read(tri.HERE/"tri_model_summary.json"))
        self.assertEqual(tri.markdown(self.report),
                         (tri.HERE/"tri_model_6000_analysis.md").read_text("utf8"))

    def test_pairs(self):
        self.assertEqual([m["threshold"] for m in self.models], ["7/39","11/57","20/57"])
        for m in self.models:
            p = Fraction(m["threshold"])
            low, high = m["delta"]
            self.assertEqual((1-p)*low+p*high, 0)
            self.assertEqual(len(m["tests"]),9)
            self.assertTrue(all(t["p"]<=t["p_holm"]<=1 for t in m["tests"]))
        self.assertEqual([v[4]["agreement"] for v in self.report["cross"].values()],
                         [.965,.8375,.8425])

    def test_glm(self):
        glm = self.models[-1]
        self.assertEqual(glm["disguise"],dict(errors=63,fake=62))
        self.assertEqual([e["step"] for e in glm["invalid"]],["44/L3/screen","114/L3/screen"])
        point = glm["robust"][0]["solution"]
        for x,y in zip(point["w"],[.125,.375,0,0,.5],strict=True):
            self.assertAlmostEqual(x,y)
        self.assertAlmostEqual(point["z"],.29)
        self.assertTrue(all(point["z"]<x for x in glm["single"]))
        self.assertAlmostEqual(glm["robust"][3]["solution"]["z"],.4264,places=4)

    def test_grid(self):
        for m,n in zip(self.models,[49,16,16],strict=True):
            self.assertEqual(len(m["grid"]),64)
            self.assertEqual(sum(bool(r["solution"]) for r in m["grid"]),n)
            for r in m["grid"]+m["robust"]:
                if sol := r["solution"]:
                    self.assertLess(sol["residual"],1e-8)
                    self.assertAlmostEqual(sol["z"],max(sol["metrics"][4:]))
                    self.assertLessEqual(sol["metrics"][0],min(r["B"],r["L"])+1e-8)
                    self.assertGreaterEqual(sol["metrics"][3]+1e-8,r["ar"])
                    self.assertGreaterEqual(sol["metrics"][2]+1e-8,r.get("ac",.87))


if __name__ == "__main__":
    unittest.main()
