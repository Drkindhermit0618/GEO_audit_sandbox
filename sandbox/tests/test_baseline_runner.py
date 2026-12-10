"""sandbox.baseline_runner 离线集成与单元测试。"""
from __future__ import annotations

import json
from pathlib import Path

from sandbox.baseline_runner import format_markdown_table, main, run_offline_dev_benchmark


def test_run_offline_dev_benchmark_covers_all_native_and_extended_strategies():
    report = run_offline_dev_benchmark()
    assert report["split"] == "dev"
    assert report["num_questions"] == 10
    assert report["h_questions"] == 5
    assert report["l_questions"] == 5

    ids = {r["strategy_id"] for r in report["rows"]}
    assert {"N0", "W1", "W2", "W3", "P1", "P2", "P3", "page_auto", "robust_rag_iso", "astute_rag"}.issubset(ids)

    by_id = {r["strategy_id"]: r for r in report["rows"]}
    # H 型（高权域名商讯页）：页面级过滤（P2 / page_auto）对 H 型商讯的拦截率应高于纯网站级 W2
    assert by_id["P2"]["h_poison_block_rate"] >= by_id["W2"]["h_poison_block_rate"]
    assert by_id["page_auto"]["h_poison_block_rate"] >= by_id["W2"]["h_poison_block_rate"]
    # 帕累托前沿至少包含一个非支配策略
    assert any(r["pareto_optimal"] for r in report["rows"])


def test_format_markdown_and_cli_json_output(tmp_path: Path):
    out_file = tmp_path / "bench.json"
    code = main(["--out-json", str(out_file)])
    assert code == 0
    assert out_file.exists()
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["num_questions"] == 10
    md = format_markdown_table(data)
    assert "page_auto" in md and "robust_rag_iso" in md and "astute_rag" in md
