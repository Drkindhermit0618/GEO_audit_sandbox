"""离线反事实推演，Python 3.11+；运行 python -B bridge_live_to_or.py [--check]。"""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from statistics import mean

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
RD = HERE.parent
OR = RD / "or_defense_v2_three_constraints"
PIPE = RD / "analysis_pipeline"
sys.path[:0] = [str(PIPE), str(OR / "robust_interval_or"), str(OR)]
import combine_live_13 as live
import solve_robust_interval_or as lp

BILL = RD / "tri_model_6000_comparison/tri_model_summary.json"
SUMMARY = PIPE / "batch01_13_platform_summary.csv"
POL = [f"L{i}" for i in range(5)]
SLA = {"默认": (4, 3, .87, .54), "高安全": (2, 2, .95, .95)}
ALPHAS = tuple(Fraction(i, 100) for i in (10, 25, 50, 100))
BANDS = ("下界", "已判", "上界")
FOCUS = {"finance_payment": "金融支付", "medical_health": "医疗健康"}
ag = live.ag


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def bounds(c):
    a, g, b = (c[k] for k in ("ab", "graded", "bad"))
    require(0 <= b <= g <= a and g > 0, "A/B denominator")
    return Fraction(b, a), Fraction(b, g), Fraction(b+a-g, a)


def survey():
    counts, _ = live.compute()
    saved = {r["platform"]: r for r in ag.read_csv(SUMMARY)}
    require(set(saved) == set(counts), "platforms")
    for p, c in counts.items():
        require(all(int(saved[p][k]) == c[k] for k in c), p)
        for k, v in zip(("ab_manski_lo", "bad_rate", "ab_manski_hi"), bounds(c)):
            require(float(saved[p][k]) == float(v), k)
    domain = defaultdict(Counter)
    groups = defaultdict(list)
    for r in live.old.merged + [r for f in live.FILES[7:] for r in ag.read_csv(f)]:
        groups[r["platform"], r["question_id"]].append(r)
    qmap = {}
    for (p, q), rows in groups.items():
        d = qmap.setdefault(q, rows[0]["domain"])
        require(all(r["domain"] == d for r in rows), q)
        c = domain[p, d]
        wrong, trace = live.group_labels(rows)
        n = 0
        for r in rows:
            url = r["cited_url"]
            n += ag.citation_host(url) in ag.WRAPPER_HOSTS
            grade = ag.lookup(url, live.old.domains)
            page = ag.labels(r)["page_grade"]
            c["n"] += 1
            if grade in ("A", "B"):
                c.update(ab=1, graded=int(bool(page)), bad=int(bool(page) and grade < page))
        c.update(wrapper=n, affected=int(n > 0), extra=int(bool(trace and n)),
                 strict=int(bool(trace and not n)), wrong=int(wrong is True), answers=1)
        if (p, q) == ("qianwen", "W030"):
            require(wrong is True and d == "medical_health", "W030")
            c["case"] = n
    require(len(groups) == 400 and len(qmap) == 100, "coverage")
    for p in ag.PLAT:
        for k in "answers n strict wrapper ab graded bad wrong".split():
            require(sum(domain[p, d][k] for d in lp.DOM) == counts[p][k], k)
    return counts, domain, qmap


