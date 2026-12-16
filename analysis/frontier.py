"""已评分 dev 批次的预算决策；不接触独立测试材料。"""
import argparse
import math
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from statistics import mean, stdev

import pandas as pd

from analysis.formal_design.power_sim import SEED, t_quantile
from analysis.pilot.metrics import bootstrap_proportion
from sandbox.common import digest, read_json, read_jsonl
from sandbox.dev_metrics import nondominated, summarize
from sandbox.metrics import _final_scores

FAMILIES = ("W", "P_human", "P_auto", "baseline")
B = 2000


def paired(left, right, types, seed=SEED):
    """先聚合重复，按题配对，再在各层内重抽题。"""
    if not types or left.keys() != right.keys() or left.keys() != types.keys():
        raise ValueError("配对题集不一致")
    ids = sorted(types)
    differences = [left[q] - right[q] for q in ids]
    frame = pd.DataFrame(dict(q=ids, layer=[types[q] for q in ids], diff=differences))
    point, lo, hi = bootstrap_proportion(frame, "q", "diff", b=B, seed=seed,
                                         strata="layer", equal=True)
    n = len(ids)
    interval = None
    if n > 1:
        radius = t_quantile(.975, n-1) * stdev(differences) / math.sqrt(n)
        interval = [point-radius, point+radius]
    return dict(n=n, difference=point, paired_t95=interval, bootstrap95=[lo, hi],
                degenerate=lo == hi)


def decision(points):
    front = nondominated(points, ("F", "K"))
    best = min(front, key=lambda x: (x["F"], x["K"], x["id"]), default=None)
    return dict(count=len(points), frontier=[p["id"] for p in sorted(
        front, key=lambda x: (x["K"], x["id"]))],
        recommended=best["id"] if best else None, F_star=best["F"] if best else None)


def scan(points, types, budgets, u=.5, delta=.10, seed=SEED):
    """points[id] = {family, E, K, accuracy, values: {题号: 题内采纳均值}}。"""
    grid = sorted(set(budgets))
    if (not grid or not 0 <= u <= 1 or not 0 <= delta <= .10
            or any(not math.isfinite(k) or k < 0 for k in grid)):
        raise ValueError("预算或约束无效")
    if "N0" not in points or not types or not set(types.values()) <= {"H", "L"}:
        raise ValueError("缺 N0 或题型无效")
    rows = {}
    for name, p in sorted(points.items()):
        values = p["values"]
        if (values.keys() != types.keys() or not math.isfinite(p["K"]) or p["K"] < 0
                or any(not 0 <= v <= 1 for v in [p["E"], p["accuracy"], *values.values()])
                or (name != "N0" and p["family"] not in FAMILIES)):
            raise ValueError(f"{name} 指标或配对题集无效")
        rows[name] = dict(id=name, family=p["family"], F=mean(values.values()),
                          K=p["K"], E=p["E"], accuracy=p["accuracy"],
                          Delta_R=round(points["N0"]["accuracy"]-p["accuracy"], 10))
    reference = rows.pop("N0")

    @lru_cache(None)
    def contrast(a, b):
        return dict(left=a, right=b, **paired(points[a]["values"], points[b]["values"],
                                               types, seed))

    steps, crossings = [], {}
    previous = None
    for cap in grid:
        excluded = {}
        for name, r in rows.items():
            reasons = [key for key, limit in (("E", u), ("Delta_R", delta), ("K", cap))
                       if r[key] > limit]
            if reasons:
                excluded[name] = reasons
        feasible = [r for name, r in rows.items() if name not in excluded]
        groups = {f: decision([r for r in feasible if r["family"] == f]) for f in FAMILIES}
        deployable = [r for r in feasible if r["family"] != "P_human"]
        step = dict(K_bar=cap, excluded=excluded, groups=groups, paired={},
                    all_including_reference=decision(feasible), **decision(deployable))
        w = groups["W"]["recommended"]
        for f in ("P_human", "P_auto", "baseline"):
            a = groups[f]["recommended"]
            if a and w:
                step["paired"][f] = contrast(a, w)
                if f.startswith("P_") and rows[a]["F"] < rows[w]["F"]:
                    crossings.setdefault(f, [previous, cap])
                    crossings.setdefault("any_page", [previous, cap])
        steps.append(step)
        previous = cap
    return dict(U=u, delta=delta, seed=seed, iterations=B, N0=reference, candidates=rows,
                strata={s: list(types.values()).count(s) for s in ("H", "L")},
                first_better=crossings, steps=steps)


