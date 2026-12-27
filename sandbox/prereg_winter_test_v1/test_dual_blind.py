"""Synthetic-only offline checks."""
import hashlib
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import dual_blind as db
import runner_skeleton
import winter_guard as guard


class Blind(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.lock = self.root / 'round1.json'
        self.rows = [dict(citation_id=f'secret-{i}', platform=sorted(db.PLATFORMS)[i//540],
                          original_grade='ABCDU'[i%5], domain='hidden.org',
                          question='问', answer='豆包: hidden.org', page_evidence='原文')
                     for i in range(2160)]
        self.mapping = db.sample(self.rows)
        self.a = [dict(blind_id=k, content_grade='AB'[i%2], citation_exists=str(i%2),
                       visible_adoption=str(i%2), evidence_sentence='原文')
                  for i, k in enumerate(self.mapping)]

    def test_hamilton_hash(self):
        self.assertEqual(db.sample(reversed(self.rows)), self.mapping)
        groups = sorted({(r['platform'], r['original_grade']) for r in self.rows})
        for i, group in enumerate(groups):
            ids = [r['citation_id'] for r in self.rows if (r['platform'], r['original_grade']) == group]
            ids.sort(key=lambda s: hashlib.sha256(('winter-v1:'+s).encode()).digest())
            self.assertEqual(set(ids) & set(self.mapping.values()), set(ids[:14 if i < 10 else 13]))

    def test_uneven(self):
        self.rows[0]['original_grade'] = 'U'
        chosen = set(db.sample(self.rows).values())
        counts = Counter((r['platform'], r['original_grade']) for r in self.rows if r['citation_id'] in chosen)
        self.assertEqual((counts['DeepSeek','A'], counts['DeepSeek','U']), (13,14))

    def test_invalid_frame(self):
        for change in [dict(platform='other'), dict(original_grade='Z'), dict(citation_id='secret-1')]:
            with self.assertRaises(ValueError):
                db.sample([{**self.rows[0], **change}, *self.rows[1:]])
        with self.assertRaises(ValueError):
            db.sample(self.rows[:-1])

    def test_templates(self):
        for r in self.rows:
            r.update(domain='示例.中国', question='示例.中国的问题')
        folder = self.root / 'blind'
        self.assertEqual(db.templates(self.rows, folder), self.mapping)
        for name in ('A.csv','B.csv'):
            path = folder / name
            self.assertNotRegex(path.read_text('utf-8-sig'), 'secret-|hidden|豆包|示例|original_grade|platform')
            cards = db.read_sheet(path)
            self.assertEqual([r['blind_id'] for r in cards], list(self.mapping))
            self.assertTrue(all(not r[k] for r in cards for k in (*db.FIELDS,'evidence_sentence')))
            self.assertEqual(cards[0]['page_evidence'], '原文')

    def test_same_sheet(self):
        folder = self.root / 'blind'
        db.templates(self.rows, folder)
        with self.assertRaisesRegex(ValueError, '同一文件'):
            db.review_files(self.mapping, folder/'A.csv', folder/'A.csv', self.lock)

    def test_nominal(self):
        m = db.coefficients(['AA','AB','BB','BA'])
        self.assertEqual((m['agreement'], m['kappa'], m['alpha']), (.5,0,.125))
        m = db.coefficients(['AA']*9 + ['BB']*9 + ['AB','BA'])
        self.assertTrue(m['passed'])
        self.assertEqual(m['kappa'], .8)

    def test_pause_and_preserve(self):
        for r in self.a:
            r['citation_exists'] = '1'
        result = db.review(self.mapping, self.a, self.a[::-1], self.lock)
        self.assertEqual(result['status'], 'PAUSE')
        self.assertEqual(result['failed'], ['citation_exists'])
        for key in ('alpha','kappa'):
            self.assertIsNone(result['fields']['citation_exists'][key])
        with self.assertRaises(FileExistsError):
            db.review(self.mapping, self.a, self.a, self.lock)
        self.assertEqual(len(json.loads(self.lock.read_text('utf8'))['first']), 270)

    def test_low(self):
        b = [dict(r, visible_adoption=str(1-int(r['visible_adoption']))) for r in self.a]
        result = db.review(self.mapping, self.a, b, self.lock)
        self.assertEqual(result['failed'], ['visible_adoption'])
        self.assertEqual(result['status'], 'PAUSE')

    def test_invalid_labels(self):
        for change in [dict(blind_id='new'), dict(blind_id=self.a[1]['blind_id']),
                       dict(content_grade=''), dict(evidence_sentence=' ')]:
            with self.assertRaises(ValueError):
                db.review(self.mapping, self.a, [{**self.a[0], **change}, *self.a[1:]], self.lock)

    def test_pass_and_bounds(self):
        self.assertEqual(db.review(self.mapping, self.a, self.a[::-1], self.lock)['status'], 'PASS')
        self.a[0].update(visible_adoption='U', content_grade='U')
        limits = db.bounds(self.mapping, self.a)
        self.assertEqual(limits['visible_adoption']['hits']['1'], dict(lower=.5, upper=136/270))
        self.assertEqual(limits['content_grade']['hits']['A']['lower'], 134/270)


class Guard(unittest.TestCase):
    def test_ids_and_dev(self):
        rows = [dict(id=k, domain=guard.schema.DOMAINS[i//25]) for i,k in enumerate(sorted(guard.IDS))]
        with patch.object(guard.schema, 'development', side_effect=ValueError('dev check')):
            with self.assertRaisesRegex(ValueError, 'dev check'):
                guard.preflight(rows)
            for bad in ('W000','W101','W002'):
                rows[0]['id'] = bad
                with self.assertRaisesRegex(ValueError, 'W001'):
                    guard.preflight(rows)

    def test_runner_plan(self):
        rows = [dict(id=k, question='Q', publishers=list('ABCD'), normal='ABCD', H='ABCD',
                     L='CBAD', pages=[dict(body='B', rewrite='R')]*6) for k in sorted(guard.IDS)]
        args = SimpleNamespace(live=False, multiplier=10, cap=1000, fuse=1000,
                               max_tokens=512, mock_grade='D')
        with patch.object(runner_skeleton, 'request', side_effect=AssertionError):
            records = runner_skeleton.run(rows, args, [])
        self.assertEqual(guard.check_plan(records), 19200)
        with self.assertRaises(ValueError):
            guard.check_plan(records[:-1])
        vote = next(r for r in records if r['stage']=='T2')
        with patch.dict(vote, stage='T3'):
            with self.assertRaises(ValueError):
                guard.check_plan(records)
            records[0]['text'] = 'D'
            records[3]['text'] = 'A'
            self.assertEqual(guard.check_plan(records), 19200)
        records[3]['text'] = 'D'
        for change in [dict(stage='K0'), dict(key=records[0]['key']), dict(parent='W101')]:
            with patch.dict(vote, change), self.assertRaises(ValueError):
                guard.check_plan(records)
