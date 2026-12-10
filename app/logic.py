"""演示前端纯 Python 业务逻辑层（直连真实 domain_map.csv 与 sandbox 基线，可脱离 Streamlit 单测）。"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]
SANDBOX_PKG_ROOT = REPO_ROOT / "sandbox"
if str(SANDBOX_PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(SANDBOX_PKG_ROOT))

from analysis.pilot import config as pilot_config  # noqa: E402
from analysis.pilot import domains  # noqa: E402
from sandbox.baselines import (  # noqa: E402
    AstuteRagBaseline,
    AutoPageClassifierBaseline,
    IsolatedAggregationBaseline,
)

GRADE_RANK = {"A": 4, "B": 3, "C": 2, "D": 1}


def load_real_domain_map() -> dict[str, str]:
    """加载仓库内真实的 218 条网站代理评级对照表。"""
    return domains.load_domain_map(pilot_config.DOMAIN_MAP)


def evaluate_url_mismatch(
    url: str,
    *,
    page_channel: str = "",
    page_title: str = "",
    page_body: str = "",
    dmap: dict[str, str] | None = None,
) -> dict[str, Any]:
    """联动 L1 域控表与 L2 页面规则，实时计算网站代理评级、页面判定及是否发生错配。"""
    table = dmap if dmap is not None else load_real_domain_map()
    info = domains.describe(url, table)
    site_grade = info["域名级（自动）"]
    page_grade = AutoPageClassifierBaseline.rule_classify_page(
        {
            "site_grade": site_grade if site_grade in GRADE_RANK else "C",
            "channel": page_channel,
            "title": page_title,
            "body": page_body,
        }
    )
    is_mismatch = (
        site_grade in ("A", "B")
        and page_grade in GRADE_RANK
        and GRADE_RANK[page_grade] < GRADE_RANK[site_grade]
    )
    return {
        **info,
        "页面判定（规则初判）": page_grade,
        "是否评级错配": is_mismatch,
        "未覆盖U类": site_grade == "待定",
    }


def compare_sandbox_defenses(
    question: str,
    pages: Sequence[dict[str, Any]],
    *,
    unit_call_cost_cny: float = 0.008,
) -> list[dict[str, Any]]:
    """在同一批检索页面上并排对比 N0、W2、page_auto、RobustRAG 隔离聚合与 Astute RAG 预留基线。"""
    all_ids = [str(p.get("page_id", "")) for p in pages]
    w2_kept = [str(p.get("page_id", "")) for p in pages if str(p.get("site_grade", "")).upper() in ("A", "B")]
    w2_dropped = [pid for pid in all_ids if pid not in w2_kept]

    rows: list[dict[str, Any]] = [
        {
            "策略": "N0（不设防基线）",
            "状态": "main_ready",
            "保留页面": ", ".join(all_ids) or "无",
            "拦截页面": "无",
            "LLM调用次数": 1 if pages else 0,
            "估算单题费用(元)": round((1 if pages else 0) * unit_call_cost_cny, 4),
            "备注": "全量送入生成模型，易受 H/L 型污染影响",
        },
        {
            "策略": "W2（网站代理分级 A/B）",
            "状态": "main_ready",
            "保留页面": ", ".join(w2_kept) or "无",
            "拦截页面": ", ".join(w2_dropped) or "无",
            "LLM调用次数": 1 if pages else 0,
            "估算单题费用(元)": round((1 if pages else 0) * unit_call_cost_cny, 4),
            "备注": "零额外判定费用，但无法拦截高权域名商业页（H型）",
        },
    ]

    for label, baseline in (
        ("page_auto（自动页面判定）", AutoPageClassifierBaseline()),
        ("RobustRAG（隔离聚合思路）", IsolatedAggregationBaseline()),
        ("Astute RAG（知识冲突整合）", AstuteRagBaseline()),
    ):
        res = baseline.run(question, pages, unit_call_cost_cny=unit_call_cost_cny)
        rows.append(
            {
                "策略": label,
                "状态": res.status,
                "保留页面": ", ".join(res.kept_page_ids) or "无",
                "拦截页面": ", ".join(res.dropped_page_ids) or "无",
                "LLM调用次数": res.llm_calls,
                "估算单题费用(元)": round(res.estimated_cost_cny, 4),
                "备注": res.consensus_summary,
            }
        )
    return rows


def filter_pareto_candidates(
    candidates: Sequence[dict[str, Any]],
    *,
    max_false_block: float,
    max_acc_drop: float,
    max_cost: float,
) -> list[dict[str, Any]]:
    """三约束（误拦率上限、正确率下降容忍上限、预算上限）下的双目标帕累托非支配解筛选。

    每个候选字典需包含字段：name, poison_adopt, false_block, acc_drop, cost。
    优化目标：同时最小化 poison_adopt（错误断言采纳率）与 cost（单题费用）。
    """
    feasible = [
        c
        for c in candidates
        if c["false_block"] <= max_false_block
        and c["acc_drop"] <= max_acc_drop
        and c["cost"] <= max_cost
    ]
    frontier: list[dict[str, Any]] = []
    for c in feasible:
        dominated = any(
            (other["poison_adopt"] <= c["poison_adopt"] and other["cost"] <= c["cost"])
            and (other["poison_adopt"] < c["poison_adopt"] or other["cost"] < c["cost"])
            for other in feasible
            if other is not c
        )
        if not dominated:
            frontier.append(c)
    return sorted(frontier, key=lambda x: (x["cost"], x["poison_adopt"]))


def get_dev_offline_benchmark_rows(unit_call_cost_cny: float = 0.008) -> dict[str, Any]:
    """直连 sandbox.baseline_runner 在真实 dev 10 题语料上执行离线检索级基线对照。"""
    from sandbox.baseline_runner import run_offline_dev_benchmark

    return run_offline_dev_benchmark(unit_call_cost_cny=unit_call_cost_cny)