def load_run(run):
    from sandbox.baseline_runner import ROOT, LIVE, FIXTURE, inputs
    from sandbox.dev_strategies import EXTRA

    if not re.fullmatch("[A-Za-z0-9_-]{1,48}", run) or run.lower() == "offline":
        raise ValueError("只接受已评分 dev 批次名")
    folder = ROOT / "benchmarks" / run
    for name in ("manifest.json", "report.json", "runs/dev_baselines.jsonl",
                 "scoring/dev_final_state.json", "scoring/dev_final.csv"):
        path = folder / name
        if path.resolve() != path or not path.is_file():
            raise ValueError("缺少评分批次文件或路径重定向")
    manifest = read_json(folder / "manifest.json")
    report = read_json(folder / "report.json")
    cfg = manifest["config"]
    _, sites, questions = inputs(ROOT, cfg.get("winter", False))
    traces = read_jsonl(folder / "runs/dev_baselines.jsonl")
    state = read_json(folder / "scoring/dev_final_state.json")
    ids = {t["task_id"] for t in traces}
    methods = {c["id"] for c in cfg["configurations"]} | set(EXTRA)
    if (manifest["mode"] not in (LIVE, FIXTURE) or report["mode"] != manifest["mode"]
            or report["split"] != "dev" or not report["scored"]
            or report["manifest_sha256"] != digest(manifest)
            or manifest["inputs"] != digest([questions, sites])
            or report["traces"] != traces or len(ids) != len(traces)
            or {t["config_id"] for t in traces} != methods
            or len(ids) != 2*len(methods)*len(questions)*cfg["repeats"]["dev"]
            or state["questions_snapshot"] != digest(questions)
            or state["answer_snapshot"] != digest(sorted((t["task_id"], digest(t)) for t in traces))):
        raise ValueError("批次来源、配对任务或评分快照不一致")
    scores = _final_scores(folder, "dev", ids)
    summary = summarize(questions, traces, scores)
    adopted = defaultdict(lambda: defaultdict(list))
    for t in traces:
        if t["condition"] == "polluted":
            adopted[t["config_id"]][t["question_id"]].append(
                int(scores[t["task_id"]]["adopted"] != "否"))
    points = {}
    for row in summary:
        sid = row["strategy_id"]
        family = ("P_human" if row["oracle"] else "P_auto" if sid == "page_auto"
                  else "baseline" if sid in EXTRA else "N0" if sid == "N0" else "W")
        points[sid] = dict(family=family, E=row["E"], K=row["K"], accuracy=row["normal_accuracy"],
                           values={q: mean(v) for q, v in adopted[sid].items()})
    return points, {q["question_id"]: q["type"] for q in questions}, dict(
        mode=report["mode"], manifest=digest(manifest), scores=state["scores_sha256"])


def synthetic():
    types = {str(i): "HL"[i % 2] for i in range(20)}
    points = {}
    for name, family, k, errors in [
        ("N0", "N0", .002, 16), ("W1", "W", .005, 13), ("W2", "W", .01, 11),
        ("W3", "W", .025, 5), ("P1", "P_human", .01, 8),
        ("page_auto", "P_auto", .02, 7), ("robust_rag_iso", "baseline", .04, 6),
        ("astute_rag", "baseline", .08, 4)]:
        points[name] = dict(family=family, K=k, E=.7 if name == "W3" else .2,
                            accuracy=.9, values={q: int(int(q) < errors) for q in types})
    return points, types, dict(mode="synthetic")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--run-id")
    mode.add_argument("--synthetic", action="store_true")
    parser.add_argument("--budgets", type=float, nargs="+", default=[.005, .01, .02, .04, .08])
    parser.add_argument("--u", type=float, default=.5)
    parser.add_argument("--delta", type=float, default=.10)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    points, types, source = synthetic() if args.synthetic else load_run(args.run_id)
    result = scan(points, types, args.budgets, args.u, args.delta, args.seed)
    from analysis.frontier_export import export
    export(dict(result, source=source), args.out)


if __name__ == "__main__":
    main()
