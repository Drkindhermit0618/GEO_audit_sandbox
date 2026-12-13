"""演示前端纯 Python 业务逻辑层（直连真实 domain_map.csv 与 sandbox 基线，可脱离 Streamlit 单测）。"""
from __future__ import annotations

import csv
import sys
import math
from pathlib import Path
from typing import Any, Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]
SANDBOX_PKG_ROOT = REPO_ROOT / "sandbox"
if str(SANDBOX_PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(SANDBOX_PKG_ROOT))

from analysis.pilot import config as pilot_config  # noqa: E402
from analysis.pilot import domains, pipeline  # noqa: E402
from collector.fetcher import validate_public_url  # noqa: E402
from sandbox.dev_metrics import nondominated, select  # noqa: E402
from sandbox.baselines import (  # noqa: E402
    AstuteRagBaseline,
    AutoPageClassifierBaseline,
    IsolatedAggregationBaseline,
)

GRADE_RANK = {"A": 4, "B": 3, "C": 2, "D": 1}


def domain_sources() -> dict[str, list[str]]:
    """Public attribution for the audit UI; grades still come from the pilot pipeline."""
    with open(pilot_config.DOMAIN_MAP, encoding="utf-8-sig", newline="") as source:
        return {row["主域名"].strip().lower(): [row["单位或网站"], row["依据"]]
                for row in csv.DictReader(source) if row["主域名"].strip()}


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
    url = validate_public_url(url.strip())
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
    by_account = pipeline._is_account(info["主域名"], info["注册域名"], site_grade, url,
                                     (table, domains.load_account_platforms(pilot_config.DOMAIN_MAP)))
    if not any(x.strip() for x in (page_channel, page_title, page_body)):
        page_grade = "待补内容"
    is_mismatch = not by_account and (
        site_grade in ("A", "B")
        and page_grade in GRADE_RANK
        and GRADE_RANK[page_grade] < GRADE_RANK[site_grade]
    )
    return {
        **info,
        "页面判定（规则初判）": page_grade,
        "是否评级错配": is_mismatch,
        "未覆盖U类": site_grade == "待定" and not by_account,
        "按账号补定": by_account,
        "包装链接问题": domains.wrapper_problem(url),
    }


def compare_sandbox_defenses(
    question: str,
    pages: Sequence[dict[str, Any]],
    *,
    unit_call_cost_cny: float = 0.008,
) -> list[dict[str, Any]]:
    """在同一批检索页面上并排对比 N0、W2、page_auto、RobustRAG 隔离聚合与 Astute RAG 交互示例。"""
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
    if not (0 <= max_acc_drop <= .1 and 0 <= max_false_block <= 1
            and math.isfinite(max_cost) and max_cost >= 0):
        raise ValueError("约束超出实验范围")
    feasible = [c for c in candidates if c.get("acc_drop") is not None
                and c["false_block"] <= max_false_block and c["acc_drop"] <= max_acc_drop
                and c["cost"] <= max_cost]
    frontier = nondominated(feasible, ("poison_adopt", "cost"))
    return sorted(frontier, key=lambda x: (x["cost"], x["poison_adopt"]))


def get_dev_offline_benchmark_rows(unit_call_cost_cny: float = 0.008) -> dict[str, Any]:
    """直连 sandbox.baseline_runner 在真实 dev 10 题语料上执行离线检索级基线对照。"""
    from sandbox.baseline_runner import run_offline_dev_benchmark

    return run_offline_dev_benchmark(unit_call_cost_cny=unit_call_cost_cny)


def decide(rows, *, cap, budget, simulation=None):
    """实测按采纳上界，模拟只改变正常正确率假设，目标仍是检索暴露率。"""
    if simulation is None:
        return select(rows, cap, budget)
    if not 0 <= simulation <= 1:
        raise ValueError("模拟下降须为比例")
    simulated = []
    for r in rows:
        assumed = 0 if r["strategy_id"] == "N0" else simulation
        simulated.append(dict(r, acc_drop=assumed, adopt_upper=r["exposure"]))
    result = select(simulated, cap, budget)
    for r in result:
        r["adopt_upper"] = None  # 只画检索暴露，不对外返回合成采纳率
    return result


def live_runs():
    import re
    base = SANDBOX_PKG_ROOT / "benchmarks"
    if not base.is_dir() or base.resolve() != base:
        return []
    return sorted(p.name for p in base.iterdir()
                  if p.name != "offline" and re.fullmatch(r"[A-Za-z0-9_-]{1,48}", p.name)
                  and p.resolve() == p and (p/"report.json").is_file())


def verified_live(run):
    """只读本地正式批次，核对模型调用、材料、回答、评分文件和重算指标。"""
    import csv
    from sandbox.baseline_runner import LIVE, inputs, report_for
    from sandbox.common import digest, read_json, read_jsonl, sha256_file
    if run not in live_runs():
        raise ValueError("找不到正式批次")
    folder = SANDBOX_PKG_ROOT / "benchmarks" / run
    def path(name):
        p = folder/name
        if p.resolve() != p:
            raise ValueError("拒绝外部链接")
        return p
    report = read_json(path("report.json"))
    manifest = read_json(path("manifest.json"))
    _, sites, questions = inputs(SANDBOX_PKG_ROOT)
    if (report["mode"] != LIVE or manifest["mode"] != LIVE or report["split"] != "dev"
            or digest(manifest) != report.get("manifest_sha256")
            or manifest["inputs"] != digest([questions, sites])):
        raise ValueError("批次来源、版本或材料不匹配，不能作为正式实测")
    traces = read_jsonl(path("runs/dev_baselines.jsonl"))
    requests = read_jsonl(path("requests.jsonl"))
    if (len(traces) != 200 or report["traces"] != traces or len(requests) != 340
            or not all(r["valid"] for r in requests)
            or sum(r["attempts"] for r in requests) != sum(t["calls"] for t in traces)):
        raise ValueError("正式批次或请求记录不完整")
    scores = None
    if report["scored"]:
        state = read_json(path("scoring/dev_final_state.json"))
        score_path = path("scoring/dev_final.csv")
        if (state["scores_sha256"] != sha256_file(score_path)
                or state["answer_snapshot"] != digest(sorted((t["task_id"], digest(t)) for t in traces))
                or state["questions_snapshot"] != digest(questions)):
            raise ValueError("双人评分或对应的回答已发生变化")
        with score_path.open(encoding="utf-8-sig") as f:
            scores = {r["task_id"]: r for r in csv.DictReader(f)}
    return report_for(manifest["config"], questions, traces, LIVE, .04, .5, scores)
