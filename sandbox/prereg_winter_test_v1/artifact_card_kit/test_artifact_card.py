"""Synthetic acceptance tests. Run with python -B test_artifact_card.py."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
import card_engine as e
import card_cli as cli
import rollback
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch


class Kit(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=e.ROOT)
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.out = self.dir/"out"
        self.spec = self.dir/"spec.json"
        self.spec.write_bytes(e.safe("example/synthetic_spec.json").read_bytes())
        self.s = e.load(self.spec.read_bytes())
        self.args = ["--output-dir",str(self.out)]

    def call(self,op="build",*extra):
        return cli.main([op,"--spec-json",str(self.spec),*self.args,*extra])

    def build(self):
        self.assertEqual(self.call(),0)
        return self.out/"dataset_card.md"

    def bad(self):
        self.assertFalse(e.audit(self.s)["ok"])

    def test_valid(self):
        self.assertEqual(e.audit(self.s)["pending"],[8,9,10,11,12])

    def test_missing(self):
        for key in e.SECTIONS:
            old = self.s["card"].pop(key)
            self.bad()
            self.s["card"][key] = old

    def test_placeholder(self):
        for key in e.SECTIONS:
            old = self.s["card"][key]
            for x in ("TBD","todo","待填","XXX"," "):
                self.s["card"][key] = x
                self.bad()
            self.s["card"][key] = old

    def test_claim(self):
        for x in ("首创","提出"):
            self.s["claim"] = "本团队"+x+" A/B/C/D 分级"
            self.bad()

    def test_credit(self):
        self.remove(e.CREDIT)

    def remove(self,x):
        self.s["card"]["ethics"] = self.s["card"]["ethics"].replace(x,"")
        self.bad()

    def test_work(self):
        self.remove(e.WORK)

    def test_dual(self):
        self.remove(e.DEFENSE)

    def test_isolation(self):
        self.remove("不混入真实独立测试集")

    def test_short(self):
        self.s["items"] = self.s["items"][:11]
        self.bad()

    def test_status(self):
        self.s["items"][0]["status"] = "DONE"
        self.bad()

    def test_evidence(self):
        for value in ("",None,"done","TODO.md"):
            self.s["items"][0]["evidence"] = value
            self.bad()

    def test_winter(self):
        self.s["items"][7].update(status="PASS",evidence="§1")
        self.bad()

    def test_exercise(self):
        self.s["items"][1]["item"] = "SYNTHETIC 演练"
        self.bad()

    def test_warn(self):
        self.s["items"][-1]["evidence"] = ""
        a = e.audit(self.s)
        self.assertTrue(a["ok"])
        self.assertEqual(a["issues"][0]["level"],"WARN")

    def test_modes(self):
        self.s["project"] = "REAL"
        self.bad()

    def test_ledger(self):
        self.s["kappa_min"] = 1.1
        self.bad()

    def test_local(self):
        for v in (r"C:\Users\demo","/home/demo","/Users/demo"):
            self.s["note"] = v
            self.bad()

    def test_private(self):
        for v in ("demo@example.invalid","sk-demo",13800000000):
            self.s["note"] = v
            self.bad()

    def test_tex(self):
        self.assertEqual(e.tex("%&_#$"),r"\%\&\_\#\$")

    def test_html(self):
        self.s["project"] = "<script>alert(0)</script>"
        self.spec.write_bytes(e.encode(self.s))
        self.build()
        for f in self.out.glob("*.html"):
            t = f.read_text(encoding="utf8")
            self.assertIn("default-src 'none'; style-src 'unsafe-inline'",t)
            self.assertIn("@media print",t)
            self.assertNotRegex(t,r"(?i)<script|href=|src=|https?://")

    def test_refuse(self):
        self.spec.write_bytes(b"{}")
        self.assertEqual(self.call(),3)
        self.assertFalse(self.out.exists())

    def test_audit(self):
        self.spec.write_bytes(b"{")
        self.assertEqual(cli.main(["audit","--spec-json",str(self.spec),"--report-md",
                        str(self.dir/"r.md"),"--report-json",str(self.dir/"r.json")]),3)

    def test_conflict(self):
        self.build()
        self.assertEqual(self.call(),2)

    def test_force(self):
        self.build()
        self.assertEqual(self.call("build","--force"),0)
        self.assertEqual(self.call("verify"),0)

    def rejects(self):
        self.assertEqual(self.call("verify"),2)
        self.assertEqual(self.call("build","--force"),2)

    def test_tamper(self):
        self.build().write_bytes(b"edit")
        self.rejects()

    def test_missing_file(self):
        self.build().unlink()
        self.rejects()

    def test_extra(self):
        self.build()
        (self.out/"extra").mkdir()
        self.rejects()

    def test_checksum(self):
        self.build()
        m = self.out/e.MAN
        data = e.load(m.read_bytes())
        data["checksum"] = "0"*64
        m.write_bytes(e.encode(data))
        self.rejects()
        self.assertEqual(rollback.main(self.args),2)

    def test_source(self):
        self.build()
        self.spec.write_bytes(self.spec.read_bytes()+b" ")
        self.assertEqual(self.call("verify"),2)

    def test_traversal(self):
        for path in ("../escape",e.ROOT.parent,r"..\escape"):
            with self.assertRaises(ValueError):
                e.safe(path)

    def test_link(self):
        link = self.dir/"alias"
        try:
            link.symlink_to(self.spec)
        except OSError as err:
            if getattr(err,"winerror",None) != 1314:
                raise
            print("WinError 1314: simulated symlink")
            with patch.object(Path,"is_symlink",return_value=True):
                with self.assertRaises(ValueError):
                    e.safe(self.spec)
        else:
            print("native symlink")
            with self.assertRaises(ValueError):
                e.safe(link)

    def test_reparse(self):
        for mode in (e.stat.S_IFDIR,e.stat.S_IFREG):
            obj = SimpleNamespace(st_mode=mode,st_file_attributes=1024,st_nlink=1)
            with patch.object(Path,"lstat",return_value=obj), patch.object(Path,"is_symlink",return_value=False):
                with self.assertRaises(ValueError):
                    e.safe(self.spec)

    def test_preserve(self):
        f = self.build()
        extra = self.out/"custom.bin"
        before = {f:b"manual",extra:bytes(range(256))}
        for path,data in before.items():
            path.write_bytes(data)
        self.assertEqual(rollback.main(self.args),0)
        for path,data in before.items():
            self.assertEqual(path.read_bytes(),data)
            self.assertEqual(e.sha(path.read_bytes()),e.sha(data))
            print("preserved",path.name,e.sha(data),e.sha(path.read_bytes()))
        self.assertFalse((self.out/"dataset_card.tex").exists())

    def test_offline(self):
        with patch.object(e,"EVENTS",[]) as events:
            with self.assertRaises(PermissionError):
                e.offline("socket.synthetic",())
            self.assertEqual(events,["socket.synthetic"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
