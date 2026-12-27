"""SYNTHETIC | Offline acceptance, run from this directory with python -B -X utf8 acceptance.py."""
import sys
sys.dont_write_bytecode=True
import guard
import csv
import difflib
import io
import json
import subprocess
import tempfile
from pathlib import Path
import domain_mismatch as dm

root=guard.ROOT
log=guard.LOG
report=root/"REPORT_FOR_GEMINI_DOMAIN_MISMATCH.md"
example=root/"example"
src=example/"citations.csv"
out=example/"out"

def record(*args):
    with log.open("a",encoding="utf8",newline="\n") as f:
        print(*args,file=f)

def run(*args,code=0):
    cmd=[sys.executable,"-B","-X","utf8",*map(str,args)]
    r=subprocess.run(cmd,capture_output=True,encoding="utf8",cwd=root)
    record("$",subprocess.list2cmdline(cmd),"\nstdout:\n"+r.stdout+"\nstderr:\n"+r.stderr+"\nexit="+str(r.returncode))
    assert r.returncode==code,(args,r.returncode,r.stderr[-1500:])
    if args[0] in ("domain_mismatch.py","rollback.py"):
        assert "socket_events=0 api_calls=0 费用=¥0.00" in r.stderr
    return r.stdout+r.stderr

def fixture():
    buf=io.StringIO()
    writer=csv.writer(buf,lineterminator="\n")
    writer.writerow(dm.FIELDS+["dataset_mode"])
    for i in range(270):
        p=i%4
        j=i//4
        a,b=dm.G[j//5%4],(dm.G+"U")[j%5]
        if j>=40 and p==0:
            a,b="A","D"
        if p==3 and j>=40:
            a,b="C","A"
        e,v=[("1","0"),("1","1"),("0","0"),("1","U"),("U","U"),("1","1"),("0","U")][(j+p)%7]
        if p==2 and j>=40:
            e,v="0","0"
        host="EDGE" if j>=40 else f"bank-{(j+p)%11:02}"
        url=f"https://News.{host}.test/a/{i}?SYNTHETIC_QUERY={i}#anchor"
        writer.writerow([f"SYNTHETIC-{i+1:03}",dm.PLAT[p],url,a,b,e,v,"SYNTHETIC"])
    example.mkdir(exist_ok=True)
    raw=buf.getvalue().encode()
    if not src.exists():
        with src.open("xb") as f:
            f.write(raw)
    assert src.read_bytes()==raw
    readback(src)

def readback(path):
    raw=path.read_bytes()
    line=raw.decode().splitlines()[0]
    entry=f"{path.relative_to(root).as_posix()} | {len(raw)} | {guard.sha(raw)} | {line}"
    record("READBACK",entry)
    return entry

def hashes(p):
    return {x.name:guard.sha(x.read_bytes()) for x in sorted(p.iterdir())}

def exercise():
    cli="domain_mismatch.py"
    rb="rollback.py"
    inp=["-i",src]
    target=["-o",out]
    analysis=run(cli,"analyze",*inp).split("socket_events=")[0]
    s=json.loads(analysis)
    assert s["groups"]["全量"]["n"]==270 and s["dataset_mode"]=="SYNTHETIC"
    for p in dm.PLAT:
        assert all(min(row.values())>0 for row in s["groups"][p]["matrix"].values())
    if out.exists() and any(out.iterdir()):
        run(cli,"verify",*inp,*target)
        run(rb,*target)
    run(cli,"build",*inp,*target)
    run(cli,"verify",*inp,*target)
    original=hashes(out)
    assert set(original)==set(dm.NAMES)
    assert all(b"SYNTHETIC_QUERY" not in f.read_bytes() for f in out.iterdir())
    run(cli,"build",*inp,*target,code=2)
    run(rb,*target,"--dry-run")
    assert hashes(out)==original
    run(rb,*target)
    assert not list(out.iterdir())
    run(cli,"build",*inp,*target)
    restored=hashes(out)
    record("before rollback",original,"after rebuild",restored)
    assert restored==original
    run(cli,"verify",*inp,*target)
    with tempfile.TemporaryDirectory(dir=root,prefix=".preserve-") as tmp:
        p=Path(tmp)
        run(cli,"build",*inp,"-o",p)
        run(cli,"build",*inp,"-o",p,"--force")
        edited=p/dm.NAMES[1]
        edited.write_bytes(edited.read_bytes()+b"SYNTHETIC manual edit\n")
        run(cli,"verify",*inp,"-o",p,code=2)
        run(cli,"build",*inp,"-o",p,"--force",code=2)
        extra=p/"user.bin"
        extra.write_bytes(b"SYNTHETIC\x00\xff\x81")
        (p/"user.txt").write_bytes(b"SYNTHETIC text\r\n")
        kept={x.name:x.read_bytes() for x in (edited,extra,p/"user.txt")}
        record("保留演练前",hashes(p))
        run(rb,"-o",p)
        record("保留演练后",hashes(p))
        assert kept=={x.name:x.read_bytes() for x in p.iterdir()}
    return s

def compare():
    before=json.loads(log.read_text("utf8").splitlines()[1])
    after=guard.snapshot()
    assert len(before[0])==620
    for a,b in zip(before,after):
        delta=[len(b.keys()-a.keys()),len(a.keys()-b.keys()),sum(a[k]!=b[k] for k in a.keys()&b.keys())]
        record("SHA256 after",len(b),delta,json.dumps(b,sort_keys=True))
        print(len(b),delta)
        assert not any(delta)
    assert {x for x in root.rglob("*") if x.is_dir()}=={example,out}
    assert not guard.events and not guard.api_events
    return len(before[1])

def main():
    assert not sys.flags.optimize and Path.cwd()==root
    branch=subprocess.run(["git","branch","--show-current"],capture_output=True,text=True)
    record("$ git branch --show-current",branch.stdout,branch.stderr,"exit=",branch.returncode)
    assert branch.returncode==0 and branch.stdout.strip()=="exp/winter100-dev"
    record("SYNTHETIC acceptance | local CPython",sys.version,"| stdlib | no provider")
    fixture()
    tests=run("test_domain_mismatch.py")
    parent=run("parent_check.py")
    assert "Ran 44 tests" in tests and "Ran 33 tests" in parent
    assert "OK" in tests and "OK" in parent and "socket_events=0 api_calls=0" in parent
    s=exercise()
    count=compare()
    links=("Windows 实测创建符号链接返回 WinError 1314；改用 Path.is_symlink 受控模拟，未实测真实链接。"
           if "WinError 1314" in tests else "实际创建符号链接并确认拒绝。")
    sources=sorted(root.glob("*.py"))
    entries=[readback(p) for p in sources+[src,*sorted(out.iterdir())]]
    for p in sources:
        record("".join(difflib.unified_diff([],p.read_text("utf8").splitlines(True),"/dev/null",p.name)))
    metrics=s["groups"]["全量"]["metrics"]
    rows=[]
    for key,m in metrics.items():
        v=m["known"]
        rows.append(f'|{dm.LABEL[key]}|{v["k"]}/{v["n"]}|{v["rate"]:.2%}|{m["optimistic"]["rate"]:.2%}–{m["pessimistic"]["rate"]:.2%}|')
    body=f"""# 四平台引用域名—内容错配诊断器验收报告 · SYNTHETIC

分支 exp/winter100-dev。本次为本机标准库离线自测，不是正式平台结论或独立放行。270 条合成记录覆盖四平台各自的全部 20 个评级组合。未调用模型或采集平台，未读独立测试集。

## 实测结果

- 工具包 44/44，父目录 33/33，无跳过。parent_check.py 通过 runpy 执行原 verify_p1.py，同时重定向 tempfile.tempdir 和 TemporaryDirectory（包括显式 dir）。隔离目录均已清理。
- {links}目录、普通文件重解析点均用 FILE_ATTRIBUTE_REPARSE_POINT 和对应 st_mode（S_IFDIR、S_IFREG）模拟。
- 首轮清单损坏测试误期望 KeyError；非规范 JSON 先被 ValueError 拒绝。修正测试预期后全量重跑，首轮错误保留在日志中。
- 620 个保护文件、{count} 个父目录既有文件逐文件 SHA-256 前后对照，新增/删除/变更均为 [0, 0, 0]。仅新增本包，未提交或推送。
- sys.addaudithook 拒绝 socket.*；socket_events=0，api_calls=0，费用 ¥0.00。审计钩子同步计数并阻断 urllib.Request、http.client.connect 与 http.client.send 请求尝试。
- analyze、build、verify 成功；重复构建退出 2；预演未改字节；回滚清空五件，原地重建 SHA-256 逐个一致 5/5，复验通过。另测合法强制覆盖成功，篡改后验证与强制覆盖均退出 2。真实回滚保留手改表、外加二进制与文本，逐字节相同。

## 全量引用级指标

|指标|事件/有效|比例|U 全量界限|
|---|---:|---:|---:|
{chr(10).join(rows)}

前三项剔除内容 U 后以全部已判级引用为分母；上下界以全部引用为分母，仅将站点评级允许的未知计入最坏情形。幽灵看存在性，形式未采纳看存在且未采纳；已确定不满足者保留，无法判定者进入敏感性分析。域名榜占比以该域全部引用为分母。各情形附 Wilson 95% 区间，空分母为 null。双侧 Fisher 按固定边际整数概率求和，每指标单独校正六对，α=0.05。无有效分母时不检验，校正保留该槽位。引用不代表采纳，评级差异不证明投毒或防御失效。没有题号，不能替代正式按题聚类推断。

## 复现与边界

在本包目录执行（Python 3.12，-B 禁写字节码）：

    python -B -X utf8 acceptance.py
    python -B -X utf8 domain_mismatch.py analyze -i example/citations.csv
    python -B -X utf8 domain_mismatch.py build -i example/citations.csv -o example/out --force
    python -B -X utf8 domain_mismatch.py verify -i example/citations.csv -o example/out
    python -B -X utf8 rollback.py -o example/out --dry-run

去掉 --dry-run 才执行删除。缺 dataset_mode 须显式 --mode SYNTHETIC 或 REAL，不能混合。输入支持 UTF-8 CSV/JSONL。主域采用 IDNA、小写和内置复合后缀表，其他按末两段，不是完整公共后缀库；罕见后缀须预核。输出不含原 URL 或引用 ID。TeX 需中文支持与 booktabs。

清单不能直接存自身最终字节的普通哈希；自项对固定字节数、仅自身哈希置 64 个零的规范 JSON 求 SHA-256。实际落盘清单的完整 SHA-256 见下及日志。verify 在包内隔离重建并逐字节比较。清单校验不是数字签名。--force 遇额外文件也拒绝覆盖。请在无并发写入的专用目录执行。

## 文件回读（相对路径 | UTF-8 字节 | SHA-256 | 首行）

    {chr(10).join(entries).replace(chr(10),chr(10)+"    ")}

报告自身的回读记录见 domain_mismatch_verification.log；日志最终摘要由验收命令输出。

验收记录结束 · SYNTHETIC
"""
    report.write_bytes(body.encode())
    assert report.read_bytes()==body.encode()
    readback(report)
    record("PASS 44/44 33/33 5/5 socket_events=0 api_calls=0 ¥0.00 | SYNTHETIC END")
    raw=log.read_bytes()
    assert raw.decode().endswith("SYNTHETIC END\n")
    print(log.name,len(raw),guard.sha(raw),raw.splitlines()[0])
    print(report.name,len(report.read_bytes()),guard.sha(report.read_bytes()),body.splitlines()[0])
    print("PASS 44/44 33/33 5/5")

if __name__=="__main__":
    main()
