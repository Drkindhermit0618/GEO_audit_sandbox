"""Offline card schema v1; all relative paths start at the kit."""
import sys

sys.dont_write_bytecode = True
EVENTS = []


def offline(name, args):
    if name.startswith("socket."):
        EVENTS.append(name)
        raise PermissionError(name)


sys.addaudithook(offline)
import hashlib
import html
import json
import re
import stat
from pathlib import Path

ROOT = Path(__file__).absolute().parent
VERSION = "1.0"
MAN = "artifact_card_manifest.json"
NAMES = ("dataset_card", "reproducibility_checklist")
FILES = {n+"."+ext for n in NAMES for ext in ("md", "tex", "html")}
FILES.add("artifact_card_summary.json")
SECTIONS = dict(zip("scope composition privacy annotation ethics maintenance".split(),
                    "动机与适用范围 数据构成与分层 采集与隐私脱敏 标注与双盲质控 贡献边界与双重用途伦理 维护与已知局限".split()))
STATES = ("PASS", "PENDING_WINTER", "NA")
MODES = ("SYNTHETIC", "REAL")
CREDIT = "A/B/C/D 分级体系源自行业团标 T/CAPT 026—2026，非本团队原创发明"
WORK = "本团队原创贡献为独立实证测量、受控防投毒压力测试、去捷径基准与失效边界发现"
DEFENSE = "仅用于受控防御评测，不公开可直接复用的恶意投毒工具"
LEAK = re.compile(r"(?i)[a-z]:[\\/]|/(?:home|users)/|[\w.+-]+@[\w.-]+\.\w+|(?<!\d)1[3-9](?:[ -]?\d){9}(?!\d)|\bsk-[a-z0-9_-]+")
CLAIM = re.compile(r"(?i)(?:首创|提出|发明|原创|创立|设计).{0,16}A[/、,，]?B[/、,，]?C[/、,，]?D|A/B/C/D分级(?:体系)?(?:由|为|是)?本团队(?:首创|提出|原创)")
PLACE = re.compile("(?i)TBD|TODO|待填|XXX")


def safe(path):
    raw = str(path)
    p = Path(raw)
    if not raw or ".." in re.split(r"[\\/]", raw) or (p.anchor and not p.is_absolute()):
        raise ValueError("unsafe path")
    parts = (ROOT / p).relative_to(ROOT).parts
    cur = ROOT
    for part in ("", *parts):
        if part and (part.endswith((" ", ".")) or re.search(r'[:\\~\x00-\x1f]', part)
                     or re.match(r"(?i)^(con|prn|aux|nul|com\d|lpt\d)(\.|$)", part)):
            raise ValueError("unsafe component")
        cur = cur / part
        try:
            info = cur.lstat()
        except FileNotFoundError:
            continue
        if cur.is_symlink() or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("link")
        if not stat.S_ISDIR(info.st_mode) and not (stat.S_ISREG(info.st_mode) and info.st_nlink == 1):
            raise ValueError("unsupported file")
    return cur


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)+"\n").encode()


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


def load(raw):
    return json.loads(raw.decode("utf8"), object_pairs_hook=unique,
                      parse_constant=lambda x: int(x))


def filled(x):
    return isinstance(x, str) and x.strip() and not PLACE.search(x)


def audit(s):
    issues, pending = [], []

    def check(ok, code, level="ERROR"):
        if not ok:
            issues.append({"level": level, "code": code})

    def obj(x):
        return x if isinstance(x, dict) else {}

    def strings(x):
        if isinstance(x, dict):
            yield from x
            x = list(x.values())
        if isinstance(x, list):
            for v in x:
                yield from strings(v)
        elif isinstance(x, str):
            yield x

    alltext = list(strings(s))
    s = obj(s)
    mode = s.get("mode")
    check(mode in MODES, "mode")
    check(not any(re.search(r"(?i)(?<![a-z])"+m+r"(?![a-z])", t)
                  for t in alltext for m in MODES if m != mode), "mixed_mode")
    check(not any(LEAK.search(t) or re.search(r"(?i)sk-[a-z0-9_]+",t) for t in alltext)
          and not any(re.fullmatch(r"1[3-9]\d{9}", n) for n in re.findall(
              r"(?<!\d)\d{11}(?!\d)", json.dumps(s))), "privacy")
    check(filled(s.get("project")), "project")
    for field in ("budget_cny", "compute_hours", "kappa_min"):
        x = s.get(field)
        check(type(x) in (float, int) and 0 <= x <= (1 if field == "kappa_min" else 1e15), field)
    card = obj(s.get("card"))
    for key in SECTIONS:
        check(filled(card.get(key)), "card."+key)
    ethics = str(card.get("ethics", ""))
    credit = CREDIT in ethics and WORK in ethics and not any(
        CLAIM.search(re.sub(r"\s+", "", t)) for t in alltext)
    defense = DEFENSE in ethics and "不混入真实独立测试集" in ethics
    check(credit, "contribution")
    check(defense, "defense")
    rows = s.get("items")
    rows = rows if isinstance(rows, list) else []
    check(len(rows) >= 12, "minimum_12")
    counts = dict.fromkeys(STATES, 0)
    seen = set()
    for i, row in enumerate(rows, 1):
        r = obj(row)
        state, evidence = r.get("status"), r.get("evidence")
        name = r.get("item")
        check(filled(r.get("category")) and filled(name) and name not in seen, f"item.{i}")
        if isinstance(name, str):
            seen.add(name)
        kind = r.get("kind")
        check(kind in ("document", "winter", "exercise", "measurement"), f"kind.{i}")
        check(state in STATES, f"status.{i}")
        if state in STATES:
            counts[state] += 1
        check(evidence is None or isinstance(evidence,str), f"locator_type.{i}")
        if state == "PASS":
            check(filled(evidence) and re.fullmatch(
                r"(?:§\d+(?:\.\d+)*|第\d+[章节]|(?:[\w-]+/)*[\w.-]+\.[a-zA-Z0-9]+(?:#[\w.-]+)?)", evidence),
                f"evidence.{i}")
            check((kind == "document" or (kind in ("winter", "measurement") and
                   mode == "REAL" and r.get("executed") is True))
                  and r.get("executed", True) is True and not re.search(
                      "synthetic|演练|模拟|合成|未执行|待执行|待测|待补|尚未|pending|未完成|dry.run|未开展|未实测|计划开展",
                      str(r), re.I)
                  and not (kind == "document" and re.search("寒假|实测|winter", str(r), re.I)),
                  f"honesty.{i}")
        elif state == "PENDING_WINTER":
            pending.append(i)
        elif state == "NA":
            check(filled(evidence), f"na_reason.{i}", "WARN")
    return dict(ok=not any(x["level"] == "ERROR" for x in issues), issues=issues,
                mode=mode if mode in MODES else "INVALID", counts=counts,
                contribution=credit, defense=defense, pending=pending)


