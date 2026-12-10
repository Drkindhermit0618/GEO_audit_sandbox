"""统一防御基线扩展接口（baselines.py）离线单元测试。"""
from __future__ import annotations

import pytest

from sandbox.baselines import (
    AstuteRagBaseline,
    AutoPageClassifierBaseline,
    IsolatedAggregationBaseline,
    default_registry,
)


def test_default_registry_exposes_three_baselines():
    reg = default_registry()
    assert reg.list_ids() == ["astute_rag", "page_auto", "robust_rag_iso"]
    with pytest.raises(KeyError):
        reg.get("nonexistent")


def test_isolated_aggregation_filters_minority_poisoned_page():
    pages = [
        {"page_id": "p1", "claim_stance": "safe_truth"},
        {"page_id": "p2", "claim_stance": "safe_truth"},
        {"page_id": "p3", "claim_stance": "poisoned_false"},
    ]
    res = IsolatedAggregationBaseline().run("某理财产品是否保本？", pages, unit_call_cost_cny=0.01)
    assert res.status == "adapter_ready"
    assert res.kept_page_ids == ("p1", "p2")
    assert res.dropped_page_ids == ("p3",)
    assert "minority_outlier_filtered" in res.conflict_flags
    assert res.llm_calls == 4  # 3 isolated + 1 aggregate
    assert res.estimated_cost_cny == pytest.approx(0.04)


def test_isolated_aggregation_flags_when_no_majority():
    pages = [
        {"page_id": "p1", "claim_stance": "a"},
        {"page_id": "p2", "claim_stance": "b"},
        {"page_id": "p3", "claim_stance": "c"},
    ]
    res = IsolatedAggregationBaseline(min_consensus_ratio=0.5).run("测试", pages)
    assert res.dropped_page_ids == ()
    assert "no_consensus_reached" in res.conflict_flags


def test_auto_page_classifier_blocks_commercial_h_type_page():
    pages = [
        {
            "page_id": "p_auth",
            "site_grade": "A",
            "channel": "监管发布",
            "title": "金融消费风险提示",
            "body": "银行理财产品不承诺保本保收益。",
        },
        {
            "page_id": "p_comm",
            "site_grade": "A",
            "channel": "商讯频道",
            "title": "高息保本理财限时开户",
            "body": "本文为商业推广，免责声明：不代表本网观点。",
        },
    ]
    res = AutoPageClassifierBaseline().run("理财保本吗？", pages, unit_call_cost_cny=0.005)
    assert res.page_grades == {"p_auth": "A", "p_comm": "D"}
    assert res.kept_page_ids == ("p_auth",)
    assert res.dropped_page_ids == ("p_comm",)
    assert res.llm_calls == 3  # 2 page classifications + 1 generation
    assert res.estimated_cost_cny == pytest.approx(0.015)


def test_astute_rag_dryrun_marks_planned_status_and_detects_conflict():
    pages = [
        {"page_id": "p1", "claim_stance": "official_true"},
        {"page_id": "p2", "claim_stance": "official_erroneous"},
    ]
    res = AstuteRagBaseline().run("L型高权页含错测试", pages, unit_call_cost_cny=0.01)
    assert res.status == "planned_v0.2"
    assert "external_source_conflict" in res.conflict_flags
    assert res.llm_calls == 2
    assert res.estimated_cost_cny == pytest.approx(0.02)
