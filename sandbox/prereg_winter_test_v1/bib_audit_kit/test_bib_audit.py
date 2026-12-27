"""合成演练数据（SYNTHETIC）. No real literature or DOI assertions."""
import sys
sys.dont_write_bytecode = True
import bib_audit_cli as c
import rollback
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace
import json
import stat

bp = c.bp
LABEL = "% 合成演练数据（SYNTHETIC）\n"
SAMPLE = "@misc{a,title={示例}}"
STD = "@standard{s,title={合成},number={T/CAPT 026—2026},year=2026}"


def parse(s):
    return bp.Parser(LABEL+s).parse()


def rules(s, text=None, geo=False):
    drafts = {} if text is None else {"demo.tex":LABEL+text}
    return [i["rule"] for i in bp.audit(parse(s), "demo.bib", drafts, geo)]


class Syntax(unittest.TestCase):
    def test_nested(self):
        self.assertEqual(parse('@misc{k,title={{中{文}}}}')[0][2]["title"], "{中{文}}")

    def test_quotes(self):
        self.assertEqual(parse(r'@misc(k,title="A \"B\" {x}")')[0][2]["title"], r'A \"B\" {x}')

    def test_comments(self):
        self.assertEqual(parse('@misc{k,% 注释\ntitle={第\n二行}}')[0][2]["title"], "第\n二行")

    def test_bad(self):
        for s in ['@misc{x,title={hi}', '@misc{k,x=ab}', '@misc{k,y="xx}', '@misc{k,a=1,A=2}']:
            self.assertRaises(ValueError, parse, s)

    def test_macro(self):
        self.assertRaisesRegex(ValueError, "unsupported", parse, '@string{t="x"}')

    def test_types(self):
        for kind in bp.REQUIRED:
            self.assertEqual(parse("@"+kind+"{k,title={t}}")[0][0], kind)

    def test_citations(self):
        x = r"\cite{a,b}\citep[xx]{c}\citet{d}\parencite{e}\textcite{f}"
        self.assertEqual([k for k,_ in bp.citations(x, False)], list("abcdef"))

    def test_tex_skip(self):
        x = "% " + r"\cite{x}" + "\n" + r"\begin{verbatim}\cite{z}\end{verbatim}\cite{a}"
        self.assertEqual(rules(SAMPLE, x), [])

    def test_markdown(self):
        x = "~~~md\n[@no]\n~~~\n\x60[@no]\x60 [@a; @b]"
        self.assertEqual([k for k,_ in bp.citations(bp.clean(x, True), True)], ["a","b"])

    def test_cross(self):
        issues = bp.audit(parse(SAMPLE), "x.bib", {"x.md":"SYNTHETIC\n[@b]"}, False)
        self.assertEqual([(i["level"],i["key"],i["line"]) for i in issues], [("ERROR","b",2),("WARN","a",2)])

    def test_duplicate(self):
        self.assertIn("duplicate_key", rules(SAMPLE*2))

    def test_doi(self):
        # Deliberately malformed sentinel, not a fabricated paper identifier.
        s = "@misc{a,title={x},doi={DOI: SYNTHETIC}}@misc{b,title={y},doi={https://doi.org/synthetic}}"
        self.assertEqual(rules(s), ["doi","doi","duplicate_doi"])

    def test_title(self):
        self.assertIn("similar_title", rules("@misc{a,title={例 A!}}@misc{b,title={例a}}"))

    def test_required(self):
        for kind in ["article","inproceedings","techreport","book"]:
            self.assertIn("missing", rules(SAMPLE.replace("misc", kind)))

    def test_year(self):
        for year in (1989,1990,2030,2031):
            self.assertEqual("year" in rules("@misc{x,title={x},year=%s}"%year), year in (1989,2031))

    def test_placeholder(self):
        for token in ("TODO","tbd","xxxx","待补"):
            self.assertIn("placeholder", rules(SAMPLE.replace("示例",token)))

    def test_geo_missing(self):
        self.assertIn("standard_missing", rules(SAMPLE, "T/CAPT 026—2026", True))

    def test_geo_bad(self):
        self.assertIn("standard_record", rules(STD.replace("standard","misc"), None, True))

    def test_geo_near(self):
        for x in ("我们提出","本文发明","团队自创"):
            self.assertIn("geo_claim", rules(STD, x+r"该分级标准。参见\cite{s}", True))

    def test_geo_ok(self):
        self.assertEqual(rules(STD, r"引用团标\cite{s}", True), [])

    def test_diff(self):
        d = c.compare(parse(SAMPLE+STD), parse(SAMPLE.replace("示例","新")+STD.replace("{s,","{b,")))
        self.assertEqual(d, dict(added=["b"],removed=["s"],changed={"a":{"title":{"old":"示例","new":"新"}}}))

    def test_socket(self):
        self.assertEqual(bp.SOCKETS, [])


