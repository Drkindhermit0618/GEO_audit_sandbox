from storage import safe, digest, encode, inspect, publish, require
import argparse
from collections import defaultdict
import csv
import io
import json
import re
import sys

FIELDS = "reviewer item_no severity category comment".split()
EDIT = "owner manuscript_ref response rationale".split()
STATES = "OPEN IN_PROGRESS RESOLVED DEFERRED".split()
DRAFT = "草稿状态：仍有未收口重大意见，禁止直接提交"
HOLE = re.compile(r"TODO|TBD|FIXME|待补|待填|待完善|待定|待回复|占位符|XXX", re.I)
CLAIM = re.compile(r"证明.{0,12}(投毒|内部算法)|(?:平台|网站).{0,6}(恶意投毒|故意投毒)|"
                   r"引用(?:即|等于|就是)采纳|错配(?:即|等于)防御失效|"
                   r"完全消除|绝对安全|100[%％](?:安全|有效|准确)|彻底解决|"
                   r"guaranteed|proves? poisoning|all platforms|所有平台", re.I)


def load_input(path):
    path = safe(path)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if path.suffix.lower() == ".csv":
            reader = csv.DictReader(stream, strict=True)
            require(sorted(reader.fieldnames or []) == sorted(FIELDS), "表头错误")
            rows = list(reader)
        else:
            require(path.suffix.lower() == ".json", "仅接受 CSV 或 JSON")
            rows = json.load(stream)
    require(isinstance(rows, list) and rows, "需要非空意见数组")
    items = {}
    for row in rows:
        require(isinstance(row, dict) and set(row) == set(FIELDS), "字段错误")
        for key in FIELDS:
            if key == "item_no" and type(row[key]) is int:
                row[key] = str(row[key])
            require(isinstance(row[key], str) and row[key].strip(), "空或无效字段：" + key)
            row[key] = row[key].strip()
        require(re.fullmatch(r"R[1-9][0-9]*", row["reviewer"])
                and re.fullmatch("[0-9]+", row["item_no"])
                and int(row["item_no"]) > 0, "编号错误")
        require(row["severity"] in ("MAJOR", "MINOR") and row["category"] in
                ("methodology", "experiment", "boundary", "writing"), "枚举错误")
        row["item_no"] = int(row["item_no"])
        key = f"{row['reviewer']}-{row['item_no']:02d}"
        require(key not in items, "重复：" + key)
        items[key] = dict(row, id=key, status="OPEN", evidence=[],
                          **dict.fromkeys(EDIT, ""))
    return sorted(items.values(), key=lambda x: (int(x["reviewer"][1:]), x["item_no"]))


def bind(root, name):
    root = safe(root)
    name = name.strip()
    candidate = root / name
    require(candidate.is_relative_to(root), "证据越界")
    path = safe(candidate)
    require(name and root.is_dir() and path.is_relative_to(root)
            and path != root, "证据越界")
    if not path.is_file():
        raise FileNotFoundError("证据不存在：" + name)
    return dict(path=path.relative_to(root).as_posix(), sha256=digest(path))


def major_open(row):
    return row["severity"] == "MAJOR" and row["status"] in STATES[:2]


def issues(row, root):
    if major_open(row):
        yield "重大意见未收口：完成修改或说明延期理由"
    if not row["response"].strip():
        yield "空回复：补充逐点回复"
    for field in EDIT:
        if HOLE.search(row[field]):
            yield "移除占位符：" + field
    if any(CLAIM.search("".join(row[k].split())) or CLAIM.search(row[k]) for k in ("response", "rationale")):
        yield "疑似超纲宣称：核对证据和研究边界"
    if row["status"] == "DEFERRED" and not row["rationale"].strip():
        yield "补充延期理由"
    if row["severity"] == "MAJOR" and row["status"] == "RESOLVED" and not (
            row["manuscript_ref"].strip() or row["evidence"]):
        yield "补充修改锚点或证据"
    for ev in row["evidence"]:
        try:
            if bind(root, ev["path"]) != ev:
                yield "证据指纹漂移，请复核并重新绑定：" + ev["path"]
        except FileNotFoundError:
            yield "恢复缺失证据：" + ev["path"]


def update(rows, args, root):
    row = next((r for r in rows if r["id"] == args.id), None)
    require(row, "未知 ID")
    row["status"] = args.status
    for key in EDIT:
        val = getattr(args, key)
        if val is not None:
            row[key] = val.strip()
    if args.evidence is not None:
        row["evidence"] = [bind(root, x) for x in args.evidence.split(",")]
    if args.status == "DEFERRED":
        require(row["rationale"] and not HOLE.search(row["rationale"]), "请填延期理由")
    if args.status == "RESOLVED" and row["severity"] == "MAJOR":
        require(row["response"] and not HOLE.search(row["response"])
                and ((row["manuscript_ref"] and not HOLE.search(row["manuscript_ref"])) or row["evidence"]), "重大意见缺有效回复或锚点/证据")
        for ev in row["evidence"]:
            require(bind(root, ev["path"]) == ev, "证据已变动")


def md(text):
    return re.sub(r"([\\|*_<>#\x60\[\]])", r"\\\1", " ".join(str(text).splitlines()))


def tex(text):
    escapes = dict(zip("&%$#_{}", [chr(92) + c for c in "&%$#_{}"]))
    escapes.update({"\\": r"\textbackslash{}", "~": r"\textasciitilde{}",
                    "^": r"\textasciicircum{}"})
    return "".join(escapes.get(c, c) for c in " ".join(text.splitlines()))


