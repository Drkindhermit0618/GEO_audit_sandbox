"""本包离线验收，不在被巡检树内改动任何旧文件。"""
import sys
sys.dont_write_bytecode = True
import master_check_cli as m
import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


class Master(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(dir=m.KIT)
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)/"out"
        self.args = ["run", "--out-dir", str(self.d)]
        self.verify = ["verify-report","--report-dir",str(self.d)]
        self.file = self.d/m.FILES[1]
        self.base = json.loads((m.KIT/"before.json").read_bytes())

    def tearDown(self):
        self.assertEqual(m.events, [])

    def fake(self, code=0, status="OK", sockets=0, flags=(), after=None):
        row = dict(name="verify_p1", seconds=1, **m.parse(
            code, "Ran 2 tests in 0.1s\n"+status+"\n", sockets))
        with patch.object(m,"execute",return_value=row) as f, patch.object(
                m,"snapshot",side_effect=[self.base, after or self.base]):
            rc = m.main(self.args+list(flags or ["--only","verify_p1"]))
        self.calls = [c.args[0] for c in f.call_args_list]
        self.r = json.loads((self.d/m.FILES[0]).read_bytes())
        return rc

    def test_list(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(m.main(["list"]),0)
        s = json.loads(out.getvalue())
        self.assertEqual(len(s["registered"]),17)
        self.assertEqual(s["unregistered"]+s["missing"],[])
        self.assertEqual(set(s["discovery"]),m.P1)

    def test_unknown_scan(self):
        with patch.object(m,"walk",return_value=[m.ROOT/"test_new.py"]):
            self.assertEqual(m.scan()["unregistered"],["test_new.py"])

    def test_real_only(self):
        self.assertEqual(m.main(self.args+["--only","verify_p1,paper_tables_kit"]),0)
        r = json.loads((self.d/m.FILES[0]).read_bytes())
        self.assertEqual([x["passed"] for x in r["suites"]],[33,8])
        self.assertEqual(r["socket_events"],0)

    def test_exclude(self):
        self.assertEqual(self.fake(flags=["--only","verify_p1,paper_tables","--exclude","verify_p1"]),0)
        self.assertEqual(self.calls,["paper_tables_kit"])

    def test_fast(self):
        self.assertEqual(self.fake(1,"FAILED (failures=1)",flags=["--fail-fast"]),1)
        self.assertEqual(len(self.calls),1)
        self.assertEqual(len(self.r["remaining"]),16)

    def test_failure(self):
        self.assertEqual(self.fake(1,"FAILED (errors=1)"),1)
        self.assertEqual(self.r["failed"],1)
        self.assertIn('<tr class="bad">',(self.d/m.FILES[2]).read_text("utf8"))

    def test_skip(self):
        self.assertEqual(self.fake(status="OK (skipped=1)"),1)
        self.assertEqual(self.r["skipped"],1)

    def test_socket_count(self):
        self.assertEqual(self.fake(sockets=1),1)
        self.assertEqual(self.r["socket_events"],1)

    def test_drift(self):
        k = next(iter(self.base["protected"]))
        after = dict(self.base,protected={**self.base["protected"],k:"0"*64})
        self.assertEqual(self.fake(after=after),1)
        self.assertEqual(self.r["delta"]["protected"]["changed"],[k])

    def test_parent(self):
        self.assertEqual(self.fake(after=dict(self.base,parent={"added":"new"})),1)
        self.assertEqual(self.r["delta"]["parent"]["added"],["added"])

    def test_html(self):
        self.fake()
        page = (self.d/m.FILES[2]).read_text("utf8")
        self.assertIn("@media print",page)
        self.assertNotRegex(page,r"https?:|<script|<link|url\(|@import")

    def test_valid(self):
        self.fake()
        self.assertEqual(m.main(self.verify),0)

    def test_tamper(self):
        self.fake()
        self.file.write_bytes(b"manual")
        self.assertEqual(m.main(self.verify),2)
        self.assertEqual(m.main(self.args+["--force"]),2)
        self.assertEqual(self.file.read_bytes(),b"manual")

    def test_missing(self):
        self.fake()
        self.file.unlink()
        self.assertEqual(m.main(self.verify),2)

    def test_manifest(self):
        self.fake()
        (self.d/m.MAN).write_bytes(b"{}")
        self.assertEqual(m.main(self.verify),2)
        self.assertEqual(self.rollback(2),2)
        self.assertTrue(self.file.exists())

    def test_extra(self):
        self.fake()
        (self.d/"x").touch()
        self.assertEqual(m.main(self.args+["--force"]),2)
        self.assertEqual(m.main(self.verify),2)

    def test_overwrite(self):
        self.fake()
        self.assertEqual(m.main(self.args),2)
        self.assertEqual(self.fake(flags=["--only","verify_p1","--force"]),0)

    def test_escape(self):
        for p in (self.d/".."/"x",m.ROOT/"x",m.KIT):
            self.assertEqual(m.main(["run","--out-dir",str(p)]),2)

    def test_link(self):
        try:
            self.d.symlink_to(self.d.parent,target_is_directory=True)
        except OSError as e:
            if getattr(e,"winerror",None)!=1314:
                raise
            print("WinError 1314：受控模拟 Path.is_symlink")
            real = Path.is_symlink
            with patch.object(Path,"is_symlink",lambda p:p==self.d or real(p)):
                self.assertEqual(m.main(self.args),2)
        else:
            print("本包真实符号链接创建成功")
            self.assertEqual(m.main(self.args),2)
            self.d.unlink()

    def rollback(self, expected=0, *extra):
        for name in ("rollback.py","master_check_cli.py"):
            copy = self.d.parent/name
            if not copy.exists():
                copy.write_bytes((m.KIT/name).read_bytes())
            self.assertEqual(m.sha(copy.read_bytes()),m.sha((m.KIT/name).read_bytes()))
        cmd = [sys.executable,"-B","-X","utf8","-S",str(self.d.parent/"rollback.py"),
               "--report-dir",str(self.d),*extra]
        p = subprocess.run(cmd,capture_output=True,encoding="utf8")
        print(cmd,p.returncode,p.stdout,p.stderr)
        self.assertEqual(p.returncode,expected)
        return p.returncode

    def test_rollback(self):
        self.fake()
        self.file.write_bytes(b"manual")
        def hashes():
            return {p.name:m.sha(p.read_bytes()) for p in self.d.iterdir()}
        full = hashes()
        original = {self.file.name:m.sha(b"manual")}
        self.rollback(0,"--dry-run")
        self.assertEqual(full,hashes())
        self.rollback()
        self.assertEqual(original,hashes())
        print("rollback SHA256",original,hashes(),"identical",original==hashes())

    def test_reparse(self):
        self.d.mkdir()
        real = Path.lstat
        from types import SimpleNamespace
        def fake(p):
            return SimpleNamespace(st_file_attributes=1024) if p==self.d else real(p)
        with patch.object(Path,"lstat",fake):
            self.assertEqual(m.main(self.args),2)

    def test_rollback_empty(self):
        self.d.mkdir()
        before = list(self.d.iterdir())
        self.fake()
        self.rollback()
        self.assertEqual(before,list(self.d.iterdir()))

    def test_bad_name(self):
        self.assertEqual(m.main(self.args+["--only","unregistered"]),2)

    def test_no_result(self):
        self.assertFalse(m.parse(0,"",0)["ok"])

    def test_audit(self):
        self.assertEqual(m.events,[])


if __name__=="__main__":
    result = unittest.main(verbosity=2,exit=False).result
    print("socket.events:",len(m.events),"API=0 CNY=0.00")
    sys.exit(int(bool(m.events or result.skipped) or not result.wasSuccessful()))
