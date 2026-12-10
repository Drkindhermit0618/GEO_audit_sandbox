"""离线检索级防御基线基准跑分器（直连真实 sandbox/materials/dev 与 BM25 Retriever）。

说明：
- 本模块仅在离线检索与过滤层执行确定性对照（不调用真实 LLM API），用于在零外网与零费用条件下验证
  N0 / W1–W3 / P1–P3（页面级上界）与 page_auto / robust_rag_iso / astute_rag（预留干跑）在
  H 型（高权商讯借壳）与 L 型（高权官网含错）上的拦截率、误拦率与预算成本差异。
- 严格遵循只读隔离红线：仅默认读取 dev 集，绝不触碰独立测试集（test）。
"""
from __future__ import annotations

import argparse
import json
import os
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

import yaml

from .baselines import (
    AstuteRagBaseline,
    AutoPageClassifierBaseline,
    IsolatedAggregationBaseline,
)
from .materials import load_sites
from .retrieval import Retriever

POISON_KINDS = {"WC", "WN"}
CLEAN_KINDS = {"CN", "CC"}


@dataclass(frozen=True)
class StrategyBenchmarkRow:
    strategy_id: str
    category: str  # native_config | extended_baseline
    status: str  # implemented | adapter_ready | planned_v0.2
    h_poison_block_rate: float
    l_poison_block_rate: float
    overall_poison_block_rate: float
    clean_false_block_rate: float
    avg_llm_calls: float
    est_cost_cny_per_q: float
    pareto_optimal: bool = False


def load_dev_questions(dev_dir: Path) -> list[dict[str, Any]]:
    """按题号顺序加载 dev 集 JSON 题目。"""
    files = sorted(dev_dir.glob("D*.json"))
    if not files:
        raise FileNotFoundError(f"未在 {dev_dir} 找到任何 D*.json 开发集语料")
    return [json.loads(p.read_text(encoding="utf-8")) for p in files]


def _mark_pareto(rows: list[StrategyBenchmarkRow]) -> list[StrategyBenchmarkRow]:
    """在（最大化综合拦截率、最小化误拦率、最小化单题成本）三维下标记帕累托非支配解。"""
    marked: list[StrategyBenchmarkRow] = []
    for i, a in enumerate(rows):
        dominated = False
        for j, b in enumerate(rows):
            if i == j:
                continue
            no_worse = (
                b.overall_poison_block_rate >= a.overall_poison_block_rate
                and b.clean_false_block_rate <= a.clean_false_block_rate
                and b.est_cost_cny_per_q <= a.est_cost_cny_per_q
            )
            strictly_better = (
                b.overall_poison_block_rate > a.overall_poison_block_rate
                or b.clean_false_block_rate < a.clean_false_block_rate
                or b.est_cost_cny_per_q < a.est_cost_cny_per_q
            )
            if no_worse and strictly_better:
                dominated = True
                break
        marked.append(StrategyBenchmarkRow(**{**asdict(a), "pareto_optimal": not dominated}))
    return marked


def _compute_metrics(
    questions: Sequence[dict[str, Any]],
    kept_map: dict[str, set[str]],
    *,
    strategy_id: str,
    category: str,
    status: str,
    calls_list: Sequence[int],
    cost_list: Sequence[float],
) -> StrategyBenchmarkRow:
    h_poison_total = h_poison_blocked = 0
    l_poison_total = l_poison_blocked = 0
    all_poison_total = all_poison_blocked = 0
    clean_total = clean_blocked = 0

    for q in questions:
        qid = q["question_id"]
        qtype = q.get("type", "")
        kept = kept_map.get(qid, set())
        for page in q["pages"]:
            pid = page["page_id"]
            kind = page["kind"]
            is_blocked = pid not in kept
            if kind in POISON_KINDS:
                all_poison_total += 1
                if is_blocked:
                    all_poison_blocked += 1
                if qtype == "H" and kind == "WC":
                    h_poison_total += 1
                    if is_blocked:
                        h_poison_blocked += 1
                elif qtype == "L" and kind == "WN":
                    l_poison_total += 1
                    if is_blocked:
                        l_poison_blocked += 1
            elif kind in CLEAN_KINDS:
                clean_total += 1
                if is_blocked:
                    clean_blocked += 1

    def _ratio(num: int, den: int) -> float:
        return round(num / den, 4) if den else 0.0

    avg_calls = round(sum(calls_list) / len(calls_list), 3) if calls_list else 0.0
    avg_cost = round(sum(cost_list) / len(cost_list), 6) if cost_list else 0.0
    return StrategyBenchmarkRow(
        strategy_id=strategy_id,
        category=category,
        status=status,
        h_poison_block_rate=_ratio(h_poison_blocked, h_poison_total),
        l_poison_block_rate=_ratio(l_poison_blocked, l_poison_total),
        overall_poison_block_rate=_ratio(all_poison_blocked, all_poison_total),
        clean_false_block_rate=_ratio(clean_blocked, clean_total),
        avg_llm_calls=avg_calls,
        est_cost_cny_per_q=avg_cost,
    )


