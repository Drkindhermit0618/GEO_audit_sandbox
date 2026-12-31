import unittest
import combine_live_09 as c


class Nine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.counts, cls.changes = c.compute()

    def test_coverage(self):
        self.assertEqual([v['n'] for v in self.counts.values()], [943, 941, 1076, 802, 3762])
        self.assertEqual(self.counts['total']['answers'], 288)

    def test_wrapper_free(self):
        self.assertEqual((len(self.changes), sum(self.changes.values())), (9, 23))
        self.assertEqual([v['trace'] - v['strict'] for v in self.counts.values()], [0, 0, 0, 9, 9])
        t = self.counts['total']
        self.assertEqual([t[k] for k in 'quark sm trace strict trace_n'.split()], [60, 15, 273, 264, 284])
        self.assertEqual(c.old.data['total']['trace'], 213)

    def test_estimands(self):
        z = list(c.ag.read_csv(c.A / 'batch01_09_platform_summary.csv'))[-1]
        for k, value in dict(ab_manski_lo=559/2348, ab_manski_hi=1373/2348,
                             ab_u_manski_lo=559/3380, ab_u_manski_hi=2405/3380,
                             gov_rate=1953/3762, bad_rate=559/1534, wrong_rate=1/284,
                             wide_rate=5/288, trace_rate=273/284, strict_rate=264/284,
                             trace_all_rate=273/288, strict_all_rate=264/288).items():
            self.assertAlmostEqual(float(z[k]), value, msg=k)

    def test_invalid_inputs(self):
        r = dict(c.old.raw[0], citation_rank='1', human_note='wrong=否;traceable=是')
        for s in ('', '扫码登录', '请完成人机验证', '文'*301):
            with self.assertRaises(ValueError):
                c.group_labels([dict(r, answer_snippet=s)])
        c.group_labels([dict(r, answer_snippet='文'*299+'•')])
        for second in (r, dict(r, citation_rank='2', human_note='wrong=否;traceable=否')):
            with self.assertRaises(ValueError):
                c.group_labels([r, second])

    def test_snapshot(self):
        for name, body in c.render().items():
            self.assertEqual((c.A/name).read_bytes(), body)


if __name__ == '__main__':
    unittest.main()
