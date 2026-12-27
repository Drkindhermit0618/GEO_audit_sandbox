"""SYNTHETIC offline unit suite."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import blind_engine as e
import blind_cli
import rollback
import unittest
import json
import tempfile
import stat
from unittest.mock import patch
from types import SimpleNamespace

class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(dir=e.ROOT)
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.src=self.root/"src"
        self.src.mkdir()
        self.f=self.src/"a.txt"
        self.f.write_bytes(b"SYNTHETIC ZUEL")
        self.dst=self.root/"out"
        self.out=self.dst/self.f.name
        self.p=e.rules()

    def detect(self,cat,text):
        clean,h=e.transform("SYNTHETIC\n"+text,"x",self.p)
        self.assertIn(cat,{x["category"] for x in h})
        self.assertEqual(h[0]["line"],2)
        self.assertNotIn(text,clean)
        self.assertFalse(e.transform(clean,"x",self.p)[1])

    def test_people(self):
        for s in "阚槿旭 李晨瑞 王飞林 管心怡 李奕铭 张子卿".split():
            self.detect("PERSON_NAME",s)
    def test_roman(self):
        for s in ["Kan Jin-Xu","CHENRUI LI","Wang Feilin","Guan Xinyi","Yiming Li","Ziqing Zhang"]:
            self.detect("PERSON_NAME",s)
    def test_width(self):
        self.detect("AFFILIATION","ＺｕＥＬ")
    def test_repo(self):
        self.detect("REPO_HANDLE","https://github.com/owner/a")
    def test_handles(self):
        self.detect("REPO_HANDLE","Drkindhermit0618")
    def test_windows(self):
        self.detect("LOCAL_PATH",r"C:\Users\Demo\desk")
    def test_unix(self):
        self.detect("LOCAL_PATH","/Users/demo/local")
    def test_email(self):
        self.detect("CONTACT","demo@example.invalid")
    def test_phone(self):
        self.detect("CONTACT","13800000000")
    def test_secret(self):
        self.detect("CONTACT","sk-SYNTHETIC")
    def test_grant(self):
        self.detect("GRANT_CONTEST","项目资助编号: ABC100")
        self.assertFalse(e.transform("GRANT_CONTEST","x",self.p)[1])
    def test_author(self):
        raw="\\author{A\n\\thanks{demo} B}"
        self.detect("LATEX_META",raw)
        self.assertEqual(e.transform(raw,"x",self.p)[0],r"\author{Anonymous Author(s)}")
    def test_ack(self):
        for s in ["\\begin{acknowledgements}\nPrivate\n\\end{acknowledgements}",
                  "\\acknowledgments{Private\nstuff}"]:
            self.detect("LATEX_META",s)
            self.assertNotIn("Private",e.transform(s,"x",self.p)[0])
    def test_pdf(self):
        self.detect("LATEX_META","pdftitle={By ZUEL}")
        self.detect("LATEX_META","pdfauthor={Example}")
    def test_csv(self):
        self.f.rename(self.src/"a.csv")
        self.assertEqual(e.scan(self.src,self.p)["ERROR"],1)
    def test_clean(self):
        self.f.write_bytes(b"SYNTHETIC")
        self.assertEqual(e.scan(self.src,self.p)["ERROR"],0)
    def test_custom(self):
        f=self.root/"rules.json"
        f.write_bytes(b'{"PERSON_NAME":["Example"]}')
        self.f.write_bytes(b"SYNTHETIC EXAMPLE")
        self.p=e.rules(f)
        self.pack()
        self.assertNotIn(b"EXAMPLE",self.out.read_bytes())
        self.check()
    def pack(self,force=False):
        e.bundle(self.src,self.dst,self.p,force)
    def check(self):
        e.verify(self.src,self.dst,self.p)
    def test_conflict(self):
        self.pack()
        with patch.object(sys,"argv",["cli","redact-bundle","--input-dir",str(self.src),"--output-dir",str(self.dst)]):
            self.assertEqual(blind_cli.main(),2)
    def test_force(self):
        self.pack()
        self.pack(True)
        self.check()
    def test_no_manifest(self):
        self.dst.mkdir()
        self.out.write_bytes(b"manual")
        self.assertRaises(OSError,self.pack,True)
    def test_modified_force(self):
        self.pack()
        self.out.write_bytes(b"manual")
        self.assertRaises(ValueError,self.pack,True)
        self.assertEqual(self.out.read_bytes(),b"manual")
    def test_manifest(self):
        self.pack()
        m=self.dst/e.MAN
        m.write_bytes(m.read_bytes().replace(b"1.0",b"2.0"))
        self.assertRaises(ValueError,self.check)
        self.assertRaises(ValueError,rollback.rollback,self.dst)
    def test_source(self):
        self.pack()
        self.f.write_bytes(b"SYNTHETIC new")
        self.assertRaises(ValueError,self.check)
    def test_output(self):
        self.pack()
        self.out.write_bytes(b"ZUEL")
        self.assertRaises(ValueError,self.check)
    def test_rescan(self):
        self.pack()
        with patch.object(e,"scan",return_value={"ERROR":1}) as scan:
            self.assertRaises(ValueError,self.check)
            scan.assert_called_once()
    def test_missing(self):
        self.pack()
        self.out.unlink()
        self.assertRaises(ValueError,self.check)
    def test_extra(self):
        self.pack()
        (self.dst/"extra").touch()
        self.assertRaises(ValueError,self.pack,True)
        self.assertRaises(ValueError,self.check)
    def test_path(self):
        self.assertRaises(ValueError,e.safe,self.src/".."/"a")
        self.assertRaises(ValueError,e.safe,e.ROOT.parent)
    def test_overlap(self):
        self.assertRaises(ValueError,e.bundle,self.src,self.src/"new",self.p)
    def test_link(self):
        link=self.src/"alias"
        try:
            link.symlink_to(self.f)
        except OSError as exc:
            if getattr(exc,"winerror",None)!=1314:
                raise
            print("WinError 1314: simulated is_symlink")
            with patch.object(Path,"is_symlink",lambda p:p==link):
                self.assertRaises(ValueError,e.safe,link)
        else:
            print("real symlink")
            self.assertRaises(ValueError,e.scan,self.src,self.p)
    def test_reparse(self):
        orig=Path.lstat
        fake=SimpleNamespace(st_mode=stat.S_IFDIR,st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
        with patch.object(Path,"lstat",lambda p:fake if p==self.src else orig(p)):
            self.assertRaisesRegex(ValueError,"reparse point",e.safe,self.f)
    def test_rollback(self):
        self.pack()
        self.out.write_bytes(b"user change")
        extra=self.dst/"custom.bin"
        extra.write_bytes(bytes(range(256)))
        def hashes():
            return [e.sha(f.read_bytes()) for f in (self.out,extra,self.f)]
        before=hashes()
        rollback.rollback(self.dst)
        self.assertEqual(before,hashes())
        print("manual binary source SHA256 before/after",before,hashes())
    def test_dry(self):
        self.pack()
        rollback.rollback(self.dst,True)
        self.check()
    def test_rename(self):
        self.f.rename(self.src/"ZUEL.txt")
        self.pack()
        self.assertNotIn(b"ZUEL",(self.dst/e.MAN).read_bytes())
        self.check()
    def test_socket_guard(self):
        # Invoke callback with a synthetic label, never emit a socket event.
        with patch.object(e,"events",[]) as simulated:
            self.assertRaises(RuntimeError,e.offline,"socket.SYNTHETIC",())
            self.assertEqual(simulated,["socket.SYNTHETIC"])

if __name__=="__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        print("socket.events",len(e.events),"API=0 CNY=0.00")
