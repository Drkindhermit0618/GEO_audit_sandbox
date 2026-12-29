"""离线验收：python -B test_collectors.py"""
import csv
import json
import socket
import ssl
import tempfile
import unittest
from unittest.mock import patch, MagicMock
from pathlib import Path
import probe_120_domains_v2 as p
import retry_8_failed_snapshots as s


class Checks(unittest.TestCase):
    def test_resume_and_dns(self):
        with tempfile.TemporaryDirectory(dir=p.D) as d:
            out = Path(d)/'mock.csv'
            with patch.object(p,'get',side_effect=[socket.gaierror('DNS'), 'ok', TimeoutError()]) as get:
                p.run(['example.org'],out)
                p.run(['example.org','example.net'],out)
                self.assertEqual(get.call_count,3)
                self.assertEqual(get.call_args_list[1].args[0],'https://www.example.org/')
            with out.open(encoding='utf-8-sig',newline='') as f:
                a,b = list(csv.DictReader(f))
            self.assertEqual((a['www_fallback'],b['www_fallback']),('True','False'))

    def test_redirect(self):
        a,b = MagicMock(), MagicMock()
        for c,code in [(a,302),(b,200)]:
            resp = c.getresponse.return_value.__enter__.return_value
            resp.status = code
            resp.getheader.return_value = 'https://www.example.org/page'
            c.sock.getpeercert.return_value = {'subject':((('commonName','example.org'),),)}
        resp.length = None
        resp.read.return_value = b'<title>Example</title><p>Content</p>'
        resp.headers.get_content_charset.return_value = 'utf-8'
        with patch.object(p,'connect',side_effect=[a,b]),patch.object(p,'pace'):
            r = p.probe('example.org')
        self.assertEqual(r['http_status'],200)
        self.assertEqual(r['final_url'],'https://www.example.org/page')
        self.assertEqual(r['tls_subject'],'commonName=example.org')
        self.assertTrue(r['is_reachable'],r['error_note'])

    def test_retry(self):
        for url in s.jobs():
            h = s.host(url)
            responses = ['ok']
            if h=='www.nhsa.gov.cn':
                responses = [TimeoutError(),TimeoutError(),'ok']
            if h=='jtys.sz.gov.cn':
                responses = [ssl.SSLError('BAD_ECPOINT'),'ok']
            with patch.object(s,'get',side_effect=responses) as get, patch.object(s.time,'sleep'):
                r = s.retry(url)
                self.assertTrue(r['fetch_ok'],r)
                self.assertEqual(get.call_count,len(responses))
                self.assertEqual(get.call_args.kwargs['legacy'],h=='jtys.sz.gov.cn')
                self.assertEqual(get.call_args.kwargs['browser'],h in s.BROWSER)
                self.assertEqual(get.call_args.kwargs['timeout'],60 if 'nhsa' in h else 20)

    def test_manual(self):
        with tempfile.TemporaryDirectory(dir=p.D) as d, patch.object(s,'D',Path(d)), patch.object(s,'get',side_effect=ValueError('HTTP 403')):
            s.main(False)
            self.assertEqual(len((Path(d)/'retry_8_results.jsonl').read_text('utf8').splitlines()),17)
            self.assertEqual((Path(d)/'remaining_manual_snapshots.md').read_text('utf8').count('- [ ]'),17)

    def test_alignment(self):
        aligned = (p.D/'external_benchmarks_aligned.jsonl').read_text('utf8').splitlines()
        self.assertEqual(len(aligned),2937)
        rows = {}
        for x in map(json.loads,aligned):
            key = x['source_dataset'],x['item_id']
            rows[key] = x
        self.assertEqual(len(rows),2937)
        for path in (p.D.parent/'cleaned_public_sets').glob('*_clean.jsonl'):
            for x in map(json.loads,path.read_text('utf-8-sig').splitlines()):
                y = rows.pop((x['source_dataset'],x['item_id']))
                self.assertEqual({k:y.get(k,y['metadata'].get(k)) for k in x},x)
        self.assertFalse(rows)


if __name__ == '__main__':
    unittest.main(verbosity=2)