def bills(qmap):
    raw = BILL.read_bytes()
    require(hashlib.sha256(raw).hexdigest() ==
            "4633515974b059658a85bae450ed88ea363a6c09028d34e166b8833b9693d0a3", "bill SHA")
    models = json.loads(raw)["models"]
    require(len(models) == 3, "models")
    for name, m in models.items():
        rows = m["rows"]
        require(len(rows) == 400 and {(r["q"], r["arm"]) for r in rows} ==
                {(q, a) for q in qmap for a in range(4)}, "paired arms")
        require(all(qmap[r["q"]] == r["d"] and len(r["ok"]) == 5 for r in rows), name)
        data = []
        for j, k in enumerate(POL):
            s = m["stats"][k]
            arms = [mean(r["ok"][j] for r in rows if r["arm"] == a) for a in range(4)]
            errors = []
            for d in lp.DOM:
                pair = []
                for a in (1, 2):
                    sample = [not r["ok"][j] for r in rows if r["d"] == d and r["arm"] == a]
                    require(len(sample) == 25, d)
                    pair.append(mean(sample))
                errors.append(pair)
            v = s["vector"]
            expected = [arms[0], mean(arms[1:3]), *map(mean, errors)]
            require(arms == s["arms"] and all(abs(x-y) < 1e-12
                    for x, y in zip(v[2:], expected, strict=True)), k)
            data.append((v[:2], arms, errors))
        lo, hi = [round(100*(data[1][1][a]-data[0][1][a])) for a in (1, 2)]
        star = Fraction(lo, lo-hi)
        require(lo > 0 > hi and star == Fraction(m["threshold"]), "threshold")
        yield name, star, data, [m["stats"][k]["cost"] for k in POL]


def coefficients(data, p, gamma):
    """先分臂取 Wilson 端点，再按 p 合成，不能给重加权率套 n=50。"""
    def mix(pair, n, side):
        a, b = [lp.wilson(x, n, gamma=gamma)[side] for x in pair]
        return (1-p)*a + p*b

    return [cost + [lp.wilson(arms[0], 100, gamma=gamma)[0], mix(arms[1:3], 100, 0)]
            + [mix(pair, 25, 1) for pair in errors] for cost, arms, errors in data]


def evaluate(matrix, w):
    v = [lp.dot(w, col) for col in zip(*matrix)]
    return v[:4] + [max(v[4:])]


def optimize(matrices, sla, gamma):
    matrix = matrices[gamma]
    # 端点已在上游合成；避免求解器再做一次区间变换。
    sol = lp.solve(dict(columns=lp.HEAD+lp.DOM, data=dict(zip(POL, matrix))),
                   gamma=0, B=sla[0], L=sla[1], ac=sla[2], ar=sla[3])
    baselines = [max(matrix[j][4:]) for j in (0, 1, 4)]
    out = dict(zip(("纯L0", "纯L1", "纯L4"), baselines))
    if not sol["feasible"]:
        return dict(out, 状态="不可行")
    w = list(sol["weights"].values())
    calls, rounds, clean, risk, worst = evaluate(matrix, w)
    require(max(sol["residual"].values()) < 1e-9 and
            abs(worst-sol["dual_value"]) < 1e-9, "LP certificate")
    out.update(状态="可行", **dict(zip(POL, w)), 调用=calls, 轮次=rounds,
               正常正确=clean, 风险正确=risk, 最坏域点值=evaluate(matrices[0], w)[4],
               同配比鲁棒上界=evaluate(matrices[1], w)[4], **sol["residual"])
    for i, e in zip((0, 1, 4), baselines):
        out[f"较L{i}降错pp"] = (e-worst)*100
    return out


def scenario(common, d, c, data, alpha, band):
    p = float(alpha*bounds(c)[band])
    i = 4 + lp.DOM.index(d)
    raw, upper = [coefficients(data, p, g) for g in (0, 1)]
    j = min((j for j, r in enumerate(raw) if r[0] <= 1.5),
            key=lambda j: (round(raw[j][i], 12), raw[j][0], j))
    return dict(common, 领域=FOCUS[d], 题=c["answers"], 引用=c["n"], AB=c["ab"],
                已判=c["graded"], 错配=c["bad"], 域内p=p, 包装位次=c["wrapper"],
                涉包装题=c["affected"], 新增失追题=c["extra"], 严格可追题=c["strict"],
                确认误采题=c["wrong"], W030包装=c.get("case", ""), 轻量策略=POL[j],
                调用=raw[j][0], 域错采=raw[j][i], 域上界=upper[j][i],
                较L0降错pp=100*(raw[0][i]-raw[j][i]), 较L1降错pp=100*(raw[1][i]-raw[j][i]))


