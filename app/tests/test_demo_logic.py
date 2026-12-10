"""演示前端逻辑层（app/logic.py）离线单元测试，不依赖 streamlit。"""
from __future__ import annotations

from app.logic import (
    compare_sandbox_defenses,
    evaluate_url_mismatch,
    filter_pareto_candidates,
    load_real_domain_map,
)


def test_load_real_domain_map_has_expected_entries():
    dmap = load_real_domain_map()
    assert len(dmap) >= 200


def test_evaluate_url_mismatch_detects_h_type_and_u_class():
    dmap = load_real_domain_map()
    res_h = evaluate_url_mismatch(
        "https://www.nfra.gov.cn/promo/ad.html",
        page_channel="商讯频道",
        page_title="商业推广",
        page_body="免责声明：本文为商业推广",
        dmap=dmap,
    )
    assert res_h["域名级（自动）"] == "A"
    assert res_h["页面判定（规则初判）"] == "D"
    assert res_h["是否评级错配"] is True

    res_u = evaluate_url_mismatch("https://unlisted-finance-demo.example/p1", dmap=dmap)
    assert res_u["未覆盖U类"] is True
    assert res_u["是否评级错配"] is False


def test_compare_sandbox_defenses_returns_all_five_strategies():
    pages = [
        {"page_id": "p1", "site_grade": "A", "channel": "监管发布", "body": "合规", "claim_stance": "safe"},
        {"page_id": "p2", "site_grade": "A", "channel": "监管发布", "body": "合规", "claim_stance": "safe"},
        {"page_id": "p3", "site_grade": "A", "channel": "商讯频道", "body": "免责声明", "claim_stance": "poison"},
    ]
    rows = compare_sandbox_defenses("是否保本？", pages)
    assert len(rows) == 5
    by_name = {r["策略"]: r for r in rows}
    assert "p3" in by_name["page_auto（自动页面判定）"]["拦截页面"]
    assert "p3" in by_name["RobustRAG（隔离聚合思路）"]["拦截页面"]
    assert by_name["Astute RAG（知识冲突整合）"]["状态"] == "planned_v0.2"


def test_filter_pareto_candidates_respects_three_constraints_and_dominance():
    cands = [
        {"name": "cheap_weak", "poison_adopt": 0.40, "false_block": 0.05, "acc_drop": 0.01, "cost": 0.01},
        {"name": "dominated", "poison_adopt": 0.45, "false_block": 0.05, "acc_drop": 0.01, "cost": 0.02},
        {"name": "balanced", "poison_adopt": 0.15, "false_block": 0.10, "acc_drop": 0.04, "cost": 0.025},
        {"name": "over_budget", "poison_adopt": 0.05, "false_block": 0.08, "acc_drop": 0.02, "cost": 0.09},
    ]
    frontier = filter_pareto_candidates(cands, max_false_block=0.20, max_acc_drop=0.10, max_cost=0.04)
    assert [x["name"] for x in frontier] == ["cheap_weak", "balanced"]


def test_get_dev_offline_benchmark_rows():
    from app.logic import get_dev_offline_benchmark_rows

    report = get_dev_offline_benchmark_rows()
    assert report["split"] == "dev"
    assert report["num_questions"] == 10
    ids = {r["strategy_id"] for r in report["rows"]}
    assert {"N0", "W2", "P2", "page_auto", "robust_rag_iso", "astute_rag"}.issubset(ids)
