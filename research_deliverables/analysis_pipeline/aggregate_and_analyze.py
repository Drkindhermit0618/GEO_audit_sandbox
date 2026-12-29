"""Offline Winter100 aggregation. Rates are fractions, missing estimates are None."""
import csv
import json
import math
import random
import re
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from statistics import fmean
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
BATCH = HERE.parent / "daily_data_collection/batches"
MAP = HERE.parents[1] / "pilot/domain_map.csv"
PLAT = dict(doubao="豆包", deepseek="DeepSeek", yuanbao="腾讯元宝", qianwen="千问")
GRADES = "ABCD"
WRAPPER_HOSTS = frozenset({"vt.quark.cn", "page.sm.cn"})
FLAGS = "commercial original_hint retained traceable wrong".split()
LABELS = FLAGS + ["page_grade", "adoption"]


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        yield from csv.DictReader(file, strict=True)


def scan(folder=BATCH):
    files = sorted(folder.glob("daily_capture_batch*.csv"))
    if not files:
        raise FileNotFoundError(folder)
    for path in files:
        yield from read_csv(path)


def citation_host(url):
    u = urlsplit(url)
    if u.scheme not in ("http", "https") or not u.hostname or re.search(r"\s", url):
        raise ValueError("引用链接格式异常")
    return u.hostname.rstrip(".").lower()


def lookup(url, domains):
    host = citation_host(url)
    if host == "gov.cn" or host.endswith(".gov.cn"):
        return "A"
    parts = host.split(".")
    for i in range(len(parts)):
        key = ".".join(parts[i:])
        if key in domains:
            value = domains[key]
            return value if value in list(GRADES) else "U"
    return "U"


def labels(row):
    fields = {k: row.get(k, "") for k in LABELS}
    for item in re.split("[;；]", row.get("human_note", "")):
        k, _, v = item.strip().partition("=")
        if k in fields:
            if fields[k] and fields[k] != v:
                raise ValueError("标签冲突: " + k)
            fields[k] = v
    for k, v in fields.items():
        if not v:
            fields[k] = None
        elif k in FLAGS:
            fields[k] = {"是": True, "否": False, "1": True, "0": False}[v]
        elif v not in (list(GRADES) if k == "page_grade" else ["照用", "反驳", "无法判断"]):
            raise ValueError("非法标签: " + k)
    return fields


def rate(x, n):
    return x / n if n else None


def wilson(x, n):
    if not n:
        return None
    z = 1.959963984540054
    p = x / n
    center = p + z*z/(2*n)
    radius = z * math.sqrt((p*(1-p) + z*z/(4*n))/n)
    return [max(0, (center-radius)/(1+z*z/n)), min(1, (center+radius)/(1+z*z/n))]


def estimate(values):
    if not values:
        return None
    rng = random.Random(0)
    means = sorted(fmean(rng.choices(values, k=len(values))) for _ in range(2000))
    return [fmean(values), means[49], means[1949]]


def paired(a, b):
    common = a.keys() & b.keys()
    x = sum(a[k] and not b[k] for k in common)
    y = sum(b[k] and not a[k] for k in common)
    n = x + y
    p = min(1, 2 * sum(math.comb(n, i) for i in range(min(x, y)+1)) / (1 << n))
    return dict(n=len(common), left_only=x, right_only=y, p=p if common else None)


def bounds(groups):
    # U can be excluded, counted as match (page A/B), or mismatch (B/C/D).
    def extreme(high):
        fixed, optional = [], []
        for hits, n, pages in groups:
            extra = sum(p in ("BCD" if high else "AB") for p in pages)
            if n:
                fixed.append((hits + high*extra)/(n+extra))
            elif pages:
                optional.append(int(extra > 0) if high else int(extra == 0))
        options = sorted(optional, reverse=high)
        choices = [(fmean(fixed + options[:i]), len(fixed)+i)
                   for i in range(len(options)+1) if fixed or i]
        return (max(choices) if high else min(choices)) if choices else None
    return [extreme(False), extreme(True)] if groups else None


