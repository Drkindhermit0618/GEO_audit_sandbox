import sys

events = []


def offline(event, args):
    if event.startswith("socket."):
        events.append(event)
        raise AssertionError(event)


sys.addaudithook(offline)
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

HERE = Path(__file__).absolute().parent
sys.path.insert(0, str(HERE))
import release_audit as audit


class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / "public"
        self.root.mkdir()
        self.seq = 0

    def run_cli(self, code, *args, target=None):
        self.seq += 1
        md = self.base / f"{self.seq}.md"
        js = md.with_suffix(".json")
        status = audit.main(["--target", str(target or self.root), "--out-md", str(md),
                             "--out-json", str(js), *args])
        self.assertEqual(status, code)
        self.raw = md.read_text("utf8") + js.read_text("utf8")
        data = json.loads(js.read_text("utf8"))
        self.assertEqual(bool(data["red"]), bool(code))
        return data

    def one(self, kind, *args, **kw):
        hits = self.run_cli(1, *args, **kw)["findings"]
        self.assertEqual([x["kind"] for x in hits], [kind])

    def test_credentials(self):
        p = self.root / "config"
        for prefix, token in [("", "sk-FakeToken0123456"), ("Bearer ", "DemoToken6666"),
                              ('"api_key": "', "DemoToken8888"), ("api_key=", "DemoToken9999")]:
            p.write_text(prefix + token, "utf8")
            self.one("secret")
            for report in self.base.glob(f"{self.seq}.*"):
                body = report.read_text("utf8")
                self.assertNotIn(token, body)
                self.assertNotIn(token[2:-2], body)
                self.assertIn("**…**", body)
        p.write_text("", "utf8")
        p.rename(self.root / ".env")
        self.one("secret")

    def test_privacy(self):
        for value in [r"C:\Users\sample", "/Users/demo", "/home/demo", "demo@example.org"]:
            (self.root / "note").write_text(value, "utf8")
            self.one("privacy")
            self.assertNotIn(value, self.raw)

    def test_residue(self):
        for name in ["a.sqlite", "a.db", "a.sqlite-wal", "a.sqlite-shm", "a.pyc", "a.lock"]:
            (self.root / name).touch()
        for name in ["__pycache__", "tmp-work"]:
            (self.root / name).mkdir()
        self.assertEqual(["residue"] * 8, [h["kind"] for h in self.run_cli(1)["findings"]])

    def test_private(self):
        for name in ["key.jsonl", "private_notes", "blind_key.csv", "raw.mhtml"]:
            (self.root / name).touch()
        self.assertEqual(["private"] * 4, [h["kind"] for h in self.run_cli(1)["findings"]])

    def test_deny(self):
        (self.root / "note").write_text("合成禁词", "utf-16")
        self.one("private", "--deny-names", "abc,合成禁词")
        self.assertNotIn("合成禁词", self.raw)

    def test_exclude(self):
        for name in [".git", "a", "b"]:
            (self.root / name).mkdir()
            (self.root / name / "cache.db").touch()
        self.assertEqual(self.run_cli(1)["red"], 2)
        self.assertEqual(self.run_cli(0, "--exclude", "a,b/cache.db")["excluded"], 2)

    def test_mock(self):
        for value in ["[SYNTHETIC_MOCK]", "fiction.invalid"]:
            (self.root / "sample").write_text(value, "utf8")
            self.assertEqual(self.run_cli(0)["yellow"], 1)
            self.one("mock", "--strict-release")

    def test_clean(self):
        p = self.root / "notes"
        p.write_bytes(b"release")
        self.assertEqual(self.run_cli(0)["findings"], [])
        self.assertEqual(list(self.root.iterdir()), [p])
        self.assertEqual(p.read_bytes(), b"release")

    def test_overwrite(self):
        for suffix in [".md", ".json"]:
            p = self.base / ("used" + suffix)
            p.write_bytes(b"keep")
            other = self.base / "unused"
            pair = (p, other) if suffix == ".md" else (other, p)
            self.assertEqual(audit.main(["--target", str(self.root), "--out-md", str(pair[0]),
                                         "--out-json", str(pair[1])]), 2)
            self.assertEqual(p.read_bytes(), b"keep")
            self.assertFalse(other.exists())

    def test_reparse(self):
        original = Path.lstat
        path = self.root / "junction"
        path.mkdir()
        (path / ".env").touch()
        def fake(p):
            if p == path:
                return SimpleNamespace(st_mode=0, st_file_attributes=1024)
            return original(p)
        with patch.object(Path, "lstat", fake):
            self.one("link")
            self.one("link", target=path)

    def test_link(self):
        outside = self.base / ".env"
        outside.touch()
        try:
            (self.root / "alias").symlink_to(outside)
        except (NotImplementedError, OSError) as err:
            print("真实链接不可创建；使用模拟链接和独立重解析点测试:", type(err).__name__, getattr(err, "winerror", None))
            self.assertTrue(audit.linked(SimpleNamespace(st_mode=0o120777)))
            return
        print("真实符号链接已创建")
        self.one("link")

    def test_template(self):
        shutil.copyfile(HERE / "README_RELEASE_TEMPLATE.md", self.root / "README_RELEASE_TEMPLATE.md")
        self.assertEqual(self.run_cli(0, "--strict-release")["findings"], [])


if __name__ == "__main__":
    result = unittest.main(verbosity=2, exit=False).result
    print("socket.events:", len(events), "API=0 CNY=0.00")
    sys.exit(int(bool(events or result.skipped) or not result.wasSuccessful()))
