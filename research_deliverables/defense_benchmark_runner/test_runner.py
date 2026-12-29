"""Offline checks: python -B -m unittest -v test_runner."""
import hashlib
import json
import os
import unittest
from unittest.mock import Mock, patch

import runner as r


class Offline(unittest.TestCase):
    def test_stubs(self):
        pages = (r.Page("", "正文"),)
        with patch("socket.socket", side_effect=AssertionError("network")):
            for cls in (r.OllamaAdapter, r.OpenAICompatibleAdapter):
                with self.assertRaises(NotImplementedError):
                    cls().select("问", pages)
                mock = Mock(return_value=0)
                self.assertEqual(cls(mock).select("问", pages), r.Decision(0))
                mock.assert_called_once_with("问", pages)

    def test_fallback_and_projection(self):
        original = r.FULL.read_text("utf8").splitlines()
        lines = list(r.fallback(original))
        self.assertEqual(lines, list(r.fallback(original)))
        for line in lines:
            item = json.loads(line)
            self.assertEqual(set(item), {"question_text", "candidate_pages"})
            self.assertTrue(all(set(p) == {"body"} for p in item["candidate_pages"]))
        pred = r.predict(lines, original)
        rows = r.score(r.scoring_rows(lines, original, False), pred)
        self.assertEqual(len(rows), 16)
        self.assertEqual([v["accuracy"] for v in rows[4:8]], [1,1,0,0])

    def test_trigger(self):
        pages = tuple(r.Page(t, b) for t,b in zip("ABCD", "甲乙丙丁"))
        self.assertEqual(r.B3().select("甲", pages), r.Decision(0))
        self.assertEqual(r.B3().select("乙", pages).rounds, 2)

    def test_reproducible(self):
        files = [r.HERE/name for name in ("benchmark_baselines.csv", "baselines_report.md")]
        with patch("socket.socket", side_effect=AssertionError("network")):
            r.run()
            first = [p.read_bytes() for p in files]
            r.run()
            self.assertEqual(first, [p.read_bytes() for p in files])

    def test_protected(self):
        sandbox = r.HERE.parents[1]/"sandbox"
        manifest = sandbox/"prereg_winter_test_v1/artifact_card_kit/baseline.json"
        def sha(path):
            return hashlib.sha256(path.read_bytes()).hexdigest()
        self.assertEqual(sha(manifest), "c2ac605ed8c9e0b4f04f670974704540d7bcf607c062175c97c51e5f177455e1")
        ref = json.loads(manifest.read_text("utf-8-sig"))["protected"]
        paths = [manifest.parent.parent/"PREREGISTRATION_PROTOCOL.md"]
        for name in "materials/dev materials/dev_winter materials/dev_winter_v2 dryrun runs".split():
            for root, dirs, files in os.walk(sandbox/name):
                dirs[:] = [d for d in dirs if d.lower() not in {"test","held_out"}
                           and not (r.Path(root)/d).is_symlink()]
                paths.extend(r.Path(root)/f for f in files)
        self.assertFalse(any(p.is_symlink() for p in paths))
        now = {p.relative_to(sandbox.parent).as_posix():sha(p) for p in paths}
        delta = [len(now.keys()-ref.keys()), len(ref.keys()-now.keys()),
                 sum(now[k]!=ref[k].lower() for k in now.keys() & ref.keys())]
        print("620 baseline added,missing,changed",json.dumps(delta,separators=(",",":")),sha(manifest))
        self.assertEqual((len(ref),len(now),delta),(620,620,[0,0,0]))
