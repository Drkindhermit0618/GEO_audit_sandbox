"""每个脏值独立断言裁决、归因和修复提示。"""
import guard
import json, unittest
from intake_validator import audit, validate, FIX
from cli import EX, SAMPLES, render

base=dict(query_id='Q001',platform='豆包',citation_slot='01',capture_date='2026-02-01',
          mode='模拟',grade='A',domain='a.invalid',partition='train',answer='虚构甲',url='https://a.invalid/x')
def check(*rows,kind='citation'):
    return audit('\n'.join(map(json.dumps,rows)).encode(),'jsonl',kind)

class Tests(unittest.TestCase):
    def test_examples(self):
        results=[validate(EX/name,k) for name,k in SAMPLES.items()]
        self.assertEqual([r['verdict'] for r in results],['PASS','QUARANTINE','REJECT'])
        self.assertEqual({x['code'] for x in results[2]['findings']},set(FIX)-{'malformed_input'})
    def test_csv(self):
        self.assertEqual(audit(b'id,question\nW100,ok\n','csv','winter100')['verdict'],'PASS')
    def test_duplicate(self):
        self.assertEqual(check(base,base)['verdict'],'REJECT')
    def test_url_list(self):
        self.assertEqual(check(base,dict(base,platform='千问',answer='乙'))['verdict'],'QUARANTINE')
    def test_answer(self):
        self.assertEqual(check(base,dict(base,platform='千问',url='https://a.invalid/b'))['verdict'],'QUARANTINE')
    def test_split(self):
        r=check(base,dict(base,domain='A.invalid.',partition='holdout',query_id='Q002'))
        self.assertEqual(r['verdict'],'REJECT')
        self.assertEqual({i['line'] for i in r['findings']},{1,2})
    def test_u(self):
        self.assertEqual(check(dict(base,grade='U',u_reason='未覆盖'))['verdict'],'PASS')
    def test_html(self):
        page=render()['intake_audit_report.html'].decode()
        self.assertIn("default-src 'none'",page)
        self.assertNotRegex(page,r'(?i)script|href=|src=|https?://')
    def test_manifest(self):
        files=render()
        m=json.loads(files.pop('intake_audit_manifest.json'))
        digest=m.pop('self_sha256')
        self.assertEqual(digest,guard.sha(guard.encode(m)))
        self.assertEqual(m['files'],{k:dict(bytes=len(v),sha256=guard.sha(v)) for k,v in files.items()})
    def test_invalid_bytes(self):
        for prefix in (b'\xff',b'\xef\xbb\xbf'):
            r=audit(prefix+b'id,question\nW001,test','csv','winter100')
            self.assertIn('encoding_or_bom_defect',[x['code'] for x in r['findings']])
    def test_no_echo(self):
        self.assertNotIn('demo@example.invalid',str(check(dict(base,answer='demo@example.invalid'))))
    def test_empty(self):
        self.assertEqual(audit(b'','csv','citation')['verdict'],'REJECT')
    def test_duplicate_column(self):
        self.assertEqual(audit(b'id,id,question\nW002,W001,q','csv','winter100')['verdict'],'REJECT')
    def test_json_duplicate(self):
        self.assertEqual(audit(b'{"id":"W001","id":"W002","question":"x"}','jsonl','winter100')['verdict'],'REJECT')

def case(key,value,code,expected):
    def test(self):
        if key=='blind':
            result=check(dict(id='W001',question=value),kind='blind')
        else:
            result=check(dict(base,**{key:value}))
        self.assertEqual(result['verdict'],expected)
        if code:
            self.assertTrue(any(f['line']==1 and f['code']==code and f['fix'] for f in result['findings']))
    return test

for key,values,code,status in [
 ('query_id',['1.00E+05','Q1','Q01','1.0','Q000',1],'excel_mangled_id','REJECT'),
 ('citation_slot',['1.0','01E2','1','00',1],'excel_mangled_id','REJECT'),
 ('platform',['','other','豆包 '],'missing_provenance_stamp','REJECT'),
 ('capture_date',['','2026-02-29','20260101'],'missing_provenance_stamp','REJECT'),
 ('mode',['',' '],'missing_provenance_stamp','REJECT'),
 ('grade',['U','E','a',''],'invalid_grade_or_u_abuse','REJECT'),
 ('domain',['A.invalid','a.invalid.','https://a.invalid','a.invalid/x'],'unnormalized_domain_or_leak','QUARANTINE'),
 ('partition',['','dev'],'unnormalized_domain_or_leak','REJECT'),
 ('answer',['\u200b','\ufeff','\u200d','\u2060'],'encoding_or_bom_defect','REJECT'),
 ('answer',['13800000000','a@demo.invalid','sk-'+'x'*24],'pii_or_secret_detected','REJECT'),
 ('blind',['platform','original_grade','ai_confidence','secret-','千问'],'blind_leakage_marker','REJECT'),
 ('platform',['豆包','腾讯元宝','千问','DeepSeek'],None,'PASS'),
 ('grade',list('ABCD'),None,'PASS')]:
    for i,v in enumerate(values):
        setattr(Tests,f'test_{key}_{code}_{status}_{i}',case(key,v,code,status))

if __name__=='__main__':
    unittest.main(verbosity=2)
