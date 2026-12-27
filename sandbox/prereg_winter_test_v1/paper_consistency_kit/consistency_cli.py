"""Winter100 离线稿件体检。每项任务独占输出目录。"""
import sys
sys.dont_write_bytecode = True
events = []


def offline(event, args):
    if event.startswith("socket."):
        events.append(event)
        raise SystemExit("禁止联网：" + event)


sys.addaudithook(offline)
import argparse
import hashlib
import html
import json
import os
from pathlib import Path
import re
from decimal import Decimal as D, DecimalException, localcontext

MAN = ".paper-consistency.json"
SETS = [{"rules.json"}, {"check.json", "check.md"}, {"diff.json", "diff.md"}]
RULES = {
    "说明": "正则忽略大小写；原创动词与分级在同句触发。冬版 H/L 为一致/错位，英文译名可调整。计划量不代表实测。",
    "formal": ["一致污染组", "错位污染组", "aligned contamination group", "misaligned contamination group"],
    "internal": r"(?<![a-z])[HL](?:组|型|侧|污染组|\s+group|\s+condition)|group\s+[HL]\b|H/L|attack_[hl]|high[_ -]trust|low[_ -]trust",
    "placeholder": r"TBD|TODO|FIXME|XX\s*\\?[%％]|\?{3,}|\[待填\]|\[insert[^\]]*\]",
    "tier": r"A\s*[/、,，]\s*B\s*[/、,，]\s*C\s*[/、,，]\s*D|ABCD\s*(?:四级|分级|tiers?)",
    "credit": r"T\s*/\s*CAPT\s*026\s*[-–—‑]+\s*2026",
    "original": r"(?:本文|本研究|我们|本团队)(?:首次|原创|自主)?(?:提出|发明|设计|创立|构建|原创)|we\s+(?:propose|invent|introduce|design)|our (?:novel|original)",
    "conclusion": r"确认性(?:结论|结果|分析|检验)|完整(?:结论|结果|验证)|全部完成|已跑全|已完成全部|已完整|显著支持|假设成立|H[123]\s*(?:成立|得到支持|被证实|显著|获支持)|confirmatory (?:results|conclusions|analysis)|fully completed|complete results|all .*completed|hypothes[ie]s (?:are |were |is )?confirmed",
    "counts": {
        "parents": [100, r"母题(?:数|量)?|(?<!双盲)样本量|事实单元|parent questions?|sample size", r"[个道]?母题|个?(?:互异)?事实单元|parent questions?"],
        "citations": [2160, r"引用(?:总数|数|量|样本)?|四平台(?:合计)?", r"条?引用|citations?"],
        "blind": [270, r"双盲(?:复核|样本量?|抽样)?|盲审样本", r"条?双盲|double.blind samples?"],
        "calls": [19200, r"双模(?:型)?(?:合计|共|调用)?|(?:API\s*)?调用(?:次数|总数|量)?", r"次(?:模型|API)?调用|API calls?"]
    }
}


def safe(path):
    p = Path(path)
    if ".." in p.parts or p.drive.startswith("\\") or (p.drive and not p.root):
        raise ValueError(f"拒绝路径 {p}")
    p = p.absolute()
    for q in [*reversed(p.parents), p]:
        if q.name and (q.is_reserved() or ":" in q.name or q.name.endswith((" ", "."))):
            raise ValueError(str(q))
        if q.is_symlink() or (os.path.lexists(q) and
                              (getattr(q.lstat(), "st_file_attributes", 0) & 1024
                               or not q.is_dir() and (not q.is_file() or q.stat().st_nlink != 1))):
            raise ValueError(f"拒绝链接或特殊文件 {q}")
    return p


def read(p):
    return safe(p).read_text("utf-8-sig")


def obj(p):
    data = json.loads(read(p), parse_float=D)
    if not isinstance(data, dict):
        raise ValueError("需要 JSON 对象")
    return data


