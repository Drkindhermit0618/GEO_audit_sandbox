"""第一阶段独立盲标、仲裁前冻结、第二阶段合并。"""
import argparse
import csv
import io
import json
import math
import re
import unicodedata
from pathlib import Path

from collector.exporter import _atomic_write_text
from .capture_qc import config, digest, dump, index, metrics, publish, read_rows, report

FIELDS = ("page_id", "excerpt", "grade")
OPTIONS = (*config.GRADES, config.UNSURE)
LINK = re.compile(r"(?:[a-z]+://|//)\S+|(?:[\w-]+[.。．])+(?:[a-zA-Z0-9-]+|中国|网络|公司)(?:[/:?#]\S*)?", re.I)


def band(k):
    if not math.isfinite(k):
        return "未定义"
    k = round(k, 12)
    if k < .60:
        return "<0.60"
    if k < .70:
        return "[0.60,0.70)"
    if k < .75:
        return "[0.70,0.75)"
    return ">=0.75"


def write_rows(path, rows, fields):
    if path.suffix == ".csv":
        buf = io.StringIO(newline="")
        writer = csv.DictWriter(buf, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
        text = "\ufeff" + buf.getvalue()
    else:
        text = "".join(dump(r)+"\n" for r in rows)
    _atomic_write_text(path, text)


def template(batch):
    pages = {}
    for r in batch["refs"]:
        if r["usable"]:
            pid = r["page_id"]
            excerpt = LINK.sub("【链接】", unicodedata.normalize("NFKC", r["excerpt"]))
            pages[pid] = dict(page_id=pid, excerpt="正文："+excerpt, grade="")
    return {k: pages[k] for k in sorted(pages)}


def grades(path, expected):
    rows = index(read_rows(path), lambda r: r["page_id"])
    if rows.keys() != expected.keys():
        raise ValueError("标注页集合不符")
    for pid, row in rows.items():
        if row.get("grade") not in OPTIONS or {**row, "grade": ""} != expected[pid]:
            raise ValueError("列、材料或判定不合法")
    return {k: rows[k]["grade"] for k in expected}


def freeze(private, pages, left, right, out):
    if left.samefile(right) or not pages:
        raise ValueError("须提供两份独立的非空原始盲标表")
    a, b = grades(left, pages), grades(right, pages)
    x, y = list(a.values()), list(b.values())
    k = metrics.cohen_kappa(x, y)
    conflicts = [dict(page_id=i, excerpt=pages[i]["excerpt"], left=a[i], right=b[i], grade="")
                 for i in pages if a[i] != b[i]]
    stats = dict(stage="仲裁前", n=len(x), agreement=metrics.agreement(x, y),
                 kappa=k if math.isfinite(k) else None, band=band(k), disagreements=len(conflicts),
                 hashes=[digest(f) for f in (private, left, right)])
    out.mkdir(parents=True, exist_ok=False)
    _atomic_write_text(out / "kappa.json", dump(stats))
    write_rows(out / "disputes.csv", conflicts, ("page_id", "excerpt", "left", "right", "grade"))


def finalize(private, batch, pages, args):
    stats = json.loads(args.freeze.read_text(encoding="utf-8"))
    if stats["hashes"] != [digest(f) for f in (private, args.left, args.right)]:
        raise ValueError("仲裁前材料或原表已变动")
    a, b = grades(args.left, pages), grades(args.right, pages)
    expected = {i: dict(pages[i], left=a[i], right=b[i]) for i in pages if a[i] != b[i]}
    decisions = grades(args.decisions, expected)
    params = json.loads((args.batch / "qc.json").read_text(encoding="utf-8"))["planning"]
    data = report(batch, params["d"], params["rho"], params["p"], {**a, **decisions})
    data.update(pre_arbitration=stats, decision_sha256=digest(args.decisions))
    args.out.mkdir(parents=True, exist_ok=False)
    publish(args.out, data)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("export", "kappa", "final"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--batch", type=Path, required=True)
        cmd.add_argument("--out", type=Path, required=True)
        if name == "export":
            cmd.add_argument("--format", choices=("csv", "jsonl"), default="csv")
        else:
            cmd.add_argument("--left", type=Path, required=True)
            cmd.add_argument("--right", type=Path, required=True)
        if name == "final":
            cmd.add_argument("--freeze", type=Path, required=True)
            cmd.add_argument("--decisions", type=Path, required=True)
    args = parser.parse_args(argv)
    private = args.batch / "private.json"
    batch = json.loads(private.read_text(encoding="utf-8"))
    pages = template(batch)
    if args.action == "export":
        args.out.mkdir(parents=True, exist_ok=False)
        for name in ("left", "right"):
            write_rows(args.out / f"{name}.{args.format}", pages.values(), FIELDS)
    elif args.action == "kappa":
        freeze(private, pages, args.left, args.right, args.out)
    else:
        finalize(private, batch, pages, args)


if __name__ == "__main__":
    main()
