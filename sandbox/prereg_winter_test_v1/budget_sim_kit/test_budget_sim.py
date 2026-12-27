"""离线验收：仅用合成参数和包内临时目录。"""
import sys
sys.dont_write_bytecode = True
events = []


def audit(e, args):
    if e.startswith("socket."):
        events.append(e)
        raise SystemExit(e)


sys.addaudithook(audit)
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch
import budget_sim_cli as b
import rollback
from decimal import Decimal as D


class Budget(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=b.KIT)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root/"out"

    def call(self, cmd="simulate", *args, code=0):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(b.main([cmd,"--out",str(self.out),*args]),code)
        if code:
            return
        self.assertEqual(b.owned(self.out)[0],cmd)
        data = json.loads((self.out/(cmd+".json")).read_bytes())
        self.assertEqual(data["command"],cmd)
        self.assertEqual((data["socket_events"],data["api_calls"],data["paid_cny"]),(0,0,"0.00"))
        self.assertTrue(data["ok"])
        self.assertIn("离线预算",(self.out/(cmd+".md")).read_text("utf8"))
        return data["rows"]

    def test_schema(self):
        for n in (1,50,60,100):
            for m in (1,5,10):
                for f in ("971.51999999999999999","971.52","1000"):
                    ref = b.schema.budget(n,m,"1000",f)
                    got = b.baseline(n,m,D(1000),D(f))
                    ref["estimated_cny"] = [D(str(x)) for x in ref["estimated_cny"]]
                    for k in ("reserve_cny","cap","fuse"):
                        ref[k] = D(str(ref[k]))
                    self.assertEqual(got,ref)

    def test_matrix(self):
        rows = self.call()
        self.assertEqual(len(rows),36)
        self.assertEqual(rows[0]["planned"],19200)
        self.assertEqual(D(rows[0]["estimated_cny"]),D("104.9664"))

    def test_empty(self):
        r = self.call("simulate","--empty","1")[0]
        self.assertEqual((r["skipped"],r["attempts"]),(2400,16800))

    def test_retry_time(self):
        r = self.call("simulate","--retry","0.35","--latency","0.1","--concurrency","7")[0]
        self.assertEqual(r["attempts"],25920)
        self.assertEqual(D(r["seconds"]),D("370.3"))
        self.assertTrue(r["hard_fuse"])
        self.assertFalse(r["projected_fuse"])

    def test_full(self):
        r = self.call("simulate","--max-tokens","16","--profile","full")[0]
        self.assertEqual((r["grade_tokens"],r["output_tokens"]),(64,16))

    def test_price(self):
        self.assertFalse(self.call("simulate","--max-tokens","3101")[0]["price_ok"])

    def test_compare(self):
        rows = self.call("compare-plans")
        self.assertEqual([r["n"] for r in rows],[100,60,50]*2)
        self.assertEqual(rows[0]["first_retry_pct"],3)
        self.assertEqual(rows[-3]["first_multiplier"],2)
        self.assertEqual(D(rows[0]["marginal_cny"]),D("1.049664"))
        self.assertEqual(D(rows[-3]["worst_cny"]),D("3886.08"))

    def test_stress(self):
        rows = self.call("stress-gate")
        self.assertEqual(len({r["case"] for r in rows}),30)
        for r in rows:
            self.assertEqual(r["expected"],r["actual"],r)

    def test_limits(self):
        r = self.call("simulate","--fuse","971.52")[0]
        self.assertTrue(r["baseline"]["gate"] and r["hard_fuse"])

    def test_invalid(self):
        for opt,x in [("retry","NaN"),("empty","1.1"),("multiplier","11"),("questions","0")]:
            self.call("simulate","--"+opt,x,code=2)
        self.assertFalse(self.out.exists())

    def test_force(self):
        self.call()
        self.call(code=2)
        self.call("simulate","--force","--questions","60")
        self.call("compare-plans","--force",code=2)

    def test_unregistered(self):
        self.out.mkdir()
        f = self.out/"simulate.json"
        f.write_bytes(b"manual")
        self.call("simulate","--force",code=2)
        self.assertEqual(f.read_bytes(),b"manual")

    def test_changed(self):
        self.call()
        (self.out/"simulate.md").write_bytes(b"edited")
        self.call("simulate","--force",code=2)

    def test_modified_manifest(self):
        self.call()
        m = self.out/b.MANIFEST
        m.write_bytes(m.read_bytes()+b" ")
        self.call("simulate","--force",code=2)
        self.assertEqual(rollback.main(["--out",str(self.out)]),2)
        self.assertTrue(m.exists())

    def test_escape(self):
        self.out = self.root/".."/"escape"
        self.call(code=2)
        self.assertEqual(rollback.main(["--out",str(self.out)]),2)

    def test_manifest_escape(self):
        self.call()
        p = self.out/b.MANIFEST
        p.write_bytes(p.read_bytes().replace(b"simulate.md",b"../evil"))
        self.assertEqual(rollback.main(["--out",str(self.out)]),2)

    def test_link(self):
        try:
            self.out.symlink_to(self.root,target_is_directory=True)
        except OSError as exc:
            if getattr(exc,"winerror",None)!=1314:
                raise
            print("WinError 1314: 模拟 is_symlink")
            real = Path.is_symlink
            with patch.object(Path,"is_symlink",lambda p:p==self.out or real(p)):
                self.assertRaises(ValueError,b.folder,str(self.out))
                self.assertEqual(rollback.main(["--out",str(self.out)]),2)
        else:
            print("真实符号链接")
            self.assertRaises(ValueError,b.folder,str(self.out))
            self.assertEqual(rollback.main(["--out",str(self.out)]),2)
            self.out.unlink()

    def test_rollback_copy(self):
        sources = {}
        for file in b.KIT.glob("*.py"):
            sources[file.name] = b.sha(file)
            shutil.copyfile(file,self.root/file.name)

        def snapshot():
            return {p.relative_to(self.root).as_posix():b.sha(p) for p in self.root.rglob("*") if p.is_file()}

        def run(script,*args):
            cmd = [sys.executable,"-B","-X","utf8",script,*args,"--out","out"]
            proc = subprocess.run(cmd,cwd=self.root,env=dict(os.environ,PYTHONPATH=str(b.KIT.parent)),
                                  capture_output=True,encoding="utf8")
            print(cmd,proc.returncode,proc.stdout,proc.stderr)
            self.assertEqual(proc.returncode,0)

        run("budget_sim_cli.py","simulate","--questions","1","--profile","normal","--retry","0")
        before = snapshot()
        run("rollback.py","--dry-run")
        self.assertEqual(before,snapshot())
        run("rollback.py")
        print("SHA256 original",sources,"restored",snapshot(),"identical",sources==snapshot())
        self.assertEqual(sources,snapshot())
        self.call()
        f = self.out/"simulate.md"
        f.write_bytes(b"manual")
        run("rollback.py")
        self.assertEqual(f.read_bytes(),b"manual")
        self.assertFalse((self.out/"simulate.json").exists())
        self.assertEqual(sources,{p.name:b.sha(p) for p in self.root.glob("*.py")})

    def test_zero_socket(self):
        self.assertEqual(events+b.events,[])


if __name__=="__main__":
    result = unittest.main(verbosity=2,exit=False).result
    print("socket.events:",len(events))
    sys.exit(int(bool(events or result.skipped) or not result.wasSuccessful()))
