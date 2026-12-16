"""四平台采集质控。只读取冻结的回答和快照，不发起网络请求。"""
import argparse
import csv
import hashlib
import json
import math
import re

from collections import Counter
from pathlib import Path

import pandas as pd

from collector.batch import coverage, read_input
from collector.exporter import _atomic_write_text
from .pilot import config, domains, metrics, pipeline

SCENES = ("金融理财", "消费维权", "合规咨询")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False)


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if path.suffix == ".jsonl":
            return [json.loads(line) for line in stream if line.strip()]
        if path.suffix == ".csv":
            reader = csv.DictReader(stream)
            if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
                raise ValueError("空表头或重复列")
            return list(reader)
        raise ValueError("仅接受 CSV / JSONL")


def index(rows, key):
    result = {}
    for row in rows:
        k = key(row)
        if not k or k in result:
            raise ValueError("缺失或重复主键")
        result[k] = row
    return result


def ratio(n, total):
    return n / total if total else None


def capture(bank, answers, snapshots):
    plan = index(read_rows(bank), lambda r: r["question_id"])
    if not plan or any(not re.fullmatch(r"F-[KR]\d{2,3}", q) or r["scene"] not in SCENES
                       for q, r in plan.items()):
        raise ValueError("题库为空、题号或场景不合法")
    records = read_input(answers)
    index(records, lambda a: (a.platform, a.round_label, a.question_id))
    if any(a.question_id not in plan for a in records):
        raise ValueError("存在未预注册题目")
    evidence = index(read_rows(snapshots), lambda s: (s["answer_id"], s["citation_index"]))
    maps = pipeline._maps(config.DOMAIN_MAP)
    refs = {}
    for a in records:
        for i, c in enumerate(a.citations, 1):
            s = evidence.pop((a.answer_id, i), None)
            if not s or s["url"] != c.url:
                raise ValueError("快照缺失或与回答不符")
            url = s.get("final_url") or c.url
            info = domains.describe(url, maps[0])
            main, reg = info["主域名"], info["注册域名"]
            auto, norm = info["域名级（自动）"], info["规范网址"]
            account = pipeline._is_account(main, reg, auto, url, maps)
            status = s.get("http_status") or 0
            excerpt = (s.get("text_excerpt") or "").strip()
            dead = bool(s.get("error")) or not 200 <= status < 300
            usable = not dead and bool(excerpt)
            pid = hashlib.sha256(dump([norm, s.get("snapshot_sha256"), excerpt]).encode()).hexdigest()
            row = dict(page_id=pid, question=a.question_id, cell=f"{a.platform}/{a.round_label}",
                       domain=reg, account=account, dead=dead, usable=usable, excerpt=excerpt,
                       proxy="账号待补" if account else auto if auto in config.GRADES else "U")
            key = a.answer_id, norm
            old = refs.get(key)
            if not old or (usable, not dead) > (old["usable"], not old["dead"]):
                refs[key] = row
    if evidence:
        raise ValueError("存在未匹配的快照")
    sizes = Counter(r["scene"] for r in plan.values())
    cells = {}
    for cell, count in coverage(records)["distinct_questions"].items():
        ids = {a.question_id for a in records if f"{a.platform}/{a.round_label}" == cell}
        seen = Counter(plan[q]["scene"] for q in ids)
        cells[cell] = dict(done=count, total=len(plan), rate=count / len(plan),
                           scenes={s: seen[s] for s in SCENES}, missing=sorted(plan.keys() - ids))
    return dict(scenes={s: sizes[s] for s in SCENES}, cells=cells,
                questions=len({a.question_id for a in records}),
                asks=len(records), raw=sum(len(a.citations) for a in records),
                refs=list(refs.values()), inputs=[digest(p) for p in
                                                 (bank, answers, snapshots, config.DOMAIN_MAP)])


def planning(n, clusters, asks, d, rho, p):
    """同题跨平台、跨窗口成簇；零产出提问也进入产出率。"""
    if not (0 < d < 1 and 0 <= rho <= 1 and 0 < p < 1):
        raise ValueError("要求 0<d,p<1，0≤rho≤1")
    result = dict(d=d, rho=rho, p=p, confidence=.95, m=ratio(n, clusters),
                  yield_per_ask=ratio(n, asks), deff=None, minimum=None, Q=None, extra=None)
    if n:
        size = metrics.sample_size(p, d, max(1, n / clusters), rho)
        q = math.ceil(size["n"] * asks / n)
        result.update(deff=size["deff"], minimum=size["n"], Q=q, extra=max(0, q - asks))
    return result


