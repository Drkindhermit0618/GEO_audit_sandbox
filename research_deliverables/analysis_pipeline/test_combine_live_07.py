import unittest
import combine_live_07 as c


class Seven(unittest.TestCase):
    def test_coverage(self):
        self.assertEqual(list(map(len,c.batches)),[435,423,430,404,429,390,424])
        self.assertEqual(len(c.answers),224)
        self.assertEqual([x["n"] for x in c.rows],[750,719,833,633,2935])

    def test_bounds(self):
        z = c.rows[-1]
        self.assertEqual([z[k] for k in "gov wrapper graded bad wrong wrong_n wide trace trace_n".split()],
                         [1474,56,1235,483,1,220,5,213,220])
        self.assertEqual((z["ab_manski_lo"],z["ab_manski_hi"]),(483/1817,1065/1817))
        self.assertEqual(z["ab_u_manski_hi"],1878/2630)
        for row in c.rows:
            for k in ("wrong","wide","gov","wrapper","bad","trace"):
                self.assertLessEqual(row[k+"_lo"],row[k+"_rate"]+1e-12)
                self.assertGreaterEqual(row[k+"_hi"],row[k+"_rate"]-1e-12)

    def test_snapshot(self):
        self.assertEqual((c.A/"batch01_07_platform_summary.csv").read_text("utf8"),c.buf.getvalue())
        self.assertEqual((c.A/"batch01_07_combined_2935_live_stats.md").read_text("utf8"),
                         "\n\n".join(c.out)+"\n")


if __name__ == "__main__":
    unittest.main()
