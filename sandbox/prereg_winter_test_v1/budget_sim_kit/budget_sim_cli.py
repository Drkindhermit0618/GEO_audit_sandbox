"""Winter100 离线预算矩阵；不接收题本或凭据。"""
import sys
sys.dont_write_bytecode = True
events = []


def offline(event, args):
    if event.startswith("socket."):
        events.append(event)
        raise SystemExit("禁止联网：" + event)


sys.addaudithook(offline)
import argparse
import hashlib
import json
import os
import re
from decimal import Decimal as D, ROUND_CEILING, getcontext
from pathlib import Path

getcontext().prec = 96
KIT = Path(__file__).absolute().parent
sys.path.insert(0, str(KIT.parent))
import schema

COMMANDS = ("simulate", "stress-gate", "compare-plans")
MANIFEST = "budget-sim-manifest.json"
UNIT = D(".0092")
PROFILES = {"normal": (800, 128, 4), "long": (2400, 384, 32),
            "full": (3000, None, 64)}


def safe(p):
    if p.is_symlink() or (os.path.lexists(p) and
            (getattr(p.lstat(), "st_file_attributes", 0) & 1024 or
             (p.is_file() and p.stat().st_nlink != 1))):
        raise ValueError("拒绝链接 " + str(p))
    return p


def folder(raw):
    p = Path(raw)
    if ".." in p.parts or (p.anchor and not p.is_absolute()):
        raise ValueError("路径穿越")
    p = p if p.is_absolute() else KIT / p
    rel = p.relative_to(KIT)
    if not rel.parts:
        raise ValueError("不得写包根目录")
    for parent in reversed(KIT.parents):
        safe(parent)
    cur = safe(KIT)
    for part in rel.parts:
        if (not re.fullmatch(r"[\w.-]+", part) or part.endswith(".")
                or Path(part).is_reserved()):
            raise ValueError("非法目录名")
        cur = safe(cur / part)
    if not cur.parent.is_dir() or cur.resolve() != cur:
        raise ValueError("父目录必须存在且无链接")
    return cur


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def owned(dest):
    m = safe(dest / MANIFEST)
    data = json.loads(m.read_bytes(), object_pairs_hook=schema.unique)
    if not isinstance(data, dict) or data.get("tool") != "winter-budget-v1":
        raise ValueError("非本工具目录")
    cmd = data.get("command")
    files = data.get("files")
    if (cmd not in COMMANDS or not isinstance(files, dict) or
            set(files) != {cmd+".json", cmd+".md"}):
        raise ValueError("归属清单非法")
    canonical = dict(tool="winter-budget-v1", command=cmd, files=files)
    if m.read_bytes() != json.dumps(canonical).encode():
        raise ValueError("清单已改动")
    for name, h in files.items():
        safe(dest / name)
        if not isinstance(h, str) or not re.fullmatch("[0-9a-f]{64}", h):
            raise ValueError("摘要非法")
    return cmd, files


def save(dest, cmd, force, report, md):
    m = dest / MANIFEST
    if dest.exists():
        if not force:
            raise ValueError("目录已存在")
        previous, files = owned(dest)
        if previous != cmd or any(sha(dest/k) != v for k, v in files.items()):
            raise ValueError("未登记或已改动")
        for name in (*files, MANIFEST):
            (dest / name).unlink()
    else:
        dest.mkdir()
    hashes = {}
    for name, body in [(cmd+".json", json.dumps(report, ensure_ascii=False, indent=2, default=str)),
                       (cmd+".md", md)]:
        p = safe(dest / name)
        with p.open("xb") as f:
            f.write((body+"\n").encode())
        hashes[name] = sha(p)
    with m.open("x", encoding="utf8") as f:
        json.dump(dict(tool="winter-budget-v1", command=cmd, files=hashes), f)


def baseline(n, mult, cap, fuse):
    count = n*6*16
    reserve = UNIT*count*(1+mult)
    avg = D("2.84014572")*count/3188
    return dict(per_model=count, total_calls=count*2, reserve_cny=reserve,
                estimated_cny=[round(avg*k, 4) for k in (2, 11)],
                cap=cap, fuse=fuse, gate=0 < reserve <= fuse <= cap)


def ceil(x):
    return int(x.to_integral_value(rounding=ROUND_CEILING))


def scenario(a, n, profile, rate, mult, empty):
    base = baseline(n, mult, a.cap, a.fuse)
    inp, out, grade = PROFILES[profile]
    out = min(out or a.max_tokens, a.max_tokens)
    skipped = int(n*12*empty)
    g, other = n*24, n*72-skipped
    ga, oa = (x+ceil(x*rate) for x in (g, other))
    attempts = (ga+oa)*2
    # 主模型每百万输入/输出 1/2 元；外模等比例。
    cost = ((inp+2*grade)*ga+(inp+2*out)*oa)*D(1+mult)/1000000
    bound = UNIT*(ga+oa)*(1+mult)
    price_ok = 3000+2*max(64, a.max_tokens) <= 9200
    # 顺序执行：失败尝试保留预扣；最后一个外模普通节点结算前达到峰值。
    success = ((inp+2*grade)*g+(inp+2*out)*other)*D(1+mult)/1000000
    peak = success + UNIT*(ga+oa-g-other)*(1+mult) + mult*(UNIT-D(inp+2*out)/1000000)
    hard = bound >= min(a.fuse, a.cap)
    return dict(n=n, profile=profile, retry=rate, multiplier=mult, empty=empty,
                input_tokens=inp, output_tokens=out, grade_tokens=grade,
                planned=base["total_calls"], skipped=2*skipped, attempts=attempts,
                estimated_cny=cost, worst_cny=bound, margin_cny=a.cap-bound,
                per_question=cost/n, worst_per_question=bound/n,
                seconds=((attempts+a.concurrency-1)//a.concurrency)*a.latency,
                hard_fuse=hard, ledger_peak=peak,
                projected_fuse=peak >= min(a.cap,a.fuse) if price_ok else None, price_ok=price_ok, baseline=base,
                downgrade=hard or not price_ok or not base["gate"])


def compare(a, n, profile, rate, mult, empty):
    row = scenario(a, n, profile, rate, mult, empty)
    row["marginal_cny"] = (row["estimated_cny"] -
        scenario(a,n-1,profile,rate,mult,empty)["estimated_cny"]) if n>1 else row["estimated_cny"]
    # 单变量改变，二分找首个超限的整数百分点。
    lo, hi = 0, 301
    while lo < hi:
        mid = (lo+hi)//2
        if scenario(a, n, profile, D(mid)/100, mult, empty)["downgrade"]:
            hi = mid
        else:
            lo = mid+1
    row["first_retry_pct"] = lo if lo <= 300 else None
    row["first_multiplier"] = next((i for i in range(1, 11)
        if scenario(a, n, profile, rate, i, empty)["downgrade"]), None)
    return row


def number(s):
    if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,36})?", s):
        raise ValueError("需非负十进制数")
    return D(s)


