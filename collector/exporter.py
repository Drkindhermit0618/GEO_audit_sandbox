"""原子导出采集快照至 JSONL 与对齐 analysis/pilot 字段的 CSV。"""
from __future__ import annotations

import csv
import json
import os
import tempfile
from pathlib import Path
from typing import Iterable

from .models import CitationSnapshot

PILOT_CSV_COLUMNS = [
    "平台",
    "题号",
    "轮次",
    "引用序号",
    "引用网址",
    "跳转后网址",
    "网页标题",
    "HTTP状态码",
    "正文快照哈希",
    "采集时间戳",
    "抓取异常",
]


def _atomic_write_text(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp_", suffix=path.suffix)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(content)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return path


def export_snapshots_jsonl(snapshots: Iterable[CitationSnapshot], output_path: str | Path) -> Path:
    """以原子写入方式导出标准 JSONL 快照台账。"""
    lines = [json.dumps(s.to_dict(), ensure_ascii=False) for s in snapshots]
    payload = ("\n".join(lines) + "\n") if lines else ""
    return _atomic_write_text(Path(output_path), payload)


def export_citations_csv(snapshots: Iterable[CitationSnapshot], output_path: str | Path) -> Path:
    """导出与 pilot/GEO预实验记录模板 对齐的中文字段 CSV（UTF-8 BOM 兼容 Excel）。"""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp_", suffix=".csv")
    try:
        with os.fdopen(fd, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=PILOT_CSV_COLUMNS)
            writer.writeheader()
            for snap in snapshots:
                writer.writerow({k: "'" + v if isinstance(v, str) and v.lstrip().startswith(
                    ("=", "+", "-", "@")) else v for k, v in snap.to_pilot_row().items()})
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return path
