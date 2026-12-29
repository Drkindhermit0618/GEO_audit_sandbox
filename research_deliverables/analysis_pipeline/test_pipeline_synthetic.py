"""In-memory batches and outputs; only the v3 schema is read from disk."""
import csv
import io
import json
import runpy
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import aggregate_and_analyze as a, fill_paper_tables as f
else:
    import aggregate_and_analyze as a
    import fill_paper_tables as f

DOMAINS = {"example.org": "A", "b.example.org": "B", "other.org": "待定"}
TEMPLATE = f.TEMPLATE.read_text(encoding="utf-8-sig")


def row(q="1", platform="doubao", rank=1, host="example.org", note="", **extra):
    return dict(date="2026-12-29", question_id=q, question_text="模拟"+q,
                domain="test", platform=platform, answer_snippet="模拟回答",
                citation_rank=str(rank) if rank else "", cited_title="标题" if rank else "",
                cited_url="https://"+host if rank else "", commercial_or_ad_hint="是",
                human_note=note if rank else "无引用;"+note, **extra)


def batch(rows):
    file = Mock()
    file.open.return_value = io.StringIO(f.csv_text([list(rows[0]), *[list(r.values()) for r in rows]]))
    return file


def table(files, i):
    return list(csv.reader(io.StringIO(files[f"table_{i}.csv"])))