def tex(s):
    table = dict(zip("\\~^", (r"\textbackslash{}", r"\textasciitilde{}", r"\textasciicircum{}")))
    table.update({c: "\\"+c for c in "%&_#$ {}" if c != " "})
    return "".join(table.get(c, c) for c in s)


def render(title, blocks):
    esc = html.escape
    md = lambda t: re.sub(r"([\\\x60*\[\]|#!])", r"\\\1", esc(t).replace("\n", " ").replace("\r", " "))
    m = ["# "+md(title).replace(r"\[", "[", 1).replace(r"\]", "]", 1)]
    t = [r"\documentclass{ctexart}", r"\usepackage{longtable}", r"\begin{document}",
         r"\section*{"+tex(title)+"}"]
    h = ['<!doctype html><html lang="zh"><meta charset="utf-8">',
         """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">""",
         "<title>"+esc(title)+"</title>",
         "<style>body{max-width:54rem;margin:auto;padding:2rem;color:#173044;font:17px/1.7 sans-serif}"
         "h2{color:#08675d;border-top:2px solid;padding-top:1em}td,th{padding:.6em;border-bottom:1px solid #ccc;text-align:left}"
         "table{width:100%;overflow-wrap:anywhere}@media print{body{padding:0;font-size:11pt}tr{break-inside:avoid}}</style>",
         "<h1>"+esc(title)+"</h1>"]
    for label, content in blocks:
        m.append("\n## "+md(label)+"\n")
        t.append(r"\subsection*{"+tex(label)+"}")
        h.append("<h2>"+esc(label)+"</h2>")
        if isinstance(content, str):
            m.append(md(content))
            t.append(tex(content))
            h.append("<p>"+esc(content)+"</p>")
            continue
        h.append("<table>")
        t.append(r"\begin{longtable}{p{.39\linewidth}p{.29\linewidth}p{.18\linewidth}}")
        for i, row in enumerate(content):
            m.append("| "+" | ".join(map(md, row))+" |")
            if not i:
                m.append("|---|---|---|")
            tag = "td" if i else "th"
            h.append("<tr>"+"".join(f"<{tag}>{esc(x)}</{tag}>" for x in row)+"</tr>")
            t.append(" & ".join(map(tex, row))+r" \\ \hline")
        h.append("</table>")
        t.append(r"\end{longtable}")
    t.append(r"\end{document}")
    h.append("</html>")
    return {ext: ("\n".join(lines)+"\n").encode() for ext, lines in zip(("md","tex","html"), (m,t,h))}


def build_bytes(raw, s, report):
    if not report["ok"]:
        raise ValueError("audit failed")
    mode = s["mode"]
    card = [(label,s["card"][key]) for key,label in SECTIONS.items()]
    card.append(("资源与一致性门槛", "预算 ¥{budget_cny}；算力 {compute_hours} 小时；κ ≥ {kappa_min}".format(**s)))
    header = ("编号与条目", "状态", "证据或说明")
    groups, todo = {}, [header]
    for i, r in enumerate(s["items"], 1):
        row = (f"{i}. "+r["item"], r["status"], str(r.get("evidence") or "—"))
        groups.setdefault(r["category"], [header]).append(row)
        if i in report["pending"]:
            todo.append(row)
    checklist = list(groups.items())+[("投稿前待补项 PENDING_WINTER 汇总表",todo)]
    files = {"artifact_card_summary.json": encode(dict(report, pending_items=todo[1:]))}
    for n,label,blocks in zip(NAMES, ("数据卡","复现与伦理自查表"), (card,checklist)):
        for ext,data in render(f"[{mode}] {s['project']} · {label}", blocks).items():
            files[n+"."+ext] = data
    manifest = dict(version=VERSION, mode=mode, source_sha256=sha(raw),
                    files={n:sha(v) for n,v in files.items()})
    manifest["checksum"] = sha(encode(manifest))
    files[MAN] = encode(manifest)
    return files
