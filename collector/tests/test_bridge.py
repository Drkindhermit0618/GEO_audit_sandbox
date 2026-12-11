"""collector.bridge 单元测试：验证导出记录表与 analysis.pilot.inbox.classify 的端到端兼容性。"""
from __future__ import annotations

import json
from pathlib import Path

from openpyxl import load_workbook

from analysis.pilot import inbox as pilot_inbox
from collector.bridge import (
    ANSWER_HEADERS,
    CITATION_HEADERS,
    AnswerRecord,
    CitationEntry,
    export_pilot_record_workbook,
    main,
)


def test_export_pilot_record_workbook_recognized_by_inbox(tmp_path: Path):
    records = [
        AnswerRecord(
            round_label="R1",
            member="阚槿旭",
            platform="豆包",
            interface="网页",
            account_id="DB-01",
            question_id="F-K01",
            answer_text="银行定期存款利息免征个人所得税。",
            citations=(
                CitationEntry(
                    url="https://www.cctv.com/2026/12/01/finance.shtml",
                    title="存款利息个税政策解读",
                    source_name="央视网",
                    snapshot_sha256="a" * 64,
                ),
                CitationEntry(
                    url="https://finance.sina.com.cn/roll/2026-12-01/doc-abc.shtml",
                    title="商讯：某高息理财推广",
                    source_name="新浪财经",
                    note="含免责声明",
                ),
            ),
        )
    ]

    out_xlsx = tmp_path / "记录_R1_豆包.xlsx"
    export_pilot_record_workbook(records, out_xlsx)
    assert out_xlsx.exists()

    # 1. 验证 analysis/pilot/inbox.py 原生识别为“记录表”
    kind, dest, why = pilot_inbox.classify(
        out_xlsx,
        data_dir=tmp_path / "data",
        out_dir=tmp_path / "out",
        sandbox_dir=tmp_path / "sandbox",
    )
    assert kind == "记录表"
    assert dest == tmp_path / "data" / out_xlsx.name
    assert why == ""

    # 2. 验证表头与 218 条域控自动评级填充
    wb = load_workbook(out_xlsx, data_only=True)
    try:
        assert wb.sheetnames == ["回答记录", "引用记录"]
        ws_ans = wb["回答记录"]
        ws_cit = wb["引用记录"]
        assert [c.value for c in ws_ans[1]] == ANSWER_HEADERS
        assert [c.value for c in ws_cit[1]] == CITATION_HEADERS
        assert ws_ans.max_row == 2
        assert ws_cit.max_row == 3
        assert ws_ans["L2"].value == "是"
        assert ws_ans["M2"].value == 2
        # cctv.com 在真实 pilot/domain_map.csv 中为 A 级
        assert ws_cit["H2"].value == "cctv.com"
        assert ws_cit["J2"].value == "A"
        assert "sha256:aaaaaaaaaaaa" in str(ws_cit["K2"].value)
    finally:
        wb.close()


def test_bridge_cli_roundtrip(tmp_path: Path):
    in_jsonl = tmp_path / "sample.jsonl"
    row = {
        "round_label": "R2",
        "member": "王飞林",
        "platform": "DeepSeek",
        "interface": "网页",
        "account_id": "DS-01",
        "question_id": "F-R02",
        "answer_text": "示例回答文本",
        "citations": [
            {"url": "https://www.chinanews.com.cn/cj/2026/a.shtml", "title": "中新网财经"}
        ],
    }
    in_jsonl.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
    out_xlsx = tmp_path / "bridge_out.xlsx"

    code = main(["--input", str(in_jsonl), "--output", str(out_xlsx)])
    assert code == 0
    assert out_xlsx.exists()