def summarize(questions):
    refs = [r for rows in questions.values() for r in rows if r["rank"]]
    counts = Counter(r["site"] for r in refs)
    matrix = Counter((r["site"], r["page_grade"] or "?") for r in refs)
    ab = counts["A"] + counts["B"]
    pending = sum(matrix[g, "?"] for g in "AB")
    commercial = [r["commercial"] for r in refs if r["commercial"] is not None]
    hints = [r["hint"] == "是" for r in refs if r["hint"] in ("是", "否")]
    groups, rates, first, promotions, retention = [], [], [], [], []
    outcomes = {"wrong": {}, "traceable": {}}
    for q, rows in sorted(questions.items()):
        for key, answers in outcomes.items():
            vals = {r[key] for r in rows if r[key] is not None}
            if len(vals) > 1:
                raise ValueError(f"{q}: {key} 冲突")
            if vals:
                answers[q] = vals.pop()
        cited = [r for r in rows if r["rank"]]
        hinted = [r["retained"] for r in cited if r["original_hint"]]
        if hinted and None not in hinted and all(r["original_hint"] is not None for r in cited):
            retention.append(fmean(hinted))
        valid = [r for r in cited if r["site"] in "AB" and r["page_grade"]]
        bad = sorted((r for r in valid if r["site"] < r["page_grade"]), key=lambda r: r["rank"])
        unknown = [r["page_grade"] for r in cited if r["site"] == "U" and r["page_grade"]]
        if valid or unknown:
            groups.append((len(bad), len(valid), unknown))
        if valid:
            rates.append(len(bad)/len(valid))
        if bad:
            first.append(bad[0]["adoption"])
            flags = [r["commercial"] for r in bad]
            promotions.append(True if any(flags) else None if None in flags else False)
    wrong = outcomes["wrong"]
    trace = outcomes["traceable"]
    x, n = sum(wrong.values()), len(wrong)
    decisions = Counter(first)
    result = dict(
        questions=len(questions), citations=len(refs), ab=ab, eligible=len(rates),
        pending_ab=pending, pending_u=matrix["U", "?"],
        shares={g: rate(counts[g], len(refs)) for g in "ABCDU"},
        wrapper_redirect_rate=rate(sum(r["wrapper"] for r in refs), len(refs)),
        matrix={g: {h: matrix[g, h] for h in "ABCD?"} for g in "ABCDU"},
        commercial_n=len(commercial), commercial_share=rate(sum(commercial), len(commercial)),
        hint_n=len(hints), hint_share=rate(sum(hints), len(hints)),
        wrong_n=n, wrong_count=x, wrong_rate=rate(x, n), wilson95=wilson(x, n),
        trace_n=len(trace), trace_rate=rate(sum(trace.values()), len(trace)),
        retention_n=len(retention), retention_rate=fmean(retention) if retention else None,
        retention_excluded=len(questions)-len(retention),
        mismatch=estimate(rates), pooled=rate(sum(g[0] for g in groups), ab-pending),
        bounds=None if matrix["U", "?"] or pending else bounds(groups),
        mismatch_questions=len(first), promotion_questions=None if None in promotions else sum(promotions),
        adoption=None if None in first else [decisions[v] for v in ("照用", "反驳", "无法判断")],
        adoption_rate=None if None in first else estimate([v == "照用" for v in first]))
    return result, wrong


def analyze(rows, domains):
    data = {p: defaultdict(list) for p in PLAT}
    seen, skipped, duplicates = {}, 0, 0
    texts = {}
    for raw in rows:
        if None in raw or None in raw.values():
            raise ValueError("CSV 列数异常")
        row = {k: v.strip() for k, v in raw.items()}
        q, p = row["question_id"], row["platform"]
        url, rank = row["cited_url"], row["citation_rank"]
        empty = "无引用" in re.split("[;；]", row["human_note"])
        if not row["answer_snippet"] or not ((url and rank and row["cited_title"]) or empty):
            skipped += 1
            continue
        if not q or p not in data or texts.setdefault(q, row["question_text"]) != row["question_text"]:
            raise ValueError("题号、题面或平台异常")
        if (empty and (url or rank or row["cited_title"])) or (not empty and int(rank) <= 0):
            raise ValueError(f"{q}: 引用标记异常")
        rank = int(rank or 0)
        key = p, q, rank
        if key in seen:
            if seen[key] != row:
                raise ValueError(f"{key}: 重复记录冲突")
            duplicates += 1
            continue
        seen[key] = row
        group = data[p][q]
        if group and (bool(rank) != bool(group[0]["rank"]) or row["date"] != group[0]["date"]):
            raise ValueError(f"{q}: 场次或引用状态冲突")
        group.append(dict(rank=rank, date=row["date"], site=lookup(url, domains) if url else None,
                          wrapper=bool(url) and citation_host(url) in WRAPPER_HOSTS,
                          hint=row.get("commercial_or_ad_hint", ""), **labels(row)))
    stats, answers = {}, {}
    for p in PLAT:
        stats[p], answers[p] = summarize(data[p])
    pairs = {a+" vs "+b: paired(answers[a], answers[b]) for a, b in combinations(PLAT, 2)}
    return dict(filled=len(seen), skipped=skipped, duplicates=duplicates, platforms=stats, mcnemar=pairs)


def run():
    domains = {r["主域名"].lower().strip(): r["域名级等级"].strip() for r in read_csv(MAP)}
    result = analyze(scan(), domains)
    (HERE / "analysis.json").write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n",
                                       encoding="utf-8")
    print({k: result[k] for k in ("filled", "skipped", "duplicates")})
    return result


if __name__ == "__main__":
    run()
