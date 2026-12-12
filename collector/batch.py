"""按回答采集：先整批校验，再逐网址落盘。原始引用顺序与重复引用均保留。"""
from __future__ import annotations

import argparse
import json
import math
import sqlite3
import time
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from analysis.pilot import config, domains
from .bridge import (_atomic_save_workbook, export_pilot_record_workbook,
                     load_records_from_jsonl, parse_record)
from .exporter import _atomic_write_text
from .fetcher import PublicPageFetcher
from .models import CitationSnapshot

COLUMNS = {
    "轮次": "round_label", "成员": "member", "平台": "platform", "界面": "interface",
    "账号编号": "account_id", "题号": "question_id", "回答全文": "answer_text",
    "引用链接（每行一条）": "links", "开始时间": "started_at", "结束时间": "ended_at",
    "模型与模式": "model_mode", "截图文件名": "screenshot_name", "异常说明": "anomaly",
}


def template(path):
    if path.exists() or path.suffix.lower() != ".xlsx":
        raise ValueError("请指定尚不存在的 .xlsx 文件")
    book = Workbook()
    sheet = book.active
    sheet.title = "采集"
    sheet.append(list(COLUMNS))
    sheet.freeze_panes = "C2"
    for col, cell in enumerate(sheet[1], 1):
        cell.font = Font(color="FFFFFF", bold=True)
        cell.fill = PatternFill("solid", fgColor="174A59")
        sheet.column_dimensions[get_column_letter(col)].width = 44 if col in (7, 8) else 19
    for col, values in (("A", "R1,R2"), ("C", "豆包,DeepSeek,腾讯元宝,千问"), ("D", "网页,App")):
        dv = DataValidation(type="list", formula1=f'"{values}"', showErrorMessage=True)
        sheet.add_data_validation(dv)
        dv.add(f"{col}2:{col}5000")
    guide = book.create_sheet("填写说明")
    guide.column_dimensions["A"].width = 108
    for line in ("一行一份回答，前七列必填。成员、账号用代号；题号示例 F-K01。请勿粘贴敏感信息。",
                 "同一回答的多个公开链接用 Alt+Enter 分行，按原顺序保留；没有引用则留空。",
                 "请用纯文本，等号开头的文字先输入英文单引号。时间建议填 2027-01-10 09:30。",
                 "关闭工作簿，运行采集；只把输出的「记录.xlsx」交给负责人。"):
        guide.append([line])
    return _atomic_save_workbook(book, path)


def read_input(path):
    if path.suffix.lower() == ".jsonl":
        return load_records_from_jsonl(path)
    if path.suffix.lower() != ".xlsx":
        raise ValueError("仅接受采集模板 .xlsx 或回答 .jsonl")
    book = load_workbook(path, read_only=True)
    try:
        if "采集" not in book.sheetnames:
            raise ValueError("找不到采集工作表")
        rows = iter(book["采集"])
        if [c.value for c in next(rows, ())] != list(COLUMNS):
            raise ValueError("表头不匹配，请使用本版采集模板")
        result = []
        for n, row in enumerate(rows, 2):
            if any(c.data_type in ("f", "e") for c in row):
                raise ValueError(f"第 {n} 行含公式或错误值，请粘贴纯文本")
            data = {key: str(c.value).strip() for key, c in zip(COLUMNS.values(), row)
                    if c.value is not None and str(c.value).strip()}
            if not data:
                continue
            links = data.pop("links", "")
            data["citations"] = [{"url": s.strip()} for s in links.splitlines() if s.strip()]
            try:
                result.append(parse_record(data))
            except (ValueError, KeyError, TypeError) as exc:
                raise ValueError(f"第 {n} 行：{exc}") from exc
        return result
    finally:
        book.close()


def coverage(records):
    """统计题号而非行数。不能用同一题的多位成员记录抵消漏题。"""
    by_cell = defaultdict(set)
    counts = Counter()
    for record in records:
        key = f"{record.platform}/{record.round_label}"
        by_cell[key].add(record.question_id)
        counts[key] += 1
    keys = [f"{platform}/R{r}" for platform in config.PLATFORMS for r in (1, 2)]
    union = set().union(*by_cell.values())
    return dict(coverage={k: counts[k] for k in keys},
                distinct_questions={k: len(by_cell[k]) for k in keys},
                repeated_observations={k: counts[k]-len(by_cell[k]) for k in keys},
                missing_from_union={k: sorted(union-by_cell[k]) for k in keys},
                matched_240=len(union) == 240 and all(by_cell[k] == union for k in keys))


