"""合规采集与公开引用页快照抓取脚手架。

仅用于公开可访问引用页的只读抓取与 SHA-256 快照留痕，对接 analysis/pilot 六步流水线。
严禁对商业 AI 搜索平台执行对抗注入或绕过鉴权的自动化爬取。
"""
from .models import CitationSnapshot, QueryRecord
from .fetcher import PublicPageFetcher, validate_public_url
from .exporter import export_snapshots_jsonl, export_citations_csv

__all__ = [
    "CitationSnapshot",
    "QueryRecord",
    "PublicPageFetcher",
    "validate_public_url",
    "export_snapshots_jsonl",
    "export_citations_csv",
]
