"""python -B test_iaa_synthetic.py -v — synthetic data only."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import sample_overlap_and_iaa as iaa


class TestIAA(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=iaa.HERE)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.sheet = self.root / "sheet.csv"
        self.a, self.b, self.diff = [self.root / s for s in ("a.csv", "b.csv", "diff.csv")]
        for n in range(6, 14):
            rows = []
            for d in range(4):
                for j in range(1 if n == 13 else 2):
                    q = f"Q{n}-{d}-{j}"
                    for platform in "abcd":
                        rows.append(dict(question_id=q, question_text="试题"+q, domain=str(d),
                                         platform=platform, human_note="禁止泄露",
                                         commercial_or_ad_hint="是"))
            iaa.write(self.root / f"daily_capture_batch{n:02}.csv",
                      tuple(rows[0]), rows + rows[:1])
        self.result = iaa.sample(self.root, self.sheet)
        self.rows = list(iaa.read(self.sheet, iaa.COLUMNS))

    def test_strata_blind_repeat(self):
        self.assertEqual(self.result["total"], 60)
        self.assertEqual(sorted(self.result["domains"].values()), [1, 1, 2, 2])
        self.assertEqual(len(iaa.index(self.sheet)), 24)
        self.assertEqual(len(self.result["selected"]), 6)
        self.assertTrue(all(set(r) == set(iaa.COLUMNS) and
                            not any(r[k] for k in iaa.LABELS) for r in self.rows))
        self.assertEqual(self.result, iaa.sample(self.root, self.sheet))
        other = self.root / "new.csv"
        iaa.sample(self.root, other)
        self.assertEqual(other.read_bytes(), self.sheet.read_bytes())

    def test_hand_calculation(self):
        m = iaa.metrics(list(zip("AABB", "AAAB")))
        self.assertAlmostEqual(m["kappa"], 0.5)
        self.assertAlmostEqual(m["alpha"], 8/15)
        self.assertEqual(iaa.metrics([("a", "b"), ("b", "a")])["kappa"], -1)
        for pairs in ([], [("a", "a")]*3):
            for key in ("alpha", "kappa"):
                self.assertIsNone(iaa.metrics(pairs)[key])

    def test_cli_end_to_end(self):
        # Isolate the CLI and its default paths in a temporary mock tree.
        script = self.root / "protocol" / "sample_overlap_and_iaa.py"
        script.parent.mkdir()
        script.write_bytes(Path(iaa.__file__).read_bytes())
        batches = self.root / "daily_data_collection" / "batches"
        batches.mkdir(parents=True)
        for p in self.root.glob("daily_capture_*.csv"):
            (batches / p.name).write_bytes(p.read_bytes())

        def run(*args):
            proc = subprocess.run([sys.executable, "-B", "-X", "utf8", script, *args],
                                  capture_output=True, encoding="utf8")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            print("synthetic CLI", args[0], "exit", proc.returncode,
                  "stdout", proc.stdout, "stderr", repr(proc.stderr))
            return json.loads(proc.stdout)

        self.assertEqual(run("sample"), self.result)
        for i, row in enumerate(self.rows):
            row.update(zip(iaa.LABELS, ("是否"[i % 2], ("官方", "商业")[i % 2],
                                        "不适用", "不确定")))
        iaa.write(self.a, iaa.COLUMNS, self.rows)
        self.rows[0]["是否误采"] = "否"
        self.rows[0]["信源归类"] = "转载"
        self.rows[1]["官方出处是否可追溯"] = ""
        iaa.write(self.b, iaa.COLUMNS, reversed(self.rows))
        scores = run("score", self.a, self.b, "--out", self.diff)
        self.assertAlmostEqual(scores["是否误采"]["kappa"], 11/12)
        self.assertEqual(scores["官方出处是否可追溯"]["n"], 23)
        with self.diff.open(encoding="utf-8-sig", newline="") as f:
            issues = list(csv.DictReader(f))
        self.assertEqual([r["reason"] for r in issues], ["分歧", "分歧", "缺标"])
        self.assertEqual(issues[1]["B"], "转载")

    def test_invalid_input(self):
        iaa.write(self.a, iaa.COLUMNS, self.rows)
        for i, rows in enumerate((self.rows[:-1], self.rows + self.rows[:1],
                                  [dict(self.rows[0], 是否误采="错")] + self.rows[1:],
                                  [dict(self.rows[0], domain="X")] + self.rows[1:])):
            path = self.root / f"bad{i}.csv"
            iaa.write(path, iaa.COLUMNS, rows)
            with self.assertRaises(ValueError):
                iaa.score(self.a, path, self.diff, self.sheet)
        self.assertFalse(self.diff.exists())
        with self.assertRaises(FileExistsError):
            iaa.sample(self.root, path)


if __name__ == "__main__":
    unittest.main()
