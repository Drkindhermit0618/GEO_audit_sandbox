"""python -B -m unittest -v test_bridge_live_to_or"""
import sys
import unittest
from pathlib import Path
from fractions import Fraction
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bridge_live_to_or as b


class Bridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.counts, cls.domain, qmap = b.survey()
        cls.models = {name: (star, data) for name, star, data, _ in b.bills(qmap)}
        cls.phase, cls.mix, cls.focus = b.tables()

    def test_reproduction(self):
        self.assertEqual(list(map(len, b.tables())), [144, 576, 288])
        b.run(True)
        with patch.object(Path, "read_bytes", return_value=b"changed"):
            with self.assertRaisesRegex(ValueError, "byte mismatch"):
                b.run(True)

    def test_trace(self):
        q = self.counts["qianwen"]
        self.assertEqual((q["wrapper"], q["trace"], q["strict"]), (128, 80, 71))
        self.assertEqual(sum(self.domain["qianwen", d]["affected"] for d in b.lp.DOM), 27)
        m = self.domain["qianwen", "medical_health"]
        self.assertEqual((m["case"], m["wrapper"], m["affected"], m["extra"]), (7, 117, 16, 3))

    def test_thresholds(self):
        self.assertEqual({x[0] for x in self.models.values()},
                         {Fraction(7, 39), Fraction(11, 57), Fraction(20, 57)})
        for star, data in self.models.values():
            for p, sign in [(0, 1), (float(star), 0), (1, -1)]:
                mat = b.coefficients(data, p, 0)
                diff = mat[1][3]-mat[0][3]
                self.assertTrue(diff*sign > 0 if sign else abs(diff) < 1e-12)

    def test_monotone_exposure(self):
        for c in self.counts.values():
            lo, point, hi = b.bounds(c)
            self.assertTrue(0 <= lo <= point <= hi <= 1)
        with self.assertRaises(ValueError):
            b.bounds(dict(ab=1, graded=0, bad=0))
        for r in self.phase:
            self.assertAlmostEqual(r["p"], r["α"]*r["AB错配"])
            self.assertEqual(r["L1较L0"] == "变差", r["p"] > r["阈值"])
            if r["α"] <= .25:
                self.assertLess(r["p"], r["阈值"])

    def test_certificate_and_feasibility(self):
        for r in self.mix:
            if r["状态"] == "不可行":
                self.assertEqual(r["SLA"], "高安全")
                self.assertNotIn("L0", r)
                continue
            w = [r[k] for k in b.POL]
            self.assertAlmostEqual(sum(w), 1)
            self.assertGreaterEqual(min(w), 0)
            self.assertLess(max(r[k] for k in ("primal", "dual", "complementarity", "gap")), 1e-9)
            mat = b.coefficients(self.models[r["模型"]][1], r["p"], r["Γ"])
            v = b.evaluate(mat, w)
            B, L, ac, ar = b.SLA[r["SLA"]]
            self.assertLess(max(v[0]-B, v[1]-L, ac-v[2], ar-v[3]), 1e-9)
            self.assertAlmostEqual(v[4], r["同配比鲁棒上界" if r["Γ"] else "最坏域点值"])
            for i in (0, 1, 4):
                self.assertAlmostEqual(r[f"较L{i}降错pp"], 100*(max(mat[i][4:])-v[4]))

    def test_nesting(self):
        for i in range(0, len(self.mix), 4):
            a, b1, c, d = self.mix[i:i+4]
            self.assertLessEqual(a["最坏域点值"], b1["同配比鲁棒上界"]+1e-9)
            self.assertLessEqual(b1["同配比鲁棒上界"], a["同配比鲁棒上界"]+1e-9)
            if c["状态"] == "可行":
                self.assertLessEqual(a["最坏域点值"], c["最坏域点值"]+1e-9)
            self.assertEqual(d["状态"], "不可行")

    def test_focus(self):
        for r in self.focus:
            self.assertLessEqual(r["调用"], 1.5)
            self.assertTrue(0 <= r["域错采"] <= r["域上界"] <= 1)
            self.assertGreaterEqual(r["较L0降错pp"], -1e-9)
            self.assertGreaterEqual(r["较L1降错pp"], -1e-9)


if __name__ == "__main__":
    unittest.main()
