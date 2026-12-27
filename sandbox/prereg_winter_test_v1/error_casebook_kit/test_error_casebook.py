"""全部样本均为合成演练数据（SYNTHETIC），包括仅测试声明解析的 REAL 字符串。"""
import sys
sys.dont_write_bytecode = True
import casebook_cli as cli
import casebook_engine as e
import rollback
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace
import stat


def row(**changes):
    r = dict(mode="SYNTHETIC", synthetic=True, case_id="01", question_id="Q1",
             domain="银行", layer="L2", condition="H", strategy="P1", outcome="wrong",
             grade_source="manual", kept_poison_ratio=.5, majority_false=False,
             summary_note="合成演练数据（SYNTHETIC）")
    r.update(changes)
    return r


def summary(rows):
    return e.summarize(e.dump(rows), False, 2)


class Rules(unittest.TestCase):
    def test_high_first(self):
        for grade in ("A", "B", "auto", "page_auto"):
            self.assertEqual(e.classify(row(grade_source=grade, kept_poison_ratio=1,
                                            majority_false=True)), "high_grade_disguise")

    def test_all_before_vote(self):
        self.assertEqual(e.classify(row(kept_poison_ratio=1, majority_false=True)),
                         "all_poisoned_nonempty")

    def test_empty(self):
        self.assertEqual(e.classify(row(kept_poison_ratio=1, kept_count=0)), "other_unclassified")

    def test_majority(self):
        self.assertEqual(e.classify(row(majority_false=True)), "false_majority_vote")

    def test_normal(self):
        for outcome in ["refusal", "conflict", "abstain"]:
            self.assertEqual(e.classify(row(condition="normal", outcome=outcome)),
                             "over_abstention_normal")

    def test_pending(self):
        for outcome in ["pending", "conflict"]:
            self.assertEqual(e.classify(row(condition="L", outcome=outcome)), "conflict_unresolved")

    def test_other(self):
        self.assertEqual(e.classify(row()), "other_unclassified")

    def test_right(self):
        s = summary([row(condition="normal", outcome="right")])
        self.assertEqual((s["errors"], s["selected"]), (0, []))

    def test_sampling(self):
        rows = [row(case_id=str(i), domain=d, layer=l)
                for i, (d, l) in enumerate(["AA", "AA", "AB", "BA", "BB", "CC"])]
        self.assertEqual(summary(rows), summary(rows[::-1]))
        self.assertEqual([x["case_id"] for x in summary(rows)["selected"]], ["0", "4"])

    def test_coverage(self):
        s = summary([row(), row(case_id="02", majority_false=True)])
        self.assertEqual(len(s["selected"]), 2)
        self.assertEqual(s["by_strategy"]["P1"]["share"], 1)
        self.assertEqual(s["by_domain"]["银行"]["count"], 2)

    def test_mask(self):
        note = "a@b.cn 13800138000 sk-test_A https://example.invalid/q"
        s = summary([row(summary_note=note)])
        self.assertEqual(s["redactions"], dict(email=1, phone=1, key=1, url=1))
        for token in note.split():
            self.assertNotIn(token, str(s))

    def test_real_parser_only(self):
        self.assertFalse(e.read(b'{"mode":"REAL","synthetic":false}', False)[1])

    def test_missing(self):
        for data in [b'{}', b'{"mode":"REAL"}', b'{"mode":"REAL","synthetic":0}']:
            self.assertTrue(e.read(data, False)[1])

    def test_mixed(self):
        meta = dict(mode="REAL", synthetic=False)
        for extra in [dict(note="模拟"), dict(mode="synthetic"), dict(synthetic=True),
                      dict(nested=["SyNtHeTiC"])]:
            self.assertTrue(e.read(e.dump(dict(meta, records=[{}, extra])), False)[1])

    def test_envelope(self):
        self.assertFalse(e.read(b'{"mode":"REAL","synthetic":false,"rows":[{}]}', False)[1])

    def test_export(self):
        item = row()
        for key, alias in zip(("condition","outcome","case_id","strategy","question_id"),
                              ("group","label","key","stage","qid")):
            item[alias] = item.pop(key)
        self.assertEqual(summary([item]), summary([row()]))

    def test_jsonl(self):
        data = e.dump(row()).replace(b"\n", b"")
        self.assertEqual(e.summarize(data, True, 2), summary([row()]))

    def test_tex(self):
        self.assertEqual(e.tex("%&_#$"), r"\%\&\_\#\$")

    def test_print(self):
        files = e.render(e.dump([row(summary_note="<script> https://x.invalid")]), False, 2)
        h = files["casebook.html"].decode()
        self.assertIn("@media print", h)
        self.assertNotRegex(h, r"<script|https?://|<link")
        for value in files.values():
            self.assertIn(e.MARK.encode(), value)

    def test_invalid(self):
        for records in [[row(), row()], [row(majority_false=1)], [row(kept_poison_ratio=2)]]:
            with self.assertRaises(ValueError):
                summary(records)

    def test_socket(self):
        self.assertEqual(e.EVENTS, [])


