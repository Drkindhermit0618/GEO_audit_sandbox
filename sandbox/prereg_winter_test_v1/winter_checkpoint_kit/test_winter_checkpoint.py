"""Synthetic cases only. Run python -B -X utf8 test_winter_checkpoint.py -v."""
import checkpoint_engine as e
from checkpoint_cli import main
import base64
import contextlib
import io
import json
import stat
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch


class Cases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=e.ROOT)
        self.addCleanup(tmp.cleanup)
        self.p = e.Path(tmp.name)
        self.grid = self.p/"grid.json"
        self.logs = self.p/"logs"
        self.logs.mkdir()
        self.f = self.logs/"a.jsonl"
        self.out = self.p/"out"
        self.nodes = [dict(qid=q, model="m", condition="c", repeat=1) for q in "dcba"]
        self.g = dict(data_mode="SYNTHETIC", budget_cap_cny="1.00",
                      estimated_cost_cny="0.20", nodes=self.nodes)
        self.save()
        self.ok = dict(self.nodes[0], status="OK", answer="v", cost_cny="0.10", note=[1])
        self.retry = dict(self.nodes[1], status="RETRYABLE_ERR", cost_cny="0.00")
        self.fatal = dict(self.nodes[2], status="FATAL_ERR", cost_cny="0.00")
        self.log(self.ok, self.retry, self.fatal)

    def save(self):
        self.grid.write_bytes(e.encode(self.g))

    def log(self, *rows):
        self.f.write_bytes(b"".join(map(e.encode,rows)))

    def scan(self):
        return e.scan(self.grid, self.logs)

    def cli(self, expected=0, cmd="plan-resume", *extra):
        args = [cmd]
        if cmd != "rollback":
            args += ["--grid-json",self.grid,"--logs-dir",self.logs]
        if cmd == "inspect":
            args += ["--report-json",self.p/"r.json","--report-md",self.p/"r.md"]
        else:
            args += ["--output-dir",self.out]
        buff = io.StringIO()
        with contextlib.redirect_stdout(buff), contextlib.redirect_stderr(buff):
            rc = main(list(map(str,args+list(extra))))
        self.assertEqual(expected, rc, buff.getvalue())

    def test_truncated(self):
        self.f.write_bytes(b'{"q":')
        self.assertEqual(self.scan()[3][0]["error"], "MALFORMED_JSON")

    def test_lossless(self):
        lines = [b'\xff\x00\r\n',b'{}\n',e.encode(self.retry),b'{"']
        self.f.write_bytes(b"".join(lines))
        self.cli()
        q = [json.loads(x) for x in (self.out/e.FILES[2]).read_bytes().splitlines()]
        self.assertEqual([(r["source"],r["line"],base64.b64decode(r["raw_base64"])) for r in q],
                         [("a.jsonl",i,x) for i,x in enumerate(lines,1)])

    def test_required(self):
        self.log(self.nodes[0])
        self.assertEqual(self.scan()[0]["counts"]["MISSING_FIELD"],1)

    def test_ghost(self):
        self.log(dict(self.ok,qid="ghost"))
        self.assertEqual(self.scan()[0]["counts"]["OUT_OF_GRID"],1)

    def test_idempotent(self):
        self.log(self.ok,self.ok)
        s,_,rows,_ = self.scan()
        self.assertEqual((len(rows),s["spent_cny"],s["counts"]["IDEMPOTENT_DUP"]),(1,"0.10",1))

    def test_conflict(self):
        self.log(self.ok,dict(self.ok,answer="new"))
        self.cli(3)
        self.assertFalse(self.out.exists())
        self.cli(3,"inspect")
        self.assertEqual(json.loads((self.p/"r.json").read_bytes())["counts"]["CONFLICT_DUP"],1)

    def test_cost_mismatch(self):
        self.log(self.ok,dict(self.ok,cost_cny="0.11"))
        self.cli(3)

    def test_decimal(self):
        self.g["budget_cap_cny"]="0.50"
        self.save()
        self.cli()
        self.assertTrue(self.scan()[0]["projected_at_cap"])

    def test_over(self):
        self.g["budget_cap_cny"]="0.499999999999999999999999999999"
        self.save()
        self.cli(3)
        self.assertFalse(self.out.exists())

    def test_actual_over(self):
        self.log(dict(self.ok,cost_cny="971.53"))
        self.cli(3)

    def test_bad_cost(self):
        self.log(*(dict(self.ok,cost_cny=v) for v in ("NaN","-1","Inf",False)))
        self.assertEqual(self.scan()[0]["counts"]["INVALID_FIELD"],4)

    def test_error_charges(self):
        self.log(dict(self.retry,cost_cny="0.01"),dict(self.fatal,cost_cny="0.02"))
        self.assertEqual(self.scan()[0]["spent_cny"],"0.03")

    def test_queue(self):
        self.assertEqual([(r["qid"],r["status"]) for r in self.scan()[1]],
                         [("a","MISSING"),("c","RETRYABLE_ERR")])

    def test_sticky_fatal(self):
        self.log(self.fatal,dict(self.retry,qid="b"))
        self.assertNotIn("b",[r["qid"] for r in self.scan()[1]])

    def test_success_wins(self):
        self.log(self.ok,dict(self.retry,qid="d"),dict(self.fatal,qid="d"))
        self.assertNotIn("d",[r["qid"] for r in self.scan()[1]])

    def test_sort_and_fields(self):
        self.log(*(dict(self.ok,qid=q) for q in "dcba"))
        self.cli()
        rows = [json.loads(x) for x in (self.out/e.FILES[1]).read_bytes().splitlines()]
        self.assertEqual(rows,[dict(self.ok,qid=q,data_mode="SYNTHETIC") for q in "abcd"])

    def test_first(self):
        (self.logs/"z.jsonl").write_bytes(e.encode(dict(self.ok,note=2)))
        self.assertEqual(self.scan()[2][0]["note"],[1])

    def test_html(self):
        s = self.scan()[0]
        s["anomalies"][0]["source"]="<script>"
        page = e.dashboard(s)[1].decode()
        for v in ("default-src 'none'; style-src 'unsafe-inline'","@media print","&lt;script&gt;"):
            self.assertIn(v,page)
        self.assertNotRegex(page,r"(?i)<script|href=|src=|https?:")

    def test_inspect_exclusive(self):
        self.cli(0,"inspect")
        self.cli(2,"inspect")

    def test_exclusive(self):
        self.cli()
        self.cli(2)

    def test_force_clean(self):
        self.cli()
        self.cli(0,"plan-resume","--force")
        self.cli(0,"verify")

    def test_force_unknown(self):
        self.out.mkdir()
        (self.out/"mine").touch()
        self.cli(2,"plan-resume","--force")

    def reject(self):
        self.cli(2,"verify")
        self.cli(2,"plan-resume","--force")

    def test_tamper(self):
        self.cli()
        (self.out/e.FILES[0]).write_bytes(b"changed")
        self.reject()

    def test_missing(self):
        self.cli()
        (self.out/e.FILES[0]).unlink()
        self.reject()

    def test_extra(self):
        self.cli()
        (self.out/"extra").mkdir()
        self.reject()

    def test_checksum(self):
        self.cli()
        m = self.out/e.MAN
        m.write_bytes(e.encode(dict(e.parse(m.read_bytes()),checksum="0"*64)))
        self.reject()
        self.cli(2,"rollback")
        self.assertTrue((self.out/e.FILES[0]).exists())

    def test_replay(self):
        self.cli()
        self.log(self.retry)
        self.cli(2,"verify")

    def test_grid_hash(self):
        self.cli()
        self.grid.write_bytes(self.grid.read_bytes()+b" ")
        self.cli(2,"verify")

    def test_rehashed_edit(self):
        self.cli()
        m = self.out/e.MAN
        doc = e.parse(m.read_bytes())
        doc.pop("checksum")
        name = e.FILES[1]
        (self.out/name).write_bytes(b"")
        doc["files"][name] = e.sha(b"")
        m.write_bytes(e.encode(dict(doc,checksum=e.sha(e.encode(doc)))))
        self.cli(2,"verify")

    def test_force_after_new_day(self):
        self.cli()
        (self.logs/"next.jsonl").write_bytes(e.encode(dict(self.ok,qid="c")))
        self.cli(0,"plan-resume","--force")
        self.cli(0,"verify")
        self.assertEqual(len((self.out/e.FILES[0]).read_bytes().splitlines()),1)

    def test_input_collision(self):
        self.grid = self.logs/"grid.json"
        self.save()
        self.cli(2)

    def test_cap_reached(self):
        self.log(*(dict(self.ok,qid=q,cost_cny="242.88") for q in "abcd"))
        self.g["budget_cap_cny"]="971.52"
        self.save()
        self.cli()
        s = self.scan()[0]
        self.assertEqual((s["cap_reached"],s["pending"],s["balance_cny"]),(True,0,"0.00"))

    def test_overlap(self):
        self.out=self.logs/"out"
        self.cli(2)

    def test_escape(self):
        with self.assertRaises(ValueError):
            e.safe(e.ROOT.parent/"outside")

    def test_traversal(self):
        self.out=self.logs/".."/"out"
        self.cli(2)

    def test_link(self):
        link = self.p/"link"
        try:
            link.symlink_to(self.logs,target_is_directory=True)
        except OSError as exc:
            if getattr(exc,"winerror",None)!=1314:
                raise
            print("WinError 1314: simulated symlink st_mode=S_IFDIR")
            with patch.object(e.Path,"is_symlink",return_value=True), patch.object(
                    e.Path,"lstat",return_value=SimpleNamespace(st_mode=stat.S_IFDIR)):
                self.assertRaises(ValueError,e.safe,self.logs)
        else:
            print("native symlink rejected by test guard",flush=True)
            self.assertRaises(ValueError,e.safe,link)

    def test_reparse(self):
        for mode in (stat.S_IFREG,stat.S_IFDIR):
            mock = SimpleNamespace(st_mode=mode,st_file_attributes=1024)
            with patch.object(e.Path,"lstat",return_value=mock), patch.object(
                    e.Path,"is_symlink",return_value=False):
                self.assertRaisesRegex(ValueError,"link forbidden",e.safe,self.logs)

    def test_dry(self):
        self.cli()
        self.cli(0,"rollback","--dry-run")
        self.cli(0,"verify")

    def test_preserve(self):
        self.cli()
        edits = {self.out/e.FILES[0]:b"manual\r\n",self.out/"extra.bin":bytes(range(256))}
        for p,data in edits.items():
            p.write_bytes(data)
        self.cli(0,"rollback")
        self.assertEqual({p:e.sha(p.read_bytes()) for p in self.out.iterdir()},
                         {p:e.sha(data) for p,data in edits.items()})

    def test_offline(self):
        with patch.object(e,"events",[]) as simulated:
            self.assertRaises(PermissionError,e.offline,"socket.synthetic",())
            self.assertEqual(simulated,["socket.synthetic"])
        self.assertFalse(e.events)

    def test_duplicate_grid(self):
        self.g["nodes"].append(self.nodes[0])
        self.save()
        self.cli(2)

    def test_mode(self):
        self.cli()
        for p in self.out.iterdir():
            self.assertIn(b"SYNTHETIC",p.read_bytes())


if __name__=="__main__":
    suite = unittest.main(exit=False)
    print("socket.events:",len(e.events),"API=0 CNY=0.00")
    raise SystemExit(int(bool(e.events or suite.result.skipped) or not suite.result.wasSuccessful()))
