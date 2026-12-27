"""Unit fixtures never count towards live fleet totals."""
import guard as g
import grand_gate as cli
import fleet_runner as f
import render as r
import rollback
import unittest, tempfile, json, sys, os
from unittest.mock import patch
from types import SimpleNamespace


class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = g.Path(self.enterContext(tempfile.TemporaryDirectory(dir=g.ROOT)))
        self.d = self.tmp/'out'
        self.rows = [dict(name=k,script=v,passed=33,total=33,failed=0,skipped=0,exit_code=0,socket_events=0)
                     for k,v in f.reg.REG.items()]
        self.core = dict.fromkeys(f.CORE,True)
        self.delta = dict.fromkeys(['parent','protected'],[0,0,0])

    def result_data(self,**kw):
        return f.decide(self.rows,self.core,self.delta,**kw)

    def call(self,*args,code=0,rb=False):
        with patch.object(f,'scan',self.result_data):
            self.assertEqual((rollback if rb else cli).main([*args,'--out',str(self.d)]),code)

    def test_inventory(self):
        self.assertEqual(len(f.reg.REG),30)
        self.assertNotIn(g.ROOT.name,f.reg.REG)
        self.assertNotIn('blind_review_270_pack',f.reg.REG)

    def test_inventory_missing(self):
        with self.assertRaises(ValueError):
            f.reg.inventory({})

    def test_core(self):
        self.assertEqual(f.core(),self.core)

    def test_core_negative(self):
        with patch.object(f,'meta',return_value={}):
            self.assertFalse(any(f.core().values()))

    def test_green(self):
        self.assertEqual(self.result_data()['verdict'],'GO')

    def test_red_core(self):
        self.core['pillar_bridge'] = False
        self.assertEqual(self.result_data()['verdict'],'NO_GO')

    def test_short(self):
        self.rows.pop()
        self.assertIn('inventory',self.result_data()['blockers'])

    def test_duplicate(self):
        self.rows[-1] = self.rows[0]
        self.assertIn('inventory',self.result_data()['blockers'])

    def test_parse(self):
        self.assertEqual(f.parse('Ran 8 tests in 1s\nFAILED (failures=1, errors=1, skipped=2)')['passed'],4)

    def test_ambiguous(self):
        with self.assertRaises(ValueError):
            f.parse('Ran 3 tests in 1s\nOK\n'*2)

    def test_whitelist(self):
        p = self.tmp/'verify_p1.py'
        p.write_bytes((g.HOME/p.name).read_bytes())
        self.assertEqual(g.approved(p),p)
        p.write_bytes(b'pass')
        with self.assertRaises(ValueError):
            g.approved(p)

    def test_real_hook(self):
        with self.assertRaises(PermissionError):
            sys.audit('subprocess.Popen','invalid',[],None,None)

    def test_escape(self):
        self.assertEqual(r.tex('%&_#{}$~\\^'),r'\%\&\_\#\{\}\$\textasciitilde{}\textbackslash{}\textasciicircum{}')

    def test_credit(self):
        t = r.bundle(self.result_data())[r.TEX].decode()
        self.assertIn(r'\toprule',t)
        self.assertTrue(t.strip().endswith(r.CREDIT))

    def test_csp(self):
        page = r.bundle(self.result_data())[r.HTML].decode()
        self.assertIn("default-src 'none'; style-src 'unsafe-inline'",page)
        self.assertIn('@media print',page)
        self.assertIn(f.MARK,page)
        self.assertNotRegex(page,r'(?i)<script|src=|href=|url\(')

    def test_manifest(self):
        m = json.loads(r.bundle(self.result_data())[r.MAN])
        self.assertEqual(m.pop('self_sha256'),g.sha(f.canonical(m)))
        self.assertEqual(len(m['files']),4)

    def test_force(self):
        self.call('build')
        self.call('build',code=2)
        self.call('build','--force')
        self.call('verify')

    def test_rollback(self):
        self.call('build')
        first = cli.verify(self.d)
        other = self.d/'other.bin'
        other.write_bytes(bytes(range(256)))
        self.call('--dry-run',rb=True)
        self.assertEqual(cli.verify(self.d),first)
        self.call(rb=True)
        self.assertEqual(list(self.d.iterdir()),[other])
        self.assertEqual(other.read_bytes(),bytes(range(256)))
        self.call('build')
        self.assertEqual(cli.verify(self.d),first)

    def test_missing(self):
        self.call('build')
        (self.d/r.JSON).unlink()
        self.call('build','--force',code=2)

    def test_traversal(self):
        with self.assertRaises(ValueError):
            cli.target(self.tmp/'..'/'x')

    def test_write(self):
        with self.assertRaises(ValueError):
            g.audit('open',(g.HOME/'x','wb',os.O_CREAT))

    def test_symlink_mock(self):
        with patch.object(g.Path,'is_symlink',lambda p:p==self.tmp):
            with self.assertRaises(ValueError):
                g.check(self.d)

    def test_symlink(self):
        self.link(True)

    def test_hardlink(self):
        self.link(False)

    def link(self,symbolic):
        p,q = self.tmp/'src',self.tmp/'alias'
        p.write_bytes(b'x')
        g.probe = p,q
        try:
            try:
                (q.symlink_to if symbolic else q.hardlink_to)(p)
            except OSError as exc:
                if not symbolic or getattr(exc,'winerror',0)!=1314:
                    raise
                print('WinError 1314: simulated symlink and reparse probes')
                self.test_symlink_mock()
                return
            with self.assertRaises(ValueError):
                g.check(q)
            print('real link rejected:', 'symlink' if symbolic else 'hardlink')
        finally:
            if q.exists():
                q.unlink()
            g.probe = None


def install():
    def network(self,event):
        counter = []
        with self.assertRaises(PermissionError):
            g.audit(event,(),counter)
        self.assertEqual(counter,[] if event in ('os.system','subprocess.Popen') else [event])

    def row(self,key):
        self.rows[-1][key] = 1
        self.assertEqual(self.result_data()['verdict'],'NO_GO')

    def boundary(self,key):
        if key in self.delta:
            self.delta[key] = [0,0,1]
            kw = {}
        else:
            kw = {key:1}
        self.assertEqual(self.result_data(**kw)['verdict'],'NO_GO')

    def tamper(self,name):
        self.call('build')
        p = self.d/name
        p.write_bytes(b'edited')
        self.call('verify',code=2)
        self.call('build','--force',code=2)
        self.call(rb=True,code=2)
        self.assertEqual(p.read_bytes(),b'edited')
        self.assertEqual(len(list(self.d.iterdir())),5)

    def reparse(self,kind):
        p = self.tmp if kind=='dir' else self.tmp/'file'
        if kind=='file':
            p.touch()
        real = g.Path.lstat
        with patch.object(g.Path,'lstat',lambda x:SimpleNamespace(st_file_attributes=1024) if x==p else real(x)):
            with self.assertRaises(ValueError):
                g.check(p)

    for fn,values in [(network,['socket.connect','socket.getaddrinfo','urllib.Request','http.client.connect',
                              'http.client.send','subprocess.Popen','os.system']),
                      (row,['exit_code','failed','skipped','total','passed','socket_events']),
                      (boundary,['protected','parent','sockets','api','cents']),
                      (tamper,r.NAMES),(reparse,['file','dir'])]:
        for v in values:
            setattr(Gate,'test_'+fn.__name__+'_'+v.replace('.','_'),lambda self,fn=fn,v=v:fn(self,v))


install()
if __name__=='__main__':
    unittest.main(verbosity=2)

