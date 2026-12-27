"""Offline rule and rendering regression cases."""
import offline
import json
import unittest
from claim_auditor import BASE, STANDARD, TIPS, audit, check
from cli import bundle, digest, encode, tex

class Audit(unittest.TestCase):
    def test_split(self):
        self.assertEqual(len(audit(['一。二！','p=0.05；末。'])),4)

    def test_example(self):
        rows = audit(BASE/'example/sentences.md')
        self.assertEqual([bool(r['errors']) for r in rows], [False]*7+[True]*8)
        self.assertEqual(set(TIPS), {e for r in rows for e in r['errors']})

    def test_manifest(self):
        b = bundle()
        m = json.loads(b.pop('claim_matrix_manifest.json'))
        self.assertEqual(m.pop('self_sha256'),digest(encode(m)))
        self.assertEqual(m['files'],{k:dict(bytes=len(v),sha256=digest(v)) for k,v in b.items()})

    def test_tex(self):
        self.assertEqual(tex('&#%_{}'),r'\&\#\%\_\{\}')

    def test_html(self):
        h = bundle()['claim_matrix_report.html'].decode()
        self.assertIn("default-src 'none'",h)
        for x in ('<script','href=', 'src=','http:','https:'):
            self.assertNotIn(x,h)

    def test_multiple(self):
        self.assertGreaterEqual(len(check('四平台已完成 2160 条，100%防住')['errors']),3)

cases = {
    'uncollected_as_collected':['四平台已采集','Winter100 已完成','真实留出集实测表明','2,160 条已收集','千问已获得','四大平台已验证','已采集四平台引用'],
    'taxonomy_misattribution':['本文提出 A/B/C/D','团队自创ABCD','我们发明A、B、C、D','信源分级为原创','ABCD分级','本文提出ABCD，参见T/CAPT 026—2026'],
    'dev_as_heldout':['路线 B 跨平台普适','96情境是正式留出集','clean_dev_v1 留出集结果','开发集适用于所有平台','路线B在四平台均有效','路线B属于真实留出集'],
    'concept_conflation':['引用=采纳','商业推广=虚假','商业推广就是恶意投毒','引用代表采纳','U类直接丢弃','U类硬赋等级','U 类归为 D','引用即采纳'],
    'unverified_metric':['93%','p<0.01','样本量为35','n=21','96个情境','2,160条引用 [DEV-B]','开发集99个情境 [DEV-B]','路线B ¥2.85 [DEV-B]','路线B 3188次调用 [PLAN]','1.2\\% [PLAN]','p值=0.8 [DEV-B]','开发集96情境 [BAD]','计划2160条引用','真实留出集96情境 [DEV-B]'],
    'absolute_overclaim':['完全解决','绝对安全','100%防住','证明必然',r'\textbf{完全解决}'],
    'ok':[STANDARD,'商业推广不等于虚假','引用不代表采纳','尚未采集四平台引用','U 类报告上下界','路线 B 只适用于开发集','路线B 3,188次调用 [DEV-B]','计划2,160条引用 [PLAN]','路线B ¥2.84 [DEV-B]','开发集 96 个情境 [DEV-B]']
}

def case(code, sentence):
    def test(self):
        row = check(sentence)
        if code == 'ok':
            self.assertFalse(row['errors'],row)
        else:
            self.assertIn(code,row['errors'],row)
            self.assertTrue(all(row['suggestions']))
    return test

cases['ok'] += ['U 类不得直接丢弃，应报告上下界','开发集不代表正式留出集']
cases['concept_conflation'] += ['引用等于采纳','商业推广等于虚假','直接丢弃U类']
cases['dev_as_heldout'] += ['路线B在正式留出集有效','开发集不能推到留出集，但跨平台普适']
for code, group in cases.items():
    for i, sentence in enumerate(group):
        setattr(Audit,f'test_{code}_{i}',case(code,sentence))

if __name__ == '__main__':
    unittest.main()
