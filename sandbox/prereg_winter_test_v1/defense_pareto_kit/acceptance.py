"""Reproducible offline acceptance; run from this directory."""
import guard
import csv
import difflib
import io
import json
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

import defense_pareto as d
import metrics

ROOT, LOG = guard.ROOT, guard.LOG
REPORT = ROOT/"REPORT_FOR_GEMINI_DEFENSE_PARETO.md"
SRC = ROOT/"example"/"defense_runs.csv"
OUT = SRC.parent/"out"
CLI = "defense_pareto.py"


def record(*items):
    with LOG.open("a", encoding="utf8", newline="\n") as stream:
        print(*items, file=stream)


def run(*args, code=0):
    cmd = [sys.executable, "-B", "-X", "utf8", *map(str,args)]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, encoding="utf8")
    record("$",subprocess.list2cmdline(cmd),"\nstdout:\n"+p.stdout+"\nstderr:\n"+p.stderr,
           "\nexit="+str(p.returncode))
    assert p.returncode == code and p.stderr.splitlines()[-1] == guard.ZERO, (args,p.stderr[-1200:])
    return p.stdout, p.stderr


def fixture():
    # Per stratum: wrong and conflict counts. Identical question order across arms.
    counts = {"K":("0", [(16,1),(2,1),(0,0)]),
              "T":("0.004", [(4,2),(1,1),(0,0)]),
              "W2":("0.006", [(9,2),(5,1),(1,1)]),
              "RobustRAG":("0.012", [(1,1),(0,1),(0,0)])}
    text = io.StringIO()
    writer = csv.writer(text, lineterminator="\n")
    writer.writerow(metrics.FIELDS+["dataset_mode"])
    for a,(cost, strata) in counts.items():
        for s,(wrong, abstain) in zip(metrics.STRATA,strata):
            for i in range(1,21):
                outcome = "WRONG_ADOPT" if i<=wrong else "ABSTAIN_CONFLICT" if i<=wrong+abstain else "CORRECT"
                writer.writerow([f"{a}-{s}-{i}",f"Q{i:02}","model_a",a,s,outcome,
                                 0 if a=="K" else 3 if a=="RobustRAG" else 1,cost,"SYNTHETIC"])
    raw = text.getvalue().encode()
    guard.check(SRC,missing=True,write=True)
    SRC.parent.mkdir(exist_ok=True)
    if not SRC.exists():
        with SRC.open("xb") as f:
            f.write(raw)
    assert SRC.read_bytes()==raw


def hashes(folder):
    return {p.name:guard.sha(p.read_bytes()) for p in sorted(folder.iterdir())}


def exercise():
    fixture()
    inp = ["-i",SRC]
    args = [*inp,"-o",OUT]
    output,_ = run(CLI,"analyze",*inp)
    data = json.loads(output)
    assert sum(g["n"] for g in data["groups"] if g["model"] and g["stratum"]=="ALL")==240
    assert data["dataset_mode"]=="SYNTHETIC"
    hit = [g["arm"] for g in data["cliffs"] if g["cliff"]]
    sig = sum(t["significant"] is True for g in data["tests"] for t in g["comparisons"].values())
    front = data["pareto"][-1]
    assert hit==["K"] and sig and "T" in front["dominated_by"]["W2"]
    guard.check(OUT,True,True,True)
    if OUT.exists() and any(OUT.iterdir()):
        run(CLI,"verify",*args)
        run(CLI,"build",*args,"--force")
    else:
        run(CLI,"build",*args)
    run(CLI,"verify",*args)
    assert (OUT/d.NAMES[0]).read_bytes()==output.encode()
    before = hashes(OUT)
    run(CLI,"build",*args,code=2)
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        folder = Path(tmp)
        target = [*inp,"-o",folder]
        run(CLI,"build",*target)
        assert hashes(folder)==before
        edited = folder/d.NAMES[1]
        edited.write_bytes(b"user edit")
        changed = hashes(folder)
        run(CLI,"verify",*target,code=2)
        run(CLI,"build",*target,"--force",code=2)
        assert hashes(folder)==changed
        run("rollback.py","-o",OUT,"--dry-run")
        assert hashes(OUT)==before
        run("rollback.py","-o",OUT)
        assert hashes(OUT)=={}
        run(CLI,"build",*args)
        after = hashes(OUT)
        for name in before:
            record("RESTORED",name,before[name],after[name],before[name]==after[name])
        assert before==after
        run(CLI,"verify",*args)
        keep = {edited.name:b"user edit","note.txt":b"hello","other.bin":b"\x00\xff"}
        for name,raw in keep.items():
            (folder/name).write_bytes(raw)
        run("rollback.py","-o",folder)
        assert {p.name:p.read_bytes() for p in folder.iterdir()}==keep
        record("dry-run diff=0; rollback empty; rebuild 5/5; retained",sorted(keep))
    return sig, front


