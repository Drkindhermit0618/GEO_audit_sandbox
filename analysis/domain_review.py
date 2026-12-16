"""Offline priority packs and pre-merge validation. Never update the source CSVs."""
import argparse
import csv
import difflib
import io
import re
from pathlib import Path
from urllib.parse import urlsplit

from analysis.pilot.domains import _valid_hostname

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/resources/domain-review.csv"
MASTER = ROOT / "pilot/domain_map.csv"
LOCAL = ROOT / "analysis/domain_review_local"
FIELDS = ["建议处理", "主域名", "单位或网站", "域名级等级", "核实情况", "原表依据"]
HEADER = ["主域名", "单位或网站", "域名级等级", "依据", "备注", "核实情况"]
PACK = FIELDS + ["预筛建议", "status", "人工等级", "证据链接", "复核人"]
GRADES = {"A", "B", "C", "D", "U", "账号类", "按账号判断"}


def read(path, header):
    if path.is_symlink():
        raise ValueError("拒绝重定向文件")
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if reader.fieldnames != header:
            raise ValueError(f"{path.name}: 列不匹配")
        rows = {}
        for row in reader:
            name = row["主域名"]
            if not name or name in rows or None in row or None in row.values():
                raise ValueError(f"{path.name}: 空域名、重复或缺列/多列")
            rows[name] = row
        return rows


def csv_text(rows, header):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, header, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def source():
    rows = read(SOURCE, FIELDS)
    master = read(MASTER, HEADER)
    for name, row in rows.items():
        current = master.get(name)
        if (not current or row["建议处理"][:1] not in {"1", "2", "3"}
                or any(row[k] != current[k] for k in FIELDS[1:5])
                or row["原表依据"] != current["依据"]):
            raise ValueError(f"{name}: 清单与主表不一致")
    if len(rows) != 106:
        raise ValueError("应有106个域名")
    return rows, master


def safe(value):
    return bool(value and value == value.strip() and value[0] not in "=+-@"
                and value.isprintable())


def valid_url(value):
    if not safe(value) or re.search(r"[\s\\<>]", value):
        return False
    try:
        url = urlsplit(value)
        return (url.scheme in {"https", "http"} and url.username is None
                and not url.netloc.endswith(":") and url.port != 0
                and _valid_hostname(url.hostname or ""))
    except ValueError:
        return False


def export(priority=None, with_ai=False):
    rows, _ = source()
    suggestions = {}
    if with_ai:
        suggestions = read(LOCAL / "suggestions.csv", ["主域名", "预筛建议"])
        if suggestions.keys() - rows.keys() or any(
                not safe(row["预筛建议"]) for row in suggestions.values()):
            raise ValueError("初筛建议含未知域名或不安全文本")
    for p in ([priority] if priority else ["1", "2", "3"]):
        path = LOCAL / f"priority-{p}.csv"
        pack = []
        for name, row in rows.items():
            if row["建议处理"].startswith(p):
                hint = suggestions.get(name, {}).get("预筛建议", row["建议处理"][2:] + "，核对主体与依据")
                pack.append(dict(row, 预筛建议=hint, status="ai_draft"))
        with path.open("x", encoding="utf-8-sig", newline="") as f:
            f.write(csv_text(pack, PACK))
        print(path, len(pack))


def check():
    rows, master = source()
    before = csv_text(master.values(), HEADER)
    for p in "123":
        pack = read(LOCAL / f"priority-{p}.csv", PACK)
        if set(pack) != {name for name, r in rows.items() if r["建议处理"].startswith(p)}:
            raise ValueError(f"优先级 {p}: 漏项、错包或未知域名")
        for name, row in pack.items():
            if any(row[k] != rows[name][k] for k in FIELDS):
                raise ValueError(f"{name}: 原始字段被修改")
            if (row["status"] != "human_reviewed" or not safe(row["复核人"])
                    or row["复核人"].lower() in {"ai", "ai_draft", "deepseek"}):
                raise ValueError(f"{name}: 缺少人工复核")
            if row["人工等级"] not in GRADES or not valid_url(row["证据链接"]):
                raise ValueError(f"{name}: 等级或证据链接无效")
            grade = row["人工等级"]
            item = master[name]
            item["域名级等级"] = "按账号判断" if grade == "账号类" else grade
            item["核实情况"] = "已核实"
            item["备注"] = (item["备注"] + f"；复核：{row['复核人']}；证据：{row['证据链接']}").lstrip("；")
    after = csv_text(master.values(), HEADER)
    diff = difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                                "pilot/domain_map.csv", "domain_map.draft.csv")
    out = LOCAL / "pending"
    out.mkdir()
    (out / "domain_map.diff").write_text("".join(diff), encoding="utf8")
    (out / "domain_map.draft.csv").write_text(after, encoding="utf-8-sig", newline="")
    print(out, len(rows), len(master))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    pack = sub.add_parser("export")
    pack.add_argument("--priority", choices=["1", "2", "3"])
    pack.add_argument("--with-ai", action="store_true")
    sub.add_parser("check")
    args = parser.parse_args()
    if LOCAL.resolve() != LOCAL:
        parser.error("拒绝重定向目录")
    LOCAL.mkdir(exist_ok=True)
    try:
        if args.action == "export":
            export(args.priority, args.with_ai)
        else:
            check()
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
