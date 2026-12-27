"""离线合成验收：python -B -X utf8 test_winter_collab.py"""
import sys

events = []


def offline(event, args):
    if event.startswith("socket."):
        events.append(event)
        raise AssertionError(event)


sys.addaudithook(offline)
sys.dont_write_bytecode = True
import contextlib
import hashlib
import io
import json
import shutil
import tempfile
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collab_tool as tool
sys.path.insert(0, str(HERE.parent / "authoring_qa_kit"))
import qa_check
import openpyxl


def signature(path):
    book = openpyxl.load_workbook(path)
    s = book.worksheets[0]
    return (book.sheetnames, s.freeze_panes, list(next(s.values)),
            [(str(d.sqref), d.formula1, d.type) for d in s.data_validations.dataValidation],
            list(book.worksheets[1].values))


def run(*args):
    tool.main(list(map(str, args)))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Flows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(dir=HERE)
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        old = tempfile.tempdir
        tempfile.tempdir = tmp.name
        cls.addClassCleanup(setattr, tempfile, "tempdir", old)
        cls.q, cls.c = cls.root/"q", cls.root/"c"
        run("split-questions", "--template", tool.Q, "--out-dir", cls.q)
        run("split-citations", "--template", tool.C, "--out-dir", cls.c,
            "--members", "甲,乙,丙,丁,戊")
        cls.expected, cls.refs = {}, {}
        for path in cls.q.glob("*.csv"):
            header, rows = tool.read_csv(path)
            for r in rows:
                key = r[0]
                token = hashlib.sha256(key.encode()).hexdigest()
                for i, col in enumerate(header):
                    if not r[i]:
                        r[i] = key + col + token[:24]
                r[2] += ',“合成”' + "\n第二行"
                r[12] = f"https://s{key}.invalid/source"
                r[13] = token + "|2026-12-01|版本一条款三|甲|乙"
                cls.expected[key] = r
            path.unlink()
            tool.write_csv(path, header, rows)
        for path in cls.c.glob("*.xlsx"):
            book = openpyxl.load_workbook(path)
            for i, cells in enumerate(list(book.worksheets[0].rows)[1:]):
                rid = cells[0].value
                for cell, value in zip(cells[2:10], [
                        "ABCDU"[i%5], "https://a.invalid/"+rid, "a.invalid",
                        "合成标题", "问题"+rid, "原文\n第二行", "证据，001", "2026-12-01"]):
                    cell.value = value
                cls.refs[rid] = [c.value for c in cells]
            book.save(path)

    def tearDown(self):
        self.assertEqual(events, [])

    def test_questions(self):
        manifest = json.loads((self.q/"questions_manifest.json").read_bytes())
        header, base = tool.read_csv(tool.Q)
        for i in range(5):
            item = manifest[f"M{i+1}"]
            path = self.q/item["file"]
            self.assertTrue(path.read_bytes().startswith(b"\xef\xbb\xbf"))
            keys, rows = tool.read_csv(path)
            self.assertEqual(keys, header)
            ids = [f"W{d+i*5+j:03}" for d in (0,25,50,75) for j in range(1,6)]
            self.assertEqual(ids, item["ids"])
            self.assertEqual(ids, [r[0] for r in rows])
            for r in rows:
                orig = base[int(r[0][1:])-1]
                self.assertEqual(r[:2]+r[5:8], orig[:2]+orig[5:8])
        out = self.root/"all.csv"
        run("merge-questions", "--in-dir", self.q, "--out", out)
        self.assertTrue(out.read_bytes().startswith(b"\xef\xbb\xbf"))
        self.assertEqual(tool.read_csv(out), (header, [self.expected[k] for k in tool.IDS]))
        report = self.root/"qa.json"
        qa_check.main(["--input", str(out), "--out-md", str(self.root/"qa.md"), "--out-json", str(report)])
        self.assertFalse([x for x in json.loads(report.read_bytes())["flags"] if x["level"]=="红"])

    def test_citations(self):
        manifest = json.loads((self.c/"citations_manifest.json").read_bytes())
        sig = signature(tool.C)
        self.assertEqual(set(manifest), set("甲乙丙丁戊"))
        for name, item in manifest.items():
            path = self.c/item["file"]
            self.assertEqual(signature(path), sig)
            rows = list(tool.frame.records(path))[1:]
            self.assertEqual(len(rows), 432)
            self.assertEqual(Counter(r[1] for r in rows), dict.fromkeys(("豆包","DeepSeek","腾讯元宝","千问"),108))
            self.assertEqual([r[0] for r in rows], item["ids"])
            self.assertEqual({r[-1] for r in rows}, {name})
        self.assertEqual(len(self.refs), 2160)
        out, target = self.root/"all.xlsx", self.root/"frame.jsonl"
        run("merge-citations", "--in-dir", self.c, "--out", out)
        self.assertEqual(signature(out), sig)
        tool.frame.main([str(out), str(target)])
        rows = [json.loads(line) for line in target.read_text("utf8").splitlines()]
        self.assertEqual(len(rows), 2160)
        self.assertEqual({r["citation_id"]:list(r.values()) for r in rows}, self.refs)

    def reject(self, msg, *args):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as cm:
            run(*args)
        self.assertEqual(cm.exception.code, 2)
        self.assertIn(msg, err.getvalue())

    def corrupt(self, kind, change, msg):
        q = kind == "questions"
        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
            src = Path(tmp)/"return"
            shutil.copytree(self.q if q else self.c, src)
            path = sorted(src.glob("*.csv" if q else "*.xlsx"))[0]
            if q:
                h, rows = tool.read_csv(path)
                change(h, rows)
                path.unlink()
                tool.write_csv(path, h, rows)
            else:
                b = openpyxl.load_workbook(path)
                change(b.worksheets[0])
                b.save(path)
            out = Path(tmp)/path.name
            self.reject(msg, "merge-"+kind, "--in-dir", src, "--out", out)
            self.assertFalse(out.exists())

    def test_duplicate_question(self):
        self.corrupt("questions", lambda h,r:r[1].__setitem__(0,r[0][0]), "题号重复")

    def test_missing_question(self):
        self.corrupt("questions", lambda h,r:r.pop(), "题号缺失")

    def test_range(self):
        self.corrupt("questions", lambda h,r:r[0].__setitem__(0,"W101"), "越界")

    def test_fixed(self):
        for key in ("domain","normal","H","L"):
            self.corrupt("questions", lambda h,r:r[0].__setitem__(h.index(key),"错"), "固定列 "+key)

    def test_headers(self):
        self.corrupt("questions", lambda h,r:h.reverse(), "表头")
        self.corrupt("citations", lambda s:s.__setitem__("A1","错"), "表头")

    def test_duplicate_citation(self):
        self.corrupt("citations", lambda s:s.__setitem__("A3",s["A2"].value), "重复")

    def test_missing_citation(self):
        self.corrupt("citations", lambda s:s.__setitem__("A3",None), "缺失")

    def test_platform(self):
        self.corrupt("citations", lambda s:s.__setitem__("B2","错"), "平台非法")

    def test_grade(self):
        self.corrupt("citations", lambda s:s.__setitem__("C2","E"), "评级非法")

    def test_distribution(self):
        self.corrupt("citations", lambda s:s.__setitem__("B2","千问"), "分布异常")

    def test_count(self):
        self.corrupt("citations", lambda s:s.delete_rows(2), "总行数异常")

    def test_no_overwrite(self):
        for kind, folder, src in [("questions",self.q,tool.Q), ("citations",self.c,tool.C)]:
            before = {p:digest(p) for p in folder.iterdir()}
            self.reject("拒绝覆盖","split-"+kind,"--template",src,"--out-dir",folder)
            self.reject("拒绝覆盖","merge-"+kind,"--in-dir",folder,"--out",next(folder.glob("*"+src.suffix)))
            self.assertEqual(before,{p:digest(p) for p in folder.iterdir()})


if __name__ == "__main__":
    result = unittest.main(verbosity=2, exit=False).result
    print("socket.events:", len(events), "API=0 CNY=0.00")
    sys.exit(int(bool(events) or not result.wasSuccessful() or bool(result.skipped)))
