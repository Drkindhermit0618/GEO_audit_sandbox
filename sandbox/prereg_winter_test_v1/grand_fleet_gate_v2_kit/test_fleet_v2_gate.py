"""Regression checks on product copies, never on source suites."""
import json,tempfile,unittest
from unittest.mock import patch
import cli
import fleet_v2_runner as f
import isolation as g
from cross_kit_audit import encode,meta,MARK,NOTICE,cross_kit_audit,semantics
from snapshot import compare

class Gate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=f.receipt()
        cls.files=cli.bundle(cls.data)

    def test_manifest(self):
        m=json.loads(self.files[cli.NAMES[-1]])
        self.assertEqual(m.pop('self_sha256'),g.sha(encode(m)))
        self.assertEqual(m['files'],{n:meta(self.files[n]) for n in cli.NAMES[:-1]})

    def test_html(self):
        h=self.files[cli.NAMES[3]].decode()
        self.assertIn("default-src 'none'",h)
        self.assertNotRegex(h,r'(?i)<script|href=|src=|url\(')

    def test_labels(self):
        for b in self.files.values():
            self.assertIn(MARK,b.decode())
            self.assertIn(NOTICE,b.decode())
            self.assertNotIn(str(g.ROOT),b.decode())

    def test_inventory(self):
        self.assertEqual(len(f.reg.REG),37)
        self.assertEqual(sum(f.COUNTS),1298)
        with self.assertRaises(ValueError): f.reg.inventory({})

    def test_delta(self):
        self.assertEqual(compare({'x':dict(a=1,b=1,c=1)},{'x':dict(b=2,d=2)}),{'x':[2,1,1]})

    def test_chain(self):
        self.assertEqual(len(cross_kit_audit()),6)

    def test_scope_denied(self):
        with self.assertRaises(ValueError): semantics('briefing',{'scope':'LIVE'},{})

    def test_ambiguous(self):
        with self.assertRaises(ValueError): f.parse('Ran 3 tests in 1s\nOK\n'*2)

    def test_fail(self):
        self.assertEqual(f.parse('Ran 5 tests in 1s\nFAILED (errors=1, skipped=2)')['passed'],2)

    def test_missing(self):
        with self.assertRaises(ValueError): f.validated(self.data['rows'][1:])

    def test_duplicate(self):
        rows=self.data['rows'][:]
        rows[-1]=rows[0]
        with self.assertRaises(ValueError): f.validated(rows)

    def test_bad_args(self):
        self.assertEqual(cli.main(['verify','--force']),2)

    def test_wrong_standard(self):
        scope="SYNTHETIC_REHEARSAL"
        with self.assertRaises(ValueError):
            semantics('provenance',dict(scope=scope),dict(scope=scope,standard='unknown',plan='尚未采集'))

    def test_false_claim(self):
        scope="SYNTHETIC_REHEARSAL"
        with self.assertRaises(ValueError):
            semantics('provenance',dict(scope=scope),
                      dict(scope=scope,standard='A/B/C/D 行业团体标准 T/CAPT 026—2026',
                           plan='尚未采集',result='四平台已采集'))

    def test_order(self):
        with self.assertRaises(ValueError): f.validated(self.data['rows'][::-1])

def corrupt(field):
    def test(self):
        rows=[dict(r) for r in self.data['rows']]
        rows[-1][field]+=1
        with self.assertRaises(ValueError): f.validated(rows)
    return test

for field in ('failed','skipped','total','passed','exit_code','socket_events'):
    setattr(Gate,'test_bad_'+field,corrupt(field))

def tripwire(event):
    def test(self):
        counter=[]
        with self.assertRaises(PermissionError): g.audit(event,(),counter)
        self.assertEqual(counter,[event])
    return test

for event in ('socket.connect','socket.getaddrinfo','urllib.Request','http.client.connect','http.client.send'):
    setattr(Gate,'test_block_'+event.replace('.','_'),tripwire(event))

def negative(name,missing,cmd):
    def test(self):
        with tempfile.TemporaryDirectory(dir=g.ROOT) as t:
            folder=g.Path(t)
            for n,b in self.files.items():
                (folder/n).write_bytes(b)
            p=folder/name
            if missing: p.unlink()
            else: p.write_bytes(self.files[name]+b'!')
            old=cli.state(folder)
            with patch.object(cli,'OUT',folder):
                self.assertEqual(cli.main(cmd[1:],cmd[0]=='rollback'),2)
            self.assertEqual(cli.state(folder),old)
    return test

for i,name in enumerate(cli.NAMES):
    for missing in (True,False):
        for cmd in (['cli','verify'],['cli','build','--force'],['rollback'],['rollback','--dry-run']):
            setattr(Gate,f'test_product_{i}_{missing}_'+'_'.join(cmd),negative(name,missing,cmd))

if __name__=='__main__':
    unittest.main(verbosity=2)
