"""离线单测与一次真实八包回归。"""
import sys

events = []


def guard(event, args):
    if event.startswith("socket."):
        events.append(event)
        raise AssertionError(event)


sys.addaudithook(guard)

import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import run_full_suite_check as kit


class Health(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=kit.KIT)
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.md = self.folder / "看板.md"
        self.js = self.folder / "摘要.json"
        self.args = ["--out-md", str(self.md), "--out-json", str(self.js)]

    def refuse(self, path):
        path.write_bytes(b"\x00keep\xff")
        with patch.object(kit, "check", side_effect=AssertionError):
            self.assertEqual(kit.main(self.args), 2)
        self.assertEqual(path.read_bytes(), b"\x00keep\xff")
        self.assertEqual(list(self.folder.iterdir()), [path])

    def test_existing_md(self):
        self.refuse(self.md)

    def test_existing_json(self):
        self.refuse(self.js)

    def test_bad_baseline(self):
        sample = {str(i): "a" * 64 for i in range(619)}
        sample[kit.PROTOCOL.relative_to(kit.BOX).as_posix()] = kit.PIN
        base = self.folder / "base.json"
        base.write_text(json.dumps({**sample, "137": "b" * 64}), "utf8")

        def fake(path, n, tmp):
            return dict(path=path, passed=n, skipped=0, failed=0, exit_code=0,
                        seconds=0, socket_events=0, ok=True)

        with patch.object(kit, "protected", return_value=sample), \
                patch.object(kit, "inventory", return_value={}), \
                patch.object(kit, "run_suite", fake):
            self.assertEqual(kit.main(self.args + ["--baseline-json", str(base)]), 1)
        self.assertEqual(json.loads(self.js.read_bytes())["baseline_changes"], ["137"])
        self.assertEqual(kit.changes({"a": "x"}, {"b": "x"}), ["a", "b"])

    def test_full(self):
        cmd = [sys.executable, "-B", "-X", "utf8", str(Path(kit.__file__)), *self.args]
        p = subprocess.run(cmd, cwd=kit.KIT, capture_output=True, encoding="utf8")
        print(cmd, p.returncode, p.stdout, p.stderr)
        self.assertEqual(p.returncode, 0)
        self.assertEqual(self.md.read_text("utf8"), p.stdout.rstrip() + "\n")
        r = json.loads(self.js.read_bytes())
        for s in r["suites"]:
            print(json.dumps(s, ensure_ascii=False))
        self.assertEqual([s["passed"] for s in r["suites"]], [33, 9, 8, 10, 14, 16, 13, 12])
        self.assertTrue(r["ok"] and r["protocol_ok"])
        self.assertEqual((r["passed"], r["skipped"], r["failed"], r["socket_events"]),
                         (115, 0, 0, 0))
        self.assertEqual((r["protected_count"], r["unchanged"]), (620, 620))
        self.assertFalse(r["parent_changes"] or r["protected_changes"])


if __name__ == "__main__":
    result = unittest.main(verbosity=2, exit=False).result
    print("socket.events:", len(events), "API=0 CNY=0.00")
    sys.exit(int(bool(events or result.skipped) or not result.wasSuccessful()))
