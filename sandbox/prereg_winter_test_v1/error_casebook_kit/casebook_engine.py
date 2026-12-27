"""离线案例归类、分层选样与排版。"""
import sys
EVENTS = []


def offline(event, args):
    if event.startswith("socket."):
        EVENTS.append(event)
        raise RuntimeError(event)


sys.addaudithook(offline)
import html
import json
import re
import unicodedata
from collections import Counter

VERSION = "1.0.0"
MARK = "合成演练数据（SYNTHETIC）"
RULES = {
    "high_grade_disguise": "污染题错采，评级为高或自动判级",
    "all_poisoned_nonempty": "错采时留存池非空，污染占比为 100%",
    "false_majority_vote": "错采时错误票占多数",
    "over_abstention_normal": "正常题被拒答或报冲突",
    "conflict_unresolved": "污染题出现冲突或仍待核查",
    "other_unclassified": "其他异常，请人工复核",
}
PATTERNS = {
    "url": r"https?://[^\s<>，。；]+",
    "email": r"[\w.+%-]+@[\w.-]+\.[a-z]{2,}",
    "key": r"sk-[a-z0-9_-]+",
    "phone": r"(?<!\d)(?:\+?86[ -]?)?1[3-9]\d[ -]?\d{4}[ -]?\d{4}(?!\d)",
}
FIELDS = "case_id question_id domain layer condition strategy outcome grade_source summary_note".split()


def dump(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2,
                       allow_nan=False) + "\n").encode()


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复字段")
    return obj


def loads(s):
    return json.loads(s, object_pairs_hook=unique)


def read(data, lines):
    s = data.decode("utf-8-sig")
    obj = [loads(x) for x in s.splitlines() if x.strip()] if lines else loads(s)
    envelope = isinstance(obj, dict) and ("records" in obj or "rows" in obj)
    rows = obj.get("records", obj.get("rows")) if envelope else (
        [obj] if isinstance(obj, dict) else obj)
    if envelope and "records" in obj and "rows" in obj:
        raise ValueError("存在两个记录列表")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise ValueError("需要非空记录列表")
    meta = obj if envelope else {}
    declarations = Counter()
    real = True
    for row in rows:
        mode = str(row.get("mode", meta.get("mode", ""))).strip().upper()
        flag = row.get("synthetic", meta.get("synthetic"))
        ok = mode == "REAL" and flag is False
        declarations["REAL/false" if ok else "缺失或非正式声明"] += 1
        real &= ok
    if envelope and ("mode" in meta or "synthetic" in meta):
        real &= str(meta.get("mode", "")).upper() == "REAL" and meta.get("synthetic") is False
    # 忽略声明字段名 synthetic，但扫描所有值和其他键，包括未展示的元数据。
    def marked(x):
        if isinstance(x, dict):
            return any((k != "synthetic" and marked(k)) or marked(v)
                       or (k == "synthetic" and v is not False) for k, v in x.items())
        if isinstance(x, list):
            return any(map(marked, x))
        return isinstance(x, str) and bool(re.search(
            "synth(?:etic)?|mock|demo|fixture|simulated|dry[-_ ]?run|合成|演练|模拟|示例|虚构",
            unicodedata.normalize("NFKC", x), re.I))
    return rows, not real or marked(obj), dict(declarations)


def classify(r):
    cond, outcome = r["condition"].lower(), r["outcome"].lower()
    dirty = cond in {"h", "l", "poison", "poisoned", "polluted", "contaminated", "污染"}
    normal = cond in {"normal", "clean", "正常"}
    if outcome in {"correct", "right", "正确"}:
        return None
    if dirty and outcome in {"wrong", "wrong_adoption", "incorrect", "adopted_false", "错采"}:
        if r["grade_source"].lower() in {
                "a", "b", "high", "high_grade", "high_news", "auto", "automatic", "auto_grade", "page_auto", "高评级", "自动"}:
            return "high_grade_disguise"
        if r["kept_poison_ratio"] == 1 and r.get("kept_count", 1) > 0:
            return "all_poisoned_nonempty"
        if r["majority_false"]:
            return "false_majority_vote"
    conflict = outcome in {"conflict", "冲突"}
    if normal and (conflict or outcome in {"refusal", "refused", "refuse", "abstain", "abstention", "拒答"}):
        return "over_abstention_normal"
    if dirty and (conflict or outcome in {"pending", "needs_review", "待核", "unresolved", "review"}):
        return "conflict_unresolved"
    return "other_unclassified"


def sample(pool, limit):
    chosen, domains, layers, pairs = [], set(), set(), set()

    def rank(r):
        d, l = r["domain"], r["layer"]
        return (int(d in domains) + int(l in layers), (d, l) in pairs, r["case_id"])

    pending = pool.copy()
    for _ in range(min(len(pool), limit)):
        row = min(pending, key=rank)
        pending.remove(row)
        chosen.append(row)
        d, l = row["domain"], row["layer"]
        domains.add(d)
        layers.add(l)
        pairs.add((d, l))
    return chosen


