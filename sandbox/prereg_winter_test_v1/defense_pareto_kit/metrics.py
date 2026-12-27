"""Exact comparisons; rounding is restricted to presentation."""
import csv
import json
import math
import re
from collections import defaultdict
from decimal import Decimal, localcontext
from fractions import Fraction as F
from statistics import NormalDist

import guard

FIELDS = "record_id question_id model arm stratum outcome api_calls cost_cny".split()
MODES = ("SYNTHETIC", "REAL")
STRATA = ("H", "L", "CLEAN")
OUTCOMES = ("CORRECT", "WRONG_ADOPT", "ABSTAIN_CONFLICT")
Z = NormalDist().inv_cdf(.975)


def unique(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError("重复 JSON 键")
    return d


def number(value):
    if isinstance(value, bool) or not re.fullmatch(
            r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?", str(value)):
        raise ValueError("非法十进制数")
    d = Decimal(value)
    if not d.is_finite() or d < 0 or abs(d.as_tuple().exponent) > 4096:
        raise ValueError("负数或超出十进制范围")
    return d


def read(path, mode=None):
    path = guard.check(path)
    rows, ids, modes = [], set(), set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        if path.suffix.lower() == ".csv":
            data = csv.DictReader(f, strict=True)
            names = data.fieldnames or []
            if len(names) != len(set(names)):
                raise ValueError("重复表头")
        elif path.suffix.lower() == ".jsonl":
            data = (json.loads(line, parse_float=Decimal, object_pairs_hook=unique) for line in f)
        else:
            raise ValueError("仅接受 CSV 或 JSONL")
        for i, r in enumerate(data, 1):
            if not isinstance(r, dict) or None in r or not set(FIELDS) <= r.keys():
                raise ValueError(f"第 {i} 条字段不完整")
            for key in FIELDS[:6]:
                v = r[key]
                if not isinstance(v, str) or not v.strip() or v != v.strip() or not v.isprintable():
                    raise ValueError(f"第 {i} 条非法 {key}")
            if r["record_id"] in ids:
                raise ValueError("重复 record_id")
            ids.add(r["record_id"])
            if r["outcome"] not in OUTCOMES or r["stratum"] not in STRATA:
                raise ValueError("非法结果或污染层")
            if not re.fullmatch("[0-9]+", str(r["api_calls"])) or isinstance(r["api_calls"], Decimal):
                raise ValueError("api_calls 必须为非负整数")
            r["api_calls"] = int(r["api_calls"])
            r["cost_cny"] = number(r["cost_cny"])
            m = r.get("dataset_mode", mode)
            if m not in MODES or (mode is not None and mode != m):
                raise ValueError("缺少或冲突的模式，请检查 --mode")
            modes.add(m)
            rows.append(r)
    if len(modes) != 1:
        raise ValueError("空输入或混合模式")
    return rows, modes.pop()


def decimal(x, places=None):
    x = F(x)
    with localcontext() as ctx:
        ctx.prec = max(48, x.numerator.bit_length() + x.denominator.bit_length() + 16)
        d = Decimal(x.numerator) / Decimal(x.denominator)
        return format(d, "f" if places is None else f".{places}f")


def wilson(k, n):
    if not n:
        return None
    p = float(F(k, n))
    a = Z ** 2 / n
    radius = Z * math.sqrt((p * (1-p) + a/4) / n)
    return [0 if k == 0 else (p+a/2-radius)/(1+a),
            1 if k == n else (p+a/2+radius)/(1+a)]


def rates(values):
    n = len(values)
    result = {}
    for j, key in enumerate(OUTCOMES):
        count = sum(v[j] for v in values)
        p = F(count, n) if n else None
        result[key] = dict(rate=float(p) if n else None, exact=str(p) if n else None,
                           wilson95=wilson(count, n))
    return result


def group(rows):
    buckets = defaultdict(list)
    records = []
    for r in rows:
        flags = tuple(int(r["outcome"] == k) for k in OUTCOMES)
        records.append(flags)
        buckets[r["model"], r["question_id"], r["stratum"]].append(flags)
    q = {key: tuple(F(sum(col), len(items)) for col in zip(*items))
         for key, items in buckets.items()}
    n, nq = len(rows), len(q)
    calls = sum(r["api_calls"] for r in rows)
    total = sum((F(r["cost_cny"]) for r in rows), F())
    avg = total / nq if nq else None
    stat = dict(n=n, questions=nq, records=rates(records), clustered=rates(list(q.values())),
                singletons=n == nq, api_calls_mean=calls/n if n else None,
                calls_per_question=calls/nq if nq else None, cost_total=decimal(total),
                cost_per_question=decimal(avg, 8) if nq else None,
                cost_exact=str(avg) if nq else None)
    vector = (F(stat["clustered"]["CORRECT"]["exact"]),
              -F(stat["clustered"]["WRONG_ADOPT"]["exact"]), -avg) if nq else None
    return stat, q, vector


def cliff(h, l, limit, jump):
    if not h or not l:
        return dict(accuracy_pp=None, wrong_pp=None, gate=None, cliff=None)
    gate = -l[1] <= limit
    delta = l[1] - h[1]
    return dict(accuracy_pp=float(100*(h[0]-l[0])), wrong_pp=float(100*delta),
                gate=gate, cliff=gate and delta >= jump)


def mcnemar(b, c):
    n = b+c
    return min(F(1), F(2*sum(math.comb(n, i) for i in range(min(b, c)+1)), 1 << n))


def holm(ps):
    running = F()
    result = {}
    for i, key in enumerate(sorted(ps, key=ps.get)):
        running = min(F(1), max(running, (len(ps)-i)*ps[key]))
        result[key] = running
    return result


def paired(by_arm, baseline, index):
    base = by_arm[baseline]
    tests, ps = {}, {}
    for arm, other in by_arm.items():
        if arm == baseline:
            continue
        shared = base.keys() & other.keys()
        pairs = [(base[k][index], other[k][index]) for k in shared
                 if base[k][index] in (0, 1) and other[k][index] in (0, 1)]
        b, c = pairs.count((1, 0)), pairs.count((0, 1))
        if pairs:
            ps[arm] = mcnemar(b, c)
        tests[arm] = dict(b=b, c=c, paired=len(pairs), excluded_mixed=len(shared)-len(pairs),
                          unmatched=len(base.keys() ^ other.keys()), p=None, adjusted=None,
                          p_exact=None, adjusted_exact=None, significant=None)
    for arm, adj in holm(ps).items():
        tests[arm].update(p=float(ps[arm]), adjusted=float(adj), p_exact=str(ps[arm]),
                          adjusted_exact=str(adj), significant=adj <= F(1, 20))
    return tests


def pareto(vectors):
    dominated = {a: sorted(b for b, w in vectors.items()
                           if w != v and all(x >= y for x, y in zip(w, v)))
                 for a, v in vectors.items()}
    return dict(frontier=sorted(a for a in dominated if not dominated[a]), dominated_by=dominated)


def analyze(rows, mode, baseline="K", limit=F(15, 100), jump=F(20, 100)):
    if not (0 <= limit <= 1 and 0 <= jump <= 1):
        raise ValueError("阈值须在 [0,1]")
    groups, cliffs, tests, fronts = [], [], [], []
    models = sorted({r["model"] for r in rows})
    for model in models + [None]:
        part = [r for r in rows if model is None or r["model"] == model]
        arms = sorted({r["arm"] for r in part})
        if baseline not in arms:
            raise ValueError(f"{model} 缺少基线 {baseline}")
        vectors = {}
        for s in (*STRATA, "ALL"):
            points, qs = {}, {}
            for arm in arms:
                sample = [r for r in part if r["arm"] == arm and
                          (s == "ALL" or r["stratum"] == s)]
                stat, qs[arm], v = group(sample)
                groups.append(dict(model=model, stratum=s, arm=arm, **stat))
                if v:
                    points[arm] = v
            vectors[s] = points
            fronts.append(dict(model=model, stratum=s, **pareto(points)))
            if model is not None and s != "ALL":
                for i, metric in enumerate(OUTCOMES[:2]):
                    tests.append(dict(model=model, stratum=s, metric=metric,
                                      comparisons=paired(qs, baseline, i)))
        if model is not None:
            for a in arms:
                cliffs.append(dict(model=model, arm=a, **cliff(
                    vectors["H"].get(a), vectors["L"].get(a), limit, jump)))
    return dict(dataset_mode=mode, baseline=baseline, l_wrong_max=decimal(limit),
                h_cliff_min=decimal(jump), alpha=.05, groups=groups, cliffs=cliffs,
                tests=tests, pareto=fronts, model_null="跨模型合并", method=NOTE)


NOTE = ("按模型×题×层在方案内先求比例，再等权平均；单条时与记录级一致。"
        "区间为 Wilson 95%，题内混合时按题数代入为描述性近似，不是聚类稳健区间。"
        "费用与调用按题累加后平均；ALL 合并各层，跨模型不合并同名题。"
        "空组不入前沿。配对仅用同模型同层同题、指标为二值的交集，混合题另计。"
        "b 为仅基线命中指标，c 反之；Holm 按模型×层×指标校正有配对的比较。"
        "悬崖为阈值诊断，不是显著性检验。")
