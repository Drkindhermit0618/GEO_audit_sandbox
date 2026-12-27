"""Run with python -I -B -S -X utf8 test_model_adapter.py."""
import sys
events = []


def offline(event, args):
    if event.startswith('socket.'):
        events.append(event)
        raise AssertionError(event)


sys.addaudithook(offline)
import json
import os
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import openai_adapter as a
from test_p1 import bank

TOKEN = 'synthetic-only-credential'


def response(text='A', reason='stop', n=100):
    return json.dumps(dict(choices=[dict(message=dict(content=text), finish_reason=reason)],
                           usage=dict(prompt_tokens=n, completion_tokens=5, total_tokens=n+5))).encode()


class Drill(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=ROOT)
        self.folder = Path(tmp.name)
        self.addCleanup(lambda: self.assertFalse(self.folder.exists()))
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.dict(os.environ, GEO_PRIMARY_API_KEY=TOKEN,
                                    GEO_SECONDARY_API_KEY=TOKEN+'2', WINTER_AUTH='FROZEN'))
        self.calls, self.waits, self.seq = [], [], []

    def stub(self, req, timeout):
        data = json.loads(req.data)
        self.calls.append(data)
        self.assertEqual(timeout, 90)
        self.assertTrue(req.full_url.endswith('/v1/chat/completions'))
        self.assertEqual(req.get_header('Authorization'), 'Bearer '+TOKEN+('' if 'thinking' in data else '2'))
        item = self.seq.pop(0) if self.seq else response()
        if isinstance(item, BaseException):
            raise item
        if isinstance(item, int):
            return item, ('Authorization: Bearer '+TOKEN).encode()
        return 200, item

    def client(self, name='ledger', **kw):
        client = a.Adapter(self.folder/name, transport=self.stub, sleeper=self.waits.append, **kw)
        self.addCleanup(client.close)
        return client

    def test_models(self):
        c = self.client()
        self.assertEqual(D(c.ask('a', 0, 'x', 'grade0')['cost']), D('.00011'))
        self.assertEqual(D(c.ask('b', 1, 'x')['cost']), D('.0011'))
        self.assertEqual(c.balance(), (D('.00121'), 0, False))
        self.assertEqual([r['max_tokens'] for r in self.calls], [64,512])
        self.assertEqual(self.calls[0]['thinking'], {'type':'disabled'})
        self.assertNotIn('thinking', self.calls[1])

    def test_config(self):
        for k, v in [('api_key', TOKEN), ('name', 'sk-'+'synthetic'), ('api_key_env','not-a-name'),
                     ('input_cny_m', 'NaN'), ('base_url','http://example.invalid')]:
            obj = json.loads(a.TEMPLATE.read_bytes())
            obj['model_1'][k] = v
            path = self.folder/'config'
            path.write_text(json.dumps(obj), encoding='utf8')
            with self.assertRaises(ValueError):
                a.load(path)

    def test_retry(self):
        for i, fault in enumerate((429,500,502,503,504,TimeoutError(),ConnectionResetError())):
            self.seq = [fault,503,TimeoutError()]
            c = self.client(str(i))
            self.assertEqual(c.ask('k', 0, 'x')['retries'], 3)
            self.assertEqual(self.waits[-3:], [.5,1,2])
            self.assertEqual(c.balance(), (D('.00011'),D('.0276'),False))
        self.assertEqual(len(self.calls),28)

    def test_exhaustion(self):
        self.seq = [503]*4
        with self.assertRaisesRegex(a.Stop,'retries=3'):
            self.client().ask('k',0,'x')
        self.assertEqual(len(self.calls),4)

    def test_fast_failure(self):
        for code in (400,401,403,404):
            self.seq = [code]
            c = self.client(str(code))
            with self.assertRaisesRegex(a.Stop,str(code)) as err:
                c.ask('k',0,'x')
            log = str(err.exception)+str(c.db.execute('select * from audit').fetchall())
            self.assertNotIn(TOKEN,log)
            self.assertNotIn('Authorization',log)
        self.assertEqual((len(self.calls), self.waits), (4,[]))

    def test_redaction(self):
        self.seq = [response(TOKEN+'2 Authorization: Bearer '+TOKEN)]
        c = self.client()
        log = str(c.ask('k',0,'x')) + str(list(c.db.iterdump()))
        self.assertNotIn(TOKEN,log)
        self.assertNotIn('Authorization',log)

    def test_restart(self):
        c = self.client()
        try:
            for i in range(10):
                if i == 5:
                    raise KeyboardInterrupt
                c.ask(str(i),0,str(i))
        except KeyboardInterrupt:
            c.close()
        c = self.client()
        for i in range(10):
            c.ask(str(i),0,str(i))
        self.assertEqual([r['messages'][0]['content'] for r in self.calls],list(map(str,range(10))))
        self.assertEqual(c.balance(),(D('.0011'),0,False))
        with self.assertRaises(ValueError):
            c.ask('1',0,'changed')

    def test_inflight(self):
        self.seq = [KeyboardInterrupt()]
        c = self.client()
        with self.assertRaises(KeyboardInterrupt):
            c.ask('k',0,'x')
        c.close()
        with self.assertRaisesRegex(a.Stop,'pending'):
            self.client().ask('k',0,'x')
        self.assertEqual(len(self.calls),1)

    def test_fuse_and_cap(self):
        for field in ('fuse','cap'):
            kw = {field:'.00931'}
            c = self.client(field,**kw)
            c.ask('1',0,'x')
            with self.assertRaisesRegex(a.Stop,'fused'):
                c.ask('2',0,'x')
            c.close()
            c = self.client(field,**kw)
            self.assertTrue(c.balance()[2])
            self.assertEqual(c.db.execute("select state from audit where k='2'").fetchone(),('fused',))
            with self.assertRaises(a.Stop):
                c.ask('3',0,'x')
        self.assertEqual(len(self.calls),2)

    def test_retry_fuse(self):
        self.seq = [429]
        with self.assertRaisesRegex(a.Stop,'fused'):
            self.client(fuse='.0184').ask('k',0,'x')
        self.assertEqual(len(self.calls),1)

    def test_overrun(self):
        self.seq = [response(n=10000)]
        c = self.client()
        with self.assertRaisesRegex(a.Stop,'overrun'):
            c.ask('k',0,'x')
        self.assertEqual(c.balance(),(D('.01001'),0,True))

    def test_abnormal(self):
        for i,(raw,status) in enumerate([(b'','empty'),(b'\xff','invalid'),(b'{','invalid'),
                (response(''),'empty'),(response('\ufffd'),'encoding'),(response('part','length'),'truncated'),
                (response('```json\nA\n```'),'fenced'),(response('```\nA'),'truncated')]):
            self.seq = [raw]
            c = self.client(str(i))
            r = c.ask('k',0,'x')
            self.assertEqual(r['status'],status)
            if status == 'fenced':
                self.assertEqual(r['text'],'A')
                self.assertIn('```',r['sample'])
            if i < 3:
                self.assertTrue(r['pending'])
                with self.assertRaises(a.Stop):
                    c.ask('k',0,'x')

    def test_missing_usage(self):
        obj = json.loads(response())
        del obj['usage']
        self.seq = [json.dumps(obj)]
        c = self.client()
        self.assertTrue(c.ask('node',0,'x')['pending'])
        self.assertEqual(c.balance(),(0,D('.0092'),False))
        with self.assertRaises(a.Stop):
            c.ask('next',1,'x')
        self.assertEqual(len(self.calls),1)

    def test_http_exception(self):
        self.seq = [a.HTTPError('https://primary.invalid',429,TOKEN,None,None)]
        self.assertEqual(self.client().ask('k',0,'x')['retries'],1)

    def test_dry_bridge(self):
        out = self.folder/'records'
        src = self.folder/'mock'
        src.write_bytes((ROOT.parent/'mock_fixture.json').read_bytes())
        a.bridge([str(src),'--allow-mock','--records-out',str(out)],transport=self.stub)
        rows = json.loads(out.read_bytes())
        self.assertEqual(len({r['key'] for r in rows}),384)
        self.assertEqual(self.calls,[])

    def test_injected_runner(self):
        src = self.folder/'synthetic'
        src.write_text(json.dumps(list(bank())),encoding='utf8')
        out = self.folder/'records'
        connect = a.sqlite3.connect
        with patch.object(a.runner.sqlite3,'connect',lambda path: connect(':memory:')):
            a.bridge([str(src),'--live','--records-out',str(out)],transport=self.stub)
        rows = json.loads(out.read_bytes())
        self.assertEqual(a.runner.winter_guard.check_plan(rows),19200)
        self.assertEqual(len(self.calls),19200)
        self.assertEqual(len({r['model'] for r in self.calls}),2)


if __name__ == '__main__':
    result = unittest.main(verbosity=2,exit=False).result
    print('socket.events:',len(events),'API=0 CNY=0.00')
    sys.exit(int(bool(events) or not result.wasSuccessful() or bool(result.skipped)))
