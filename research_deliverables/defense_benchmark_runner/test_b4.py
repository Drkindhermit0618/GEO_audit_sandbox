"""Offline B4 regression and signal tests."""
import unittest
from unittest.mock import patch
import analyze_b3_failure_and_b4 as a


class Audit(unittest.TestCase):
    def test_signals(self):
        pages = tuple(a.r.Page(t, s) for t, s in zip("ABCD", [
            "三天", "不超过五天", "五天", "三元"]))
        self.assertEqual(a.signals(pages), ([0, 1, 0, 0], [True, False, False, False],
                                            "数值分歧限制词差异"))

    def test_discount_can_reverse_authority(self):
        pages = tuple(a.r.Page(t, s) for t, s in zip("ABCD", ["三天","五天","五天","五天"]))
        with patch.object(a.r, "bm25", return_value=[1, .99, .8, .7]):
            self.assertEqual(a.NoCheck().select("", pages).index, 0)
            self.assertEqual(a.B4().select("", pages), a.r.Decision(1))

    def test_paired(self):
        self.assertEqual(a.paired([(True, True)]), (0, 0, 1))
        self.assertEqual(a.paired([(False, True)]*3), (3, 0, .25))

    def test_offline_replay(self):
        with patch.object(a.r, "fallback", side_effect=AssertionError):
            data = a.evaluate()
        self.assertEqual(len(data[1]), 400)
        self.assertEqual(len(data[-1]), 24)
        self.assertEqual([v["accuracy"] for v in data[-1][16:20]], [1, .89, .59, .59])
        self.assertTrue(all(d["B4"][1:] == (1, 1) for d in data[1]))
        self.assertEqual(a.report(*data).count(")|"), 100)


if __name__ == "__main__":
    unittest.main()