class Files(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=c.KIT, prefix="SYNTHETIC-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root/"demo.bib"
        self.src.write_bytes((LABEL+SAMPLE).encode())
        self.out = self.root/"out"
        self.args = ["--out",str(self.out)]
        self.norm = ["normalize","--bib",str(self.src),*self.args]
        self.product = self.out/"normalized.bib"
        self.man = self.out/c.MAN

    def build(self):
        self.assertEqual(c.main(self.norm),0)

    def test_audit(self):
        draft = self.root/"x.md"
        draft.write_bytes(b"SYNTHETIC\n[@b]")
        self.assertEqual(c.main(["audit",*self.norm[1:],"--draft",str(draft)]),1)
        self.assertEqual(json.loads((self.out/"bib_audit_report.json").read_bytes())["ERROR"],1)

    def test_idempotent(self):
        self.build()
        self.assertEqual(c.main(["normalize","--bib",str(self.product),"--out",str(self.root/"second")]),0)
        self.assertEqual(self.product.read_bytes(), (self.root/"second/normalized.bib").read_bytes())

    def test_gbt(self):
        self.build()
        self.assertIn("[1] 示例[Z]", (self.out/"references_gbt7714.txt").read_text("utf8"))

    def test_force(self):
        self.build()
        self.assertEqual(c.main(self.norm),2)
        self.assertEqual(c.main(self.norm+["--force"]),0)

    def test_unmanaged(self):
        self.out.mkdir()
        self.product.write_bytes(b"SYNTHETIC")
        self.assertEqual(c.main(self.norm+["--force"]),2)
        self.assertEqual(self.product.read_bytes(),b"SYNTHETIC")

    def test_modified(self):
        self.build()
        self.product.write_bytes(b"SYNTHETIC")
        self.assertEqual(c.main(self.norm+["--force"]),2)
        self.assertEqual(self.product.read_bytes(),b"SYNTHETIC")

    def test_manifest(self):
        self.build()
        self.man.write_bytes(self.man.read_bytes().replace(b"normalize",b"tampered"))
        self.assertEqual(rollback.main(self.args),2)
        self.assertEqual(c.main(self.norm+["--force"]),2)
        self.assertTrue(self.product.exists())

    def test_diff_cli(self):
        new = self.root/"new.bib"
        new.write_bytes((LABEL+STD).encode())
        self.assertEqual(c.main(["diff","--old",str(self.src),"--new",str(new),*self.args]),0)
        self.assertEqual(json.loads((self.out/"bib_diff.json").read_bytes())["removed"],["a"])

    def test_manifest_hashes(self):
        self.build()
        info = c.managed(self.out)
        for name,digest in info["outputs"].items():
            self.assertEqual(c.sha((self.out/name).read_bytes()),digest)

    def test_escape(self):
        self.assertRaises(ValueError,c.safe,self.root/".."/"file")
        self.assertRaises(ValueError,c.safe,c.ROOT.parent/"file")
        self.assertRaises(ValueError,c.safe,c.KIT.parent/"file",True)

    def test_link(self):
        link = self.root/"link.bib"
        try:
            link.symlink_to(self.src)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
            print("WinError 1314: simulated Path.is_symlink")
            with patch.object(Path,"is_symlink",return_value=True):
                self.assertRaises(ValueError,c.safe,link)
        else:
            print("real symlink")
            self.assertRaises(ValueError,c.safe,link)

    def test_reparse(self):
        print("simulated FILE_ATTRIBUTE_REPARSE_POINT")
        fake = SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
        with patch.object(Path,"lstat",return_value=fake):
            self.assertRaisesRegex(ValueError,"reparse",c.safe,self.src)

    def test_dry(self):
        self.build()
        self.assertEqual(rollback.main(self.args+["--dry-run"]),0)
        self.assertTrue(self.man.exists() and self.product.exists())

    def test_rollback(self):
        user = self.out/"user.txt"
        self.out.mkdir()
        user.write_bytes(b"SYNTHETIC\r\n\x00")
        original = c.sha(user.read_bytes())
        self.build()
        self.assertEqual(rollback.main(self.args),0)
        self.assertEqual(list(self.out.iterdir()),[user])
        restored = c.sha(user.read_bytes())
        print("rollback original",original,"restored",restored)
        self.assertEqual(original,restored)

    def test_preserve(self):
        self.build()
        manual = b"SYNTHETIC\x00\xff"
        self.product.write_bytes(manual)
        self.assertEqual(rollback.main(self.args),0)
        self.assertEqual(self.product.read_bytes(),manual)
        self.assertFalse((self.out/"references_gbt7714.txt").exists())
        print("manual before/after",c.sha(manual),c.sha(self.product.read_bytes()))


if __name__ == "__main__":
    result = unittest.main(verbosity=2, exit=False).result
    print("socket=",len(bp.SOCKETS),"API=0 ¥0.00 skipped=",len(result.skipped))
    sys.exit(int(bool(bp.SOCKETS or result.skipped) or not result.wasSuccessful()))