def matrix(rows, warning):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    lines = [warning, "# 逐条追踪", ""]
    if warning:
        writer.writerow([warning])
    header = ["编号", "审稿人", "严重度", "分类", "状态", "负责人", "意见", "回复", "修改位置", "证据", "延期理由"]
    writer.writerow(header + ["审稿人完成率", "严重度完成率", "审稿人×严重度完成率"])
    def labels(r):
        return r["reviewer"], r["severity"], r["reviewer"] + "/" + r["severity"]
    groups = defaultdict(list)
    for r in rows:
        for key in labels(r):
            groups[key].append(r["status"] == "RESOLVED")
    rates = {key: f"{sum(group)/len(group):.1%}" for key, group in groups.items()}
    lines += ["|".join(header), "|".join(["---"] * len(header))]
    for r in rows:
        values = [r[x] for x in "id reviewer severity category status owner comment response manuscript_ref".split()]
        values += [proof(r), r["rationale"]]
        writer.writerow(["'" + v if v.lstrip().startswith(("=", "+", "-", "@")) else v for v in values] + [rates[key] for key in labels(r)])
        lines.append("|".join(map(md, values)))
    lines += ["", "## 完成率（仅计 RESOLVED）", "", "分组|完成/总数|完成率", "---|---|---"]
    for key, group in sorted(groups.items()):
        lines.append(f"{key}|{sum(group)}/{len(group)}|{sum(group)/len(group):.1%}")
    return stream.getvalue(), "\n".join(lines).lstrip() + "\n"


def proof(row):
    return "; ".join(f"{e['path']} (SHA-256: {e['sha256'][:16]})" for e in row["evidence"])


def letter(rows, title, warning, latex):
    esc = tex if latex else md
    if latex:
        lines = (["% " + warning] if warning else []) + [
            r"\documentclass{article}", r"\begin{document}", r"\section*{" + esc(title) + "}"]
    else:
        lines = ["# " + esc(title)]
    if warning:
        lines.insert(3 if latex else 0, warning)
    lines.append("尊敬的编辑和审稿人：感谢各位的意见。以下按原编号逐条回复。")
    reviewer = None
    for r in rows:
        if reviewer != r["reviewer"]:
            reviewer = r["reviewer"]
            lines.append(r"\subsection*{" + esc(reviewer) + "}" if latex else "## " + esc(reviewer))
        lines.append(esc(r["id"] + " / " + r["severity"] + " / " + r["status"]))
        quote = esc(r["comment"])
        lines.append(r"\begin{quote}" + quote + r"\end{quote}" if latex else "> " + quote)
        for label, value in [("回复", r["response"]), ("修改位置", r["manuscript_ref"]),
                             ("证据", proof(r)), ("延期理由", r["rationale"])]:
            if value or label != "延期理由":
                lines.append(label + "：" + esc(value or "未提供"))
    lines.append("谨致谢意，作者团队")
    if latex:
        lines.append(r"\end{document}")
    return "\n\n".join(lines) + "\n"


def run(a):
    if a.cmd == "init-review":
        rows = load_input(a.input)
    else:
        ledger = safe(a.ledger)
        require(ledger.name == "ledger.json", "请指定 ledger.json")
        if a.cmd == "update":
            inspect(ledger.parent, "init")
        rows = json.loads(ledger.read_text("utf8"))["items"]
        require(isinstance(rows, list) and rows, "台账为空")
        root = safe(getattr(a, "evidence_root", None) or ledger.parent)
        if a.cmd == "update":
            update(rows, a, root)
    if a.cmd == "audit":
        errors = [dict(id=r["id"], hint=h) for r in rows for h in issues(r, root)]
        report = "# 返修安检：" + ("阻断" if errors else "通过") + "\n"
        report += "".join(f"- {e['id']}：{md(e['hint'])}\n" for e in errors)
        publish(a.out_dir, "audit", {"audit.json": encode(dict(ok=not errors, issues=errors)),
                                     "audit.md": report}, a.force)
        print(report)
        return int(bool(errors))
    warning = DRAFT if any(map(major_open, rows)) else ""
    table, overview = matrix(rows, warning)
    if a.cmd == "export":
        publish(a.out_dir, "export", {"revision_matrix.csv": table, "revision_matrix.md": overview,
                "response_letter.md": letter(rows, a.title, warning, False),
                "response_letter.tex": letter(rows, a.title, warning, True)}, a.force)
    else:
        changing = a.cmd == "update"
        publish(ledger.parent if changing else a.out_dir, "init",
                {"ledger.json": encode(dict(items=rows)), "summary.md": overview}, changing or a.force)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(allow_abbrev=False)
    subs = parser.add_subparsers(dest="cmd", required=True)
    for cmd in ("init-review", "update", "audit", "export"):
        p = subs.add_parser(cmd, allow_abbrev=False)
        p.add_argument("--input" if cmd == "init-review" else "--ledger", required=True)
        if cmd != "update":
            p.add_argument("--out-dir", required=True)
            p.add_argument("--force", action="store_true")
        if cmd in ("audit", "update"):
            p.add_argument("--evidence-root")
        if cmd == "update":
            p.add_argument("--id", required=True)
            p.add_argument("--status", choices=STATES, required=True)
            for key in EDIT + ["evidence"]:
                p.add_argument("--" + key.replace("_", "-"))
        if cmd == "export":
            p.add_argument("--title", default="审稿意见逐点回复信")
    try:
        return run(parser.parse_args(argv))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, csv.Error) as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
