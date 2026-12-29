"""离线集成检查；保存仅在临时目录。"""
import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

import studio


class AuditTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=studio.HERE)
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.app = studio.Studio(self.folder)

    def check_save(self, module, key, choice, **kw):
        req = dict(module=module, id=key, choice=choice, **kw)
        saved = self.app.save(req)
        self.assertEqual(saved['choice'], choice)
        self.assertEqual(studio.Studio(self.folder).saved[module][key], saved)
        return saved

    def test_questions(self):
        rows = self.app.rows['questions']
        self.assertEqual(sum(not r['extra'] for r in rows), 22)
        self.assertEqual({r['id'] for r in rows if r['extra']}, {'W086', 'W087'})
        self.assertEqual({r['id'] for r in rows if r['alert'] and
                          r['snap']['http_status'] == 404}, set(studio.CAAC))
        self.assertTrue(any(r['snap'].get('excerpt_300chars') for r in rows))
        url = 'https://example.org/article'
        self.assertEqual(self.check_save('questions', 'W088', 'replace', url=url)['url'], url)
        with self.assertRaises(ValueError):
            self.app.save(dict(module='questions', id='W088', choice='replace', url='file:///bad'))
        self.assertNotIn('url', self.check_save('questions', 'W088', 'pass'))

    def test_domains(self):
        probe = self.folder / 'sample.csv'
        rows = studio.domains(probe)
        self.assertEqual(len(rows), 120)
        self.assertIsNone(rows[0]['probe'])
        domain = rows[1]['id']
        probe.write_text('domain,http_status,tls_subject\n'+domain+',200,CN=sample\n', encoding='utf8')
        result = studio.domains(probe)
        self.assertIsNone(result[0]['probe'])
        self.assertEqual(result[1]['probe']['tls_subject'], 'CN=sample')
        self.assertEqual(result[1]['probe']['http_status'], '200')
        for key in 'ABCDX':
            self.check_save('domains', domain, key)
        with self.assertRaises(ValueError):
            self.app.save(dict(module='domains', id=domain, choice='E'))

    def test_changes(self):
        rows = self.app.rows['changes']
        self.assertEqual(len(rows), 112)
        pages = {p for r in rows for p in r['pages']}
        self.assertEqual(len(pages), 313)
        source = list(studio.lines(studio.ROOT / 'winter100_controlled_corpus/clean_eval_v2/body_changes.jsonl'))
        for r in rows:
            for i, name in enumerate(('before', 'after'), 1):
                self.assertEqual({''.join(part[i] for part in r['parts'])},
                                 {x[name] for x in source if x['page_id'] in r['pages']})
        for choice in ('stable', 'rework'):
            value = self.check_save('changes', rows[0]['id'], choice)
            self.assertEqual(value['page_ids'], rows[0]['pages'])

    def test_http(self):
        with studio.HTTPServer(('127.0.0.1', 0), studio.Handler) as server:
            server.studio = self.app
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            c = HTTPConnection(*server.server_address, timeout=4)
            try:
                c.request('GET', '/')
                self.assertIn('人工审核台', c.getresponse().read().decode())
                c.request('GET', '/data')
                row = json.loads(c.getresponse().read())['rows']['domains'][0]
                body = json.dumps(dict(module='domains', id=row['id'], choice='X'))
                headers = {'Content-Type': 'application/json'}
                for h, status in [(dict(headers, Origin='https://example.org'), 403), (headers, 200)]:
                    c.request('POST', '/save', body, h)
                    resp = c.getresponse()
                    self.assertEqual(resp.status, status)
                    resp.read()
                self.assertEqual(self.app.saved['domains'][row['id']]['choice'], 'X')
            finally:
                c.close()
                server.shutdown()
                thread.join()


if __name__ == '__main__':
    unittest.main(verbosity=2)
