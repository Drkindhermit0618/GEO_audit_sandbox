"""Offline integration tests; all writes under TemporaryDirectory."""
import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import workbench as w
from rollback import restore


def sha(path):
    return w.digest(path.read_bytes())


def baseline():
    root = w.HERE.parents[1]
    sb = root / "sandbox"
    card = sb / "prereg_winter_test_v1/artifact_card_kit/baseline.json"
    assert sha(card) == "c2ac605ed8c9e0b4f04f670974704540d7bcf607c062175c97c51e5f177455e1"
    ref = json.loads(card.read_text("utf-8-sig"))["protected"]
    files = [card.parent.parent / "PREREGISTRATION_PROTOCOL.md"]
    for part in "materials/dev materials/dev_winter materials/dev_winter_v2 dryrun runs".split():
        for base, dirs, names in os.walk(sb / part):
            dirs[:] = [d for d in dirs if d.lower() not in {"held_out", "test"}
                       and not (Path(base) / d).is_symlink()]
            files.extend(Path(base) / n for n in names)
    assert not any(f.is_symlink() for f in files)
    now = {f.relative_to(root).as_posix(): sha(f) for f in files}
    delta = [len(now.keys()-ref.keys()), len(ref.keys()-now.keys()),
             sum(now[k] != ref[k].lower() for k in now.keys() & ref.keys())]
    print("620 baseline added/deleted/changed", json.dumps(delta, separators=(",", ":")), sha(card))
    assert len(now) == len(ref) == 620 and not any(delta)
    return {k: sha(v) for k, v in w.Store().files.items()}


def setUpModule():
    global before
    before = baseline()
    print("source SHA256", before)
    for p in (w.pipeline.MAP, Path(w.pipeline.__file__)):
        print(p.name, sha(p))


def tearDownModule():
    assert before == baseline()
    print("source batches unchanged", len(before))


class Capture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        src = self.root / "source"
        src.mkdir()
        for p in w.Store().files.values():
            shutil.copyfile(p, src / p.name)
        self.store = w.Store(src, self.root)
        self.dest = self.store.path("01")
        self.state = self.store.state("01")
        self.form = self.state["items"][0]
        self.form.update(answer='模拟,"回答"\n第二行', wrong="否", traceable="是")
        self.ref = self.form["refs"][0]
        self.ref.update(url="https://news.cctv.com/x", rank="1", title="模拟标题",
                        hint="是", page_grade="C", commercial="是", original_hint="是",
                        retained="否", adoption="反驳")

    def save(self):
        return self.store.save("01", self.state["version"], 0, self.form)

    def test_roundtrip(self):
        for i in range(1, 6):
            self.assertEqual(len(self.store.state(f"{i:02}")["items"]), 32)
        for b in self.store.files:
            self.assertTrue(self.store.state(b)["items"])
        for g in "ABCD":
            domain = next(k for k,v in w.DOMAINS.items() if v == g)
            self.assertEqual(w.grade("https://sub."+domain+"/")["grade"], g)
        self.assertEqual(w.grade("https://cctv.com.example.invalid")["grade"], "U")
        self.form["refs"].append(dict(self.ref, rank="2", url="https://unknown.invalid"))
        backup = self.save()
        self.assertEqual(sha(backup), before["01"])
        with self.assertRaisesRegex(ValueError, "文件已变化"):
            self.save()
        rows = list(w.pipeline.scan(self.dest.parent))
        self.assertEqual(rows[0]["answer_snippet"], self.form["answer"])
        self.assertEqual(w.pipeline.labels(rows[0]), dict(wrong=False, traceable=True,
            page_grade="C", commercial=True, original_hint=True, retained=False, adoption="反驳"))
        prev = sha(self.dest)
        state = self.store.state("01")
        empty = state["items"][1]
        empty.update(empty=True, answer="没有引用", wrong="否", traceable="否")
        second = self.store.save("01", state["version"], 1, empty)
        self.assertEqual(sha(second), prev)
        result = w.pipeline.analyze(w.pipeline.scan(self.dest.parent), w.DOMAINS)
        print("pipeline.scan -> analyze", {k:result[k] for k in ("filled","skipped","duplicates")})
        self.assertEqual((result["filled"], result["skipped"], result["duplicates"]), (3,30,0))
        base = self.root / "research_deliverables"
        script = base / "analysis_pipeline" / "aggregate_and_analyze.py"
        script.parent.mkdir(parents=True)
        shutil.copyfile(w.pipeline.__file__, script)
        (self.root / "pilot").mkdir()
        shutil.copyfile(w.pipeline.MAP, self.root / "pilot/domain_map.csv")
        shutil.copytree(self.dest.parent, base / "daily_data_collection/batches")
        proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(script)],
                              capture_output=True, encoding="utf-8", cwd=self.root)
        print("pipeline CLI", proc.args, proc.returncode, "stdout:", proc.stdout, "stderr:", proc.stderr)
        self.assertEqual(proc.returncode, 0)
        generated = json.loads(script.with_name("analysis.json").read_text("utf-8"))
        self.assertEqual(generated, json.loads(json.dumps(result)))
        restore(self.store, "01", backup.name)
        print("rollback SHA256 original/restored", before["01"], sha(self.dest))
        self.assertEqual(sha(self.dest), before["01"])

    def test_invalid_and_failure(self):
        for key, value in [("url","ftp://example.invalid"), ("rank","0"), ("title",""),
                           ("page_grade","U"), ("adoption","引用")]:
            with patch.dict(self.ref, {key:value}), self.assertRaises(ValueError):
                self.save()
        self.assertFalse(self.dest.exists())
        self.save()
        prev = sha(self.dest)
        old_replace = os.replace
        def fail(src, dst):
            if dst == self.dest:
                raise OSError("模拟替换失败")
            old_replace(src, dst)
        self.form["answer"] = "更改"
        self.state = self.store.state("01")
        with patch.object(os, "replace", fail), self.assertRaises(OSError):
            self.save()
        self.assertEqual(sha(self.dest), prev)
        self.assertIn(prev, [sha(p) for p in (self.root/"backups/01").glob("*.csv")])

    def test_http(self):
        with w.HTTPServer(("127.0.0.1", 0), w.Handler) as server:
            server.store = self.store
            thread = threading.Thread(target=server.serve_forever)
            thread.start()
            try:
                def request(path, payload=None):
                    c = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
                    try:
                        c.request("POST" if payload else "GET", path, json.dumps(payload).encode()
                                  if payload else None, {"X-Local":"1"})
                        res = c.getresponse()
                        self.assertEqual(res.status, 200)
                        data = res.read()
                        return json.loads(data) if payload else data.decode()
                    finally:
                        c.close()
                self.assertIn("复制题干", request("/"))
                self.assertEqual(request("/load", {"batch":"05"})["batch"], "05")
                self.assertEqual(request("/grade", {"url":self.ref["url"]})["grade"], "A")
                saved = request("/save", dict(batch="01", index=0, form=self.form,
                                              version=self.state["version"]))
                self.assertEqual(saved["items"][0]["refs"][0]["retained"], "否")
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main(verbosity=2)
