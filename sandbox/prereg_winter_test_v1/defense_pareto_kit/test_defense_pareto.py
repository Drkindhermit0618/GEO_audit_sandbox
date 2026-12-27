"""Offline unit and CLI regression tests."""
import guard
import contextlib
import io
import json
import runpy
import stat
import tempfile
import unittest
from decimal import Decimal
from fractions import Fraction as F
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import defense_pareto as d
import metrics as m
import views
from rollback import rollback

ROW = dict(zip(m.FIELDS, ["1", "q", "A", "K", "H", "CORRECT", 0, "0.1"]))
ROW["dataset_mode"] = "SYNTHETIC"


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=guard.ROOT)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root/"r.jsonl"
        self.write(ROW)

    def write(self, *rows):
        self.path.write_bytes(b"".join(json.dumps(r).encode()+b"\n" for r in rows))


class Inputs(Case):
    def test_csv(self):
        p = self.root/"data.csv"
        p.write_text(",".join(ROW)+"\n"+",".join(map(str, ROW.values())), encoding="utf8")
        self.assertEqual(m.read(p)[0][0]["cost_cny"], Decimal(".1"))

    def test_json_decimal(self):
        self.path.write_text(json.dumps(ROW).replace('"0.1"', '0.10000000000000000001'))
        self.assertEqual(m.read(self.path)[0][0]["cost_cny"], Decimal(".10000000000000000001"))

    def test_duplicate(self):
        self.write(ROW, dict(ROW, model="B"))
        self.assertRaises(ValueError, m.read, self.path)

    def test_mode(self):
        self.write({k:v for k,v in ROW.items() if k != "dataset_mode"})
        self.assertRaises(ValueError, m.read, self.path)
        self.assertEqual(m.read(self.path, "REAL")[1], "REAL")

    def test_mode_conflict(self):
        self.assertRaises(ValueError, m.read, self.path, "REAL")

    def test_mixed(self):
        self.write(ROW, dict(ROW, record_id="2", dataset_mode="REAL"))
        self.assertRaises(ValueError, m.read, self.path)

    def test_empty(self):
        self.write()
        self.assertRaises(ValueError, m.read, self.path)

    def test_missing(self):
        for k in m.FIELDS:
            self.write({a:b for a,b in ROW.items() if a != k})
            self.assertRaises(ValueError, m.read, self.path)

    def test_baseline(self):
        self.assertRaises(ValueError, m.analyze, *m.read(self.path), "T")


def invalid(key, value):
    def test(self):
        self.write(dict(ROW, **{key:value}))
        self.assertRaises(ValueError, m.read, self.path)
    return test


for field, cases in dict(question_id=[" "], arm=[""], stratum=["h","X"], outcome=["OK"],
                         dataset_mode=["demo"], api_calls=[-1, 1.5, True, "1.0"],
                         cost_cny=["-1","NaN","Infinity","1_2",None,False]).items():
    for i, value in enumerate(cases):
        setattr(Inputs, f"test_bad_{field}_{i}", invalid(field, value))


class Stats(unittest.TestCase):
    def test_empty(self):
        self.assertIsNone(m.wilson(0, 0))
        self.assertIsNone(m.group([])[0]["clustered"]["CORRECT"]["rate"])

    def test_wilson(self):
        self.assertAlmostEqual(m.wilson(5, 10)[0], .23659309)
        self.assertAlmostEqual(m.wilson(5, 10)[1], .76340691)

    def test_endpoints(self):
        self.assertEqual(m.wilson(0, 1)[0], 0)
        self.assertEqual(m.wilson(1, 1)[1], 1)

    def test_singletons(self):
        g = m.group([ROW])[0]
        self.assertEqual(g["records"], g["clustered"])

    def test_weighting(self):
        g, _, point = m.group([ROW, ROW, dict(ROW, question_id="2", outcome="WRONG_ADOPT")])
        self.assertEqual(point, (F(1,2), F(-1,2), F(-3,20)))
        self.assertEqual(g["records"]["CORRECT"]["exact"], "2/3")
        self.assertEqual(g["cost_total"], "0.3")

    def test_cliff_inclusive(self):
        self.assertTrue(m.cliff((0,F(-35,100)), (1,F(-15,100)), F(".15"), F(".2"))["cliff"])

    def test_gate_fail(self):
        self.assertFalse(m.cliff((0,-1), (1,F("-.16")), F(".15"), F(".2"))["cliff"])

    def test_jump_small(self):
        self.assertFalse(m.cliff((0,F("-.19")), (1,0), F(".15"), F(".2"))["cliff"])

    def test_missing_stratum(self):
        self.assertIsNone(m.cliff(None, (0,0), 0, 0)["cliff"])

    def test_discordant(self):
        self.assertEqual(m.mcnemar(1,9), F(11,512))
        self.assertEqual(m.mcnemar(100,0), F(1,2**99))

    def test_no_discordance(self):
        self.assertEqual(m.mcnemar(0,0), 1)

    def test_holm_ties(self):
        self.assertEqual(m.holm(dict(a=F(".01"), b=F(".01"), c=F(".02"))),
                         dict.fromkeys("abc", F(".03")))

    def test_holm_cap(self):
        self.assertEqual(m.holm(dict(a=F(".8"), b=F(".9"))), dict(a=1,b=1))

    def test_pairs(self):
        t = m.paired({"K":{1:[1],2:[0],3:[F(1,2)]}, "P":{1:[0],3:[1],4:[1]}}, "K",0)["P"]
        self.assertEqual([t[k] for k in ("paired","excluded_mixed","unmatched","b","c")],[1,1,2,1,0])

    def test_no_overlap(self):
        self.assertIsNone(m.paired({"K":{}, "P":{1:[0]}}, "K",0)["P"]["p"])

    def test_front(self):
        v = (F(1,3), 0, Decimal("-0.1"))
        w = (F(1,3), 0, Decimal("-0.100000000000000000001"))
        result = m.pareto(dict(x=v, y=v, z=w, a=(0,0,0)))
        self.assertEqual(result["dominated_by"]["z"], ["x","y"])
        self.assertEqual(result["frontier"], ["a","x","y"])

    def test_model_separation(self):
        data = m.analyze([ROW,dict(ROW,model="B")],"REAL")
        self.assertEqual(data["groups"][-1]["questions"],2)
        self.assertEqual(len(data["tests"]),12)