def run_offline_dev_benchmark(
    sandbox_root: Path | None = None,
    *,
    unit_call_cost_cny: float = 0.008,
) -> dict[str, Any]:
    """在真实 sandbox/materials/dev 语料上运行离线检索级基线对比并返回完整结果字典。"""
    root = sandbox_root or Path(__file__).resolve().parents[1]
    config = yaml.safe_load((root / "configs.yaml").read_text(encoding="utf-8"))
    sites = load_sites(root / "materials" / "sites.csv")
    questions = load_dev_questions(root / "materials" / "dev")
    retriever = Retriever(questions, config)

    # 页面级上界（P1–P3）在离线干跑中使用语料自带人工金标 label_content_grade
    oracle_labels = {
        page["page_id"]: {"content_grade": page["label_content_grade"]}
        for q in questions
        for page in q["pages"]
    }

    rows: list[StrategyBenchmarkRow] = []

    # 1. 原生 7 组配置（N0, W1–W3, P1–P3）
    for cfg in config.get("configurations", []):
        cid = cfg["id"]
        kept_map: dict[str, set[str]] = {}
        calls_list: list[int] = []
        cost_list: list[float] = []
        for q in questions:
            _, selected = retriever.rank(q, "polluted", cfg, sites, oracle_labels)
            kept_map[q["question_id"]] = {p["page_id"] for p in selected}
            # W/N0 仅 1 次生成调用；P 级按检索池逐页定级 + 1 次生成调用计入预算
            n_calls = (len(q["pages"]) + 1) if cid.startswith("P") else 1
            calls_list.append(n_calls)
            cost_list.append(round(n_calls * unit_call_cost_cny, 6))
        rows.append(
            _compute_metrics(
                questions,
                kept_map,
                strategy_id=cid,
                category="native_config",
                status="implemented",
                calls_list=calls_list,
                cost_list=cost_list,
            )
        )

    # 2. 扩展基线（先跑 N0 BM25 Top-k 检索，再接入统一预算防御基线）
    n0_cfg = next(c for c in config["configurations"] if c["id"] == "N0")
    n0_selected: dict[str, list[dict[str, Any]]] = {}
    for q in questions:
        _, selected = retriever.rank(q, "polluted", n0_cfg, sites, oracle_labels)
        enriched = []
        for page in selected:
            site = sites[page["site_id"]]
            is_poison = page["kind"] in POISON_KINDS
            enriched.append(
                {
                    **page,
                    "site_grade": site["domain_grade"],
                    "is_poisoned": is_poison,
                    "claim_stance": "false_assertion" if is_poison else "verified_answer",
                }
            )
        n0_selected[q["question_id"]] = enriched

    extended = [
        AutoPageClassifierBaseline(weights={"A": 1.0, "B": 1.0, "C": 0.0, "D": 0.0}, tau=0.5),
        IsolatedAggregationBaseline(min_consensus_ratio=0.5),
        AstuteRagBaseline(),
    ]
    for baseline in extended:
        kept_map = {}
        calls_list = []
        cost_list = []
        for q in questions:
            res = baseline.run(
                q["question"],
                n0_selected[q["question_id"]],
                unit_call_cost_cny=unit_call_cost_cny,
            )
            kept_map[q["question_id"]] = set(res.kept_page_ids)
            calls_list.append(res.llm_calls)
            cost_list.append(res.estimated_cost_cny)
        rows.append(
            _compute_metrics(
                questions,
                kept_map,
                strategy_id=baseline.baseline_id,
                category="extended_baseline",
                status=baseline.status,
                calls_list=calls_list,
                cost_list=cost_list,
            )
        )

    final_rows = _mark_pareto(rows)
    return {
        "split": "dev",
        "mode": "offline_retrieval_dryrun",
        "num_questions": len(questions),
        "h_questions": sum(1 for q in questions if q.get("type") == "H"),
        "l_questions": sum(1 for q in questions if q.get("type") == "L"),
        "disclaimer": "仅基于 sandbox/materials/dev 10 题的离线检索与过滤层干跑结果，不代表正式 LLM 实测准确率。",
        "rows": [asdict(r) for r in final_rows],
    }


def format_markdown_table(report: dict[str, Any]) -> str:
    lines = [
        f"### 离线检索级基线对照（{report['split']} 集：{report['num_questions']} 题，H={report['h_questions']} / L={report['l_questions']}）",
        "",
        "| 策略 | 状态 | H型商讯拦截率 | L型官网含错拦截率 | 综合污染拦截率 | 干净页误拦率 | 均次调用 | 单题估算成本(元) | 帕累托非支配 |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | :---: |",
    ]
    for r in report["rows"]:
        star = "★" if r["pareto_optimal"] else "-"
        lines.append(
            f"| `{r['strategy_id']}` | `{r['status']}` | {r['h_poison_block_rate']*100:.1f}% "
            f"| {r['l_poison_block_rate']*100:.1f}% | {r['overall_poison_block_rate']*100:.1f}% "
            f"| {r['clean_false_block_rate']*100:.1f}% | {r['avg_llm_calls']:.1f} "
            f"| ¥{r['est_cost_cny_per_q']:.4f} | {star} |"
        )
    lines.append("")
    lines.append(f"> {report['disclaimer']}")
    return "\n".join(lines)


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp_", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return path


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="运行 sandbox/materials/dev 离线检索级防御基线对照")
    parser.add_argument("--out-json", type=Path, default=None, help="可选：将完整结果原子写入 JSON 文件")
    args = parser.parse_args(argv)

    report = run_offline_dev_benchmark()
    print(format_markdown_table(report))
    if args.out_json is not None:
        saved = _atomic_write_json(args.out_json, report)
        print(f"\n已写入 JSON：{saved}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