class Pipeline(unittest.TestCase):
    def test_government_suffix(self):
        for host in ("gov.cn", "www.GoV.CN.", "a.b.gov.cn"):
            self.assertEqual(a.lookup("https://" + host, {"cn": "C"}), "A")
        for host in ("notgov.cn", "gov.cn.example.net"):
            self.assertEqual(a.lookup("https://" + host, {}), "U")

    def test_wrapper_redirect_rate(self):
        hosts = ["VT.QUARK.CN.:443/a", "page.sm.cn", "page.sm.cn.example.org",
                 "example.org/?next=vt.quark.cn"]
        rows = [row(rank=i, host=h) for i, h in enumerate(hosts, 1)]
        stats = a.analyze(rows + [rows[0], row(q="2", rank=0)],
                          {**DOMAINS, "sm.cn": "C"})["platforms"]
        self.assertEqual(stats["doubao"]["wrapper_redirect_rate"], 0.5)
        self.assertEqual(stats["doubao"]["shares"],
                         dict(A=0.5, B=0, C=0.25, D=0, U=0.25))
        self.assertIsNone(stats["deepseek"]["wrapper_redirect_rate"])

    def test_cli_in_memory(self):
        outputs = {}

        def fake_open(path, *args, **kwargs):
            if path == a.MAP:
                return io.StringIO("主域名,域名级等级\nexample.org,A\n")
            if path == f.TEMPLATE:
                return io.StringIO(TEMPLATE)
            raise AssertionError(path)

        def save(path, data, **kwargs):
            outputs[path.name] = data if isinstance(data, str) else data.decode("utf-8-sig")

        with patch.object(a.Path, "open", fake_open), patch.object(a.Path, "glob",
                return_value=[batch([row(note="wrong=是")])]), patch.object(
                a.Path, "write_text", save), patch.object(a.Path, "write_bytes", save), patch("builtins.print"):
            runpy.run_module(f.__name__, run_name="__main__")
        self.assertEqual(len(outputs), 9)
        self.assertEqual(json.loads(outputs["analysis.json"])["platforms"]["doubao"]["hint_share"], 1)
        self.assertEqual(table(outputs, 1)[1][2], "1 / 1")

    def test_incremental(self):
        folder = Mock()
        one = row(note="page_grade=C;commercial=是;adoption=反驳;wrong=否;traceable=是;original_hint=是;retained=否")
        two = row(rank=2, host="b.example.org", note="page_grade=B;commercial=否;original_hint=是;retained=是")
        blank = dict(row(), answer_snippet="", cited_url="", citation_rank="", cited_title="")
        folder.glob.return_value = [batch([blank, two, one, one, row("2", rank=0, note="wrong=是")])]
        result = a.analyze(a.scan(folder), DOMAINS)
        folder.glob.assert_called_once_with("daily_capture_batch*.csv")
        self.assertEqual(result, a.analyze([one, two, blank, one, row("2", rank=0, note="wrong=是")], DOMAINS))
        self.assertEqual((result["duplicates"], result["skipped"], result["filled"]), (1, 1, 3))
        s = result["platforms"]["doubao"]
        for key in ("wrong_rate", "retention_rate", "commercial_share", "pooled"):
            self.assertEqual(s[key], .5)
        self.assertEqual(s["trace_rate"], 1)
        self.assertEqual(s["matrix"]["A"]["C"], 1)
        files = f.render(result, TEMPLATE)
        self.assertEqual(table(files, 1)[1][1:4], ["1 / 1", "2 / 2", "0.00"])
        self.assertEqual(table(files, 2)[1][1:6], ["1", "1", "0", "1", "0"])
        self.assertIn("50.00（50.00–50.00）", files["paper_tables.md"])

    def test_empty(self):
        result = a.analyze([], DOMAINS)
        files = f.render(result, TEMPLATE)
        headers = [line.strip("|").split("|") for line in TEMPLATE.splitlines()
                   if line.startswith(("|平台|", "|模型与办法|", "|业务情景|"))]
        for i, header in enumerate(headers, 1):
            rows = table(files, i)
            self.assertEqual(rows[0], header)
            for r in rows[1:]:
                self.assertEqual(r[1:], [f.NA]*(len(header)-1))
        self.assertEqual(len(result["mcnemar"]), 6)

    def test_missing(self):
        result = a.analyze([row(), dict(row("2"), cited_title="")], DOMAINS)
        s = result["platforms"]["doubao"]
        self.assertEqual(s["pending_ab"], 1)
        for key in ("wrong_rate", "commercial_share", "trace_rate", "retention_rate", "mismatch"):
            self.assertIsNone(s[key])
        self.assertEqual(table(f.render(result, TEMPLATE), 2)[1][1:], [f.NA]*6)

    def test_bounds(self):
        s = a.analyze([row(page_grade="C"), row("2", host="other.org", page_grade="A"),
                       row("3", host="notexample.org", page_grade="D")], DOMAINS)["platforms"]["doubao"]
        self.assertEqual(s["shares"]["U"], 2/3)
        self.assertEqual(s["bounds"][0], (.5, 2))
        self.assertEqual(s["bounds"][1][0], 1)
        self.assertEqual(a.bounds([(0, 1, ["B", "D"])]), [(0, 1), (2/3, 1)])

    def test_paired(self):
        rows = [row(str(i), p, wrong=str(int(p == "doubao")))
                for i in range(6) for p in ("doubao", "deepseek")]
        result = a.analyze(rows+[row("7", wrong="0")], DOMAINS)
        self.assertEqual(result["mcnemar"]["doubao vs deepseek"],
                         dict(n=6, left_only=6, right_only=0, p=.03125))
        self.assertIsNone(a.paired({}, {})["p"])
        self.assertEqual(a.paired({"q": True}, {"q": True})["p"], 1)
        self.assertAlmostEqual(a.wilson(0, 10)[1], .2775328, places=6)
        self.assertIsNone(a.wilson(0, 0))

    def test_conflict(self):
        for other in [row(host="other.org"), row(rank=0), row(rank=2, wrong="0")]:
            with self.assertRaises(ValueError):
                a.analyze([row(wrong="1"), other], DOMAINS)

    def test_equal_question_weight(self):
        s = a.analyze([row(page_grade="B", adoption="无法判断"),
                       row("2", page_grade="A"), row("2", rank=2, page_grade="A")], DOMAINS)["platforms"]["doubao"]
        self.assertEqual(s["mismatch"], [.5, 0, 1])
        self.assertEqual(s["pooled"], 1/3)
        self.assertEqual(s["adoption"], [0, 0, 1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