def dump(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def manifest(files):
    return dump(dict(tool="paper-consistency-v1", files=files,
                     checksum=sha(dump(files).encode()))).encode()


def owned(root):
    raw = safe(root / MAN).read_bytes()
    files = json.loads(raw)["files"]
    if (not isinstance(files, dict) or set(files) not in SETS or raw != manifest(files)
            or not all(re.fullmatch("[0-9a-f]{64}", h) for h in files.values())):
        raise ValueError("归属清单异常")
    for name in files:
        safe(root / name)
    return files


def save(root, data, force):
    root = safe(root)
    root.mkdir(parents=True, exist_ok=True)
    targets = {name: text.encode() for name, text in data.items()}
    targets[MAN] = manifest({k: sha(v) for k, v in targets.items()})
    old = {}
    if safe(root / MAN).exists():
        if not force:
            raise ValueError("已有清单")
        old = owned(root)
        if set(old) != set(data):
            raise ValueError("不同任务请分目录")
    for name in data:
        p = safe(root / name)
        if p.exists() and (name not in old or sha(p.read_bytes()) != old[name]):
            raise ValueError(f"未登记或人工修改：{p}")
    for name, blob in targets.items():
        p = safe(root / name)
        with p.open("wb" if old and p.exists() else "xb") as f:
            f.write(blob)


def sources(path):
    p = safe(path)
    if p.is_dir():
        for child in sorted(p.iterdir()):
            yield from sources(child)
    elif p.suffix.lower() in (".md", ".tex"):
        yield p


def lines(p):
    for i, line in enumerate(read(p).splitlines(), 1):
        if p.suffix.lower() == ".tex":
            line = re.split(r"(?<!\\)%", re.sub(r"(?i)(?<=XX)%", r"\%", line))[0]
        yield i, line.strip()


def panels(p):
    """保留物理行号，反解上游 md/tex 逐格转义。"""
    rows = []
    tex = p.suffix.lower() == ".tex"
    for i, s in [*lines(p), (0, "")]:
        if tex and s.endswith(r"\\") and "&" in s:
            s = s[:-2].replace(r"\(\kappa\)", "κ").replace(r"\(\alpha\)", "α")
            cells = [re.sub(r"\\([%_&#{}$])", r"\1", c).strip()
                     for c in re.split(r"(?<!\\)&", s)]
            rows.append((i, cells))
        elif not tex and "|" in s:
            cells = [html.unescape(re.sub(r"\\([\\|])", r"\1", c)).strip()
                     for c in re.split(r"(?<!\\)\|", s.strip("|"))]
            if all(re.fullmatch(":?-+:?", c) for c in cells):
                continue
            rows.append((i, cells))
        elif rows and (not tex or not i or s.startswith((r"\end{", r"\bottomrule"))):
            yield rows
            rows = []


NUM = r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][+-]?\d+)?|[-+]?\.\d+(?:[eE][+-]?\d+)?"


def close(a, b, tol):
    with localcontext() as ctx:
        ctx.prec = max(60, len(str(a)) + len(str(b)) + 5)
        return abs(D(a) - D(b)) <= tol


def equal(a, b, tol):
    if a == b:
        return True
    if a.startswith("[") and b.startswith("[") and a.endswith("]") and b.endswith("]"):
        x, y = a[1:-1].split(","), b[1:-1].split(",")
        return len(x) == len(y) == 2 and all(equal(i.strip(), j.strip(), tol) for i, j in zip(x, y))
    if a.endswith("%") != b.endswith("%"):
        return False
    x, y = a.removesuffix("%"), b.removesuffix("%")
    return bool(re.fullmatch(NUM, x) and re.fullmatch(NUM, y)
                and close(x.replace(",", ""), y.replace(",", ""), tol))


def compare(paths, directory, tol, add, strict):
    ref = safe(Path(directory) / "tables.md")
    if not ref.exists():
        ref = safe(Path(directory) / "tables.tex")
    tables = list(panels(ref))
    if not tables:
        raise ValueError("无参考表")
    matched = set()
    for p in paths:
        for rows in panels(p):
            line, header = rows[0]
            candidates = [j for j, t in enumerate(tables) if sorted(header) == sorted(t[0][1])]
            if not candidates:
                if strict:
                    add(p, line, "header", "未知表头 " + str(header))
                continue
            head = tables[candidates[0]][0][1]
            order = [header.index(k) for k in head]
            n = (0 if head[0] == "唯一页槽数" else 4 if head[0] == "领域" else 3 if "策略" in head or "侧" in head
                 else 2 if head[1] in ("情境", "真值/预测", "类别") else 1)
            def row_key(row):
                # 领域表的题数是度量，不是身份字段。
                return (row[0], row[2], row[3]) if n == 4 else tuple(row[:n])
            actual = {}
            for i, values in rows[1:]:
                if len(values) != len(head):
                    add(p, i, "width", "列数错误")
                    continue
                cells = [values[k] for k in order]
                key = row_key(cells)
                if key in actual:
                    add(p, i, "duplicate", f"重复行 {key}")
                actual[key] = (i, cells)
            j = max(candidates, key=lambda k: sum(row_key(v) in actual for _, v in tables[k][1:]))
            if (p, j) in matched:
                add(p, line, "duplicate", "重复面板")
            matched.add((p, j))
            for _, expected in tables[j][1:]:
                key = row_key(expected)
                if key not in actual:
                    add(p, line, "missing", f"缺失行 {key}")
                    continue
                i, cells = actual.pop(key)
                for col, x, y in zip(head, cells, expected):
                    if not equal(x, y, 0 if y.isdigit() else tol):
                        add(p, i, "cell", f"{key} 列 {col} 应为 {y}，实为 {x}")
            for key, (i, _) in actual.items():
                add(p, i, "extra", f"多余行 {key}")
    if not matched:
        add(paths[0], 1, "no_table", "未定位到标准表格")
    elif strict:
        for j, table in enumerate(tables):
            if not any(k == j for _, k in matched):
                add(paths[0], 1, "panel", f"缺失面板 {table[0][1]}")


