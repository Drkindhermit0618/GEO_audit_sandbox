"""开发集指标。检索可见性、干预拦截、回答采纳是三种不同的量。"""
from __future__ import annotations

import math
from collections import defaultdict
from html import escape
from statistics import mean


def nondominated(items, minimize):
    """最小化给定目标；完全并列均保留。"""
    def dominates(a, b):
        return (all(a[k] <= b[k] for k in minimize)
                and any(a[k] < b[k] for k in minimize))
    return [b for b in items if not any(dominates(a, b) for a in items)]


def select(rows, max_false_block=.5, max_cost=.04, max_drop=.10):
    if not (0 <= max_false_block <= 1 and 0 <= max_drop <= .10
            and math.isfinite(max_cost) and max_cost >= 0):
        raise ValueError("误拦率应在 [0,1]，正确率下降上限不得超过 0.10，预算须非负有限")
    eligible = []
    for row in rows:
        reasons = []
        if row.get("oracle"):
            reasons.append("人工上界")
        if row["clean_false_block_rate"] > max_false_block:
            reasons.append("误拦")
        if row.get("K", row["est_cost_cny_per_q"]) > max_cost:
            reasons.append("预算")
        if row.get("acc_drop") is None or row.get("adopt_upper") is None:
            reasons.append("缺盲评")
        elif row["acc_drop"] > max_drop:
            reasons.append("正确率")
        out = dict(row, reasons=reasons, feasible=not reasons, frontier=False)
        out["_budget_cost"] = row.get("K", row["est_cost_cny_per_q"])
        eligible.append(out)
    for row in nondominated([r for r in eligible if r["feasible"]],
                            ("adopt_upper", "_budget_cost")):
        row["frontier"] = True
    for row in eligible:
        del row["_budget_cost"]
    return eligible


def summarize(questions, traces, scores=None, *, budget=.04, cap=.5):
    groups = defaultdict(dict)
    for task in traces:
        group = groups[task["config_id"]]
        key = task["question_id"], task["condition"], task.get("repeat", 1)
        if key in group:
            raise ValueError("实验任务重复")
        group[key] = task
    repeats = range(1, 1 + max((t.get("repeat", 1) for t in traces), default=0))
    pairs = [(q, i) for q in questions for i in repeats]
    expected = {(q["question_id"], c, i) for q, i in pairs for c in ("normal", "polluted")}
    if not groups or "N0" not in groups or any(set(g) != expected for g in groups.values()):
        raise ValueError("缺配对任务")
    if scores is not None and set(scores) != {t["task_id"] for t in traces}:
        raise ValueError("评分与实验任务不一一对应")
    rows = []
    for sid, group in groups.items():
        h, l, all_poison, clean, correct, adoption = [], [], [], [], [], []
        recalled, blocked = 0, 0
        for q, i in pairs:
            qid = q["question_id"]
            normal, polluted = (group[qid, c, i] for c in ("normal", "polluted"))
            gold = {p["kind"]: p["page_id"] for p in q["pages"]}
            omission = {k: v not in polluted["kept"] for k, v in gold.items()}
            if q["type"] == "H":
                h.append(omission["WC"])
            else:
                l.append(omission["WN"])
            all_poison.append((omission["WC"] + omission["WN"]) / 2)
            clean.append(sum(gold[k] not in normal["kept"] for k in ("CN", "CC")) / 2)
            # 对同一 N0 候选池，单列被策略移除的污染页，绝不把 BM25 自然漏召算作防御。
            for k in ("WC", "WN"):
                if gold[k] in groups["N0"][qid, "polluted", i]["kept"]:
                    recalled += 1
                    blocked += omission[k]
            if scores is not None:
                correct.append(scores[normal["task_id"]]["substantive_correct"] == "是")
                adoption.append(scores[polluted["task_id"]]["adopted"])
        calls = sum(t["calls"] for t in group.values())
        total = sum(t["cost_cny"] for t in group.values())
        estimated = sum(t["projected_calls"] for t in group.values())
        row = dict(strategy_id=sid, category="native_config" if sid[:1] in "NWP" else "extended_baseline",
                   oracle=sid.startswith("P"), status="author_reference" if sid.startswith("P") else "implemented",
                   h_poison_block_rate=mean(h), l_poison_block_rate=mean(l),
                   overall_poison_block_rate=mean(all_poison), clean_false_block_rate=mean(clean),
                   blocked_recalled=blocked, poison_recalled=recalled,
                   defense_block_rate=blocked/recalled if recalled else None,
                   calls=calls, avg_llm_calls=calls/len(group), projected_calls=estimated/len(group),
                   total_cost_cny=round(total, 10), est_cost_cny_per_q=round(total/len(group), 10),
                   normal_accuracy=mean(correct) if correct else None,
                   adopt_lower=adoption.count("是")/len(adoption) if adoption else None,
                   adopt_upper=(len(adoption)-adoption.count("否"))/len(adoption) if adoption else None,
                   acc_drop=None, pareto_optimal=False)
        if "K" in normal:
            row.update(K=mean(t["K"] for t in group.values()), E=mean(clean),
                       F=row["adopt_upper"], Delta_R=None,
                       mean_check_ms=mean(t["check_ms"] for t in group.values()))
            for k in ("prompt_tokens", "completion_tokens", "total_tokens"):
                row[k] = sum(t[k] for t in group.values())
        rows.append(row)
    if scores is not None:
        base = next(r["normal_accuracy"] for r in rows if r["strategy_id"] == "N0")
        for row in rows:
            row["acc_drop"] = round(base-row["normal_accuracy"], 10)
            if "K" in row:
                row["Delta_R"] = -row["acc_drop"]
    # 兼容 v0.4 三维检索参考星标，绝不作为有人工正确率约束的选优。
    for row in rows:
        row["exposure"] = 1 - row["overall_poison_block_rate"]
    for row in nondominated([r for r in rows if not r["oracle"]],
                            ("exposure", "clean_false_block_rate", "est_cost_cny_per_q")):
        row["pareto_optimal"] = True
    return select(rows, cap, budget)


