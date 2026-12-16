"""离线分发和回收四平台采集表。"""
import argparse
import csv
import math
import re
from dataclasses import asdict
from pathlib import Path
from zipfile import BadZipFile

from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.datavalidation import DataValidation

from collector.batch import read_input
from collector.fetcher import PublicPageFetcher
from collector.models import CitationSnapshot
from collector.bridge import parse_record
from collector.exporter import _atomic_write_text
from .capture_qc import SCENES, dump, index, read_rows
from .pilot.config import PLATFORMS

PLAT = ["腾讯元宝" if p == "元宝" else p for p in PLATFORMS]
ROUNDS = {"T1": "R1", "T2": "R2"}
HEADER = "平台 窗口 题号 场景 题干 成员 账号编号 界面 模型与模式 回答全文 引用链接 截图文件名".split()
HELP = """只交 CSV 或 Excel 一份。前五列和截图名不要改。题干空白请对照冻结题单。
成员填不含短横线的代号，账号用代号，界面选网页或 App，照录模型与模式及完整回答。
引用按显示顺序一行一个完整 http(s) 链接（Alt+Enter），无引用留空。不要填公式。
截图另交，按末列命名：平台_窗口_题号.png。平台：豆包、DeepSeek、腾讯元宝、千问；窗口：T1/T2。"""


def plan(path):
    rows = index(read_rows(path), lambda r: r.get("question_id"))
    if not rows or any(not re.fullmatch(r"F-[KR][0-9]{2,3}", q)
                       or row.get("scene") not in SCENES or None in row
                       for q, row in rows.items()):
        raise ValueError("检查题库题号、场景和列数")
    return {q: (r["scene"], (r.get("question_text") or "").strip()) for q, r in rows.items()}


def screenshot(p, t, q):
    return f"{p}_{t}_{q}.png"