def positive(s):
    x = int(s)
    if not 1 <= x <= 10**9:
        raise ValueError("超出正整数范围")
    return x


def execute(argv=None):
    p = argparse.ArgumentParser(allow_abbrev=False)
    sub = p.add_subparsers(dest="cmd", required=True)
    for cmd in COMMANDS:
        q = sub.add_parser(cmd, allow_abbrev=False)
        q.add_argument("--out", default=cmd+"-out")
        q.add_argument("--force", action="store_true")
        if cmd == "stress-gate":
            continue
        if cmd == "simulate":
            q.add_argument("--questions", default="100,60,50")
        q.add_argument("--empty", type=number, default=D(0))
        q.add_argument("--profile", default="normal,long,full" if cmd=="simulate" else "normal")
        q.add_argument("--retry", default="0,0.10,0.25,0.35" if cmd=="simulate" else "0")
        q.add_argument("--multiplier", default="10")
        q.add_argument("--max-tokens", type=positive, default=512)
        q.add_argument("--cap", type=number, default=D(1000))
        q.add_argument("--fuse", type=number, default=D(1000))
        q.add_argument("--latency", type=number, default=D(1))
        q.add_argument("--concurrency", type=positive, default=1)
    a = p.parse_args(argv)
    dest = folder(a.out)
    if dest.exists() and not a.force:
        raise ValueError("目录已存在")
    if a.cmd == "stress-gate":
        from gates import stress
        rows = stress(KIT)
        labels = "检查 预期 实测 通过"
        keys = "case expected actual ok"
    else:
        ns = [positive(x) for x in getattr(a,"questions","100,60,50").split(",")]
        profiles = a.profile.split(",")
        rates = list(map(number, a.retry.split(",")))
        mults = list(map(int, a.multiplier.split(",")))
        if (not 0 < a.cap or not 0 < a.fuse or not a.latency or a.empty > 1
                or max(rates)>3 or not set(profiles)<=PROFILES.keys()
                or not set(mults)<=set(range(1,11))):
            raise ValueError("情景参数越界")
        fn = compare if a.cmd=="compare-plans" else scenario
        rows = [fn(a,n,t,r,m,a.empty) for n in ns for t in profiles for r in rates for m in mults]
        labels = "题量 分布 重试比 外模倍率 计划 空筛 含重试 估算元 封顶元 预算余量元 单题元 秒 顺序预估熔断 封顶熔断风险 需降级或修参"
        keys = "n profile retry multiplier planned skipped attempts estimated_cny worst_cny margin_cny per_question seconds projected_fuse hard_fuse downgrade"
        if fn is compare:
            rows += [compare(a,n,"full",D(3),10,D(0)) for n in ns]
            labels += " 边际元 首次降级重试% 首次降级倍率"
            keys += " marginal_cny first_retry_pct first_multiplier"
    header = ["# 离线预算 · "+a.cmd, "", "API 0 · 实付 ¥0.00 · socket 0", ""]
    if a.cmd != "stress-gate":
        header += [f"预算 {a.cap} 元，熔断 {a.fuse} 元，并发 {a.concurrency}，每次 {a.latency} 秒，输出上限 {a.max_tokens}。",
                   "顺序预估按成功结算、重试留扣；降级按每次预占封顶判断风险，不代表实际扣费。100 题为 A；60/50 仅作预算备选。"
                   "阈值独立扫描，— 表示范围内未触发或不适用。", ""]
        if fn is compare:
            header += ["末三行为满重试、无空筛。", ""]
    md = "\n".join(header+["|"+"|".join(labels.split())+"|", "|"+"---|"*len(keys.split())]+
        ["|"+"|".join("—" if row[k] is None else str(row[k]) for k in keys.split())+"|" for row in rows])
    ok = all(r.get("ok", True) for r in rows)
    save(dest,a.cmd,a.force,dict(command=a.cmd,parameters=vars(a),rows=rows,ok=ok,
                                 socket_events=len(events),api_calls=0,paid_cny="0.00"),md)
    print(md)
    return int(not ok)


def main(argv=None):
    try:
        return execute(argv)
    except (OSError, ValueError, ArithmeticError) as exc:
        print(exc, file=sys.stderr)
        return 2
    finally:
        print("socket.events:",len(events))


if __name__ == "__main__":
    sys.exit(main())
