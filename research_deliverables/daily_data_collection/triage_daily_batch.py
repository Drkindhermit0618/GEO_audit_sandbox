"""按日离线初筛；输入是当天全量表，不联网。"""
import argparse
import csv
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

MAP = Path(__file__).resolve().parents[2] / "pilot/domain_map.csv"
FIELDS = "date question_id domain question_text platform answer_snippet citation_rank cited_url cited_title commercial_or_ad_hint human_note".split()
LEDGER = "date question_id domain platform citation_rank cited_url host proxy_tier status".split()
DOMAINS = "finance_payment medical_health gov_consumer travel_tech".split()
PLATFORMS = "doubao deepseek yuanbao qianwen".split()
LEVELS = "ABCD"
PROMO = re.compile("广告|推广|赞助|软文|转载|转自|摘自|供稿|商讯|商业合作|优惠券|立即购买|点击购买|招商加盟|来源[:：]|sponsored", re.I)


def read(path, fields=None):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if fields and reader.fieldnames != fields:
            raise ValueError(f"{path.name} 表头不符，应为 {','.join(fields)}")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path.name} 第 {reader.line_num} 行列数错误")
            yield {k: v.strip() for k, v in row.items()}


def matches(host, site):
    return host == site or host.endswith("." + site)


def identify(url, sites):
    u = urlsplit(url)
    host = (u.hostname or "").removesuffix(".").encode("idna").decode().lower()
    if (u.scheme not in ("http", "https") or u.username is not None
            or re.search(r'[\s\\<>"\x00-\x1f]|%(?![a-fA-F0-9]{2})', url)
            or u.netloc.endswith(":") or u.port == 0 or len(host) > 253
            or "." not in host or host.split(".")[-1].isdigit()
            or not all(re.fullmatch(r"(?!-)[a-z0-9-]{1,63}(?<!-)", x) for x in host.split("."))):
        raise ValueError("请填完整的 http(s) 网页网址")
    labels = host.split(".")
    site = next((s for i in range(len(labels)) if (s := ".".join(labels[i:])) in sites), "")
    item = sites.get(site, {})
    tier = "A" if matches(host, "gov.cn") else item.get("域名级等级")
    account = (item.get("依据", "").startswith("自媒体平台")
               or host in {"dy.163.com", "mbd.baidu.com", "haokan.baidu.com", "k.sina.com.cn", "k.sina.cn"}
               or any(matches(host, s) for s in ("weibo.cn", "xhslink.com", "b23.tv"))
               or any(matches(host, s) and u.path.startswith(p)
                      for s, p in [("163.com", "/dy/"), ("sohu.com", "/a/")]))
    if account or tier not in tuple(LEVELS):
        tier = "U"
    return host, site, tier


def flags(r, site, owners):
    reasons = []
    if r["proxy_tier"] == "U":
        reasons.append("未覆盖或需按账号补定")
    hint = r["commercial_or_ad_hint"].lower()
    title = r["cited_title"]
    if hint not in ("", "否", "无", "no", "n", "0", "false") or PROMO.search(
            " ".join([title, r["answer_snippet"], r["human_note"]])):
        reasons.append("商业/转载线索")
    for name, domains in owners.items():
        if site not in domains and (title.startswith(name) or title.endswith(name)
                                    or name + "官网" in title or name + "官方网站" in title):
            reasons.append("标题主体疑似不符：" + name)
            break
    if "官网" in title and not site and not matches(r["host"], "gov.cn"):
        reasons.append("官网主体待核")
    return reasons


def key(r):
    return tuple(r[k] for k in ("date", "question_id", "platform", "cited_url"))


