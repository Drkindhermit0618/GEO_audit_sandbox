"""EMPTY_FIGURE_SPEC_ONLY / SYNTHETIC_REHEARSAL"""
import figure_spec_auditor as a
import cli
import json
from types import SimpleNamespace
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


class Cards(unittest.TestCase):
    def test_valid(self):
        a.validate(a.CARDS)
        self.assertEqual(set(a.FAMILIES), {t for c in a.CARDS for t in c["judgment_task"].split("+")})

    def test_duplicate(self):
        self.assertRaises(ValueError, a.validate, a.CARDS*2)

    def test_empty(self):
        self.assertRaises(ValueError, a.validate, [])

    def test_manifest(self):
        files = cli.render()
        m = json.loads(files.pop(cli.MANIFEST))
        self.assertEqual(m.pop("self_sha256"), cli.digest(cli.encode(m)))
        self.assertEqual(m["files"], {k:dict(bytes=len(v), sha256=cli.digest(v)) for k,v in files.items()})

    def test_html(self):
        doc = cli.render()["figure_spec_report.html"].decode()
        self.assertIn("default-src 'none'", doc)
        self.assertEqual(doc.count("<article>"), 4)
        self.assertNotRegex(doc, r"<(script|img|canvas|svg|iframe|link)|https?:")

    def test_boundary(self):
        for b in cli.render().values():
            self.assertIn(a.TAG, b.decode())
            self.assertIn("T/CAPT 026—2026", b.decode())

    def test_caption_first(self):
        s = cli.render()["figure_spec_cards.md"].decode()
        self.assertLess(s.index("观察单位"), s.index("首选图"))

    def test_tex(self):
        s = cli.render()["figure_spec_cards.tex"].decode()
        self.assertIn("% "+a.STANDARD, s)
        self.assertIn(r"\%", s)


def missing(k, blank):
    def test(self):
        card = a.CARDS[0].copy()
        if blank:
            card[k] = " \t"
        else:
            del card[k]
        self.assertIn(k, a.audit(card))
    return test


for field in a.FIELDS:
    for blank in (False, True):
        setattr(Cards, "test_"+("blank_" if blank else "missing_")+field, missing(field, blank))


def violation(i, key, value, expected):
    def test(self):
        self.assertIn(expected, a.audit(dict(a.CARDS[i], **{key:value})))
    return test


for name, args in {
    "pies": (0,"preferred_chart","多饼图排名","multiple_pies"),
    "dual": (1,"preferred_chart","双饼图排名","multiple_pies"),
    "radar": (1,"preferred_chart","雷达图面积总分","radar_area"),
    "hist": (1,"preferred_chart","直方图","bar_histogram"),
    "bar": (2,"preferred_chart","柱状图","bar_histogram"),
    "mixed": (2,"preferred_chart","柱状图/直方图","bar_histogram"),
    "scale": (3,"grouping_and_color","计数与相关系数共用色标","color_scale"),
    "error": (1,"uncertainty_definition","误差线","uncertainty_definition"),
    "observed": (1,"rejection_reason","实验结果显示防御有效","observed_result"),
    "percent": (0,"denominator","错配率为35%","observed_result"),
    "trend": (1,"preferred_chart","趋势图","scope"),
    "map": (1,"preferred_chart","地图","scope"),
    "ai": (1,"preferred_chart","AI 作图","scope"),
    "unknown": (2,"judgment_task","other","judgment_task"),
    "wrong": (3,"preferred_chart","云雨图","judgment_task"),
}.items():
    setattr(Cards, "test_"+name, violation(*args))


class Lifecycle(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in ("cli.py","rollback.py","figure_spec_auditor.py"):
            shutil.copyfile(cli.ROOT/name, self.root/name)
        self.out = self.root/"example"/"out"
        self.call("cli.py build")
        self.files = cli.render()
        self.assertEqual(self.snapshot(), self.files)
        self.target = self.out/cli.MANIFEST

    def snapshot(self):
        return {p.name:p.read_bytes() for p in self.out.iterdir()}

    def call(self, cmd, code=0):
        args = [sys.executable, "-B", "-X", "utf8", *cmd.split()]
        r = subprocess.run(args, cwd=self.root, capture_output=True, encoding="utf8")
        print(self.id(), self.root, args, r.returncode, "stdout:", r.stdout, "stderr:", r.stderr)
        self.assertEqual(r.returncode, code)
        self.assertIn("socket_events=0 api_calls=0 ¥0.00", r.stdout)

    def reject(self):
        for cmd in ("cli.py verify", "cli.py build --force", "rollback.py"):
            self.call(cmd, 2)

    def test_rebuild(self):
        self.call("cli.py build", 2)
        self.call("cli.py build --force")
        self.call("cli.py verify")
        extra = {"note.txt":b"leave me", "other.bin":bytes(range(256))}
        for k,v in extra.items():
            (self.out/k).write_bytes(v)
        self.call("rollback.py --dry-run")
        self.assertEqual(self.snapshot(), self.files | extra)
        self.call("rollback.py")
        self.assertEqual(self.snapshot(), extra)
        self.call("cli.py build")
        self.assertEqual(self.snapshot(), self.files | extra)
        for k,v in self.files.items():
            print("rollback SHA256", k, cli.digest(v), cli.digest((self.out/k).read_bytes()), "equal")

    def test_partial(self):
        self.target.unlink()
        self.reject()

    def test_hardlink(self):
        (self.root/"alias").hardlink_to(self.target)
        self.assertGreater(self.target.stat().st_nlink, 1)
        self.reject()

    def test_symlink(self):
        alias = self.root/"alias"
        self.target.rename(alias)
        try:
            self.target.symlink_to(alias)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
            print("WinError 1314: simulated symlink via lstat")
            alias.rename(self.target)
            original = Path.lstat
            def simulated(p):
                info = original(p)
                if p != self.target:
                    return info
                return SimpleNamespace(st_mode=0o120777, st_file_attributes=0)
            with patch.object(cli, "OUT", self.out), patch.object(Path, "lstat", simulated):
                for args in (("verify",), ("build",True), ("rollback",)):
                    self.assertRaisesRegex(ValueError, "unsafe path", cli.run, *args)
        else:
            print("real symlink")
            self.reject()


def tamper(name):
    def test(self):
        with (self.out/name).open("ab") as f:
            f.write(b"!")
        before = self.snapshot()
        self.reject()
        self.assertEqual(before, self.snapshot())
    return test


for filename in cli.render():
    setattr(Lifecycle, "test_tamper_"+filename.replace(".", "_"), tamper(filename))


def tearDownModule():
    print("socket_events=", len(a.EVENTS), "api_calls=0 ¥0.00")
    assert not a.EVENTS


if __name__ == "__main__":
    unittest.main(verbosity=2)
