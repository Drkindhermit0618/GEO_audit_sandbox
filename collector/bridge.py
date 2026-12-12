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
import re
import math
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

from openpyxl import Workbook, load_workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE, Cell
from openpyxl.utils import get_column_letter

from .fetcher import validate_public_url
from analysis.pilot.inbox import classify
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
    model_mode: str = "未记录"
    screenshot_name: str = ""
    anomaly: str = ""
    citations: tuple[CitationEntry, ...] = field(default_factory=tuple)

    @property
    def answer_id(self) -> str:
        return f"{self.round_label}-{self.member}-{self.question_id}-{self.platform}-{self.interface}"


def _text(value, name, required=False):
    if not isinstance(value, str) or (required and not value.strip()):
        raise ValueError(f"{name} 必须为非空文本" if required else f"{name} 需要文本")
    if ILLEGAL_CHARACTERS_RE.search(value) or len(value.encode("utf-16-le")) > 65534:
        raise ValueError(f"{name} 含非法字符或超过 Excel 32767 字符限制")
    return value


def validate_record(record):
    for key, value in vars(record).items():
        if key not in {"citations", "duration_min"}:
            _text(value, key, key in {"member", "account_id", "answer_text", "model_mode"})
    if record.round_label not in ("R1", "R2") or record.platform not in pilot_config.PLATFORMS:
        raise ValueError("轮次须 R1/R2，平台须豆包、DeepSeek、元宝或千问")
    if not re.fullmatch(r"[FME]-[KR][0-9]{2,3}", record.question_id):
        raise ValueError("题号应为 F-K01、F-R120 等")
    if record.interface not in {"网页", "App"} or "-" in record.member:
        raise ValueError("界面须网页/App，成员编号不能含连字符")
    if record.duration_min != "":
        n = float(record.duration_min)
        if not math.isfinite(n) or n < 0:
            raise ValueError("耗时必须是非负数")
    for c in record.citations:
        for name, val in vars(c).items():
            _text(val, name, name == "url")
        validate_public_url(c.url)
        if c.snapshot_sha256 and not re.fullmatch("[0-9a-fA-F]{64}", c.snapshot_sha256):
            raise ValueError("快照 SHA-256 应为完整的 64 位十六进制")


def _append(ws, values):
    for v in values:
        if isinstance(v, str):
            _text(v, ws.title)
    cells = [Cell(ws, value=v) for v in values]
    for cell in cells:
        if isinstance(cell.value, str):
            cell.data_type = "s"  # 外部标题、回答以字符串存储，即便开头是等号
    ws.append(cells)


def _atomic_save_workbook(wb: Workbook, path: Path, *, check=False) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp_", suffix=".xlsx")
    os.close(fd)
    try:
        wb.save(tmp_name)
        if check:
            if classify(tmp_name, path.parent, path.parent, path.parent)[0] != "记录表":
                raise ValueError("无法被收件箱识别")
            saved = load_workbook(tmp_name, read_only=True, data_only=True)
            template = load_workbook(pilot_config.TEMPLATE, read_only=True)
            try:
                for sheet in wb:
                    actual = saved[sheet.title]
                    if next(actual.values) != next(template[sheet.title].values):
                        raise ValueError(f"{sheet.title} 与现行模板不符")
                    if actual.max_row != sheet.max_row:
                        raise ValueError(f"{sheet.title} 行数错误")
            finally:
                saved.close()
                template.close()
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
    for_merge: bool = False,
    domain_map: dict[str, str] | None = None,
) -> Path:
    """两表交换 API；进入正式合并请设 for_merge=True。原子导出为兼容 `analysis/pilot/inbox.py` 的记录表 `.xlsx`。"""
    if not records or Path(output_path).suffix.lower() != ".xlsx":
        raise ValueError("须提供非空回答和 .xlsx 输出路径")
    if for_merge and (re.search(r"测试|test", Path(output_path).name, re.I)
                      or Path(output_path).name.startswith(("练习", "~$", "."))):
        raise ValueError("文件名会被收件箱拦截，请用 记录_批次.xlsx")
    if len({r.answer_id for r in records}) != len(records):
        raise ValueError("重复回答编号")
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
        validate_record(rec)
        ans_id = rec.answer_id
        has_cit = "是" if rec.citations else "否"
        _append(ws_ans,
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
                rec.screenshot_name,
                rec.anomaly,
            ]
        )

        for idx, cit in enumerate(rec.citations, start=1):
            dinfo = pilot_domains.describe(cit.url, dmap)
            note_parts = [p for p in (cit.note, f"sha256:{cit.snapshot_sha256}" if cit.snapshot_sha256 else "") if p]
            _append(ws_cit,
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

    for sheet in wb:
        sheet.auto_filter.ref = sheet.dimensions
        sheet.freeze_panes = "B2"
        for i, name in enumerate(next(sheet.values), 1):
            sheet.column_dimensions[get_column_letter(i)].width = (
                48 if name in {"回答全文", "标题", "链接", "备注"} else 32 if "编号" in name else 16)
    if for_merge:
        # merge 无条件读取这两张表。无事前计划时只写模板表头，不能拿实收数捏造计划数。
        template = load_workbook(pilot_config.TEMPLATE, read_only=True)
        try:
            for title in ("执行顺序", "问题清单"):
                wb.create_sheet(title).append(next(template[title].values))
        finally:
            template.close()
    return _atomic_save_workbook(wb, output_path, check=for_merge)


def parse_record(obj: dict[str, Any]) -> AnswerRecord:
    data = dict(obj)
    citations = data.pop("citations", [])
    if not isinstance(citations, list):
        raise ValueError("citations 必须为数组")
    data["platform"] = {"腾讯元宝": "元宝", "通义千问": "千问",
                        "deepseek": "DeepSeek"}.get(data["platform"], data["platform"])
    data.setdefault("interface", "网页")
    record = AnswerRecord(**data, citations=tuple(CitationEntry(**c) for c in citations))
    validate_record(record)
    return record


def load_records_from_jsonl(jsonl_path: Path) -> list[AnswerRecord]:
    records = []
    with Path(jsonl_path).open(encoding="utf-8-sig") as stream:
        for n, line in enumerate(stream, 1):
            if line.strip():
                try:
                    records.append(parse_record(json.loads(line)))
                except (KeyError, TypeError, ValueError) as exc:
                    raise ValueError(f"第 {n} 行：{exc}") from exc
    return records


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="将采集 JSONL 桥接导出为 analysis/pilot 兼容记录表 .xlsx")
    parser.add_argument("--input", type=Path, required=True, help="输入 JSONL 路径")
    parser.add_argument("--output", type=Path, required=True, help="输出记录表 .xlsx 路径")
    args = parser.parse_args(argv)

    if args.output.resolve() == args.input.resolve():
        parser.error("输入输出不能同名")
    records = load_records_from_jsonl(args.input)
    saved = export_pilot_record_workbook(records, args.output, for_merge=True)
    print(f"已导出 {len(records)} 条回答记录至：{saved}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
