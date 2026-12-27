"""Fast fixtures: no recursive fleet execution."""
import sys
sys.dont_write_bytecode = True
import fleet_engine as e
from fleet_cli import main
import unittest, tempfile, stat, contextlib, io, json
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path

class Fleet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snap = e.integrity()
        cls.fixed = e.synthetic()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=e.ROOT)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.d = self.root/'result'
        self.rows = [dict(self.fixed['rows'][0],name=n) for n in e.discover()]
        ctx = patch.object(e,'integrity',return_value=self.snap)
        ctx.start()
        self.addCleanup(ctx.stop)

    def cli(self,verb,*extra):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main([verb,'--output-dir',str(self.d),*extra])

    def gate(self,expected,**bad):
        self.rows[0].update(bad)
        with patch.object(e,'run_suite',side_effect=self.rows):
            self.assertEqual(self.cli('run-gate'),expected)
        self.assertEqual(e.verify(self.d)['verdict'],'NO_GO' if expected else 'GO')

    def make(self):
        e.save(self.d,self.fixed)

    def hashes(self):
        return {p.name:e.sha(p.read_bytes()) for p in self.d.iterdir()}

    def reject(self):
        self.assertEqual(self.cli('verify'),2)
        self.assertEqual(self.cli('run-gate','--suite-filter','synthetic','--force'),2)

    def test_sort(self):
        for n in ('z_kit','a_kit'):
            d=self.root/n
            d.mkdir()
            for t in ('test_z.py','test_a.py'):
                (d/t).touch()
        self.assertEqual(list(e.discover(self.root)),['a_kit','z_kit'])
        self.assertEqual(e.discover(self.root)['a_kit'],['test_a.py','test_z.py'])

    def test_exclusion(self):
        for n in ('blind_review_270_pack',e.ROOT.name):
            (self.root/n).mkdir()
            (self.root/n/'test_bad.py').touch()
        self.assertFalse(e.discover(self.root))

    def test_parent(self):
        (self.root/'verify_p1.py').touch()
        self.assertEqual(e.discover(self.root),{'parent':['verify_p1.py']})

    def test_real_inventory(self):
        self.assertEqual(len(e.discover()),24)

    def test_green(self): self.gate(0)
    def test_fail(self): self.gate(3,failed=1)
    def test_error(self): self.gate(3,errors=1)
    def test_skip(self): self.gate(3,skipped=1)
    def test_exit(self): self.gate(3,exit_code=1)
    def test_zero(self): self.gate(3,passed=0)
    def test_socket(self): self.gate(3,socket_events=1)
    def test_timeout(self): self.gate(3,exit_code=124)
    def test_limit(self):
        with patch.dict(self.snap['protected'],count=621):
            self.gate(3)

    def test_changes(self):
        with patch.dict(self.snap['parent'],changes=[0,0,1]):
            self.gate(3)

    def test_filtered(self):
        with patch.object(e,'run_suite',return_value=self.rows[0]):
            self.assertEqual(self.cli('run-gate','--suite-filter',self.rows[0]['name']),3)

    def test_delta(self):
        self.assertEqual(e.delta(dict(a=0,b=1),dict(b=2,c=3)),[1,1,1])

    def test_hook(self):
        with patch.object(e,'events',[]) as hits:
            with self.assertRaises(PermissionError):
                e.offline('socket.synthetic',())
            self.assertEqual(hits,['socket.synthetic'])

    def test_csp(self):
        self.assertIn(b"default-src 'none'; style-src 'unsafe-inline'",e.render(self.fixed)[e.HTML])

    def test_print(self):
        self.assertIn(b'@media print',e.render(self.fixed)[e.HTML])

    def test_static(self):
        self.assertNotRegex(e.render(self.fixed)[e.HTML].decode(),r'(?i)<script|href=|src=|url\(')

    def test_no_overwrite(self):
        self.make()
        self.assertEqual(self.cli('run-gate'),2)

    def test_force(self):
        self.make()
        before=self.hashes()
        self.assertEqual(self.cli('run-gate','--force','--suite-filter','synthetic'),3)
        self.assertEqual(self.hashes(),before)

    def test_missing(self):
        self.make()
        (self.d/e.HTML).unlink()
        self.reject()

    def test_extra(self):
        self.make()
        (self.d/'extra').touch()
        self.reject()

    def test_tamper(self):
        self.make()
        (self.d/e.MD).write_bytes(b'edited')
        self.reject()

    def test_manifest(self):
        self.make()
        (self.d/e.MAN).write_bytes(b'{}')
        self.reject()

    def test_rehashed(self):
        self.make()
        (self.d/e.HTML).write_bytes(b'<script>')
        h=self.hashes()
        del h[e.MAN]
        (self.d/e.MAN).write_bytes(e.manifest(h))
        self.reject()

    def test_traversal(self):
        self.assertRaises(ValueError,e.target,self.root/'..'/'x')

    def test_absolute(self):
        self.assertRaises(ValueError,e.target,e.HOME/'x')

    def test_alias(self):
        self.assertRaises(ValueError,e.target,'x.')

    def test_reparse(self):
        for mode in (stat.S_IFREG,stat.S_IFDIR):
            st=SimpleNamespace(st_mode=mode,st_file_attributes=1024)
            with patch.object(Path,'lstat',return_value=st):
                self.assertRaises(ValueError,e.plain,self.d)

    def test_link(self):
        try:
            self.d.symlink_to(self.root,target_is_directory=True)
        except OSError as exc:
            if getattr(exc,'winerror',0)!=1314:
                raise
            print('WinError 1314: simulated symlink')
            with patch.object(Path,'is_symlink',return_value=True):
                self.assertRaises(ValueError,e.target,self.root)
        else:
            self.assertRaises(ValueError,e.target,self.d)
            self.d.unlink()

    def test_dry(self):
        self.make()
        h=self.hashes()
        self.assertEqual(set(e.rollback(self.d,True)),set(h))
        self.assertEqual(h,self.hashes())

    def test_preserve(self):
        self.make()
        for k in (e.JSON,'opaque.bin'):
            (self.d/k).write_bytes(bytes(range(256)))
        h=self.hashes()
        e.rollback(self.d)
        self.assertEqual(self.hashes(),{k:h[k] for k in (e.JSON,'opaque.bin')})

    def test_restore(self):
        self.make()
        h=self.hashes()
        e.rollback(self.d)
        self.assertFalse(self.hashes())
        self.make()
        self.assertEqual(h,self.hashes())

if __name__=='__main__':
    unittest.main(verbosity=2)
