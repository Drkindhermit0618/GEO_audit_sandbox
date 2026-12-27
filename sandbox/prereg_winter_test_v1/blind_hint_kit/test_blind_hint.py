"""合成样例；不调用网络或读取封存集。"""
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(KIT))
import hint_and_arb as h

sys.addaudithook(h.offline)
import contextlib
import csv
import io
import json
import runpy
import tempfile
import unittest

ROW = dict(blind_id="x", question="问", answer="答", page_evidence="来源：记者，2024年版",
           content_grade="A", citation_exists="1", visible_adoption="U", evidence_sentence="原句")


class Offline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=KIT)
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.a = self.dir / "A.csv"
        self.b = self.dir / "B.jsonl"
        self.out = self.dir / "arbitration_sheet.csv"
        self.args = ["diff-arb", str(self.a), str(self.b), "-o", str(self.out)]
        with self.a.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=ROW)
            writer.writeheader()
            writer.writerows([ROW, dict(ROW, blind_id="y")])
        self.y = dict(ROW, blind_id="y", evidence_sentence="另一句")

    def write(self, *rows):
        self.b.write_text("".join(json.dumps(r) + "\n" for r in rows), "utf8")

    def reject(self, *rows):
        self.write(*rows)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as ex:
            h.main(self.args)
        self.assertEqual(ex.exception.code, 2)
        self.assertFalse(self.out.exists())

    def test_hits(self):
        for key, words in {
            "notices": "商讯 供稿 广告 推广 不代表本网观点 免责声明",
            "bylines": "记者 编辑 审核 药师 医师 律师 来源",
            "dates": "2020-01-02 2023年03月 2024年版",
            "access": "登录墙 付费墙 登录后查看 付费阅读",
        }.items():
            self.assertEqual(h.hints("x", {"text": words + "文"*60})[key], words.split())

    def test_text(self):
        p = self.dir / "raw.txt"
        for i, (body, expected) in enumerate([(" ", ["空正文"]), ("字", ["过短"]), ("字"*50, [])]):
            p.write_text(body, "utf8")
            out = self.dir / str(i)
            h.main(["extract-hints", str(p), "-o", str(out)])
            self.assertEqual(json.loads(out.read_bytes())["access"], expected)

    def test_gate(self):
        self.write(dict(citation_id="p1", original_grade="A", score=99,
                        page_evidence="广告 A级 B级 C级 D级 建议选 可信度 grade tier score confidence recommend"))
        h.main(["extract-hints", str(self.b), "-o", str(self.out)])
        raw = self.out.read_text("utf8")
        self.assertNotRegex(raw, r"(?i)grade|tier|score|confidence|recommend|[ABCD]级|建议选|可信度")
        self.assertEqual(set(json.loads(raw)), {"blind_id", "notices", "bylines", "dates", "access"})
        self.assertEqual(json.loads(raw)["blind_id"], h.hashlib.sha256(b"blind:p1").hexdigest())
        with self.assertRaises(ValueError):
            h.hints("Ａ级", ROW)

    def test_missing(self):
        self.reject(ROW)

    def test_duplicate(self):
        self.reject(ROW, ROW, self.y)

    def test_blank(self):
        for key in ("blind_id", *h.VALUES):
            self.reject(dict(ROW, **{key: " "}), self.y)
        self.reject(dict(ROW, citation_exists=2), self.y)

    def test_manifest(self):
        p = self.dir / "private.json"
        p.write_text('{"x":"1","y":"2","z":"3"}', "utf8")
        self.args.extend(["--manifest", str(p)])
        self.reject(ROW, self.y)

    def test_arbitration(self):
        self.write(self.y, dict(ROW, content_grade="B", visible_adoption=0,
                                citation_exists=0, evidence_sentence="乙，证据\n次行"))
        h.main(self.args)
        self.assertTrue(self.out.read_bytes().startswith(b"\xef\xbb\xbf"))
        row, = h.rows(self.out)
        self.assertEqual(row["blind_id"], "x")
        self.assertEqual(row["differences"].split("|"), list(h.LABELS))
        self.assertEqual(row["B_evidence_sentence"], "乙，证据\n次行")
        self.assertEqual(row["A_evidence_sentence"], "原句")
        self.assertEqual(row["bylines"], "来源；记者")
        self.assertNotIn("decision", row)

    def test_agreement(self):
        self.write(self.y, ROW)
        h.main(self.args)
        self.assertEqual(list(h.rows(self.out)), [])

    def test_protected(self):
        suite = runpy.run_path(str(KIT.parent / "suite_health_kit/run_full_suite_check.py"))
        baseline = json.loads((KIT / "before.json").read_bytes())
        self.assertEqual(len(baseline), 620)
        self.assertEqual(baseline, suite["protected"]())

    def test_socket(self):
        self.assertEqual(h.events, [])


def tearDownModule():
    if h.events:
        raise AssertionError(h.events)
    print("socket events=0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