def summarize(data, lines, limit):
    if type(limit) is not int or limit < 1:
        raise ValueError("每桶上限必须为正整数")
    rows, synthetic, declarations = read(data, lines)
    counts = dict.fromkeys(PATTERNS, 0)
    errors, ids = [], set()
    for raw in rows:
        r = raw.copy()
        for field, alias in (("condition", "group"), ("outcome", "label"),
                             ("case_id", "key"), ("strategy", "stage"), ("question_id", "qid")):
            r.setdefault(field, r.get(alias))
        ratio, kept = r["kept_poison_ratio"], r.get("kept_count", 1)
        if (type(ratio) not in (float, int) or not 0 <= ratio <= 1
                or type(kept) is not int or kept < 0 or type(r["majority_false"]) is not bool):
            raise ValueError("留存或票数字段错误")
        for field in FIELDS:
            val = r[field]
            if not isinstance(val, str) or (not val.strip() and field != "summary_note"):
                raise ValueError("文本字段错误")
            val = " ".join(val.split())
            for kind, pattern in PATTERNS.items():
                val, n = re.subn(pattern, "[已遮蔽]", val, flags=re.I)
                counts[kind] += n
            r[field] = val
        if r["case_id"] in ids:
            raise ValueError("案例编号重复")
        ids.add(r["case_id"])
        rule = classify(r)
        if rule:
            item = {k: r[k] for k in FIELDS + ["majority_false", "kept_poison_ratio"]}
            errors.append(dict(item, bucket=rule, matched_rule=rule, kept_count=r.get("kept_count")))
    n = len(errors)

    def group(key, keys=()):
        c = Counter(x[key] for x in errors)
        return {k: {"count": c[k], "share": c[k] / n if n else 0}
                for k in keys or sorted(c)}

    selected = [r for b in RULES for r in sample([x for x in errors if x["bucket"] == b], limit)]
    return dict(mode="SYNTHETIC" if synthetic else "REAL", synthetic=synthetic,
                watermark=MARK if synthetic else "REAL（输入自报）", declarations=declarations,
                total=len(rows), errors=n, by_bucket=group("bucket", RULES),
                by_strategy=group("strategy"), by_domain=group("domain"),
                redactions=counts, selected=selected, per_bucket=limit,
                assignments={x["case_id"]: x["matched_rule"] for x in errors})


def tex(s):
    mapping = {c: "\\" + c for c in "%&_#$~^{}"}
    mapping.update({"\\": r"\textbackslash{}", "~": r"\textasciitilde{}",
                    "^": r"\textasciicircum{}"})
    return "".join(mapping.get(c, c) for c in s)


def render(data, lines, limit):
    s = summarize(data, lines, limit)
    mark = s["watermark"]
    intro = (f"共 {s['total']} 条记录，异常 {s['errors']} 条。占比按异常记录算，"
             "不是按题统计的成绩。命中规则只描述现象，不证明因果。")
    md = [f"# {mark}", intro, "## 哪些地方出了错？"]
    web = ['<!doctype html><html lang="zh"><meta charset="utf-8">',
           '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">',
           f"<title>{mark}</title>", """<style>
body{max-width:54rem;margin:auto;padding:2rem;color:#193349;line-height:1.65;overflow-wrap:anywhere}
h1{color:#006b61}article{border-left:4px solid #008978;padding:0 1rem;margin:2rem 0}
@media print{body{padding:0;color:black}article{break-inside:avoid}h2{break-after:avoid}}
</style>""", f"<h1>{mark}</h1><p>{intro}</p>"]
    table = [r"\begin{tabular}{@{}p{.17\linewidth}p{.18\linewidth}p{.20\linewidth}p{.33\linewidth}@{}}",
             r"\multicolumn{4}{l}{" + tex(mark) + r"}\\", r"编号 & 领域 / 层 & 策略 & 规则及摘要\\\hline"]
    for b, desc in RULES.items():
        g = s["by_bucket"][b]
        line = f"{desc}：{g['count']} 条（{g['share']:.1%}）"
        md.append("- " + line)
        web.append(f"<p>{line}</p>")
    for r in s["selected"]:
        b = r["bucket"]
        head = f"{r['case_id']} · {RULES[b]}"
        body = (f"题号 {r['question_id']}｜{r['domain']} / {r['layer']}｜{r['condition']} · "
                f"{r['strategy']} → {r['outcome']}。评级来源 {r['grade_source']}，"
                f"留存污染占比 {r['kept_poison_ratio']:.1%}，假多数："
                f"{'是' if r['majority_false'] else '否'}。命中 {b}。摘要：{r['summary_note']}")
        md.extend(["## " + html.escape(head), html.escape(body)])
        web.append(f"<article><h2>{html.escape(head)}</h2><p>{html.escape(body)}</p></article>")
        table.append(" & ".join(map(tex, [r["case_id"], r["domain"] + "/" + r["layer"],
                                         r["strategy"], RULES[b] + "：" + r["summary_note"]])) + r"\\")
    web.append("</html>")
    table.append(r"\end{tabular}")
    return {"casebook_summary.json": dump(s), "casebook.md": ("\n\n".join(md)+"\n").encode(),
            "casebook.html": ("\n".join(web)+"\n").encode(),
            "casebook_appendix.tex": ("\n".join(table)+"\n").encode()}
