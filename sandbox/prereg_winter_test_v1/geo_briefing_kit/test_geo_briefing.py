"""本包离线自测；所有临时数据均为合成演练数据（SYNTHETIC）。"""
import sys
sys.dont_write_bytecode = True
import briefing_cli as b
import rollback
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import json


class TestKit(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=b.KIT)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root/"out"
        self.card = self.out/"defense_card.md"
        self.man = self.out/b.MAN
        self.args = ["--out", str(self.out)]

    def build(self, *more, rc=0):
        self.assertEqual(b.main(["build", *self.args, *more]), rc)

    def check(self, rc=0):
        self.assertEqual(b.main(["verify", *self.args]), rc)

    def fixture(self, name="status", **kw):
        p = self.root/(name+".json")
        p.write_bytes(b.encode(dict(mode="SYNTHETIC", synthetic=True, **kw)))
        return str(p)

    def test_sources(self):
        before = {k:b.sha(p.read_bytes()) for k,p in b.BASE.items()}
        self.build()
        info = b.inventory(self.out)
        self.assertEqual(before, {k:v["sha256"] for k,v in info["sources"].items()})
        self.assertEqual(before, {k:b.sha(p.read_bytes()) for k,p in b.BASE.items()})

    def test_protocol(self):
        f,_ = b.collect({})
        self.assertEqual((f["plan"],f["cap"],f["blind"]), ("19,200","1000","270"))

    def test_master(self):
        f,_ = b.collect({})
        self.assertEqual((f["suites"], f["passed"], f["socket"]), (17,299,0))

    def test_route(self):
        f,_ = b.collect({})
        self.assertEqual((f["calls"], f["cost"], f["errors"], f["conflicts"]),
                         ("3188","2.84014572","7","20"))

    def test_boundary(self):
        self.build()
        for word in ("2,160","非完采证明","T/CAPT 026—2026","U 类","常见追问"):
            self.assertIn(word, self.card.read_text("utf8"))

    def test_absent(self):
        self.build()
        self.check()
        for n in b.NAMES:
            self.assertGreaterEqual((self.out/n).read_text("utf8").count(b.WAIT),5)

    def test_synthetic(self):
        self.build("--winter-status", self.fixture(completed=34),
                   "--winter-stats", self.fixture("stats",wrong_rate=.125),
                   "--winter-audit", self.fixture("audit",reviewed=43))
        self.check()
        for n in b.NAMES:
            s = (self.out/n).read_text("utf8")
            self.assertEqual(s.count("SYNTHETIC"),2)
            self.assertNotIn("正式进展", s)
            for word in ("34","0.125","43"):
                self.assertIn(word,s)

    def test_unmarked(self):
        p = self.root/"status.json"
        p.write_bytes(b.encode({"completed":3}))
        self.build("--winter-status",str(p))
        self.assertIn("未认证",self.card.read_text("utf8"))

    def test_contradiction(self):
        p = self.root/"status.json"
        p.write_bytes(b.encode(dict(mode="REAL",synthetic=False,note="合成演练数据")))
        self.build("--winter-status",str(p))
        self.assertNotIn("正式进展", self.card.read_text("utf8"))

    def test_invalid_rate(self):
        self.build("--winter-stats",self.fixture("stats",wrong_rate=1.1),rc=2)

    def test_collision(self):
        self.build()
        self.build(rc=2)
        self.check()

    def test_force(self):
        self.build()
        self.build("--force","--winter-status",self.fixture(completed=32))
        self.check()
        self.assertIn("32",self.card.read_text("utf8"))

    def test_unmanaged(self):
        self.out.mkdir()
        self.card.write_bytes(b"mine")
        self.build("--force",rc=2)
        self.assertEqual(self.card.read_bytes(),b"mine")

    def test_edited(self):
        self.build()
        self.card.write_bytes(b"custom")
        self.build("--force",rc=2)
        self.assertEqual(self.card.read_bytes(),b"custom")

    def test_extra(self):
        self.build()
        extra = self.out/"notes"
        extra.write_bytes(b"mine")
        self.build("--force")
        self.assertEqual(extra.read_bytes(),b"mine")

    def test_manifest_only(self):
        self.out.mkdir()
        self.man.write_bytes(b"{}")
        self.build(rc=2)
        self.build("--force",rc=2)

    def test_source_change(self):
        p = self.fixture(completed=2)
        self.build("--winter-status",p)
        self.fixture(completed=3)
        self.check(2)

    def test_number_change(self):
        self.build()
        self.card.write_bytes(self.card.read_bytes().replace(b"299",b"300"))
        self.check(2)

    def test_changed_tag(self):
        self.build("--winter-status",self.fixture(completed=3))
        self.card.write_bytes(self.card.read_bytes().replace(b"SYNTHETIC",b"REAL"))
        self.check(2)

    def test_manifest_edit(self):
        self.build()
        self.man.write_bytes(self.man.read_bytes()+b" ")
        self.check(2)
        self.build("--force",rc=2)
        self.assertEqual(rollback.main(self.args),2)
        self.assertTrue(self.card.exists())

    def test_missing(self):
        self.build()
        self.card.unlink()
        self.check(2)

    def test_html(self):
        self.build()
        for p in self.out.glob("*.html"):
            s = p.read_text("utf8")
            self.assertIn("@media print",s)
            self.assertNotRegex(s,r"(?i)https?:|<script|url\(|@import|href=|src=")
        p.write_text(s+'<script src="https://invalid"></script>',"utf8")
        self.check(2)

    def test_dotdot(self):
        self.assertEqual(b.main(["build","--out",str(self.root/".."/"x")]),2)

    def test_outside(self):
        self.assertEqual(b.main(["build","--out",str(b.KIT.parent)]),2)

    def test_source_escape(self):
        self.build("--winter-audit",str(b.BASE["master"]),rc=2)

    def test_symlink(self):
        link = self.root/"alias"
        self.out.mkdir()
        try:
            link.symlink_to(self.out,target_is_directory=True)
        except OSError as e:
            if getattr(e,"winerror",None)!=1314:
                raise
            print("WinError 1314：受控模拟 Path.is_symlink")
            orig = Path.is_symlink
            with patch.object(Path,"is_symlink",lambda p:p==link or orig(p)):
                self.assertRaisesRegex(ValueError,"符号链接",b.checked,link/"out")
        else:
            print("真实目录链接验证")
            try:
                self.assertRaisesRegex(ValueError,"符号链接",b.checked,link/"out")
            finally:
                link.unlink()

    def test_reparse(self):
        print("受控模拟 FILE_ATTRIBUTE_REPARSE_POINT")
        orig = Path.lstat
        with patch.object(Path,"lstat",lambda p:
                type("Reparse",(),{"st_file_attributes":1024,"st_mode":orig(p).st_mode})
                if p==self.root else orig(p)):
            self.assertRaisesRegex(ValueError,"重解析点",b.checked,self.out)

    def test_dry(self):
        self.build()
        self.assertEqual(rollback.main(self.args+["--dry-run"]),0)
        self.check()

    def test_rollback(self):
        self.build()
        note = self.out/"note"
        note.mkdir()
        original = bytes(range(256))
        self.card.write_bytes(original)
        (note/"user").write_bytes(original)
        self.assertEqual(rollback.main(self.args),0)
        self.assertEqual(set(self.out.iterdir()),{self.card,note})
        for p in (self.card,note/"user"):
            self.assertEqual(original,p.read_bytes())
            print(p.name,"before",b.sha(original),"after",b.sha(p.read_bytes()))

    def test_restore(self):
        self.build()
        old = {p.name:b.sha(p.read_bytes()) for p in self.out.iterdir()}
        self.assertEqual(rollback.main(self.args),0)
        self.assertFalse(list(self.out.iterdir()))
        self.build()
        new = {p.name:b.sha(p.read_bytes()) for p in self.out.iterdir()}
        print("restore original",old,"restored",new)
        self.assertEqual(old,new)

    def test_socket(self):
        self.assertEqual(b.EVENTS,[])


if __name__ == "__main__":
    result = unittest.main(verbosity=2,exit=False).result
    print("socket=%d API=0 ¥0.00" % len(b.EVENTS))
    sys.exit(int(bool(b.EVENTS or result.skipped or not result.wasSuccessful())))