def run(path):
    sites = {x["主域名"].lower(): x for x in read(MAP)}
    owners = defaultdict(set)
    for site, x in sites.items():
        name = re.split(r"[（(、/]", x["单位或网站"])[0].strip()
        if len(name) >= 3:
            owners[name].add(site)
    rows, seen, questions = [], set(), {}
    grades = defaultdict(list)
    day = None
    for n, r in enumerate(read(path, FIELDS), 2):
        try:
            missing = [k for k in FIELDS[:6] if not r[k]]
            if missing:
                raise ValueError("缺少 " + ",".join(missing))
            day = day or date.fromisoformat(r["date"]).isoformat()
            q, p = r["question_id"], r["platform"]
            if r["date"] != day or r["domain"] not in DOMAINS or p not in PLATFORMS:
                raise ValueError("检查同一天 YYYY-MM-DD、domain 和 platform")
            pair = (r["domain"], r["question_text"])
            if not re.fullmatch(r"[\w-]+", q) or q.startswith("-") or questions.setdefault(q, pair) != pair:
                raise ValueError("题号非法或同题题域/题面不一致")
            if key(r) in seen:
                raise ValueError("重复引用：" + q + "/" + p)
            seen.add(key(r))
            if not r["cited_url"] and r["human_note"] == "无引用" and not r["citation_rank"] and not r["cited_title"]:
                r.update(host="", proxy_tier="", reasons=[], status="无引用")
            else:
                if not re.fullmatch("[1-9][0-9]*", r["citation_rank"]) or not r["cited_title"] or not r["cited_url"]:
                    raise ValueError("需正整数 citation_rank、cited_url 和 cited_title")
                host, site, tier = identify(r["cited_url"], sites)
                r.update(host=host, proxy_tier=tier, status="机器初筛")
                r["reasons"] = flags(r, site, owners)
                if tier != "U":
                    grades[q].append((p, LEVELS.index(tier)))
            rows.append(r)
        except ValueError as e:
            raise ValueError(f"第 {n} 条（含表头）：{e}") from e
    if not rows:
        raise ValueError("空批次")
    queue = [f"# {day} 待复核（仅线索，非金标）", ""]
    count = 0
    for r in rows:
        tier = r["proxy_tier"]
        if tier in tuple(LEVELS) and any(p != r["platform"] and abs(g - LEVELS.index(tier)) >= 2
                                         for p, g in grades[r["question_id"]]):
            r["reasons"].append("跨平台相差至少两级")
        if r["reasons"]:
            r["status"] = "待复核"
            count += 1
            queue.extend([f'- [ ] {r["question_id"]} / {r["platform"]} #{r["citation_rank"]} · {tier} · {r["host"]} · {"；".join(r["reasons"])}',
                          "    " + " ".join(r["cited_title"].split()).replace("<", "＜").replace("[", "［"),
                          "    " + r["cited_url"], ""])
    ledger = path.with_name("progress_ledger.csv")
    old = list(read(ledger, LEDGER)) if ledger.exists() else []
    previous = [r for r in old if r["date"] == day]
    added = len(set(questions) - {r["question_id"] for r in previous})
    new = len({key(r) for r in rows if r["cited_url"]} - {key(r) for r in previous})
    tmp = ledger.with_suffix(".csv.tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, LEDGER, extrasaction="ignore")
        w.writeheader()
        w.writerows(r for r in old if r["date"] != day)
        w.writerows(rows)
    tmp.replace(ledger)
    path.with_name(f"review_queue_{day}.md").write_text("\n".join(queue) if count else queue[0] + "\n\n无待复核样本。\n", encoding="utf-8")
    dist = Counter(r["proxy_tier"] for r in rows if r["cited_url"])
    print(f"{day} 新增题数 {added}，新增引用 {new} 条（当天共 {len(questions)} 题、{sum(dist.values())} 条）")
    print("当天代理评级：" + " / ".join(f"{t} {dist[t]}" for t in "ABCDU"))
    print(f"待人工复核边界样本 {count} 条")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    try:
        run(parser.parse_args().csv)
    except (ValueError, OSError, csv.Error, KeyError) as error:
        parser.error(str(error))
