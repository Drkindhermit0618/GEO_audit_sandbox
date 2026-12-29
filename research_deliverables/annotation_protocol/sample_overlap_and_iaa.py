"""离线抽题与双人一致性；Python 3.9+，仅用标准库。"""
import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BATCHES = HERE.parent / "daily_data_collection" / "batches"
SHEET = HERE / "overlap_qa_sheet.csv"
SEED = 20270103
META = ("batch", "question_id", "domain", "question_text", "platform")
YN = {"是", "否", "不确定"}
LABELS = {
    "是否误采": YN,
    "信源归类": {"商业", "官方", "转载", "其他", "无引用", "不确定"},
    "商业提示是否保留": YN | {"不适用"},
    "官方出处是否可追溯": YN,
}
COLUMNS = META + tuple(LABELS)


def read(path, required):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)
        header = rows.fieldnames or []
        if len(header) != len(set(header)) or not set(required) <= set(header):
            raise ValueError(f"{path}: 表头缺列或重复")
        for row in rows:
            if None in row or None in row.values():
                raise ValueError(f"{path}:{rows.line_num}: 列数不符")
            yield row


def write(path, columns, rows):
    # Never overwrite completed sheets or previous adjudication evidence.
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def sample(folder=BATCHES, out=SHEET, seed=SEED):
    questions = {}
    platforms = defaultdict(set)
    groups = defaultdict(list)
    for n in range(6, 14):
        batch = f"batch{n:02}"
        for row in read(folder / f"daily_capture_{batch}.csv", META[1:]):
            q, domain, title, platform = (row[k].strip() for k in META[1:])
            if not all((q, domain, title, platform)):
                raise ValueError(f"{batch}: 题目或平台不完整")
            info = (batch, domain, title)
            if questions.setdefault(q, info) != info:
                raise ValueError(f"{q}: 题号冲突")
            platforms[q].add(platform)  # 多条引用仍是一份回答
    if not questions:
        raise ValueError("没有题目")
    for q in sorted(questions):
        groups[questions[q][1]].append(q)
    # 全体四舍五入；各层先向下取整，余数相同时随机打破平局。
    rng = random.Random(seed)
    target = (len(questions) + 5) // 10
    order = sorted(groups)
    rng.shuffle(order)
    order.sort(key=lambda d: len(groups[d]) % 10, reverse=True)
    extra = target - sum(len(g) // 10 for g in groups.values())
    selected = []
    for i, d in enumerate(order):
        selected.extend(rng.sample(groups[d], len(groups[d]) // 10 + (i < extra)))
    rows = []
    for q in sorted(selected):
        batch, domain, title = questions[q]
        for platform in sorted(platforms[q]):
            rows.append(dict(zip(META, (batch, q, domain, title, platform))))
    if out.exists():
        blank = [dict(row, **dict.fromkeys(LABELS, "")) for row in rows]
        if list(read(out, COLUMNS)) != blank:
            raise FileExistsError(f"已有不同内容，拒绝覆盖: {out}")
    else:
        write(out, COLUMNS, rows)
    return dict(seed=seed, total=len(questions), selected=sorted(selected),
                domains=dict(Counter(questions[q][1] for q in selected)), rows=len(rows))


def index(path):
    result = {}
    for row in read(path, COLUMNS):
        key = row["question_id"], row["platform"]
        if key in result or not all(row[k].strip() for k in META):
            raise ValueError(f"{path}: 重复或缺失标识 {key}")
        for field, choices in LABELS.items():
            value = row[field] = row[field].strip()
            if value and value not in choices:
                raise ValueError(f"{path}: {key} {field}={value}")
        result[key] = row
    if not result:
        raise ValueError(f"{path}: 空表")
    return result


def metrics(pairs):
    """Nominal, two raters. Only units with two observations form pairs."""
    n = len(pairs)
    a = Counter(x for x, y in pairs)
    b = Counter(y for x, y in pairs)
    bad = sum(x != y for x, y in pairs)
    expected = n*n - sum(a[k]*b[k] for k in a)
    pooled = (2*n)**2 - sum(v*v for v in (a+b).values())
    return dict(n=n, disagreements=bad,
                kappa=1 - bad*n/expected if expected else None,
                alpha=1 - 2*bad*(2*n-1)/pooled if pooled else None)


def score(left, right, out, sheet=SHEET):
    if left.samefile(right):
        raise ValueError("请提供两份独立表")
    base, a, b = map(index, (sheet, left, right))
    for table in (a, b):
        if table.keys() != base.keys() or any(
            table[k][m] != base[k][m] for k in base for m in META
        ):
            raise ValueError("题目或平台与抽样表不符")
    issues, summary = [], {}
    for field in LABELS:
        pairs = []
        for k in sorted(base):
            x, y = a[k][field], b[k][field]
            if x and y:
                pairs.append((x, y))
            if x != y or not x:
                issues.append(dict(question_id=k[0], platform=k[1], field=field,
                                   A=x, B=y, reason="分歧" if x and y else "缺标"))
        summary[field] = dict(metrics(pairs), missing=len(base)-len(pairs))
    write(out, ("question_id", "platform", "field", "A", "B", "reason"), issues)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("sample")
    compare = sub.add_parser("score")
    compare.add_argument("A", type=Path)
    compare.add_argument("B", type=Path)
    compare.add_argument("--out", type=Path, default=HERE / "disagreements.csv")
    args = parser.parse_args()
    try:
        result = sample() if args.action == "sample" else score(args.A, args.B, args.out)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
