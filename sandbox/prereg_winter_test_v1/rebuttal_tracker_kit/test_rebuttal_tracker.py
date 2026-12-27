import storage
import contextlib
import csv
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import rebuttal_cli as cli
import rollback

HERE = Path(__file__).absolute().parent
ROW = dict(reviewer="R1", item_no=1, severity="MAJOR", category="boundary", comment="请说明边界")
LINK = []


class Tracker(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.src = self.base / "reviews.json"
        self.work = self.base / "work"
        self.ledger = self.work / "ledger.json"
        self.out = self.base / "out"
        self.proof = self.base / "a_b.txt"
        self.proof.write_bytes(b"proof")
        self.init([ROW])

    def call(self, code, *args, fn=cli.main):
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream), contextlib.redirect_stdout(stream):
            rc = fn(list(map(str, args)))
        self.assertEqual(rc, code, stream.getvalue())
        return stream.getvalue()

    def init(self, rows, code=0):
        self.src.write_text(json.dumps(rows), "utf8")
        self.call(code, "init-review", "--input", self.src, "--out-dir", self.work, "--force")

    def change(self, status, *args, code=0):
        self.call(code, "update", "--ledger", self.ledger, "--id", "R1-01",
                  "--status", status, "--evidence-root", self.base, *args)

    def resolve(self):
        self.change("RESOLVED", "--response", "已补充", "--evidence", self.proof.name)

    def audit(self, code=1):
        output = self.call(code, "audit", "--ledger", self.ledger, "--out-dir", self.out,
                           "--evidence-root", self.base)
        self.assertEqual(json.loads((self.out / "audit.json").read_bytes())["ok"], not code)
        self.assertIn(output.strip(), (self.out / "audit.md").read_text("utf8"))
        return output

    def export(self, *args, code=0):
        self.call(code, "export", "--ledger", self.ledger, "--out-dir", self.out, *args)

    def row(self):
        return json.loads(self.ledger.read_bytes())["items"][0]

    def test_json(self):
        self.assertEqual((self.row()["id"], self.row()["status"]), ("R1-01", "OPEN"))

    def test_csv(self):
        path = self.src.with_suffix(".csv")
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=cli.FIELDS)
            w.writeheader()
            w.writerow(dict(ROW, item_no="03"))
        self.call(0, "init-review", "--input", path, "--out-dir", self.work, "--force")
        self.assertEqual(self.row()["id"], "R1-03")

    def test_duplicate(self):
        self.init([ROW, dict(ROW, item_no="01")], 2)

    def test_empty(self):
        self.init([dict(ROW, comment="  ")], 2)

    def test_enum(self):
        self.init([dict(ROW, severity="BIG")], 2)
        self.init([dict(ROW, category="unknown")], 2)

    def test_progress(self):
        self.change("IN_PROGRESS", "--owner", "甲")
        self.change("RESOLVED", "--response", "已修订", "--manuscript-ref", "§2")
        self.assertEqual(self.row()["owner"], "甲")
        self.assertIn("RESOLVED", (self.work / "summary.md").read_text("utf8"))
        self.change("OPEN")
        self.assertEqual(self.row()["status"], "OPEN")

    def test_bind(self):
        self.resolve()
        self.assertEqual(self.row()["evidence"], [dict(path="a_b.txt", sha256=storage.sha(b"proof"))])

    def test_missing_response(self):
        self.change("RESOLVED", "--manuscript-ref", "2", code=2)

    def test_placeholder(self):
        for tag in ("todo", "TBD", "[待补]", "[TODO]"):
            self.change("RESOLVED", "--response", tag, "--manuscript-ref", "2", code=2)

    def test_no_anchor(self):
        self.change("RESOLVED", "--response", "已改", code=2)

    def test_deferred(self):
        self.change("DEFERRED", code=2)
        self.change("DEFERRED", "--rationale", "超出抽样范围", "--response", "已说明限制")
        self.audit(0)

    def test_open(self):
        self.assertIn("R1-01：重大意见", self.audit())

    def test_blank_minor(self):
        self.init([dict(ROW, severity="MINOR")])
        self.assertIn("空回复", self.audit())

    def test_hole(self):
        self.change("IN_PROGRESS", "--response", "[TODO]")
        self.assertIn("占位符", self.audit())

    def test_claim(self):
        self.change("RESOLVED", "--response", "引用即采纳", "--manuscript-ref", "2")
        self.assertIn("超纲", self.audit())

    def test_drift(self):
        self.resolve()
        self.proof.write_bytes(b"changed")
        self.assertIn("漂移", self.audit())
        self.change("RESOLVED", code=2)

    def test_missing(self):
        self.resolve()
        self.proof.unlink()
        self.assertIn("缺失", self.audit())

    def test_green(self):
        self.resolve()
        self.audit(0)

    def test_export(self):
        self.export()
        self.assertEqual({p.name for p in self.out.iterdir()}, storage.KINDS["export"] | {storage.MAN})
        for name in storage.KINDS["export"]:
            self.assertIn(cli.DRAFT, (self.out / name).read_text("utf8").splitlines()[0])
        self.resolve()
        self.export("--force")
        for name in storage.KINDS["export"]:
            body = (self.out / name).read_text("utf8")
            self.assertNotIn(cli.DRAFT, body)
            self.assertIn(storage.sha(b"proof")[:16], body)
        self.assertIn("100.0%", (self.out / "revision_matrix.md").read_text("utf8"))

    def test_csv_rates(self):
        self.init([ROW, dict(ROW, reviewer="R2"), dict(ROW, item_no=2, severity="MINOR")])
        self.resolve()
        self.export()
        with (self.out / "revision_matrix.csv").open(encoding="utf8", newline="") as stream:
            data = list(csv.reader(stream))
        self.assertEqual(data[2][-3:], ["50.0%", "50.0%", "100.0%"])

    def test_bad_anchor(self):
        self.change("RESOLVED", "--response", "已修改", "--manuscript-ref", "待补", code=2)

    def test_missing_binding(self):
        self.change("IN_PROGRESS", "--evidence", "a_b.txt,absent", code=2)
        self.assertEqual(self.row()["evidence"], [])

    def test_wrong_kind(self):
        self.export()
        self.call(2, "audit", "--ledger", self.ledger, "--out-dir", self.out, "--force")

    def test_tex(self):
        self.init([ROW, dict(ROW, reviewer="R2")])
        self.export("--title", r"&%$#_{}~^\ ")
        body = (self.out / "response_letter.tex").read_text("utf8")
        self.assertIn(r"\&\%\$\#\_\{\}\textasciitilde{}\textasciicircum{}\textbackslash{}", body)
        self.assertEqual(body.count(r"\subsection*"), 2)
        for env, n in [("document", 1), ("quote", 2)]:
            for tag in ("begin", "end"):
                self.assertEqual(body.count("\\" + tag + "{" + env + "}"), n)
        self.assertTrue(body.strip().endswith(r"\end{document}"))

    def test_escape(self):
        self.change("OPEN", "--evidence", "../storage.py", code=2)
        self.change("OPEN", "--evidence", HERE / "storage.py", code=2)
        self.call(2, "export", "--ledger", self.ledger, "--out-dir", self.work / ".." / "out")

    def test_overwrite(self):
        self.export()
        self.export(code=2)
        (self.out / "extra").touch()
        self.export("--force", code=2)

    def test_tampered(self):
        self.export()
        (self.out / "response_letter.md").write_bytes(b"edit")
        self.export("--force", code=2)
        self.assertEqual((self.out / "response_letter.md").read_bytes(), b"edit")

    def test_link(self):
        link = self.base / "link"
        try:
            link.symlink_to(self.proof)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
            LINK.append("WinError 1314: simulated Path.is_symlink")
            link.write_bytes(b"proof")
            real = Path.is_symlink
            with patch.object(Path, "is_symlink", lambda p: p == link or real(p)):
                self.change("OPEN", "--evidence", "link", code=2)
        else:
            LINK.append("real symlink")
            self.change("OPEN", "--evidence", "link", code=2)

    def test_atomic(self):
        before = storage.digest(self.ledger)
        original = storage.replace

        def fail(path, data):
            if path.name == "summary.md":
                raise OSError("simulated write failure")
            original(path, data)

        with patch.object(storage, "replace", fail):
            self.change("IN_PROGRESS", code=2)
        storage.inspect(self.work)
        self.assertEqual(storage.digest(self.ledger), before)
        print("atomic rollback SHA256", before, storage.digest(self.ledger))

    def test_rollback(self):
        self.export()
        copy = self.base / "copy"
        shutil.copytree(self.out, copy)
        edited = copy / "response_letter.md"
        edited.write_bytes(b"manual")
        self.call(0, "--out-dir", copy, "--dry-run", fn=rollback.main)
        self.assertEqual(len(list(copy.iterdir())), 5)
        self.call(0, "--out-dir", copy, fn=rollback.main)
        self.assertEqual(list(copy.iterdir()), [edited])
        self.assertEqual(edited.read_bytes(), b"manual")
        print("manual SHA256", storage.sha(b"manual"), storage.digest(edited))

    def test_socket(self):
        self.assertEqual(storage.events, [])


if __name__ == "__main__":
    result = unittest.main(verbosity=2, exit=False).result
    print(LINK, "socket.events:", len(storage.events), "API=0 CNY=0.00")
    raise SystemExit(int(not result.wasSuccessful() or bool(result.skipped or storage.events)))