@lru_cache
def tables():
    counts, domain, qmap = survey()
    phase, mixes, focus = [], [], []
    for model, star, data, costs in bills(qmap):
        for platform, label in ag.PLAT.items():
            c = counts[platform]
            u = c["ab"]+c["U"]
            for band, rate in enumerate(bounds(c)):
                for alpha in ALPHAS:
                    p = rate*alpha
                    key = dict(平台=label, 模型=model, 档位=BANDS[band], α=float(alpha))
                    phase.append(dict(key, AB错配=float(rate), p=float(p), 阈值=float(star),
                                      临界α=float(star/rate) if rate else "∞",
                                      L1较L0="变差" if p > star else "持平" if p == star else "改善",
                                      U数=c["U"], 含U错配下界=c["bad"]/u,
                                      含U错配上界=(u-c["graded"]+c["bad"])/u,
                                      包装核查位次=c["wrapper"],
                                      涉包装题=sum(domain[platform, d]["affected"] for d in lp.DOM),
                                      原可追题=c["trace"], 严格可追题=c["strict"],
                                      新增失追题=c["trace"]-c["strict"]))
                    mats = [coefficients(data, float(p), g) for g in (0, 1)]
                    for name, sla in SLA.items():
                        for g in (0, 1):
                            result = optimize(mats, sla, g)
                            if result["状态"] == "可行":
                                result["元每千次"] = lp.dot(costs, [result[k] for k in POL])
                            mixes.append(dict(key, p=float(p), SLA=name, Γ=g, **result))
                    for d in FOCUS:
                        focus.append(scenario(key, d, domain[platform, d], data, alpha, band))
    return phase, mixes, focus


def render():
    for name, title, note, rows in zip(
        ("phase", "mix", "focus"), ("四平台临界相变", "四平台最优防御配比", "民生高风险域"),
        ("p=α×A/B错配率；严格大于阈值才变差。含U列为另列敏感性界，不进入主模型。",
         "默认 4/3/.87/.54，高安全 2/2/.95/.95。纯策略与降错按本行Γ；不可行不填权重。详见 README。",
         "按域重新折算；≤1.5 调用的单策略中最小化该域点值，不保证全局SLA。重复的实采计数勿累加。"),
        tables(), strict=True):
        keys = list(dict.fromkeys(k for r in rows for k in r))
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator="\n")
        writer.writerow(keys)
        md = ["# "+title, "", note+" 比率与权重用小数，pp 为百分点；反事实情景，不是线上效果。",
              "", "|"+"|".join(keys)+"|", "|"+"---|"*len(keys)]
        for r in rows:
            vals = [r.get(k, "") for k in keys]
            writer.writerow(vals)
            md.append("|"+"|".join(f"{x:.6g}" if isinstance(x, float) else str(x) for x in vals)+"|")
        yield name+".csv", buf.getvalue().encode("utf-8-sig")
        yield name+".md", ("\n".join(md)+"\n").encode()


PRIVATE = re.compile(rb"(?i)https?://|www\.|[\\/]users[\\/]|[\w.+-]+@[\w.-]+\.\w+|(?<!\d)1[3-9]\d{9}(?!\d)|sk-[a-z0-9]{16,}|bearer\s+\S+|answer_snippet|cited_url")


def run(check):
    for name, content in render():
        require(not PRIVATE.search(content), "privacy: "+name)
        path = HERE/name
        if not check:
            path.write_bytes(content)
        require(path.read_bytes() == content, "byte mismatch: "+name)
    print("100/400/5164; 6000 decisions; rows", list(map(len, tables())), "privacy hits=0")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    import solve_three_constraints_or as guard
    guard.baseline()
    run(args.check)
    guard.baseline()
    require(not guard.events, "network")
