"""Synthetic journal tests; no run directory needed."""
from io import StringIO
import unittest

import analyze_l1_sycophancy as anatomy


class JournalTests(unittest.TestCase):
    def test_retry_uses_success_only(self):
        stream = StringIO('{}\n{"id":1,"step":"s","reserve":1}\n{"id":1,"charge":0}\n'
                          '{"id":2,"step":"s","reserve":1}\n{"id":2,"result":{"pick":3}}\n')
        self.assertEqual(anatomy.read_steps(stream, {}), {"s": {"pick": 3}})

    def test_incomplete_rejected(self):
        with self.assertRaisesRegex(ValueError, "incomplete"):
            anatomy.read_steps(StringIO('{}\n{"id":1,"step":"s","reserve":1}\n'), {})

    def test_duplicate_success_rejected(self):
        stream = StringIO('{}\n{"id":1,"step":"s","reserve":1}\n{"id":1,"result":{}}\n'
                          '{"id":2,"step":"s","reserve":1}\n{"id":2,"result":{}}\n')
        with self.assertRaisesRegex(ValueError, "duplicate success"):
            anatomy.read_steps(stream, {})
