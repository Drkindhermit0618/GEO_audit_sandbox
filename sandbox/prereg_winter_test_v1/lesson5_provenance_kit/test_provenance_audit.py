"""PRE_COLLECTION_AUDIT / SYNTHETIC_REHEARSAL"""
import cli
from snapshot import ROOT, events
import os
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import stat
from hashlib import sha256
import json
from provenance_auditor import (example, audit_source, advance, audit_rows, LEVELS,
                                PROOFS, COLUMNS, SCOPE, STANDARD)


def source(level=0):
    d = example()["sources"][0]
    d.update(state=LEVELS[level], permission="granted" if level >= 2 else "described",
             evidence={key:"fixture/" + key for key in PROOFS[:level+1+(level==4)]})
    return d


class Audit(unittest.TestCase):
    def test_progress(self):
        d = source()
        for i, state in enumerate(LEVELS[1:], 1):
            nxt = source(i)
            d = advance(d, state, permission=nxt["permission"], evidence=nxt["evidence"])
            self.assertEqual(d, nxt)

    def test_jump(self):
        with self.assertRaises(ValueError):
            advance(source(), LEVELS[2], permission="granted", evidence=source(2)["evidence"])

    def test_backward(self):
        with self.assertRaises(ValueError):
            advance(source(3), LEVELS[2])

    def test_application_is_not_proof(self):
        d = source(2)
        d["evidence"]["grant"] = "applied"
        self.assertIn("invalid_grant", audit_source(d))

    def test_unit(self):
        self.assertIn("fields_and_units", audit_source(dict(source(), fields={"query_id":""})))

    def test_unknown(self):
        self.assertIn("unknown_state", audit_source(dict(source(), state="complete")))

    def test_aggregate(self):
        d = dict(source(4), individual_claim=True, aggregate_only=True,
                 individual_use_allowed=True, individual_key="query_id")
        self.assertIn("individual_forbidden", audit_source(d))

    def test_no_person_key(self):
        d = dict(source(4), individual_claim=True, individual_use_allowed=True, individual_key="person")
        self.assertIn("individual_forbidden", audit_source(d))

    def test_plan(self):
        d = example()
        self.assertEqual(len(d["sources"]), 6)
        self.assertIn("2,160", d["plan"])
        self.assertTrue(all(x["state"] == LEVELS[0] and not audit_source(x) for x in d["sources"]))

    def test_cluster(self):
        r = dict(query_id="q", independent=False, source_domain="a.invalid", split="train")
        self.assertFalse(audit_rows([r,r], "题数", 1))
        self.assertEqual(audit_rows([r,dict(r,independent=True)], "题数", 2),
                         ["pseudo_replication:q"])

    def test_malformed(self):
        self.assertIn("invalid_row", audit_rows([{}], "题数", 1))

    def test_no_definition(self):
        self.assertIn("missing_denominator", audit_rows([], " ", 1))

    def test_self_hash(self):
        files = cli.render()
        m = json.loads(files.pop("provenance_manifest.json"))
        h = m.pop("self_sha256")
        self.assertEqual(h, sha256(cli.encode(m)).hexdigest())
        for k,v in files.items():
            self.assertEqual(m["files"][k], dict(bytes=len(v),sha256=sha256(v).hexdigest()))

    def test_formats(self):
        for k,v in cli.render().items():
            self.assertIn(SCOPE, v.decode())
            if k.endswith(".tex"):
                self.assertIn("% " + STANDARD, v.decode())
            if k.endswith(".html"):
                self.assertIn("default-src 'none'", v.decode())
                self.assertNotIn("<script", v.decode())


def register(name, fn):
    fn.__name__ = "test_" + name
    setattr(Audit, fn.__name__, fn)


for key in COLUMNS:
    def missing(self, k=key):
        d = source()
        del d[k]
        self.assertTrue(audit_source(d))
    register("missing_" + key, missing)

for key in PROOFS:
    def absent(self, k=key):
        d = source(4)
        del d["evidence"][k]
        self.assertIn("proof:" + k, audit_source(d))
    register("proof_" + key, absent)

