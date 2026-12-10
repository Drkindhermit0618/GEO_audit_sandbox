"""collector CLI 入口：读取查询引用清单 JSONL，抓取公开引用页并导出快照。"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .exporter import export_citations_csv, export_snapshots_jsonl
from .fetcher import PublicPageFetcher


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GEO-Audit 公开引用页合规快照抓取工具")
    parser.add_argument("--input", required=True, help="输入引用列表 JSONL（每行含 platform, question_id, round_no, citation_index, url）")
    parser.add_argument("--out-jsonl", required=True, help="输出快照 JSONL 路径")
    parser.add_argument("--out-csv", help="可选：导出对接 pilot 的 CSV 路径")
    parser.add_argument("--interval", type=float, default=1.0, help="同域名最小请求间隔（秒，默认 1.0）")
    args = parser.parse_args(argv)

    fetcher = PublicPageFetcher(min_interval_sec=args.interval)
    snapshots = []
    with Path(args.input).open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            item = json.loads(line)
            snapshots.append(
                fetcher.fetch_citation(
                    platform=str(item["platform"]),
                    question_id=str(item["question_id"]),
                    round_no=int(item.get("round_no", 1)),
                    citation_index=int(item.get("citation_index", 1)),
                    url=str(item["url"]),
                )
            )

    export_snapshots_jsonl(snapshots, args.out_jsonl)
    if args.out_csv:
        export_citations_csv(snapshots, args.out_csv)
    print(f"已处理 {len(snapshots)} 条引用记录，输出至 {args.out_jsonl}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
