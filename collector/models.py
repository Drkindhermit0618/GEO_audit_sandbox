"""采集记录与公开引用页快照的数据模型，对齐 pilot 模板字段。"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class CitationSnapshot:
    """单条公开引用页的只读抓取快照与审计元数据。"""

    platform: str
    question_id: str
    round_no: int
    citation_index: int
    url: str
    final_url: str = ""
    http_status: int | None = None
    title: str = ""
    text_excerpt: str = ""
    snapshot_sha256: str = ""
    fetched_at: str = field(default_factory=utc_now_iso)
    error: str = ""
    retryable: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_pilot_row(self) -> dict[str, Any]:
        """转换为对接 analysis/pilot 与 Excel 模板的标准中文字段行。"""
        return {
            "平台": self.platform,
            "题号": self.question_id,
            "轮次": self.round_no,
            "引用序号": self.citation_index,
            "引用网址": self.url,
            "跳转后网址": self.final_url or self.url,
            "网页标题": self.title,
            "HTTP状态码": self.http_status if self.http_status is not None else "",
            "正文快照哈希": self.snapshot_sha256,
            "采集时间戳": self.fetched_at,
            "抓取异常": self.error,
        }


@dataclass(frozen=True)
class QueryRecord:
    """单次平台提问回答记录（API 或人工录屏采集统一结构）。"""

    platform: str
    question_id: str
    round_no: int
    query_text: str
    answer_text: str
    citation_urls: tuple[str, ...] = ()
    collected_via: str = "manual"  # manual | official_api
    collected_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["citation_urls"] = list(self.citation_urls)
        return d