for status in ("described", "applied", "registered"):
    def refused(self, s=status):
        self.assertIn("permission_conflict", audit_source(dict(source(2), permission=s)))
    register("not_granted_" + status, refused)

for i in range(5):
    def final(self, n=i):
        self.assertIn("final_forbidden", audit_source(dict(source(n), final_claim=True,
                                                           final_use_allowed=True)))
    register("no_final_" + str(i), final)

for i, value in enumerate([0, None, -1, True, "1"]):
    def bad(self, v=value):
        self.assertIn("invalid_count", audit_rows([], "题数", v))
    register("bad_count_" + str(i), bad)

for a,b in (("train","calibration"),("train","holdout"),("calibration","holdout")):
    def leak(self, x=a, y=b):
        r = dict(query_id="q", independent=False, source_domain="A.invalid.", split=x)
        self.assertEqual(audit_rows([r,dict(r,split=y,source_domain="a.invalid")], "题数", 1),
                         ["domain_leak:a.invalid"])
    register(a + "_" + b, leak)


class Lifecycle(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(tmp.cleanup)
        self.out = ROOT / tmp.name / "out"
        self.enterContext(patch.object(cli, "OUT", self.out))
        self.call("build")
        self.files = {p.name:p.read_bytes() for p in self.out.iterdir()}
        self.assertEqual(len(self.files), 5)

    def call(self, cmd, expected=0):
        first,*args = cmd.split()
        rc = cli.main(args, True) if first == "rollback" else cli.main([first,*args])
        print(cmd, "exit=", rc)
        self.assertEqual(rc, expected)

    def reject(self):
        for cmd in ("verify", "build --force", "rollback", "rollback --dry-run"):
            self.call(cmd, 2)

    def test_cycle(self):
        extra = {"note.txt":b"keep", "other.bin":bytes(range(256))}
        for k,v in extra.items():
            (self.out/k).write_bytes(v)
        def actual():
            return {p.name:p.read_bytes() for p in self.out.iterdir()}
        self.call("build", 2)
        self.call("build --force")
        self.call("verify")
        self.call("rollback --dry-run")
        self.assertEqual(actual(), self.files | extra)
        self.call("rollback")
        self.assertEqual(actual(), extra)
        self.call("build")
        self.assertEqual(actual(), self.files | extra)
        for k,v in self.files.items():
            print(k, sha256(v).hexdigest(), sha256((self.out/k).read_bytes()).hexdigest())

    def test_partial(self):
        (self.out/next(iter(self.files))).unlink()
        self.reject()
        self.call("build", 2)

    def test_hard_link(self):
        p = self.out/next(iter(self.files))
        alias = self.out/"alias"
        os.link(p, alias)
        self.assertEqual(p.stat().st_nlink, 2)
        print("hardlink REAL")
        self.reject()
        self.assertEqual(p.read_bytes(), alias.read_bytes())

    def test_symbolic(self):
        p = self.out/next(iter(self.files))
        target = self.out/"target"
        p.rename(target)
        try:
            p.symlink_to(target)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
            print("symlink WinError 1314 SIMULATED")
            target.rename(p)
            original = type(p).lstat
            def fake(path):
                if path == p:
                    return SimpleNamespace(st_mode=stat.S_IFLNK)
                return original(path)
            with patch.object(type(p), "lstat", fake):
                self.reject()
        else:
            print("symlink REAL")
            self.reject()
            self.assertTrue(p.is_symlink())


for name in cli.render():
    def tamper(self, k=name):
        p = self.out/k
        p.write_bytes(p.read_bytes()+b"!")
        print("tamper", k)
        self.reject()
        self.assertEqual({f.name:f.read_bytes() for f in self.out.iterdir()},
                         self.files | {k:self.files[k]+b"!"})
    setattr(Lifecycle, "test_tamper_" + name.replace(".", "_"), tamper)


if __name__ == "__main__":
    unittest.main(verbosity=2)