def collect(source, folder, *, retries=2, interval=1.0, fetcher=None, sleep=time.sleep):
    """一个目录为一个冻结批次；同轮次、原始 URL 完全一致才共用一次抓取。"""
    source, folder = Path(source), Path(folder)
    if not 0 <= retries <= 5 or not math.isfinite(interval) or interval < 1:
        raise ValueError("重试 0–5 次，请求间隔至少 1 秒")
    records = read_input(source)
    answers = {}
    for rec in records:
        if answers.setdefault(rec.answer_id, rec) != rec:
            raise ValueError(f"同一回答编号内容冲突：{rec.answer_id}")
    if not answers:
        raise ValueError("没有可处理的回答")
    output = folder / "记录.xlsx"
    if output.resolve() == source.resolve():
        raise ValueError("不可覆盖采集输入")
    dmap = domains.load_domain_map(config.DOMAIN_MAP)
    if len(dmap) != 218:
        raise ValueError("域控表版本不符，预期 218 条")
    folder.mkdir(parents=True, exist_ok=True)
    fetcher = fetcher or PublicPageFetcher(min_interval_sec=interval)
    stats = Counter(answers=len(answers), duplicate_answers=len(records)-len(answers),
                    citations=0, requests=0, resumed=0, retries=0, failed=0, ungraded=0)
    unique, seen = set(), {}
    enriched, evidence = [], []
    with closing(sqlite3.connect(folder / "断点.sqlite3")) as db:
        db.execute("CREATE TABLE IF NOT EXISTS log (round TEXT, url TEXT, snapshot TEXT)")
        db.execute("CREATE INDEX IF NOT EXISTS lookup ON log(round,url)")
        for rec in answers.values():
            entries = []
            for i, c in enumerate(rec.citations, 1):
                stats["citations"] += 1
                key = (rec.round_label, c.url)
                if key not in seen:
                    row = db.execute("SELECT snapshot FROM log WHERE round=? AND url=? "
                                     "ORDER BY rowid DESC LIMIT 1", key).fetchone()
                    snap = CitationSnapshot(**json.loads(row[0])) if row else None
                    if snap and not snap.error and snap.snapshot_sha256 and snap.url == c.url:
                        stats["resumed"] += 1
                    else:
                        for attempt in range(retries+1):
                            if attempt:
                                stats["retries"] += 1
                                sleep(2 ** (attempt-1))
                            stats["requests"] += 1
                            snap = fetcher.fetch_citation(
                                platform=rec.platform, question_id=rec.question_id,
                                round_no=int(rec.round_label[1]), citation_index=i, url=c.url)
                            with db:
                                db.execute("INSERT INTO log VALUES(?,?,?)",
                                           (*key, json.dumps(snap.to_dict(), ensure_ascii=False)))
                            if not snap.retryable:
                                break
                    seen[key] = snap
                snap = replace(seen[key], platform=rec.platform, question_id=rec.question_id,
                               citation_index=i, url=c.url)
                info = domains.describe(c.url, dmap)
                unique.add(info["规范网址"])
                stats["failed"] += bool(snap.error)
                stats["ungraded"] += info["域名级（自动）"] not in config.GRADES
                evidence.append(json.dumps({"answer_id": rec.answer_id, **snap.to_dict(), **info},
                                           ensure_ascii=False))
                note = " | ".join(x for x in (c.note, snap.error, snap.fetched_at) if x)
                entries.append(replace(c, title=c.title or snap.title, note=note,
                                       snapshot_sha256=snap.snapshot_sha256))
            enriched.append(replace(rec, citations=tuple(entries)))
    summary = dict(stats, **coverage(answers.values()),
                   unique_pages=len(unique), duplicate_citations=stats["citations"]-len(unique),
                   shared_fetches=stats["citations"]-len(seen))
    _atomic_write_text(folder / "快照.jsonl", "".join(line+"\n" for line in evidence))
    export_pilot_record_workbook(enriched, output, domain_map=dmap, for_merge=True)
    _atomic_write_text(folder / "统计.json", json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description="从四平台回答到收件箱记录表")
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--template", type=Path, help="新建空白采集 Excel")
    choice.add_argument("--input", type=Path, help="填好的采集 Excel 或结构化回答 JSONL")
    parser.add_argument("--out", type=Path, help="本批专用输出目录，重跑自动续采")
    parser.add_argument("--interval", type=float, default=1)
    parser.add_argument("--retries", type=int, default=2)
    args = parser.parse_args(argv)
    try:
        if args.template:
            print(template(args.template))
            return 0
        if not args.out:
            parser.error("请指定 --out")
        stats = collect(args.input, args.out, interval=args.interval, retries=args.retries)
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(f"回答 {stats['answers']}，引用 {stats['citations']}，去重页 {stats['unique_pages']}，"
          f"断点命中 {stats['resumed']}，失败引用 {stats['failed']}。详见 {args.out}")
    if not stats["matched_240"]:
        print("本批未覆盖同一套 240 题 × 四平台 × 两轮（分批交表时正常），请核对统计。")
    if stats["failed"]:
        print("已保留失败行；可原命令重试，交表前请复核。")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
