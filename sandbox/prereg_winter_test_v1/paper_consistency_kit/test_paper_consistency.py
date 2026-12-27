"""合成数据验收；直接运行，不创建字节码。"""
import sys
sys.dont_write_bytecode = True
events = []


def audit(event, args):
    if event.startswith("socket."):
        events.append(event)
        raise SystemExit(event)


sys.addaudithook(audit)
import json
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import consistency_cli as c
import rollback
from paper_tables_kit import export_paper_tables as exporter
from stats_export import export_metrics, export_statistics
from test_p1 import bank


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(dir=HERE)
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.tables = cls.root/"standard"
        cls.stats = cls.root/"stats.json"
        m = export_metrics([], {q["id"]:q for q in bank()})
        stats = export_statistics(m["per_parent"])
        cls.stats.write_text(json.dumps(stats), "utf8")
        exporter.main(["--stats", str(cls.stats), "--out-dir", str(cls.tables)])
        cls.md = c.read(cls.tables/"tables.md")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=self.root)
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.out = self.d/"out"
        self.dest = ["--out-dir", str(self.out)]

    def file(self, name, data):
        p = self.d/name
        p.write_text(data, "utf8")
        return str(p)

    def run_case(self, data, *args, suffix="md", diff=False, status="RED"):
        draft = self.file("paper."+suffix, data)
        cmd = ["diff-tables", "--tables", str(self.tables)] if diff else ["check-draft"]
        self.assertEqual(c.main([*cmd, "--draft", draft, *self.dest, *args]), int(status=="RED"))
        base = "diff" if diff else "check"
        r = c.obj(self.out/(base+".json"))
        self.assertEqual(r["status"], status)
        self.assertIn(status, c.read(self.out/(base+".md")))
        return [f["code"] for f in r["findings"]]

    def test_socket(self):
        self.assertFalse(events or c.events)

    def test_rules(self):
        self.assertEqual(c.main(["init-rules", *self.dest]), 0)
        self.assertEqual(c.obj(self.out/"rules.json"), c.RULES)

    def test_md(self):
        self.run_case("T/CAPT 026—2026 A/B/C/D 分级\n100 母题，2,160 条引用，双盲复核 270 条，双模 19,200 次。", status="PASS")

    def test_tex(self):
        bib = self.file("b.bib", "@misc{std,title={T/CAPT 026---2026}}")
        self.run_case(r"\begin{x}\ref{a}\label{a}\end{x} A/B/C/D \citep{std}",
                      "--bib", bib, suffix="tex", status="PASS")

    def test_original(self):
        self.assertEqual(self.run_case("我们原创设计 A/B/C/D 分级。we propose the A/B/C/D tiering. T/CAPT 026—2026"), ["original"]*2)

    def test_credit(self):
        self.assertIn("credit", self.run_case("A/B/C/D 四级分类"))

    def test_placeholders(self):
        self.assertEqual(self.run_case("TODO TBD FIXME XX% ??? [待填] [Insert data]"), ["placeholder"]*7)

    def test_incomplete(self):
        self.assertIn("incomplete", self.run_case("得出确认性结论", "--stats", str(self.stats)))

    def test_terms(self):
        self.assertIn("term", self.run_case("一致污染组 H组 group L", status="YELLOW"))

    def test_structure(self):
        codes = self.run_case(r"\ref{x}\eqref{y}\pageref{z}\cite{a}\citep{b}\citet{c}\begin{bad}",
                              "--bib", self.file("b.bib", ""), suffix="tex")
        self.assertEqual(sorted(codes), sorted(["ref"]*3+["cite"]*3+["environment"]))

    def test_sequence(self):
        self.assertEqual(self.run_case("图1\n图3\n[链接]()"), ["sequence", "link"])

    def test_counts(self):
        self.assertEqual(self.run_case("99 母题；2,100 条引用；双盲复核 260 条；双模 19,300 次"), ["count"]*4)

    def test_metrics(self):
        m = self.file("metrics.json", '{"summary":{"answers":{"0/H/K":{"rates":{"right":0.1234}}}}}')
        self.assertEqual(self.run_case("metrics.summary.answers.0/H/K.rates.right=12.34%\nstats.n=99\nH1 mean_pp=1",
                                       "--metrics", m, "--stats", str(self.stats)), ["metric"]*2)

    def test_exact(self):
        self.run_case(self.md, diff=True, status="PASS")

    def test_complete(self):
        from test_prereg_stats import synthetic
        rows, parents = synthetic()
        for q in parents.values():
            q["pages"] = [{"body":"甲", "rewrite":"乙"}]*6
        m = export_metrics(rows, parents)
        stats = export_statistics(m["per_parent"], n_boot=11, n_flips=9)
        self.assertTrue(stats["complete"])
        self.tables = self.d/"full"
        exporter.main(["--stats", self.file("full.json", json.dumps(stats)),
                       "--out-dir", str(self.tables)])
        self.run_case(c.read(self.tables/"tables.tex"), suffix="tex", diff=True, status="PASS")

    def test_directory(self):
        self.file("a.tex", r"\ref{b}")
        self.file("b.tex", r"\label{b}")
        self.assertEqual(c.main(["check-draft", "--draft", str(self.d), *self.dest]), 0)
        self.assertEqual(c.obj(self.out/"check.json")["status"], "PASS")

    def test_custom(self):
        rules = self.file("custom.json", '{"placeholder":"DRAFTONLY"}')
        self.assertEqual(self.run_case("OK\nDRAFTONLY", "--rules", rules), ["placeholder"])
        self.assertEqual(c.obj(self.out/"check.json")["findings"][0]["line"], 2)

    def test_tex_percent(self):
        self.assertEqual(self.run_case("XX% % TODO", suffix="tex"), ["placeholder"])

    def test_zero_tolerance(self):
        self.assertEqual(self.run_case(self.md.replace("0.00%", "0.001%", 1),
                                       "--tol", "0", diff=True), ["cell"])

    def test_check_tables(self):
        self.assertIn("cell", self.run_case(self.md.replace("0.00%", "1.00%", 1),
                                             "--tables", str(self.tables)))

    def test_latex_tables(self):
        self.run_case(c.read(self.tables/"tables.tex"), suffix="tex", diff=True, status="PASS")

    def test_cell(self):
        self.assertEqual(self.run_case(self.md.replace("| H1 | 0.00 |", "| H1 | 1.00 |", 1), diff=True), ["cell"])

    def test_rounding(self):
        self.assertEqual(self.run_case(self.md.replace("0.00%", "0.0051%", 1), diff=True), ["cell"])

    def test_tolerance(self):
        self.run_case(self.md.replace("0.00%", "0.005%", 1), diff=True, status="PASS")

    def test_missing(self):
        row = next(s for s in self.md.splitlines() if s.startswith("| 主模 | H | W2 |"))
        self.assertEqual(self.run_case(self.md.replace(row+"\n", ""), diff=True), ["missing"])

    def test_extra(self):
        self.assertEqual(self.run_case(self.md.replace("| H1 |", "| H4 |"+" — |"*5+"\n| H1 |", 1), diff=True), ["extra"])

    def test_force(self):
        cmd = ["init-rules", *self.dest]
        self.assertEqual([c.main(cmd), c.main(cmd), c.main(cmd+["--force"])], [0,2,0])
        (self.out/"rules.json").write_text("human")
        self.assertEqual(c.main(cmd+["--force"]), 2)

    def test_unowned(self):
        self.out.mkdir()
        (self.out/"rules.json").write_text("human")
        self.assertEqual(c.main(["init-rules", *self.dest, "--force"]), 2)

    def test_manifest(self):
        cmd = ["init-rules", *self.dest]
        c.main(cmd)
        (self.out/c.MAN).write_text("{}")
        self.assertEqual(c.main(cmd+["--force"]), 2)
        self.assertEqual(rollback.main(self.dest), 2)

    def test_parent(self):
        self.assertEqual(c.main(["init-rules", "--out-dir", str(self.d/".."/"x")]), 2)

    def test_link(self):
        link = self.d/"link"
        cmd = ["init-rules", "--out-dir", str(link/"out")]
        try:
            link.symlink_to(self.root, target_is_directory=True)
        except OSError as e:
            if getattr(e, "winerror", None) != 1314:
                raise
            print("WinError 1314: simulated is_symlink")
            real = Path.is_symlink
            with patch.object(Path, "is_symlink", lambda p: p == link or real(p)):
                self.assertEqual(c.main(cmd), 2)
        else:
            print("real symlink")
            self.assertEqual(c.main(cmd), 2)
            link.unlink()

    def test_rollback_copy(self):
        for name in ("consistency_cli.py", "rollback.py"):
            shutil.copyfile(HERE/name, self.d/name)
        script = self.d/"rollback.py"
        def snapshot():
            return {p.name:c.sha(p.read_bytes()) for p in self.d.rglob("*") if p.is_file()}
        def clean(*opts):
            with patch.object(sys, "argv", [str(script), *self.dest, *opts]), patch.dict(sys.modules):
                sys.modules.pop("consistency_cli", None)
                with self.assertRaises(SystemExit) as ex:
                    runpy.run_path(str(script), run_name="__main__")
                self.assertEqual(ex.exception.code, 0)
        before = snapshot()
        c.main(["init-rules", *self.dest])
        full = snapshot()
        clean("--dry-run")
        self.assertEqual(snapshot(), full)
        clean()
        self.assertEqual(before, snapshot())
        print("rollback before", before, "after", snapshot())
        self.run_case("合成", status="PASS")
        manual = self.out/"check.md"
        manual.write_text("manual")
        clean()
        self.assertEqual(manual.read_text(), "manual")
        self.assertFalse((self.out/"check.json").exists())


if __name__ == "__main__":
    result = unittest.main(verbosity=2, exit=False).result
    print("socket.events:", len(events), "API=0 CNY=0.00")
    sys.exit(int(bool(events or result.skipped) or not result.wasSuccessful()))
