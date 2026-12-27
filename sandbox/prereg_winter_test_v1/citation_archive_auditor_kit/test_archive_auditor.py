"""离线参数化单测；每种输入独立计数。"""
import archive_auditor as a
import json
import unittest
import cli


def single(**kw):
    return a.audit_archive([dict(a.examples()[0],**kw)])['rows'][0]


class Tests(unittest.TestCase):
    def test_examples(self):
        s = a.audit_archive(a.examples())
        self.assertEqual((s['citations'],s['unique_urls'],s['u_count']),(9,8,5))
        self.assertEqual((s['link_rot_rate'],s['unreadable_u_rate'],s['high_drift_rate'],
                          s['sensitivity_width']),(1/9,4/9,2/9,5/9))
        self.assertEqual(s['scope'],a.SCOPE)
        self.assertTrue(s['rows'][2]['review'])

    def test_empty(self):
        with self.assertRaises(ValueError):
            a.audit_archive([])

    def test_violations(self):
        for r in a.violations():
            with self.assertRaises(ValueError):
                a.audit_archive([r])

    def test_url(self):
        self.assertEqual(a.canonicalize_url('HTTP://A.INVALID.:88/x?z=2&a=&a=1#test'),
                         'http://a.invalid:88/x?a=&a=1&z=2')

    def test_manifest(self):
        files = cli.render()
        m = json.loads(files.pop(cli.MANIFEST))
        self.assertEqual(m.pop('self_sha256'),cli.sha(cli.encode(m)))
        self.assertEqual(m['files'],{n:{'bytes':len(b),'sha256':cli.sha(b)} for n,b in files.items()})

    def test_html(self):
        b = cli.render()['archive_audit_report.html']
        self.assertIn(b"default-src 'none'",b)
        for term in (b'<script',b'href=',b'src=',b'://'):
            self.assertNotIn(term,b)

    def test_redirect(self):
        r = a.examples()[2]
        self.assertTrue(a.audit_archive([r])['rows'][0]['cross_domain_redirect'])
        r['final_url']='http://OLD.invalid./x'
        self.assertFalse(a.audit_archive([r])['rows'][0]['cross_domain_redirect'])
        del r['final_url']
        with self.assertRaises(ValueError):
            a.audit_archive([r])

    def test_unknown(self):
        self.assertEqual(single(grade='U',u_reason='未覆盖')['u_reason'],'未覆盖')

    def test_deterministic(self):
        self.assertEqual(cli.render(),cli.render())


def reject(**kw):
    def test(self):
        with self.assertRaises(ValueError):
            single(**kw)
    return test


def track(key):
    def test(self):
        self.assertEqual(a.canonicalize_url('https://a.invalid/?q=1&'+key+'=x'),
                         'https://a.invalid/?q=1')
    return test


def delay(hours, warning, risk):
    def test(self):
        r = single(capture_delay_hours=hours)
        self.assertEqual((r['drift_warning'],r['drift_high_risk']),(warning,risk))
    return test


def unreadable(status, grade):
    def test(self):
        kw = dict(snapshot_status=status,grade=grade,snapshot_bytes=None,snapshot_sha256=None)
        if grade:
            with self.assertRaisesRegex(ValueError,'forced_grade_on_unreadable'):
                single(**kw)
        else:
            r = single(**kw)
            self.assertEqual(r['grade'],'U')
            self.assertIn(status,r['u_reason'])
    return test


for key, values in {
    'url':['file:///x','ftp://a.invalid','https://a','//a.invalid','https://x@a.invalid',
           'https://a.invalid:99999','https://a..invalid','https://a.invalid/%xx','',None],
    'snapshot_sha256':['a'*63,'a'*65,'F'*64,'z'*64,None,123],
    'snapshot_status':['200','',None], 'platform':['未知',None],
    'snapshot_bytes':[0,-1,True,1.2,None], 'grade':['U','E',None],
    'capture_delay_hours':[-1,float('nan'),float('inf'),True,None,'1']
}.items():
    for i,v in enumerate(values):
        setattr(Tests,f'test_bad_{key}_{i}',reject(**{key:v}))
for k in sorted(a.TRACK|{'UTM_Campaign','utm_x'}):
    setattr(Tests,'test_track_'+k,track(k))
for h,w,d in [(0,False,False),(24,False,False),(24.1,True,False),(168,True,False),(169,True,True)]:
    setattr(Tests,'test_delay_'+str(h).replace('.','_'),delay(h,w,d))
for st in a.UNREADABLE:
    for g in [None,'A','B','C','D']:
        setattr(Tests,f'test_{st}_{g}',unreadable(st,g))


def tearDownModule():
    assert not a.events
    print('socket_events=0 api_calls=0 ¥0.00')


if __name__=='__main__':
    a.runtime()
    unittest.main(verbosity=2)
