"""Offline regression and sharpness checks."""
import csv
import itertools
import unittest
from fractions import Fraction

import compute_selection_bias_bounds as b


class BoundsTest(unittest.TestCase):
    def test_sharpness(self):
        for m in range(6):
            for k in range(m+1):
                for h in range(k+1):
                    attainable = [Fraction(1+h+sum(bits), 7)
                                  for bits in itertools.product((0, 1), repeat=m-k)]
                    self.assertEqual(b.bounds(7, 1, m, k, h),
                                     (min(attainable), max(attainable)))

    def test_edges(self):
        self.assertEqual(b.bounds(3, 0, 3), (0, 1))
        self.assertEqual(b.bounds(3, 1, 0), (Fraction(1, 3),)*2)
        for args in [(0, 0, 0), (3, 2, 2), (3, 1, 1, 2), (3, 1, 1, 1, 2)]:
            with self.assertRaises(ValueError):
                b.bounds(*args)

    def test_labels(self):
        proxy, mismatch, strict = b.METRICS
        for s, g, event in [('A','B',True), ('B','B',False), ('B','A',False),
                            ('B','C',True), ('A',None,None)]:
            self.assertIs(b.outcome(mismatch, s, g, None), event)
        for label, x, y in [('照用',False,False), ('无法判断',True,None),
                            ('反驳',True,True), (None,None,None)]:
            self.assertIs(b.outcome(proxy, 'A', 'B', label), x)
            self.assertIs(b.outcome(strict, 'A', 'B', label), y)

    def test_snapshot(self):
        rows = b.load()
        self.assertEqual(len(rows), 858)
        for metric, y, m in zip(b.METRICS, [38,78,0], [313,312,351]):
            seq = list(b.curve(rows, metric))
            self.assertEqual([r['resolved'] for r in seq], [0,31,62,93,124,156])
            for r in seq:
                self.assertEqual((r['N'],r['events'],r['unknown']), (476,y,m))
                self.assertEqual(r['width'], (m-r['resolved'])/476)
                self.assertEqual(r['upper_if_all'], (y+m)/476)
            ext = next(b.curve(rows, metric, True))
            self.assertEqual((ext['N'],ext['unknown']), (745,m+269))

    def test_exports(self):
        with (b.HERE/'selection_bias_bounds_table.csv').open(encoding='utf-8-sig',
                                                               newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 180)
        self.assertEqual(len({(r['platform'],r['population'],r['metric'],r['target_pct'])
                              for r in rows}), 180)
        for r in rows:
            n, y, m, k = (int(r[x]) for x in ('N','events','unknown','resolved'))
            for field, value in zip(('lower_if_zero','upper_if_zero',
                                     'lower_if_all','upper_if_all'), (y,y+m-k,y+k,y+m)):
                self.assertEqual(float(r[field]), value/n)
        report = (b.HERE/'selection_bias_bounds_report.md').read_text(encoding='utf-8')
        for s in ('38/163','78/164','10.47%','88.46%'):
            self.assertIn(s, report)


if __name__ == '__main__':
    unittest.main()