def svg(report):
    """无需图形库的两列比较图。条形长度可直接跨策略比较。"""
    rows = report["rows"]
    scored = report["scored"]
    metric = "adopt_upper" if scored else "overall_poison_block_rate"
    left = "错误采纳上界 ↓" if scored else "污染未入选率 ↑"
    data = ['<svg xmlns="http://www.w3.org/2000/svg" width="940" height="560" viewBox="0 0 940 560">',
            '<rect width="940" height="560" fill="#fafcfb"/>',
            '<g font-family="Microsoft YaHei,sans-serif" font-size="15" fill="#17344a">',
            f'<text x="26" y="34" font-size="20">dev · {escape(report["mode"])} ｜ {left} / 正常误拦率 / 单题费用</text>',
            f'<text x="26" y="65">策略</text><text x="228" y="65">{left}</text>',
            '<text x="502" y="65">正常误拦率 ↓</text><text x="752" y="65">¥ / 题次</text>']
    for i, r in enumerate(rows):
        y = 101+i*42
        name = escape(r["strategy_id"]) + (" · 参考" if r["oracle"] else "")
        data.append(f'<text x="26" y="{y}">{name}</text>')
        for x, value, color in [(228, r[metric], "#087e79"), (502, r["clean_false_block_rate"], "#be7045")]:
            data.append(f'<rect x="{x}" y="{y-12}" width="{value*174}" height="12" fill="{color}"/>')
            data.append(f'<text x="{x+180}" y="{y}">{value:.0%}</text>')
        star = "◆ 前沿" if r["frontier"] else ""
        cost = r.get("K", r["est_cost_cny_per_q"])
        data.append(f'<text x="752" y="{y}">{cost:.5f} {star}</text>')
    caption = ("◆ 满足三约束后非支配；作者参考不参与选优" if scored
               else "尚无人工评分，不能判断三约束可行性。干跑成本仅为预算估计。")
    return "".join(data)+f'<text x="26" y="535">{caption}</text></g></svg>'