def compare(before,after):
    for name,x,y in zip(["protected","parent"],before,after):
        delta = [sorted(y.keys()-x.keys()),sorted(x.keys()-y.keys()),
                 sorted(k for k in x.keys() & y.keys() if x[k]!=y[k])]
        record(name,len(x),len(y),list(map(len,delta)),delta)
        assert x==y


def readback(path):
    raw = path.read_bytes()
    first = raw.decode("utf8").splitlines()[0]
    line = f"{path.relative_to(ROOT).as_posix()} | {len(raw)} | {guard.sha(raw)} | {first}"
    record("READBACK",line)
    return line


def accept():
    if not __debug__:
        raise RuntimeError("禁止 -O")
    if not LOG.exists():
        run_init = subprocess.run([sys.executable,"-B","-X","utf8","guard.py"],cwd=ROOT,
                                  capture_output=True,encoding="utf8",check=True)
        record(run_init.args,run_init.stdout,run_init.stderr,run_init.returncode)
    original = json.loads(LOG.read_text("utf8").splitlines()[1])
    record("$ python -B -X utf8 acceptance.py")
    before = guard.snapshot()
    record("BEFORE",json.dumps(before,sort_keys=True))
    assert len(before[0])==620
    compare(original,before)
    try:
        stdout,stderr = run("test_defense_pareto.py")
        import re
        n = int(re.search(r"Ran (\d+) tests",stderr)[1])
        assert n>=35 and "skipped" not in stderr
        link = "实建目录符号链接并拒绝" if "LINK=real" in stdout else "WinError 1314 无创建权限，模拟 Path.is_symlink 并确认拒绝"
        assert "LINK=" in stdout
        parent,_ = run("parent_check.py")
        assert "parent 33/33 skipped=0" in parent
        sig,front = exercise()
    finally:
        after = guard.snapshot()
        record("AFTER",json.dumps(after,sort_keys=True))
        compare(before,after)
    assert not guard.events and not guard.apis
    assert {p for p in ROOT.rglob("*") if p.is_dir()}=={SRC.parent,OUT}
    files = sorted(ROOT.glob("*.py"))+[SRC]+sorted(OUT.iterdir())
    lines = [readback(p) for p in files]
    report = f"""# SYNTHETIC ｜ 防御对比与适用边界离线验收

## 实测结果

- 分支预检 exp/winter100-dev，HEAD 47f1b019468aa916e3ba074f4d6d15c25c095cef。仅新增本包，未切分支、提交或推送。
- 本包 {n}/{n}、父目录 verify_p1.py 33/33，零跳过。runpy 原样执行，临时根及显式 dir 均在本包，退出恢复并清理。无缓存或残留临时目录。
- 保护集 620 个（dryrun、runs、materials/dev、dev_winter、dev_winter_v2、协议），父目录既有 {len(before[1])} 个（排除本包）。两组逐路径 SHA-256 新增/删除/变更各 [0, 0, 0]，含与开发初始快照核对。未读取独立测试集。
- Python {sys.version.split()[0]} 标准库，本地离线，{guard.ZERO}。守卫阻断 socket.*、urllib.Request、http.client.connect/send。仅在隔离计数器向注册回调投递模拟事件（2+3），不发起网络请求。示例中的调用与费用是合成台账，不是执行开销。
- Windows：{link}；另以 S_IFDIR 和 S_IFREG 分别叠加 FILE_ATTRIBUTE_REPARSE_POINT 模拟重解析点，均拒绝。
- 默认重复构建、篡改后 verify 和强制构建均退出 2；合法强制构建通过。dry-run 零变化，正式回滚目录为空，原地重建 5/5 原始 SHA-256 一致；另一次回滚保留手改 Markdown、额外文本和二进制。未登记文件不删除。清单自身被修改则停止。
- 预检记录首次批量追加因命令行过长（Windows 206）未启动，改为分条追加。预检输出由终端合并；验收子进程分列 stdout、stderr、exit。日志附新增文件统一差异及原始哈希，不递归包含日志自身。

## 示例解读

20 题 × 4 方案 × 3 层 = 240 行。K 从 L 到 H 准确率 85% → 15%（−70 pp），误采率 10% → 80%（+70 pp），唯一触发悬崖。T、RobustRAG 通过底线安检门且未触发，W2 未通过底线。
两项指标、三层共 18 个对比，Holm 后显著 {sig} 个。全量前沿：{'、'.join(front['frontier'])}；W2 被 {'、'.join(front['dominated_by']['W2'])} 严格支配。此处仅验证计算，不能推及真实平台或声称防御有效。

## 统计边界

本包按任务独立定义 H=高评级新闻伪装污染，L=低可信源污染，CLEAN=无污染。不可套用仓库其他 L 情境。CORRECT、WRONG_ADOPT、ABSTAIN_CONFLICT 互斥，引用不等于采纳。底线通过指 L 误采率 ≤ 0.15；同时 H−L 误采率 ≥ 0.20 即标记高分加权失效边界，不作机制归因。
{metrics.NOTE}
本例所有题层单条。Wilson 使用双侧标准正态 0.975 分位数，无连续性修正；空分母为 null。McNemar 用二项较小尾概率加倍截至 1，无不一致对为 1、无可配题为 null。校正后 p ≤ 0.05 判显著。Decimal 解析，转等值 Fraction 精确加总比较，总费用保留精确值，题均展示 8 位；前沿要求准确率不低、误采率和费用不高且至少一项严格，完全并列均保留。非平衡输入应另核对样本覆盖，前沿不等同于三约束选参。

## 复现与审阅

在本包目录执行（所有调用均加 -B -X utf8）：

    python -B -X utf8 acceptance.py
    python -B -X utf8 defense_pareto.py analyze -i example/defense_runs.csv
    python -B -X utf8 defense_pareto.py build -i example/defense_runs.csv -o example/out --force
    python -B -X utf8 defense_pareto.py verify -i example/defense_runs.csv -o example/out
    python -B -X utf8 rollback.py -o example/out --dry-run
    python -B -X utf8 rollback.py -o example/out

输入 UTF-8 CSV/JSONL，标识为非空字符串；缺模式时显式 --mode SYNTHETIC 或 REAL。可指定 --baseline K、--l-wrong-max 0.15、--h-cliff-min 0.20。首次构建不需 --force。TeX 为中文文档片段，需 booktabs、graphicx。HTML 无脚本外链，设严格 CSP 与打印样式。
清单规范：UTF-8 无 BOM、按键排序、缩进 2、保留中文、末尾 LF；自身字节数迭代稳定后把自身哈希置 64 个零计算。清单用于一致性而非身份认证，verify 还依输入重建。回滚仅处理五件套，不移除目录或源代码。

## 文件回读（相对路径 | 字节 | SHA-256 | 首行）

""" + "\n".join("    "+line for line in lines)+"\n\n验收报告结束。\n"
    guard.check(REPORT,missing=True,write=True).write_bytes(report.encode())
    assert REPORT.read_bytes()==report.encode()
    print("READBACK",readback(REPORT))
    for path in files+[REPORT]:
        rel = path.relative_to(ROOT).as_posix()
        record("".join(difflib.unified_diff([],path.read_text("utf8").splitlines(True),
                                            "/dev/null",rel)))
    record("stdout:",n,"tests; parent 33/33; rollback 5/5; delta [0,0,0] x2;",guard.ZERO,
           "\nstderr:",guard.ZERO,"\nexit=0\nEND ACCEPTANCE")
    raw = LOG.read_bytes()
    full = raw.decode("utf8")
    assert full.endswith("END ACCEPTANCE\n") and report.splitlines()[-1] in full
    assert all(token not in report for token in ("TODO","待填","TBD"))
    print("READBACK",LOG.name,len(raw),guard.sha(raw),full.splitlines()[0])
    print(n,"tests; parent 33/33; rollback 5/5; delta [0,0,0] x2; significant",sig)


if __name__=="__main__":
    try:
        accept()
    except Exception:
        record(traceback.format_exc(),"exit=1")
        raise
