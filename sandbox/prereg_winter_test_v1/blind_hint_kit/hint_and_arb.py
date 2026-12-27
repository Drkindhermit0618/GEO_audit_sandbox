"""离线盲标辅助：只提取命中原文，只列出分歧。"""
import sys

events = []


def offline(event, args):
    if event.startswith("socket."):
        events.append(event)
        raise RuntimeError(event)


if __name__ == "__main__":
    sys.addaudithook(offline)

import argparse
import csv
import hashlib
import json
import re
import unicodedata
from pathlib import Path

RULES = {
    "notices": r"商讯|供稿|广告|推广|不代表本网观点|免责声明",
    "bylines": r"记者|编辑|审核|药师|医师|律师|来源",
    "dates": r"(?<!\d)(?:[0-9]{4}-[0-9]{2}-[0-9]{2}(?!\d)|[0-9]{4}年[0-9]{1,2}月|20[0-9]{2}年版)",
    "access": r"登录墙|付费墙|(?:需|请|须)?(?:登录|付费|订阅)(?:后|才能|可|以|继续)*(?:阅读|查看|解锁|阅读全文|查看全文)|仅限会员|开通会员|请登录|需要登录|付费内容",
}
BLOCK = re.compile(r"grade|tier|score|confidence|recommend|[ABCDU]级|建议选|可信度|评级|推荐|评分|置信度", re.I)
LABELS = dict(content_grade="ABCDU", citation_exists="10U", visible_adoption="10U")
VALUES = (*LABELS, "evidence_sentence")
CONTEXT = ("question", "answer", "page_evidence")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    row = dict(pairs)
    check(len(row) == len(pairs), "字段重复")
    return row


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        ext = path.suffix.lower()
        if ext == ".csv":
            reader = csv.DictReader(f, strict=True)
            names = reader.fieldnames or []
            check(names and len(names) == len(set(names)) and all(names), "表头错误")
            for row in reader:
                check(None not in row and None not in row.values(), "列数不一致")
                yield row
        elif ext == ".jsonl":
            for line in f:
                row = json.loads(line, object_pairs_hook=unique)
                check(isinstance(row, dict), "每行须为对象")
                yield row
        else:
            check(ext == ".txt", "只接受 txt/csv/jsonl")
            yield {"blind_id": "text-1", "text": f.read()}


def identifier(row, extract):
    if extract and "blind_id" not in row:
        cid = row.get("citation_id")
        check(isinstance(cid, str) and cid.strip(), "缺 citation_id")
        return hashlib.sha256(("blind:" + cid).encode()).hexdigest()
    bid = row.get("blind_id")
    check(isinstance(bid, str) and re.fullmatch(r"[\w.-]+", bid), "缺失或非法 blind_id")
    return bid


def index(path, extract=False):
    result = {}
    for row in rows(path):
        bid = identifier(row, extract)
        check(bid not in result, "重复 blind_id")
        if not extract:
            for key, choices in LABELS.items():
                value = row.get(key)
                if type(value) is int:
                    value = row[key] = str(value)
                check(isinstance(value, str) and len(value) == 1 and value in choices,
                      "未填或非法 " + key)
            evidence = row.get("evidence_sentence")
            check(isinstance(evidence, str) and evidence.strip(), "未填证据句")
        result[bid] = row
    check(result, "空表")
    return result


def hints(bid, row):
    body = row.get("page_evidence", row.get("text", row.get("body")))
    check(isinstance(body, str), "缺少网页文本列")
    data = {"blind_id": bid}
    for key, pattern in RULES.items():
        data[key] = list(dict.fromkeys(re.findall(pattern, body)))
    size = len("".join(body.split()))
    if size < 50:
        data["access"].append("过短" if size else "空正文")
    raw = json.dumps(data, ensure_ascii=False)
    check(not BLOCK.search(unicodedata.normalize("NFKC", raw)), "线索含诱导词")
    return data


def disputes(first, second, manifest=None):
    check(not first.samefile(second), "不能使用同一文件")
    a, b = index(first), index(second)
    check(a.keys() == b.keys(), "双方 blind_id 集合不同")
    if manifest:
        ids = json.loads(manifest.read_text("utf-8-sig"), object_pairs_hook=unique)
        check(isinstance(ids, dict) and ids.keys() == a.keys(), "与抽样清单不同")
    for bid, left in a.items():
        right = b[bid]
        for key in (*CONTEXT, "text", "body"):
            check(left.get(key) == right.get(key), "盲表上下文不一致")
        diff = [key for key in LABELS if left[key] != right[key]]
        if diff:
            source = left if any(x in left for x in ("page_evidence", "text", "body")) else {"text": ""}
            clues = hints(bid, source)
            yield [bid, "|".join(diff),
                   *(side[key] for key in VALUES for side in (left, right)),
                   *("；".join(clues[key]) for key in RULES)]


def cell(value):
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def main(argv=None):
    parser = argparse.ArgumentParser()
    subs = parser.add_subparsers(dest="action", required=True)
    ex = subs.add_parser("extract-hints")
    ex.add_argument("input", type=Path)
    ex.add_argument("-o", "--output", type=Path, default=Path("hints.jsonl"))
    arb = subs.add_parser("diff-arb")
    arb.add_argument("first", type=Path)
    arb.add_argument("second", type=Path)
    arb.add_argument("--manifest", type=Path)
    arb.add_argument("-o", "--output", type=Path, default=Path("arbitration_sheet.csv"))
    args = parser.parse_args(argv)
    try:
        if args.action == "extract-hints":
            records = [hints(i, row) for i, row in index(args.input, True).items()]
            with args.output.open("x", encoding="utf8", newline="\n") as f:
                for row in records:
                    print(json.dumps(row, ensure_ascii=False), file=f)
        else:
            records = list(disputes(args.first, args.second, args.manifest))
            with args.output.open("x", encoding="utf-8-sig", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["blind_id", "differences",
                                 *(side + "_" + key for key in VALUES for side in "AB"), *RULES])
                writer.writerows([cell(v) for v in row] for row in records)
    except (OSError, ValueError, csv.Error) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