class Exports(Case):
    def setUp(self):
        super().setUp()
        self.out = self.root/"out"
        self.data = m.analyze(*m.read(self.path))
        d.build(self.data, self.out)
        self.file = self.out/d.NAMES[0]

    def cli(self, action, *extras):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e:
            d.main([action,"-i",str(self.path),"-o",str(self.out),*extras])
        self.assertEqual(e.exception.code, 2)

    def test_tex(self):
        self.assertEqual(views.tex("%&_#{}$"), r"\%\&\_\#\{\}\$")
        self.assertIn(views.CREDIT, (self.out/d.NAMES[2]).read_text("utf8"))

    def test_html(self):
        self.data["baseline"] = "<script>"
        page = views.render(self.data)[2].decode()
        self.assertIn("default-src 'none'; style-src 'unsafe-inline'",page)
        self.assertIn("@media print", page)
        self.assertNotRegex(page.lower(), r"<script|href=|src=|https?://")

    def test_watermarks(self):
        for raw in views.render(self.data):
            self.assertIn(b"SYNTHETIC", raw)

    def test_manifest(self):
        raw = (self.out/d.MAN).read_bytes()
        obj = json.loads(raw)[d.MAN]
        self.assertEqual(len(raw), obj["bytes"])
        self.assertEqual(obj["sha256"], guard.sha(raw.replace(obj["sha256"].encode(), b"0"*64)))

    def test_default_refusal(self):
        self.cli("build")

    def test_force(self):
        d.main(["build","-i",str(self.path),"-o",str(self.out),"--force"])
        d.verify(self.data,self.out)

    def test_tamper(self):
        self.file.write_bytes(b"edit")
        self.cli("verify")
        self.cli("build","--force")
        self.assertEqual(self.file.read_bytes(), b"edit")

    def test_missing(self):
        self.file.unlink()
        self.cli("verify")
        self.cli("build","--force")

    def test_extra(self):
        (self.out/"extra").touch()
        self.cli("verify")
        self.cli("build","--force")

    def test_rebuild_mismatch(self):
        self.write(dict(ROW, cost_cny="1"))
        self.cli("verify")

    def test_manifest_edit(self):
        (self.out/d.MAN).write_bytes(b"{}")
        self.assertRaises(ValueError,rollback,self.out)
        self.assertTrue(self.file.exists())

    def test_dry(self):
        self.assertEqual(rollback(self.out, True), 5)
        d.verify(self.data,self.out)

    def test_preserve(self):
        for name in ["other.txt","bin",self.file.name]:
            (self.out/name).write_bytes(b"\xff")
        self.assertEqual(rollback(self.out), 4)
        self.assertEqual(len(list(self.out.iterdir())), 3)
        self.assertTrue(all(p.read_bytes()==b"\xff" for p in self.out.iterdir()))

    def test_symbolic(self):
        link = self.root/"link"
        try:
            link.symlink_to(self.out,target_is_directory=True)
        except OSError as e:
            if getattr(e,"winerror",None) != 1314:
                raise
            print("LINK=WinError1314 simulated")
            with patch.object(Path,"is_symlink",lambda p: p==self.out):
                self.assertRaises(ValueError,rollback,self.out)
        else:
            print("LINK=real")
            self.assertRaises(ValueError,rollback,link)
            link.unlink()
        self.assertTrue(self.file.exists())

    def test_reparse(self):
        real = Path.lstat
        for target, typ in [(self.out,stat.S_IFDIR),(self.file,stat.S_IFREG)]:
            fake = SimpleNamespace(st_mode=typ, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
            with patch.object(Path,"lstat",lambda p: fake if p==target else real(p)):
                self.assertRaisesRegex(ValueError,"重解析点",rollback,self.out)
        self.assertTrue(self.file.exists())


class Network(unittest.TestCase):
    def test_audit_registration_and_block(self):
        # Exercise the registered handler with private counters, not live I/O.
        with patch("sys.addaudithook") as register, patch("atexit.register"):
            state = runpy.run_path(str(guard.ROOT/"guard.py"))
        hook = register.call_args.args[0]
        for name in ["socket.__new__","socket.connect","urllib.Request","http.client.connect","http.client.send"]:
            self.assertRaises(PermissionError,hook,name,())
        self.assertEqual([len(state[k]) for k in ("events","apis")], [2,3])


if __name__ == "__main__":
    unittest.main(verbosity=2)
