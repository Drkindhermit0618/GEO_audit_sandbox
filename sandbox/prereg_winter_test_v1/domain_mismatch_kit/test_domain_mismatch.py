"""SYNTHETIC | Offline contract tests."""
import sys
sys.dont_write_bytecode=True
import domain_mismatch as d
import rollback
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import stat
import tempfile
import json
from pathlib import Path

MODE="SYNTHETIC"
ROW=dict(zip(d.FIELDS,["SYNTHETIC-1","豆包","https://Sub.A.test/p?token=X#t","A","D","1","0"]))
ROW["dataset_mode"]=MODE

def parse(*rows,mode=None):
    return d.parse(b"".join(d.encode(r).replace(b"\n",b"")+b"\n" for r in rows),".jsonl",mode)

class Data(unittest.TestCase):
    def bad(self,**kw):
        with self.assertRaises(ValueError):
            parse(ROW|kw)
    def test_blank(self): self.bad(citation_id=" ")
    def test_unique(self):
        with self.assertRaises(ValueError): parse(ROW,ROW)
    def test_platform(self): self.bad(platform="千问")
    def test_domain_grade(self): self.bad(domain_grade="U")
    def test_content_grade(self): self.bad(content_grade="AB")
    def test_exists(self): self.bad(citation_exists=True)
    def test_visible(self): self.bad(visible_adoption="2")
    def test_contradiction(self): self.bad(citation_exists=0,visible_adoption=1)
    def test_mode(self): self.bad(dataset_mode="real")
    def test_missing_mode(self):
        r=ROW.copy()
        del r["dataset_mode"]
        with self.assertRaises(ValueError): parse(r)
        self.assertEqual(parse(r,mode=MODE)[1],MODE)
    def test_csv(self):
        raw=(",".join(ROW)+"\n"+",".join(ROW.values())).encode()
        self.assertEqual(d.parse(raw,".csv"),parse(ROW))
    def test_url(self): self.assertEqual(parse(ROW)[0][0][1],"a.test")
    def test_cn(self): self.assertEqual(d.domain("NEWS.BANK.COM.CN:80?q#f"),"bank.com.cn")
    def test_invalid(self): self.bad(domain="a..test")
    def test_credentials(self): self.bad(domain="https://u:p@foo.test/")
    def test_private(self):
        for raw in d.bundle(b"SYNTHETIC",d.analyze(*parse(ROW))).values():
            self.assertNotIn(b"token=",raw)

class Stats(unittest.TestCase):
    rows=[("豆包","b.test",a,b,e,v) for a,b,e,v in [
        ("A","C","1","0"),("B","U","U","U"),("C","A","0","U"),("D","U","1","U")]]
    def setUp(self):
        self.s=d.analyze(self.rows,MODE)
        self.g=self.s["groups"]["全量"]
        self.m=self.g["metrics"]
    def test_matrix(self):
        self.assertEqual(self.g["matrix"]["A"],dict(A=0,B=0,C=1,D=0,U=0))
        self.assertEqual(sum(sum(x.values()) for x in self.g["matrix"].values()),4)
        self.assertEqual(len(self.s["groups"]),5)
    def test_wilson(self):
        for x,y in zip(d.wilson(5,10),(.236593090512564,.763406909487436)):
            self.assertAlmostEqual(x,y,14)
    def test_edges(self):
        self.assertEqual(d.wilson(0,0),[None,None])
        self.assertEqual(d.wilson(0,1)[0],0)
        self.assertEqual(d.wilson(1,1)[1],1)
    def bounds(self,key,vals):
        self.assertEqual([self.m[key][k]["rate"] for k in ("known","optimistic","pessimistic")],vals)
    def test_mismatch(self): self.bounds("mismatch",[1,.5,1])
    def test_high(self): self.bounds("high_low",[.5,.25,.5])
    def test_low(self): self.bounds("low_high",[.5,.25,.5])
    def test_ghost(self): self.bounds("ghost",[1/3,.25,.5])
    def test_formal(self): self.bounds("formal",[.5,.25,.75])
    def test_fisher(self): self.assertAlmostEqual(d.fisher(1,9,11,3),.0027594561852200836,15)
    def test_fisher_ties(self): self.assertEqual(d.fisher(0,3,3,0),d.Fraction(1,10))
    def test_holm(self): self.assertEqual(d.holm([.01,.05,.03,.04]),[.04,.09,.09,.09])
    def test_cap(self): self.assertEqual(d.holm([.8,.9]),[1,1])
    def test_pairs(self):
        self.assertEqual(len(self.s["tests"]),12)
        self.assertTrue(all(t["p"] is None for t in self.s["tests"]))
    def test_significance(self):
        rows=[(p,"a.test","A","D" if i else "A","1","0") for i,p in enumerate(d.PLAT)]*20
        tests=d.analyze(rows,MODE)["tests"]
        self.assertEqual(sum(t["significant"] for t in tests),3)
    def test_rank(self):
        rows=self.rows+[("豆包",x,"A","C","1","1") for x in ("z.test","a.test")]
        self.assertEqual([r["domain"] for r in d.analyze(rows,MODE)["domains"]],["a.test","z.test","b.test"])
    def test_tex(self):
        self.assertEqual(d.tex("%&_#$"),r"\%\&\_\#\$")
        t=d.render(self.s)[1].decode()
        self.assertIn("T/CAPT 026—2026，非本团队自创",t)
        self.assertIn(r"\toprule",t)
    def test_html(self):
        h=d.render(self.s)[2].decode()
        self.assertIn("default-src 'none'; style-src 'unsafe-inline'",h)
        self.assertIn("@media print",h)
        self.assertIn("SYNTHETIC",h)
        self.assertNotRegex(h.lower(),r"script|href=|src=|https?:|url\(")