def check(paths, a, add):
    rules = RULES | (obj(a.rules) if a.rules else {})
    rx = {k: re.compile(rules[k], re.I) for k in
          ("tier", "original", "credit", "internal", "placeholder", "conclusion")}
    stats = obj(a.stats) if a.stats else {}
    metrics = obj(a.metrics) if a.metrics else {}
    roots = dict(stats=stats, metrics=metrics)
    bib = read(a.bib) if a.bib else ""
    entries = dict(re.findall(r"@\w+\s*[{(]\s*([^,\s]+)\s*,([^@]*)", bib))
    labels, refs, stack, nums = set(), [], [], {}
    tier = None
    credited = False
    anchor = re.compile(r"((?:stats|metrics)\.[\w./*-]+)\s*[=:：]\s*("+NUM+r")\s*(%?)")
    for p in paths:
        for i, s in lines(p):
            def issue(code, msg, level="RED"):
                add(p, i, code, msg, level)

            if p.suffix.lower() == ".tex":
                for cmd, value in re.findall(
                        r"\\(label|ref|eqref|pageref|cite[pt]?|begin|end)\*?\s*(?:\[[^]]*\]\s*)*{([^}]*)}", s):
                    if cmd == "begin":
                        stack.append((p, i, value))
                    elif cmd == "end":
                        if stack and stack[-1][2] == value:
                            stack.pop()
                        else:
                            issue("environment", "环境结束不匹配 " + value)
                    elif cmd == "label":
                        if value in labels:
                            issue("label", "重复标签 " + value)
                        labels.add(value)
                    elif cmd.startswith("cite"):
                        for key in map(str.strip, value.split(",")):
                            if a.bib and key not in entries:
                                issue("cite", "缺少文献 " + key)
                            credited |= bool(rx["credit"].search(entries.get(key, "")))
                    else:
                        refs.append((p, i, value))
            if re.search(r"\]\(\s*\)|\\(?:href|url)\s*{\s*}|href\s*=\s*['\"]\s*['\"]", s):
                issue("link", "空链接")
            for name, num in re.findall(r"^(?:[#*\s]+|\\caption\{|\\par\\medskip\\noindent\\textbf\{)?(表|图|Table|Figure|Fig\.?|T)\s*(\d+)", s, re.I):
                kind = "图" if name.lower().startswith(("图", "fig")) else "表"
                if int(num) != nums.get(kind, 0)+1:
                    issue("sequence", kind+"编号不连续 "+num, "YELLOW")
                nums[kind] = int(num)
            s = s.replace(r"\%", "%").replace(r"\_", "_")
            credited |= bool(rx["credit"].search(s))
            for sentence in re.split("[。；;!?！？]", s):
                if rx["tier"].search(sentence):
                    tier = tier or (p, i)
                    if rx["original"].search(sentence):
                        issue("original", "分级沿用团标，不是原创：" + sentence)
                if stats.get("complete") is False and rx["conclusion"].search(sentence):
                    if not re.search(r"不得|不可|不能|未作|暂停|不下|无确认|no |not ", sentence, re.I):
                        issue("incomplete", "计划未完整，不得作确认性解读")
            for m in rx["placeholder"].finditer(s):
                issue("placeholder", "残留占位符 "+m[0])
            if rx["internal"].search(s) and not s.startswith("|") and "&" not in s:
                issue("term", "内部代号请核对："+" / ".join(rules["formal"]), "YELLOW")
            for key, (expected, left, right) in rules["counts"].items():
                count = r"(\d+(?:,\d{3})*)"
                for pattern in (rf"(?:{left})\s*(?:为|共|计|=|:|：)?\s*{count}(?![\d%])",
                                rf"(?<![\d,]){count}\s*(?:{right})"):
                    for m in re.finditer(pattern, s, re.I):
                        if int(m[1].replace(",", "")) != expected:
                            issue("count", f"{key} 计划 {expected}，文中 {m[1]}")
            claims = [m.groups() for m in anchor.finditer(s)]
            if not stats and not a.stats:
                for val in re.findall(r"(?<![.\w])n\s*=\s*(\d+)", s, re.I):
                    if int(val) != rules["counts"]["parents"][0]:
                        issue("count", "母题计划数不符 n="+val)
            if stats:
                for h, field, val in re.findall(
                        r"(?<!\.)\b(H[123])\s*(均差|mean_pp|原始p|p|lower95|upper95)\s*[=:：为]?\s*("+NUM+")", s):
                    field = {"均差":"mean_pp", "原始p":"p"}.get(field, field)
                    claims.append((f"stats.confirmatory.{h}.{field}", val, ""))
                for val in re.findall(r"(?<![.\w])n\s*=\s*(\d+)", s, re.I):
                    claims.append(("stats.n", val, ""))
                for val in re.findall(r"K\s*暴露\s*[=为：:]?\s*(\d+)", s):
                    claims.append(("stats.exposed", val, ""))
            for path, val, percent in claims:
                x = roots
                try:
                    for part in path.split("."):
                        x = x[int(part)] if isinstance(x, list) else x[part]
                    if type(x) not in (int, D):
                        raise ValueError(path)
                except (KeyError, TypeError, ValueError, IndexError):
                    issue("anchor", "无可用数值 "+path)
                    continue
                expect = x * (100 if percent else 1)
                if not close(val.replace(",", ""), expect, 0 if type(x) is int and not percent else a.tol):
                    issue("metric", f"{path} 应为 {expect}{percent}，文中 {val}{percent}")
    if tier and not credited:
        add(*tier, "credit", "漏引 T/CAPT 026—2026")
    for p, i, key in refs:
        if key not in labels:
            add(p, i, "ref", "悬空引用 "+key)
    for p, i, env in stack:
        add(p, i, "environment", "未闭合 "+env)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("init-rules", "check-draft", "diff-tables"):
        q = sub.add_parser(name, allow_abbrev=False)
        q.add_argument("--out-dir", required=True)
        q.add_argument("--force", action="store_true")
        if name != "init-rules":
            q.add_argument("--draft", required=True)
            q.add_argument("--tables", required=name == "diff-tables")
            q.add_argument("--tolerance", "--tol", dest="tol", default="0.005")
        if name == "check-draft":
            for k in ("stats", "metrics", "bib", "rules"):
                q.add_argument("--"+k)
    a = parser.parse_args(argv)
    try:
        if a.action == "init-rules":
            save(a.out_dir, {"rules.json":dump(RULES)}, a.force)
            return 0
        a.tol = D(a.tol)
        if not a.tol.is_finite() or a.tol < 0:
            raise ValueError("容差必须有限非负")
        paths = list(sources(a.draft))
        if not paths:
            raise ValueError("未找到稿件")
        findings = []

        def add(p, i, code, msg, level="RED"):
            findings.append(dict(file=str(p), line=i, code=code, message=msg, level=level))

        diff = a.action == "diff-tables"
        if not diff:
            check(paths, a, add)
        if a.tables:
            compare(paths, a.tables, a.tol, add, diff)
        status = ("RED" if any(f["level"] == "RED" for f in findings)
                  else "YELLOW" if findings else "PASS")
        result = dict(status=status, findings=findings, files=list(map(str, paths)),
                      tolerance=str(a.tol), socket_events=len(events))
        title, prefix = ("表格差异", "diff") if diff else ("稿件体检", "check")
        md = [f"# {title}：{status}", "", "RED 阻断 / YELLOW 警告 / PASS 通过", ""]
        md.extend("- {level} {file}:{line} [{code}] {message}".format(**f) for f in findings)
        save(a.out_dir, {prefix+".json":dump(result), prefix+".md":"\n".join(md)+"\n"}, a.force)
        print(status, len(findings))
        return int(status == "RED")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, re.error, DecimalException) as e:
        print("拒绝：", e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
