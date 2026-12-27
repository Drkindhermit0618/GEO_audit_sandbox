"""SYNTHETIC_REHEARSAL / BRIEFING_AUDIT"""
import cli
import copy, hashlib, json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from briefing_auditor import *

class Rules(unittest.TestCase):
    def test_examples(self):
        for c in CARDS:
            self.assertTrue(audit(c))

    def test_mixed_rehearsal(self):
        card=copy.deepcopy(CARDS[1])
        card["offline_rehearsed"]+="实验已经完成。"
        with self.assertRaises(ValueError):
            audit(card)

    def test_manifest(self):
        files=cli.render()
        raw=files.pop(cli.MANIFEST)
        m=json.loads(raw)
        self.assertEqual(len(raw),m["bytes"])
        sha=m.pop("self_sha256")
        self.assertEqual(sha,hashlib.sha256(cli.encoded(m)).hexdigest())
        for n,b in files.items():
            self.assertEqual(m["files"][n],dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))

    def test_outputs(self):
        f=cli.render()
        self.assertEqual(len(f),5)
        self.assertEqual(f,cli.render())
        for data in f.values():
            self.assertIn(TAG,data.decode())
            self.assertIn(STANDARD,data.decode())
        page=f["briefing_report.html"].decode()
        self.assertIn("default-src 'none'",page)
        self.assertNotRegex(page,r"<script|src=|href=|https?://")

def reject(key,label=None,value=None):
    def test(self):
        card=copy.deepcopy(CARDS[0])
        if label is None:
            if value is None:
                del card[key]
            else:
                card[key]=value
        else:
            card[key][label]=value
        with self.assertRaises(ValueError):
            audit(card)
    return test

for key in (*SECTIONS,*COLUMNS):
    setattr(Rules,"test_missing_"+key,reject(key))
for key,(_, *labels) in SECTIONS.items():
    for label in labels:
        setattr(Rules,"test_empty_"+label,reject(key,label,"  "))
for label,values in {
 "依据":["作者暗示","作者明说或据原文重建"],
 "失效条件":["GPT-4 和 BM25","当材料变化时另选模型"],
 "选文理由":["这篇很有意义","为了学习先进技术和经验"],
 "改动步骤":["谢谢大家欢迎指正","改为探索更好的思路"],
 "删减依据":["所有内容均要展示"],
 "步骤":["验证模型效果"],
 "排除替代解释":["实验结果很好"],
 "结论":["效果提升了 95%","约提升三成左右","提升到零点七五","效果达到三分之二","已经完成全部实验","本组真实实验已完成","离线预演已证明了结果"],
 "未覆盖":["适用所有数据源"],
 "停止条件":["永远持续运行"],
 "导师选择":["请老师谈谈看法？","选哪类？A：校准商业页 B：校准商业页","选哪类？A：校准商业页 B：检查未覆盖页 C：换题",
          "选哪类？怎么做？A：校准商业页 B：更换测试题","先选哪类以及怎么做？A：校准商业页 B：更换测试题",
          "选哪类？A：校准商业页 B：另选测试题，为什么","选哪类？A：一 B：二","选哪类再选谁来做？A：校准商业页 B：更换测试题"],
}.items():
    section=next(k for k,v in SECTIONS.items() if label in v[1:])
    for i,value in enumerate(values):
        setattr(Rules,f"test_cut_{label}_{i}",reject(section,label,value))
for key,val in zip(COLUMNS,("作者完成本组寒假测试","离线预演真实实验已完成","寒假真数据待核，已验证结果")):
    setattr(Rules,"test_boundary_"+key,reject(key,None,val))

class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.out=self.root/"example/out"
        for n in ("cli.py","briefing_auditor.py","rollback.py"):
            shutil.copyfile(Path(__file__).with_name(n),self.root/n)
        self.call("cli.py build")
        self.original=self.read()
        self.assertEqual(self.original,cli.render())

    def call(self,cmd,expected=0):
        args=[sys.executable,"-B","-X","utf8",*cmd.split()]
        r=subprocess.run(args,cwd=self.root,capture_output=True,encoding="utf8",
                         env=dict(os.environ,PYTHONHASHSEED="0"))
        print("\n$",args,"cwd",self.root,"exit",r.returncode,"stdout",r.stdout,"stderr",r.stderr)
        self.assertEqual(r.returncode,expected)
        self.assertIn("socket_events=0",r.stdout)

    def read(self):
        return {p.name:p.read_bytes() for p in self.out.iterdir()}

    def denied(self):
        before=self.read()
        for cmd in ("cli.py verify","cli.py build --force","rollback.py"):
            self.call(cmd,2)
            self.assertEqual(self.read(),before)

    def test_roundtrip(self):
        self.call("cli.py build",2)
        self.call("cli.py build --force")
        self.call("cli.py verify")
        others={"note.txt":b"keep\r\n","other.bin":bytes(range(256))}
        for n,b in others.items():
            (self.out/n).write_bytes(b)
        self.call("rollback.py --dry-run")
        self.assertEqual(self.read(),self.original|others)
        self.call("rollback.py")
        self.assertEqual(self.read(),others)
        self.call("cli.py build")
        self.assertEqual(self.read(),self.original|others)
        for n,b in self.original.items():
            print(n,"before",cli.digest(b),"after",cli.digest(self.read()[n]))
        print("byte identical 5/5; note.txt other.bin unchanged")

    def test_partial(self):
        (self.out/cli.MANIFEST).unlink()
        self.denied()

    def test_hardlink(self):
        link=self.root/"extra"
        link.hardlink_to(self.out/cli.MANIFEST)
        self.assertEqual(link.stat().st_nlink,2)
        self.denied()
        print("hardlink REAL")

    def test_symlink(self):
        target=self.out/cli.MANIFEST
        real=target.rename(self.root/"original")
        try:
            target.symlink_to(real)
        except OSError as e:
            if getattr(e,"winerror",None)!=1314:
                raise
            print("WinError 1314; simulated symlink via lstat")
            real.rename(target)
            old=Path.lstat
            def fake(p):
                if p==target:
                    return os.stat_result((0o120777,*old(p)[1:]))
                return old(p)
            with patch.object(Path,"lstat",fake):
                for action in ("verify","build","rollback"):
                    with self.assertRaisesRegex(ValueError,"链接"):
                        cli.operate(action,force=action=="build",out=self.out)
        else:
            self.assertTrue(target.is_symlink())
            self.denied()
            print("symlink REAL")

def tamper(n):
    def test(self):
        p=self.out/n
        p.write_bytes(self.original[n]+b"!")
        print("tamper",n)
        self.denied()
    return test
for n in cli.render():
    setattr(Lifecycle,"test_tamper_"+n.replace(".","_"),tamper(n))

if __name__=="__main__":
    unittest.main(verbosity=2)