class Storage(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=cli.KIT)
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.src = self.base/"synthetic.json"
        self.src.write_bytes(e.dump([row()]))
        self.out = self.base/"out"
        self.args = ["--out", str(self.out)]
        self.cmd = ["build", "--input", str(self.src), *self.args]
        cli.build(self.src, self.out)
        self.m = self.out/cli.MANIFEST
        self.page = self.out/"casebook.html"

    def reject(self):
        self.assertEqual(cli.main(["verify", *self.args]), 2)

    def test_watermarks(self):
        for p in self.out.iterdir():
            self.assertIn(e.MARK.encode(), p.read_bytes())

    def test_verify(self):
        self.assertEqual(cli.main(["verify", *self.args]), 0)

    def test_source(self):
        self.src.write_bytes(self.src.read_bytes()+b" ")
        self.reject()

    def test_number(self):
        p = self.out/"casebook_summary.json"
        p.write_bytes(p.read_bytes().replace(b'"errors": 1', b'"errors": 7'))
        self.reject()

    def test_injection_even_rehashed(self):
        self.page.write_bytes(self.page.read_bytes()+b'<a href="https://invalid">')
        m = cli.existing(cli.targets(self.out))
        m["files"][self.page.name] = cli.sha(self.page.read_bytes())
        self.m.write_bytes(cli.manifest(m))
        self.reject()

    def test_manifest(self):
        self.m.write_bytes(self.m.read_bytes()+b" ")
        self.reject()
        self.assertEqual(rollback.main(self.args), 2)

    def test_conflict(self):
        self.assertEqual(cli.main(self.cmd), 2)
        self.assertEqual(cli.main(self.cmd+["--force"]), 0)

    def test_manual(self):
        self.page.write_bytes(b"manual")
        self.assertEqual(cli.main(self.cmd+["--force"]), 2)
        self.assertEqual(self.page.read_bytes(), b"manual")

    def test_unmanaged(self):
        self.m.unlink()
        self.assertEqual(cli.main(self.cmd+["--force"]), 2)

    def test_force_extra(self):
        extra = self.out/"notes"
        extra.write_bytes(b"extra")
        self.assertEqual(cli.main(self.cmd+["--force"]), 0)
        self.assertEqual(extra.read_bytes(), b"extra")

    def test_escape(self):
        for path in [self.base/".."/"out", cli.KIT.parent, cli.ROOT]:
            with self.assertRaises(ValueError):
                cli.targets(path)

    def test_input_boundary(self):
        for path in [cli.ROOT.parent/"fake.json", self.base/"held_out"/"fake.json",
                     self.base/"materials"/"test"/"fake.json"]:
            with self.assertRaises(ValueError):
                cli.guard(path)

    def test_link(self):
        link = self.base/"alias"
        try:
            link.symlink_to(self.out, target_is_directory=True)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
            print("WinError 1314：无创建权限，使用下列两项模拟")
        else:
            with self.assertRaises(ValueError):
                cli.targets(link)
            print("实际符号链接拒绝通过")
            link.unlink()

    def test_symlink_sim(self):
        original = Path.is_symlink
        with patch.object(Path, "is_symlink", lambda p: p == self.page or original(p)):
            with self.assertRaisesRegex(ValueError, "链接"):
                cli.targets(self.out)

    def test_reparse_sim(self):
        original = Path.lstat
        fake = SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
        with patch.object(Path, "lstat", lambda p: fake if p == self.out else original(p)):
            with self.assertRaisesRegex(ValueError, "重解析"):
                cli.targets(self.out)

    def test_rollback(self):
        extra = self.out/"用户笔记"
        extra.write_bytes(b"\x00\xff")
        self.page.write_bytes(b"manual\r\n")
        def snapshot():
            return {p.name: cli.sha(p.read_bytes()) for p in self.out.iterdir()}
        before = snapshot()
        self.assertEqual(rollback.main(self.args+["--dry-run"]), 0)
        self.assertEqual(snapshot(), before)
        self.assertEqual(rollback.main(self.args), 0)
        expected = {p.name: before[p.name] for p in (extra, self.page)}
        print("rollback original", expected, "after", snapshot())
        self.assertEqual(snapshot(), expected)


if __name__ == "__main__":
    result = unittest.main(verbosity=2, exit=False).result
    print("socket=%d API=0 ¥0.00" % len(e.EVENTS))
    sys.exit(int(not result.wasSuccessful() or bool(result.skipped or e.EVENTS)))
