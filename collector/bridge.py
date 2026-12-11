"""采集快照与 analysis/pilot 收件箱记录表的桥接导出器。

将四平台采集的回答与公开引用快照（JSON/JSONL）直接转换为与
`pilot/GEO预实验记录模板.xlsx` 表头完全对齐的 `.xlsx` 记录表：
- 自动复用 `analysis.pilot.domains` 与 `pilot/domain_map.csv`（218 条域控表）填报
  主机名、主域名、注册域名与域名级（自动）；
- 产出的工作簿包含 `回答记录` 与 `引用记录` 两个标准工作表，可直接放入
  `data/pilot/inbox/` 并被 `analysis.pilot.inbox.classify` 识别为 `记录表`；
- 全程采用临时文件原子替换写入，避免半截文件污染收件箱。
"""
from __future__ import annotations

import argparse
import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from analysis.pilot import config as pilot_config
from analysis.pilot import domains as pilot_domains

ANSWER_HEADERS = [
    "回答编号",
    "轮次",
    "成员",
    "平台",
    "界面",
    "账号编号",
    "题号",
    "开始时间",
    "结束时间",
    "耗时（分钟）",
    "模型与模式",
    "是否显示引用",
    "引用数",
    "回答全文",
    "截图文件名",
    "异常说明",
]

CITATION_HEADERS = [
    "引用编号",
    "回答编号",
    "序号",
    "标题",
    "链接",
    "显示来源名",
    "主机名",
    "主域名",
    "注册域名",
    "域名级（自动）",
    "备注",
]


@dataclass(frozen=True)
class CitationEntry:
    url: str
    title: str = ""
    source_name: str = ""
    note: str = ""
    snapshot_sha256: str = ""


@dataclass(frozen=True)
class AnswerRecord:
    round_label: str  # 例如 "R1" / "R2"
    member: str
    platform: str  # 豆包 / DeepSeek / 元宝 / 千问
    interface: str  # 网页 / App
    account_id: str
    question_id: str
    answer_text: str
    started_at: str = ""
    ended_at: str = ""
    duration_min: int | float | str = ""
    model_mode: str = "联网搜索开"
    screenshot_name: str = ""
    anomaly: str = ""
    citations: tuple[CitationEntry, ...] = field(default_factory=tuple)

    @property
    def answer_id(self) -> str:
        return f"{self.round_label}-{self.member}-{self.question_id}-{self.platform}-{self.interface}"


def _atomic_save_workbook(wb: Workbook, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp_", suffix=".xlsx")
    os.close(fd)
    try:
        wb.save(tmp_name)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return path


def export_pilot_record_workbook(
    records: Sequence[AnswerRecord],
    output_path: Path,
    *,
    domain_map: dict[str, str] | None = None,
) -> Path:
    """将结构化回答与引用记录原子导出为兼容 `analysis/pilot/inbox.py` 的记录表 `.xlsx`。"""
    dmap = domain_map if domain_map is not None else pilot_domains.load_domain_map(pilot_config.DOMAIN_MAP)

    wb = Workbook()
    ws_ans = wb.active
    ws_ans.title = "回答记录"
    ws_cit = wb.create_sheet("引用记录")

    header_fill = PatternFill("solid", fgColor="005CA2")
    header_font = Font(name="Microsoft YaHei", size=10, bold=True, color="FFFFFF")

    ws_ans.append(ANSWER_HEADERS)
    for cell in ws_ans[1]:
        cell.fill = header_fill
        cell.font = header_font

    ws_cit.append(CITATION_HEADERS)
    for cell in ws_cit[1]:
        cell.fill = header_fill
        cell.font = header_font

    for rec in records:
        ans_id = rec.answer_id
        has_cit = "是" if rec.citations else "否"
        ws_ans.append(
            [
                ans_id,
                rec.round_label,
                rec.member,
                rec.platform,
                rec.interface,
                rec.account_id,
                rec.question_id,
                rec.started_at,
                rec.ended_at,
                rec.duration_min,
                rec.model_mode,
                has_cit,
                len(rec.citations),
                rec.answer_text,
                rec.screenshot_name or f"{ans_id}.png",
                rec.anomaly,
            ]
        )

        for idx, cit in enumerate(rec.citations, start=1):
            dinfo = pilot_domains.describe(cit.url, dmap)
            note_parts = [p for p in (cit.note, f"sha256:{cit.snapshot_sha256[:12]}" if cit.snapshot_sha256 else "") if p]
            ws_cit.append(
                [
                    f"{ans_id}-{idx}",
                    ans_id,
                    idx,
                    cit.title,
                    cit.url,
                    cit.source_name,
                    dinfo.get("主机名", ""),
                    dinfo.get("主域名", ""),
                    dinfo.get("注册域名", ""),
                    dinfo.get("域名级（自动）", "待定"),
                    " | ".join(note_parts),
                ]
            )

    return _atomic_save_workbook(wb, output_path)


def load_records_from_jsonl(jsonl_path: Path) -> list[AnswerRecord]:
    """从 JSONL 文件读取结构化回答与引用列表。"""
    records: list[AnswerRecord] = []
    for raw_line in Path(jsonl_path).read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        obj: dict[str, Any] = json.loads(line)
        cits = tuple(
            CitationEntry(
                url=str(c.get("url", "")),
                title=str(c.get("title", "")),
                source_name=str(c.get("source_name", "")),
                note=str(c.get("note", "")),
                snapshot_sha256=str(c.get("snapshot_sha256", "")),
            )
            for c in obj.get("citations", [])
            if c.get("url")
        )
        records.append(
            AnswerRecord(
                round_label=str(obj.get("round_label", "R1")),
                member=str(obj.get("member", "成员1")),
                platform=str(obj["platform"]),
                interface=str(obj.get("interface", "网页")),
                account_id=str(obj.get("account_id", "")),
                question_id=str(obj["question_id"]),
                answer_text=str(obj.get("answer_text", "")),
                started_at=str(obj.get("started_at", "")),
                ended_at=str(obj.get("ended_at", "")),
                duration_min=obj.get("duration_min", ""),
                model_mode=str(obj.get("model_mode", "联网搜索开")),
                screenshot_name=str(obj.get("screenshot_name", "")),
                anomaly=str(obj.get("anomaly", "")),
                citations=cits,
            )
        )
    return records


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="将采集 JSONL 桥接导出为 analysis/pilot 兼容记录表 .xlsx")
    parser.add_argument("--input", type=Path, required=True, help="输入 JSONL 路径")
    parser.add_argument("--output", type=Path, required=True, help="输出记录表 .xlsx 路径")
    args = parser.parse_args(argv)

    records = load_records_from_jsonl(args.input)
    saved = export_pilot_record_workbook(records, args.output)
    print(f"已导出 {len(records)} 条回答记录至：{saved}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
