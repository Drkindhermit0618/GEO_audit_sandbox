"""寒假五人拆表、合表。只读原模板，所有输出均排他新建。"""
import argparse
import csv
import json
import re
import sys
from collections import Counter
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
Q = ROOT / "authoring_template_100.csv"
C = ROOT / "platform_citations_kit/platform_citations_template.xlsx"
sys.path.insert(0, str(C.parent))
import citations_to_frame as frame

IDS = [f"W{i:03}" for i in range(1, 101)]
FIXED = ("domain", "normal", "H", "L")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, strict=True)
        return next(reader, []), list(reader)


def write_csv(path, header, rows):
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def questions(paths, personal):
    header, base = read_csv(Q)
    reference = {r[0]: r for r in base}
    require(sorted(reference) == IDS and len(base) == 100, "原模板题号异常")
    result, counts = {}, []
    for path in paths:
        keys, rows = read_csv(path)
        require(keys == header, f"{path.name} 表头不符")
        counts.append(len(rows))
        for n, row in enumerate(rows, 2):
            loc = f"{path.name} 第{n}行"
            require(row and row[0], loc + " 题号缺失")
            key = row[0]
            require(key in reference, f"{loc} 题号越界：{key}")
            require(key not in result, f"{loc} 题号重复：{key}")
            require(len(row) == len(header), loc + " 列数异常")
            for col in FIXED:
                j = header.index(col)
                require(row[j] == reference[key][j], f"{loc} {key} 固定列 {col} 与模板不一致")
            result[key] = row
    missing = sorted(reference.keys() - result.keys())
    require(not missing, "题号缺失：" + ",".join(missing))
    require(not personal or counts == [20]*5, f"每人应有20题，实际 {counts}")
    return header, [result[k] for k in IDS]


def workbook(path):
    book = openpyxl.load_workbook(path)
    require(book.sheetnames == [frame.SHEET, "填写说明"], "模板工作表不符")
    sheet = book[frame.SHEET]
    require(sheet.max_row == 1 and list(next(sheet.values)) == frame.HEADER, "引用模板表头不符或非空")
    return book


def save_book(book, path):
    buf = BytesIO()
    book.save(buf)
    with path.open("xb") as f:
        f.write(buf.getvalue())


def split(args, q):
    names = [s.strip() for s in args.members.split(",")]
    require(len(set(s.casefold() for s in names)) == len(names) == 5 and
            all(re.fullmatch(r"[\w-]{1,40}", s) for s in names),
            "请给出五个不重复的成员编号，仅限文字、数字、下划线、短横线")
    if q:
        header, rows = questions([args.template], False)
    else:
        workbook(args.template)
    dest = args.out_dir
    dest.mkdir(parents=True)
    manifest = {}
    for i, name in enumerate(names):
        if q:
            part = [r for j, r in enumerate(rows) if j % 25 // 5 == i]
            file = dest / f"questions_{name}.csv"
            write_csv(file, header, part)
            ids = [r[0] for r in part]
        else:
            book = workbook(args.template)
            file = dest / f"citations_{name}.xlsx"
            ids = []
            for code, platform in zip(("DB", "DS", "YB", "QW"), frame.PLATFORMS):
                for j in range(108):
                    rid = f"WINTER-{code}-{i*432+len(ids)+1:06}"
                    ids.append(rid)
                    book[frame.SHEET].append([rid, platform] + [None]*8 + [name])
            save_book(book, file)
        manifest[name] = {"file": file.name, "ids": ids}
    kind = "questions" if q else "citations"
    with (dest / (kind + "_manifest.json")).open("x", encoding="utf8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)


def citations(paths, out):
    seen, rows, counts = set(), [], []
    for path in paths:
        records = frame.records(path)
        try:
            require(next(records, []) == frame.HEADER, path.name + " 表头不符")
            start = len(rows)
            for n, row in enumerate(records, 2):
                loc = f"{path.name} 第{n}行"
                rid, platform, grade = row[:3]
                require(isinstance(rid, str) and rid.strip(), loc + " citation_id 缺失或非文本")
                require(rid not in seen, loc + " citation_id 重复：" + rid)
                require(platform in frame.PLATFORMS, loc + " 平台非法")
                require(grade in frame.GRADES, loc + " 评级非法，仅限 A/B/C/D/U")
                seen.add(rid)
                rows.append(row)
            counts.append(len(rows)-start)
        finally:
            records.close()
    require(len(rows) == 2160, f"总行数异常：应为2160，实际{len(rows)}")
    require(counts == [432]*5, f"个人行数异常：{counts}")
    dist = Counter(r[1] for r in rows)
    require(all(dist[p] == 540 for p in frame.PLATFORMS), f"平台分布异常：{dict(dist)}")
    frame.validate(iter([frame.HEADER, *rows]))
    book = workbook(C)
    for n, row in enumerate(sorted(rows, key=lambda r: r[0]), 2):
        sheet = book[frame.SHEET]
        sheet.append(row)
        # 文本形式的等号或错误码不得被重新解释成公式或错误单元格。
        for j in range(1, len(row)+1):
            cell = sheet.cell(n, j)
            if isinstance(cell.value, str):
                cell.data_type = "s"
    save_book(book, out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for kind in ("questions", "citations"):
        p = sub.add_parser("split-" + kind)
        p.add_argument("--template", type=Path, required=True)
        p.add_argument("--out-dir", type=Path, required=True)
        p.add_argument("--members", default="M1,M2,M3,M4,M5")
        p = sub.add_parser("merge-" + kind)
        p.add_argument("--in-dir", type=Path, required=True)
        p.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    q = args.cmd.endswith("questions")
    dest = getattr(args, "out", None) or args.out_dir
    try:
        require(not dest.exists() and not dest.is_symlink(), f"{dest} 已存在，拒绝覆盖")
        if args.cmd.startswith("split"):
            split(args, q)
        else:
            ext = ".csv" if q else ".xlsx"
            paths = sorted(p for p in args.in_dir.iterdir() if p.is_file() and p.suffix.lower() == ext)
            require(len(paths) == 5, f"需要5份个人表，实际{len(paths)}份")
            if q:
                write_csv(dest, *questions(paths, True))
            else:
                citations(paths, dest)
    except (OSError, ValueError, csv.Error, BadZipFile, openpyxl.utils.exceptions.InvalidFileException) as exc:
        parser.error(f"处理失败：{exc}")
    print("已生成：", dest)


if __name__ == "__main__":
    main()
