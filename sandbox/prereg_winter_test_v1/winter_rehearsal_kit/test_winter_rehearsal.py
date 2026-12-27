"""运行：python -B -X utf8 test_winter_rehearsal.py"""
import sys
sys.dont_write_bytecode = True
import rehearsal_cli as app
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace


class Winter(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(prefix="wr-test-")
        self.addCleanup(d.cleanup)
        self.t = Path(d.name)

    def call(self, *args, code=0, script=None):
        r = app.invoke(script or app.KIT / "rehearsal_cli.py", args, self.t, self.t)
        print(args, "exit", r["exit_code"], r["stdout"], r["stderr"], flush=True)
        self.assertEqual(r["socket_events"], 0)
        self.assertEqual(r["exit_code"], code, r["stderr"] + r["stdout"][-600:])
        return r["stdout"]

    def test_offline_hook(self):
        # 只分派受控字符串，不构造 socket 或发出事件。
        with patch.object(app, "events", []) as hits:
            with self.assertRaises(PermissionError):
                app.offline("socket.simulated", ())
            self.assertEqual(hits, ["socket.simulated"])
        self.assertFalse(app.events)

    def test_pinned_snapshot(self):
        snap = app.snapshot()
        self.assertEqual(snap, json.loads(app.BASE.read_bytes()))
        self.assertEqual(app.compare(snap, snap)["protected"], 620)

    def test_protected_only(self):
        self.call("verify-protected", "--baseline", app.ROOT / "blind_hint_kit/before.json")

    def test_generate_and_tamper(self):
        path = self.t / "base.json"
        self.call("verify-protected", "--generate", path)
        b = json.loads(path.read_bytes())
        b[app.PROTOCOL] = "0"*64
        path.write_text(app.dumps(b), "utf8")
        out = self.call("verify-protected", "--baseline", path, code=1)
        self.assertEqual(json.loads(out)["changes"], [app.PROTOCOL])

    def test_parent_inventory(self):
        baseline = json.loads(app.BASE.read_bytes())
        changed = dict(baseline)
        changed.pop(app.ROOT.name+"/schema.py")
        changed["new"] = "1"*64
        self.assertEqual(len(app.compare(changed, baseline)["changes"]), 2)

    def test_force(self):
        p = self.t / "new.json"
        p.write_bytes(b"keep")
        args = ("verify-protected", "--generate", p)
        self.call(*args, code=2)
        self.assertEqual(p.read_bytes(), b"keep")
        self.call(*args, "--force")
        self.assertEqual(json.loads(p.read_bytes()), json.loads(app.BASE.read_bytes()))

    def test_pair_collision(self):
        for mode, name in (("health-check", "health"), ("e2e-rehearsal", "e2e")):
            p = self.t / (name+"_summary.md")
            p.write_bytes(b"keep")
            self.call(mode, "--output-dir", self.t, code=2)
            self.assertFalse(p.with_suffix(".json").exists())
            self.assertEqual(p.read_bytes(), b"keep")

    def test_invalid(self):
        p = self.t / "bad.json"
        p.write_text('{"x":1}', "utf8")
        self.call("verify-protected", "--baseline", p, code=2)

    def test_traversal(self):
        self.call("health-check", "--output-dir", self.t / "..", code=2)
        with self.assertRaises(ValueError):
            app.target(app.ROOT / "other.json", True)

    def test_reparse(self):
        path = self.t / "alias"
        target = self.t / "file"
        target.write_bytes(b"unchanged")
        try:
            path.symlink_to(target)
        except OSError as e:
            print("真实链接不可用，受控重解析点模拟", getattr(e, "winerror", None))
            old = Path.lstat

            def fake(p):
                return SimpleNamespace(st_mode=0, st_file_attributes=1024) if p == path else old(p)
            with patch.object(Path, "lstat", fake), self.assertRaises(ValueError):
                app.safe(path)
        else:
            with self.assertRaises(ValueError):
                app.safe(path)
        self.assertEqual(target.read_bytes(), b"unchanged")

    def test_health(self):
        self.call("health-check", "--output-dir", self.t)
        result = json.loads((self.t / "health_summary.json").read_bytes())
        self.assertEqual((result["passed"], len(result["steps"])), (126, 9))
        self.assertEqual(result["before"], result["after"])
        self.assertTrue(result["ok"])
        self.assertTrue(all(x["ok"] and "OK\n" in x["stderr"] for x in result["steps"]))
        self.assertIn("离线总检", (self.t / "health_summary.md").read_text("utf8"))

    def test_e2e(self):
        (self.t / "e2e_summary.md").write_bytes(b"old")
        self.call("e2e-rehearsal", "--output-dir", self.t, "--force")
        r = json.loads((self.t / "e2e_summary.json").read_bytes())
        self.assertTrue(r["ok"] and r["findings"])
        self.assertEqual(r["qa"]["通过"], 100)
        self.assertEqual(len(r["steps"]), 16)
        self.assertEqual((r["api_calls"], r["socket_events"], r["cost_cny"]), (0, 0, "0.00"))
        self.assertTrue(all(x["exit_code"] == 0 and x["fields"] for x in r["steps"]))
        files = {a["file"]: a for x in r["steps"] for a in x["artifacts"]}
        self.assertIn("b_review", files["filled.csv"]["header"])
        self.assertEqual(files["diff.csv"]["rows"], 1)
        self.assertEqual(files["blind/A.csv"]["encoding"], "UTF-8-SIG")
        self.assertEqual(files["frame.jsonl"]["encoding"], "UTF-8")
        self.assertIn("接口契约核查发现", (self.t / "e2e_summary.md").read_text("utf8"))

    def copy_kit(self):
        kit = self.t / app.KIT.name
        kit.mkdir()
        for name in ("rollback.py", "rehearsal_cli.py", "baseline.json"):
            shutil.copyfile(app.KIT / name, kit / name)
        (self.t / "health_summary.md").write_bytes(b"parent")
        (kit / "other.txt").write_bytes(b"unrelated")
        return kit

    def test_rollback(self):
        kit = self.copy_kit()

        def hashes():
            return {str(p.relative_to(self.t)): app.digest(p) for p in self.t.rglob("*") if p.is_file()}
        before = hashes()
        for stem in ("health_summary", "e2e_summary"):
            (kit / (stem+".md")).write_text("<!-- winter_rehearsal_kit -->", "utf8")
            (kit / (stem+".json")).write_text(app.dumps(dict(kit=kit.name)), "utf8")
        full = hashes()
        self.call("--dry-run", script=kit / "rollback.py")
        self.assertEqual(full, hashes())
        self.call(script=kit / "rollback.py")
        after = hashes()
        print("rollback SHA-256 before", before, "after", after, "identical", before == after)
        self.assertEqual(after, before)

    def test_rollback_unknown(self):
        kit = self.copy_kit()
        p = kit / "health_summary.md"
        p.write_bytes(b"foreign")
        self.call(script=kit / "rollback.py", code=2)
        self.assertEqual(p.read_bytes(), b"foreign")


def tearDownModule():
    if app.events:
        raise AssertionError(app.events)
    print("socket.events: 0 API=0 CNY=0.00")


if __name__ == "__main__":
    unittest.main(verbosity=2)