class Files(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(dir=d.guard.ROOT)
        self.addCleanup(tmp.cleanup)
        self.p=Path(tmp.name)
        self.raw=json.dumps(ROW).encode()
        self.files=d.bundle(self.raw,d.analyze(*parse(ROW)))
        d.build(self.p,self.files)
        self.f=self.p/d.NAMES[0]
    def reject(self):
        with self.assertRaises((ValueError,OSError)):
            d.verify(self.p,self.raw,".jsonl",None)
    def test_overwrite(self):
        with self.assertRaises(ValueError): d.build(self.p,self.files)
        d.build(self.p,self.files,True)
        d.inspect(self.p)
    def test_missing(self):
        self.f.unlink()
        self.reject()
    def test_extra(self):
        (self.p/"mismatch_extra.txt").write_bytes(b"SYNTHETIC")
        self.reject()
        with self.assertRaises(ValueError): d.build(self.p,self.files,True)
    def test_tamper(self):
        self.f.write_bytes(b"SYNTHETIC")
        self.reject()
        with self.assertRaises(ValueError): d.build(self.p,self.files,True)
    def test_manifest(self):
        (self.p/d.MAN).write_bytes(b"{}")
        with self.assertRaises(ValueError): d.inventory(self.p)
        with self.assertRaises(ValueError): rollback.rollback(self.p)
        self.assertTrue(self.f.exists())
    def test_input_hash(self):
        self.raw+=b" "
        self.reject()
    def test_dry(self):
        rollback.rollback(self.p,True)
        d.inspect(self.p)
    def test_keep(self):
        extra=self.p/"user.bin"
        extra.write_bytes(b"SYNTHETIC\xff")
        self.f.write_bytes(b"SYNTHETIC")
        rollback.rollback(self.p)
        self.assertEqual(extra.read_bytes(),b"SYNTHETIC\xff")
        self.assertEqual(self.f.read_bytes(),b"SYNTHETIC")
    def test_traversal(self):
        with self.assertRaises(ValueError): d.guard.check(self.p/".."/"abc")
    def test_link(self):
        link=self.p/"alias"
        try:
            link.symlink_to(self.f)
        except OSError as e:
            if getattr(e,"winerror",None)!=1314: raise
            print("WinError 1314: simulated Path.is_symlink")
            with patch.object(Path,"is_symlink",lambda p:p==self.f):
                with self.assertRaises(ValueError): d.guard.check(self.f)
        else:
            print("real symlink tested")
            with self.assertRaises(ValueError): d.guard.check(link)
    def test_reparse(self):
        orig=Path.lstat
        for target,mode in [(self.p,stat.S_IFDIR),(self.f,stat.S_IFREG)]:
            def fake(p):
                if p==target:
                    return SimpleNamespace(st_mode=mode,st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
                return orig(p)
            with patch.object(Path,"lstat",fake):
                with self.assertRaisesRegex(ValueError,"reparse"): d.guard.check(self.f)

if __name__=="__main__":
    unittest.main(verbosity=2)
