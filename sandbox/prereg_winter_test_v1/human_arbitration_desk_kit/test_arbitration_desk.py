"""Offline contract and exact-value tests."""
import offline
import json
import unittest
import cli
import arbitration_desk as d


def locked(x, y):
    return x, y, d.lock('annotator_a', x), d.lock('annotator_b', y)


class Desk(unittest.TestCase):
    def setUp(self):
        self.args, self.answers = d.sample()
        self.x, self.y = self.args[:2]

    def test_changed_after_lock(self):
        self.x[0]['grade'] = 'C'
        self.assertRaisesRegex(ValueError, 'lock', d.audit, *self.args)

    def test_same_lock(self):
        self.assertRaises(ValueError, d.audit, *self.args[:3], self.args[2])

    def test_short(self):
        self.assertRaises(ValueError, d.audit, *locked(self.x, self.y[:-1]))

    def test_empty(self):
        self.assertRaises(ValueError, d.audit, *locked([], []))

    def test_missing_review(self):
        self.assertRaises(ValueError, d.adjudicate, *self.args, self.answers[:-1])

    def test_duplicate_review(self):
        self.assertRaises(ValueError, d.adjudicate, *self.args, self.answers*2)

    def test_extra_review(self):
        self.answers.append(dict(self.answers[0], id='Q002'))
        self.assertRaises(ValueError, d.adjudicate, *self.args, self.answers)

    def test_pause(self):
        args, _ = d.sample(True)
        self.assertRaisesRegex(ValueError, 'PAUSE_RELABEL', d.adjudicate, *args, [])

    def test_weak_group(self):
        for r in self.x+self.y:
            if r['id'] in ('Q001','Q002'):
                r['group'] = 'G9'
        res = d.audit(*locked(self.x,self.y))
        self.assertTrue(res['overall']['passed'])
        self.assertEqual(res['status'], 'PAUSE_RELABEL')

    def test_no_conflict(self):
        res = d.adjudicate(*locked(self.x,self.x), [])
        self.assertEqual(res['packet'], [])
        self.assertIsNone(res['u_upgrade_share'])

    def test_swapped(self):
        self.assertEqual(d.audit(*self.args)['packet'],
                         d.audit(*locked(self.y[::-1], self.x))['packet'])

    def test_gold(self):
        res = d.adjudicate(*self.args, self.answers)
        self.assertEqual(res['gold_sha256'], d.digest(d.encode(res['gold'])))
        self.assertEqual(len(res['gold']), 270)
        self.assertEqual(res['adoption'], dict(annotator_a=7,annotator_b=7,neither=4))
        self.assertEqual(res['u_upgrade_share'], 4/18)

    def test_packet(self):
        packet = d.audit(*self.args)['packet']
        self.assertEqual(len(packet),18)
        for r in packet:
            self.assertEqual(set(r), {'id','candidates'})
            self.assertLess(*r['candidates'])
        body = cli.render()['arbitration_packet.md'].decode()
        for word in ('annotator','平台','预测','置信度','proxy','G1','u_reason'):
            self.assertNotIn(word, body)

    def test_matrix(self):
        res = d.audit(*self.args)
        self.assertEqual(res['overall']['matrix'][0], [50,4,0,0,0])
        self.assertEqual([g['n'] for g in res['groups'].values()], [90]*3)

    def test_known(self):
        m = d.metrics([('A','A'),('A','B'),('B','B')])
        self.assertEqual(m['kappa'], .4)
        self.assertEqual(m['alpha'], 4/9)
        self.assertEqual(m['agreement'], 2/3)

    def test_boundary(self):
        m = d.metrics([('A','A'),('B','B')]*9+[('A','B'),('B','A')])
        self.assertEqual(m['kappa'], .8)
        self.assertTrue(m['passed'])

    def test_constant(self):
        self.assertFalse(d.metrics([('U','U')])['passed'])

    def test_pause_packet(self):
        res = d.rehearsal()['low']
        self.assertNotIn('gold', res)
        self.assertEqual(res['packet'], [])

    def test_manifest(self):
        files = cli.render()
        m = json.loads(files.pop('arbitration_manifest.json'))
        self.assertEqual(m.pop('self_sha256'), d.digest(d.encode(m)))
        self.assertEqual(set(files), set(m['files']))
        for name, data in files.items():
            self.assertEqual(m['files'][name], dict(bytes=len(data),sha256=d.digest(data)))

    def test_html(self):
        html = cli.render()['arbitration_report.html'].decode()
        self.assertIn("default-src 'none'", html)
        for tag in ('script','href=', 'src=', 'http:','https:'):
            self.assertNotIn(tag,html.lower())


def invalid(target, field, value):
    def test(self):
        rows = [self.x, self.y, self.answers][target]
        if value is None:
            rows[0].pop(field)
        else:
            rows[0][field] = value
        self.assertRaises(ValueError, d.adjudicate, *locked(self.x,self.y), self.answers)
    return test


for role in range(3):
    cases = dict(id=['Q016','Q999','平台','',None], grade=['Z','a','',None,'U'],
                 platform=['外部'], proxy=['A'], confidence=[.9], ai_prediction=['B'])
    if role == 2:
        cases['adjudication_reason'] = [None, '', '  ', 'English', 1]
    else:
        cases['group'] = [None, '', 'G2','品牌']
    for field, values in cases.items():
        for j, value in enumerate(values):
            setattr(Desk, f'test_bad_{role}_{field}_{j}', invalid(role, field, value))


if __name__ == '__main__':
    d.runtime()
    unittest.main(verbosity=2)