def split(bank, out):
    (out / "填写说明.txt").write_text(HELP, encoding="utf-8-sig")
    for p in PLAT:
        for t in ROUNDS:
            path = out / f"{p}_{t}"
            book = Workbook()
            sheet = book.active
            sheet.title = "采集"
            sheet.freeze_panes = "F2"
            sheet.append(HEADER)
            for col in "ABCDEFGHIJKL":
                sheet.column_dimensions[col].width = 45 if col in "EJKL" else 16
            for col, options in [("A", [p]), ("B", [t]), ("H", ["网页", "App"])]:
                dv = DataValidation(type="list", formula1='"' + ",".join(options) + '"',
                                    showErrorMessage=True)
                sheet.add_data_validation(dv)
                dv.add(f"{col}2:{col}{len(bank)+1}")
            with path.with_suffix(".csv").open("w", encoding="utf-8-sig", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(HEADER)
                for q, (scene, prompt) in bank.items():
                    row = [p, t, q, scene, prompt, "", "", "", "", "", "", screenshot(p, t, q)]
                    writer.writerow(row)
                    sheet.append(row)
                    sheet.cell(sheet.max_row, 5).data_type = "s"
            guide = book.create_sheet("填写说明")
            guide.column_dimensions["A"].width = 115
            for line in HELP.splitlines():
                guide.append([line])
            book.save(path.with_suffix(".xlsx"))


def table(path):
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            yield from csv.reader(f, strict=True)
    elif path.suffix.lower() == ".xlsx":
        book = load_workbook(path, read_only=True)
        try:
            for n, row in enumerate(book["采集"], 1):
                if any(c.data_type in ("f", "e") for c in row):
                    raise ValueError(f"第 {n} 行含公式或错误，请粘贴纯文本")
                yield ["" if c.value is None else str(c.value) for c in row]
        finally:
            book.close()
    else:
        raise ValueError("只接受 CSV 或 XLSX")


def convert(row, bank, shots):
    if len(row) != len(HEADER):
        raise ValueError("列数不符，请检查逗号、引号或换行")
    p, t, q, scene, prompt, member, account, ui, mode, answer, links, shot = map(str.strip, row)
    if p not in PLAT or t not in ROUNDS:
        raise ValueError("平台或窗口错误，请按原模板恢复")
    if bank.get(q) != (scene, prompt):
        raise ValueError("题号、场景或题干与题库不符")
    for name, value in zip(HEADER[5:10], (member, account, ui, mode, answer)):
        if not value:
            raise ValueError(f"缺少{name}")
    expected = screenshot(p, t, q)
    if shot != expected or not (shots / expected).is_file() or not (shots / expected).stat().st_size:
        raise ValueError(f"请核对截图索引并补交非空文件 {expected}")
    try:
        return parse_record(dict(platform=p, round_label=ROUNDS[t], question_id=q,
                                 member=member, account_id=account, interface=ui, model_mode=mode,
                                 answer_text=answer, screenshot_name=shot,
                                 citations=[dict(url=u.strip()) for u in links.splitlines() if u.strip()]))
    except ValueError as exc:
        raise ValueError(f"请核对回答、界面和引用网址：{exc}") from exc


def merge(bank, files, shots, out):
    errors, records, sources = [], {}, {}
    for path in files:
        try:
            rows = table(path)
            if next(rows, None) != HEADER:
                rows.close()
                raise ValueError("表头不匹配，请恢复原模板列")
            count = 0
            for n, row in enumerate(rows, 2):
                if not any(row):
                    continue
                count += 1
                location = f"{path.name} 第 {n} 行"
                try:
                    a = convert(row, bank, shots)
                    key = a.platform, a.round_label, a.question_id
                    if key in records and records[key] != a:
                        raise ValueError(f"与 {sources[key]} 重复冲突，请确认唯一主回答")
                    records[key] = a
                    sources.setdefault(key, location)
                except (ValueError, OSError) as exc:
                    errors.append(f"{location}：{exc}")
            if not count:
                errors.append(f"{path.name}：没有回答行")
        except (ValueError, KeyError, OSError, csv.Error, BadZipFile) as exc:
            errors.append(f"{path.name}：{exc}")
    if errors:
        _atomic_write_text(out / "errors.md", "# 请修正后重新合并\n\n- " + "\n- ".join(errors) + "\n")
        return 1
    answers, snapshots = [], []
    for key in sorted(records):
        a = records[key]
        answers.append(dump(asdict(a)) + "\n")
        for i, c in enumerate(a.citations, 1):
            snapshots.append(dump(dict(answer_id=a.answer_id, citation_index=i, url=c.url,
                                       error="未抓取（离线登记）", http_status=None)) + "\n")
    _atomic_write_text(out / "answers.jsonl", "".join(answers))
    _atomic_write_text(out / "snapshots.jsonl", "".join(snapshots))
    print(f"{len(answers)} 份回答，{len(snapshots)} 条引用未抓取，仅供覆盖检查")
    return 0


def fetch_snapshots(folder, interval, dry_run):
    """按轮次和原始 URL 共享抓取，逐引用保留 QC 主键。"""
    path = folder / "snapshots.jsonl"
    rows = index(read_rows(path), lambda s: (s["answer_id"], s["citation_index"]))
    groups = {}
    answers = index(read_input(folder / "answers.jsonl"), lambda a: a.answer_id)
    count = 0
    for a in answers.values():
        for i, c in enumerate(a.citations, 1):
            row = rows.get((a.answer_id, i))
            if not row or row["url"] != c.url:
                raise ValueError("快照缺失或与回答不符")
            groups.setdefault((a.round_label, c.url), []).append((a, row))
            count += 1
    if count != len(rows):
        raise ValueError("存在多余快照")

    pending = {}
    for key, entries in groups.items():
        todo = [(a, r) for a, r in entries if r.get("error") or not r.get("http_status")]
        if todo:
            pending[key] = todo
    print(f"{count} 条引用，按窗口去重后 {len(groups)} 组，待补抓 {len(pending)} 组")
    if dry_run or not pending:
        return 0

    fetcher = PublicPageFetcher(min_interval_sec=interval)
    failed = 0
    for (window, url), entries in pending.items():
        first, row = entries[0]
        fields = dict(platform=first.platform, question_id=first.question_id,
                      round_no=int(window[1:]), citation_index=row["citation_index"], url=url)
        try:
            snap = fetcher.fetch_citation(**fields)
        except Exception as exc:
            snap = CitationSnapshot(**fields, error=f"{type(exc).__name__}: 抓取失败")
        failed += bool(snap.error)
        for a, row in entries:
            row.update(snap.to_dict(), platform=a.platform, question_id=a.question_id,
                       citation_index=row["citation_index"])
        _atomic_write_text(path, "".join(dump(r) + "\n" for r in rows.values()))
    print(f"抓取失败 {failed} 组，重跑可补抓")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("split", "merge"):
        cmd = sub.add_parser(action)
        cmd.add_argument("--bank", type=Path, required=True)
        cmd.add_argument("--out", type=Path, required=True)
    cmd.add_argument("--shots", type=Path, required=True)
    cmd.add_argument("files", type=Path, nargs="+")
    fetch = sub.add_parser("fetch-snapshots", help="补抓合并目录中的公开引用页")
    fetch.add_argument("--run", type=Path, required=True)
    fetch.add_argument("--interval", type=float, default=1, help="同主机最小间隔秒数（至少 1）")
    fetch.add_argument("--dry-run", action="store_true", help="只检查索引并统计，不联网、不写入")
    args = parser.parse_args(argv)
    if args.action == "fetch-snapshots":
        if not math.isfinite(args.interval) or args.interval < 1:
            parser.error("请求间隔至少 1 秒")
        return fetch_snapshots(args.run, args.interval, args.dry_run)
    args.out.mkdir(parents=True, exist_ok=False)
    try:
        bank = plan(args.bank)
    except (ValueError, OSError, csv.Error) as exc:
        _atomic_write_text(args.out / "errors.md", f"# 题库错误\n\n{exc}\n")
        return 1
    if args.action == "split":
        split(bank, args.out)
        return 0
    return merge(bank, args.files, args.shots, args.out)


if __name__ == "__main__":
    raise SystemExit(main())
