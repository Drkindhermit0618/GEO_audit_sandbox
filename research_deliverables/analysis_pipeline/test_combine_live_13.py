import unittest
from unittest.mock import patch

import combine_live_13 as c


class Winter100(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.counts, cls.changes = c.compute()

    def test_full_coverage(self):
        self.assertEqual([v['n'] for v in self.counts.values()], [1289, 1293, 1441, 1141, 5164])
        self.assertEqual([v['answers'] for v in self.counts.values()], [100]*4 + [400])
        self.assertEqual(sum(c.EXPECTED[9:]), 1402)

    def test_native_repeat(self):
        rows = [r for r in c.ag.read_csv(c.FILES[11])
                if (r['question_id'], r['platform']) == ('W050', 'qianwen')]
        self.assertEqual([r['citation_rank'] for r in rows[2:4]], ['3', '4'])
        self.assertEqual(rows[2]['cited_url'], rows[3]['cited_url'])
        c.group_labels(rows)

    def test_wrapper_alignment(self):
        self.assertEqual((len(self.changes), sum(self.changes.values())), (9, 23))
        self.assertEqual([v['trace'] - v['strict'] for v in self.counts.values()], [0, 0, 0, 9, 9])
        t = self.counts['total']
        self.assertEqual([t[k] for k in 'quark sm trace strict trace_n'.split()], [101, 27, 375, 366, 396])

    def test_rates(self):
        total = list(c.ag.read_csv(c.A / 'batch01_13_platform_summary.csv'))[-1]
        for k, value in dict(ab_manski_lo=733/3221, ab_manski_hi=1902/3221,
                             ab_u_manski_lo=733/4617, ab_u_manski_hi=3298/4617,
                             gov_rate=2700/5164, bad_rate=733/2052, wrong_rate=1/396,
                             wide_rate=5/400, trace_rate=375/396, strict_rate=366/396,
                             trace_all_rate=375/400, strict_all_rate=366/400).items():
            self.assertAlmostEqual(float(total[k]), value, msg=k)

    def test_digest_guard(self):
        with patch.object(c, 'PUBLISHED', c.PUBLISHED[:-1] + ['0'*64]):
            with self.assertRaisesRegex(ValueError, 'batch13'):
                c.compute()

    def test_snapshot(self):
        for name, body in c.render().items():
            self.assertEqual((c.A/name).read_bytes(), body)


if __name__ == '__main__':
    unittest.main()
