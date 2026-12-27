"""Offline deterministic fixture for rollback rehearsals."""
import unittest

class Smoke(unittest.TestCase):
    def test_round_trip(self):
        import json
        data = {'rows':[1,2,3]}
        self.assertEqual(json.loads(json.dumps(data)),data)

if __name__=='__main__':
    unittest.main()