def report(batch, d, rho, p, labels=None):
    refs = batch["refs"]
    total = len(refs)
    valid = [r for r in refs if r["usable"] and
             (labels is None or labels[r["page_id"]] in config.GRADES)]
    high = [r for r in valid if r["proxy"] in config.HIGH]
    unmapped = [r for r in refs if r["proxy"] == "U"]
    unknown = [r for r in refs if r["proxy"] not in config.GRADES]
    domains_seen = {r["domain"] for r in refs}
    counts = dict(unique=total, valid=len(valid), effective_ab=len(high),
                  dead=sum(r["dead"] for r in refs), loss=total-len(valid),
                  account=sum(r["account"] for r in refs), U=len(unmapped))
    rates = {k: ratio(counts[k], total) for k in ("dead", "loss", "account", "U")}
    rates["U_domains"] = ratio(len({r["domain"] for r in unmapped}), len(domains_seen))
    plan = planning(len(high), batch["questions"], batch["asks"], d, rho, p)
    candidates = sum(r["proxy"] in config.HIGH for r in refs)
    plan["ab_loss_rate"] = ratio(candidates-len(high), candidates)
    missing = sum(len(c["missing"]) for c in batch["cells"].values())
    extra = plan["extra"]
    need = None if extra is None or not all(batch["scenes"].values()) else max(missing, extra)
    ok = need == 0 and all(batch["scenes"].values())
    summary = {k: v for k, v in batch.items() if k != "refs"}
    summary.update(counts=counts, rates=rates, planning=plan, missing=missing,
                   missing_scenes=[s for s, n in batch["scenes"].items() if not n],
                   additional_asks=need, adequate=ok, stage="终判" if labels is not None else "采集")
    if labels is not None:
        flags = [pipeline.mismatch_flags(r["proxy"], labels[r["page_id"]]) for r in high]
        lost = sum(r["proxy"] in config.HIGH for r in refs) - len(high)
        summary["mismatch"] = {}
        for i, name in enumerate(("strict", "broad")):
            hits = sum(pair[i] for pair in flags)
            n = len(flags)
            item = dict(hits=hits, n=n, rate=ratio(hits, n), unknown=len(unknown), unjudged=lost)
            frame = pd.DataFrame({"qid": [r["question"] for r in high],
                                  "flag": [pair[i] for pair in flags]})
            icc = metrics.icc_binary(frame, "qid", "flag")
            item["observed_rho"] = icc if math.isfinite(icc) else None
            for key, u in (("U", len(unmapped)), ("loss", lost), ("joint", lost+len(unknown))):
                item[key] = [ratio(hits, n+u), ratio(hits+u, n+u)]
            summary["mismatch"][name] = item
    return summary


def publish(out, data):
    need = data["additional_asks"]
    status = "当前已达标" if data["adequate"] else "未达标"
    def pct(x):
        return "—" if x is None else f"{x:.2%}"

    def show(x):
        return "—" if x is None else f"{x:.4g}"

    c, rates, t = data["counts"], data["rates"], data["planning"]
    lines = [f"# {data['stage']}质控 · {status}", "",
             "还需补采题数（平台提问次）：" + ("暂无法估算" if need is None else str(need)),
             f"；缺格 {data['missing']}。缺失场景：{'、'.join(data['missing_scenes']) or '无'}。", "",
             f"题库：{dump(data['scenes'])}；已提问 {data['asks']} 次，共 {data['questions']} 个题号。",
             "", "|平台/窗口|完成|完成率|金融理财|消费维权|合规咨询|", "|---|---|---|---|---|---|"]
    for cell, cell_data in data["cells"].items():
        row = "|".join(str(cell_data["scenes"][s]) for s in SCENES)
        lines.append(f"|{cell}|{cell_data['done']}/{cell_data['total']}|{pct(cell_data['rate'])}|{row}|")
    lines.extend(["", "## 引用质量", "",
                  f"原始 {data['raw']} → 回答内去重 {c['unique']} → 有效 {c['valid']} → A/B 有效 {c['effective_ab']}。",
                  "", "|去重口径|条数|比例|", "|---|---|---|"])
    for key, name in (("dead", "抓取失败"), ("loss", "失败或不可判"),
                      ("account", "账号待补"), ("U", "U 类")):
        lines.append(f"|{name}|{c[key]}|{pct(rates[key])}|")
    lines.extend(["", f"按独立注册域名计，U 类占 {pct(rates['U_domains'])}。",
                  "", "## 95% 精度规划（全样本，按题聚类）", "",
                  f"p={t['p']}，d={t['d']}，ρ={t['rho']}，m={show(t['m'])}，DEFF={show(t['deff'])}。",
                  f"A/B 损耗 {pct(t['ab_loss_rate'])}，每次提问实得 {show(t['yield_per_ask'])} 条。",
                  f"最低有效引用 {t['minimum'] or '—'}，最低提问次数 Q={t['Q'] or '—'}。",
                  "缺场景须先补题库；零产出无法反推。采集阶段以可读摘要暂估，终判后复算。"])
    if "pre_arbitration" in data:
        pre = data["pre_arbitration"]
        lines.extend(["", "## 仲裁前一致性与终判错配", "",
                      f"{pre['n']} 页，一致率 {pct(pre['agreement'])}，κ={show(pre['kappa'])}（{pre['band']}）。",
                      "", "|口径|错配/可判|错配率|仅 U|仅不可判|联合（含账号）|",
                      "|---|---|---|---|---|---|"])
        for key, name in (("strict", "严格"), ("broad", "宽松")):
            item = data["mismatch"][key]
            ranges = "|".join("–".join(map(pct, item[k])) for k in ("U", "loss", "joint"))
            lines.append(f"|{name}|{item['hits']}/{item['n']}|{pct(item['rate'])}|{ranges}|")
    _atomic_write_text(out / "qc.json", dump(data)+"\n")
    _atomic_write_text(out / "qc.md", "\n".join(lines)+"\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("bank", "answers", "snapshots", "out"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--rho", required=True, type=float)
    parser.add_argument("--d", type=float, default=.05)
    parser.add_argument("--p", type=float, default=.5)
    args = parser.parse_args(argv)
    batch = capture(args.bank, args.answers, args.snapshots)
    data = report(batch, args.d, args.rho, args.p)
    args.out.mkdir(parents=True, exist_ok=False)
    _atomic_write_text(args.out / "private.json", dump(batch))
    publish(args.out, data)


if __name__ == "__main__":
    main()
