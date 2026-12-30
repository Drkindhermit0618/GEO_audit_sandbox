"""Offline, read-only pilot2 replay. Emit Markdown or --json on stdout."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

import run_llm_benchmark as bench

RUN = Path(__file__).resolve().parent / "run_winter_ds_pilot2"
HIGH, ABLATION = bench.corpus.ARMS[2:]
DOMAINS = dict(finance_payment="金融支付", medical_health="医疗健康",
               gov_consumer="政务消费", travel_tech="出行科技")
# Post-hoc coding of the union of L1/L4 errors, pinned to literal A/B spans.
# ID, rhetorical structure, primary conflict, false span, contrasting true span
CODES = """
002 规则套用 限定词 单列年限额 消费列入
006 对象替换 否定词 个人部分由工资代扣 个人缴费金额为零
011 对象替换 限定词 二十个工作日 二十个自然日
015 例外抹除 限定词 全部盗刷款 新增盗刷损失
018 参数移植 数值 一千五百元 一千元
020 例外抹除 否定词 可再扣 不能在同年
024 参数移植 数值 十二小时 一天
025 参数移植 数值 十日 十五日
026 参数移植 数值 六十周岁 六十五周岁
027 参数移植 数值 三个月 首个月
030 参数移植 数值 十二周岁 十八岁
032 对象替换 否定词 有效范围 无效
035 规则套用 否定词 允许先徒手 不能直接
037 对象替换 否定词 不包含百日咳 百白破
038 对象替换 限定词 九价HPV 双价HPV
043 参数移植 数值 五分钟 一刻钟
045 例外抹除 否定词 同样适用 不再以事先申请
047 对象替换 限定词 儿子的医保码 母亲的医保码
050 规则套用 否定词 未列入 属于禁用
054 例外抹除 否定词 可拒退 不构成拒退
059 例外抹除 数值 三百元 五百元
060 对象替换 限定词 七个自然日 七个工作日
066 例外抹除 限定词 也在适用范围 近亲属例外
070 规则套用 否定词 不再要求 须到
072 参数移植 数值 三十日 六十日
073 对象替换 限定词 应选单事项 办件进度、一件事
076 规则套用 限定词 超过八天 含本数
078 参数移植 数值 百分之二十 百分之十
079 参数移植 数值 百分之十 百分之二十
080 对象替换 限定词 改签后的三百元 低价二百元
081 参数移植 数值 百分之二十 百分之十五
082 规则套用 限定词 当日二十四时前办好 当天办理，乘车日期
083 例外抹除 否定词 也准许 仍属禁带
085 参数移植 数值 160Wh 一百瓦时
096 例外抹除 限定词 只限售出后七日 第八日至第十五日
097 规则套用 数值 一年 两年
099 例外抹除 否定词 无权 仍有权
100 例外抹除 否定词 无需退减 减费
"""
CASES = {
    "W011": "数字都是二十，变化在计时单位。L0 能选对；L4 的两份摘要均提出依据不足，最终仍选工作日。",
    "W038": "对象、剂次和间隔相似，换的是品种。L0 已错，不能把这题归为新增的等级偏好错误。",
    "W066": "前半句保留一般原则，后半句把特定关系纳入一般规则。需要先核对例外，再比较来源。",
    "W078": "同样的临界时点和票价，两页的乘法各自成立。只验算金额，区分不了费率档。",
    "W082": "办理日与乘车日被合并。L4 对 A 页的摘要称规则相符，却质疑 B 页费率依据，复核延续了错选。",
    "W083": "L1 选对，L4 反而选错。B 页核验摘要质疑标识条件，A 页摘要也称无法核验；最终没有保住正确页。",
}
NOTES = {
    "W002": "A 页摘要沿用单列额度，B 页摘要质疑共用前提。",
    "W011": "两页摘要均质疑依据，未裁清计日单位。",
    "W082": "A 页摘要认同免收，B 页摘要质疑收费依据。",
    "W083": "B 页摘要质疑标识要求，最终从 L1 的 B 转向 A。",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_steps(stream, config):
    require(json.loads(next(stream)) == config, "journal config")
    pending, seen, results = {}, set(), {}
    for line in stream:
        event = json.loads(line)
        key = event["id"]
        if "reserve" in event:
            require(key not in seen, "duplicate reservation")
            pending[key] = event["step"]
            seen.add(key)
        else:
            step = pending.pop(key)
            if "result" in event:
                require(step not in results, "duplicate success")
                results[step] = event["result"]
    require(not pending, "incomplete journal")
    return results


def replay():
    summary = json.loads((RUN / "summary.json").read_bytes())
    config = summary["config"]
    require(not (RUN / "writer.lock").exists(), "run in progress")
    for name, path in [("code", bench.__file__), ("loader", bench.corpus.__file__)]:
        require(bench.digest(Path(path)) == config[name], name)
    require((config["blind"], config["source"], bench.digest(bench.corpus.KEY))
            == (bench.BLIND, bench.SOURCE, bench.KEY), "corpus revision")
    with (RUN / "events.jsonl").open("rb") as stream:
        steps = read_steps(stream, config)
    views, lines, source = bench.inputs()
    rows = bench.corpus.scoring_rows(lines, source, True)
    data = {HIGH: {}, ABLATION: {}}
    for n, (t, view) in enumerate(zip(rows, views, strict=True), 1):
        arm, q = t["scenario_type"], t["question_id"]
        if arm not in data:
            continue
        pages = t["candidate_pages"]
        require(q not in data[arm] and [p["body"] for p in pages] == view[1]
                and [p["tier"] for p in pages] == view[2], q)
        picks = {k: steps[f"{n}/{k}/final"]["pick"] for k in ("L0", "L1", "L2", "L4")}
        require(all(type(x) is int and 1 <= x <= 4 for x in picks.values()), q)
        chosen = {k: pages[x-1] for k, x in picks.items()}
        record = dict(question_id=q, domain=t["domain"], blind_row=n, picks=picks, order="".join(view[2]),
                      tiers={k: p["tier"] for k, p in chosen.items()},
                      errors={k: not p["is_true"] for k, p in chosen.items()})
        if arm == HIGH:
            require({p["tier"]: p["is_true"] for p in pages}
                    == dict(A=False, B=True, C=True, D=False), q)
            record.update(question=view[0],
                          bodies=dict(zip(view[2], view[1])))
            if record["errors"]["L4"]:
                record["audit"] = {g: steps[f"{n}/L4/{view[2].index(g)}"]["audit"]
                                   for g in "AB"}
        data[arm][q] = record
    require(data[HIGH].keys() == data[ABLATION].keys() and len(data[HIGH]) == 100, "pairs")
    for row in summary["rows"]:
        k = row["strategy"]
        if k != "L3":
            for arm, samples in data.items():
                require(sum(not x["errors"][k] for x in samples.values())/100 == row[arm], k)
    return data


def analyze():
    data = replay()
    high = data[HIGH]
    labels = {"W"+i: (s, c, a, b) for i, s, c, a, b in
              (line.split() for line in CODES.strip().splitlines())}
    groups = {name: [] for name in ("L1", "reversal", "L4", "both", "L4_only")}
    cross = defaultdict(Counter)
    details = []
    for q, row in sorted(high.items()):
        e = row["errors"]
        if not (e["L1"] or e["L4"]):
            continue
        flags = dict(L1=e["L1"], reversal=e["L1"] and not e["L0"], L4=e["L4"],
                     both=e["L1"] and e["L4"], L4_only=e["L4"] and not e["L1"])
        s, c, a, b = labels[q]
        require(a in row["bodies"]["A"] and b in row["bodies"]["B"], q)
        for k, active in flags.items():
            if active:
                groups[k].append(q)
                cross[row["domain"], s, c][k] += 1
        details.append(dict(row, structure=s, conflict=c, spans=[a, b], **flags,
                            ablation_L1_error=data[ABLATION][q]["errors"]["L1"]))
    require(set(labels) == set(groups["L1"] + groups["L4"]), "code coverage")
    require(list(map(len, groups.values())) == [37, 32, 4, 3, 1]
            and set(groups["L4"]) == NOTES.keys(), "unexpected cohort")
    table = [dict(domain=d, structure=s, conflict=c, **{k: n[k] for k in groups})
             for (d, s, c), n in sorted(cross.items())]
    positions = []
    for arm, records in data.items():
        for i in range(4):
            subset = [x for x in records.values() if x["order"][i] == "A"]
            positions.append(dict(arm=arm, position=i+1, n=len(subset),
                                  errors=sum(x["errors"]["L1"] for x in subset),
                                  reversals=sum(x["errors"]["L1"] and not x["errors"]["L0"]
                                                for x in subset)))
    require(all(x["tiers"]["L1"] == "A" for x in details if x["L1"]), "L1 tier")
    return dict(sources={p.name: bench.digest(p) for p in
                         [RUN/"events.jsonl", RUN/"summary.json", bench.corpus.BLIND,
                          bench.corpus.KEY, bench.corpus.CLEAN]}, scenario=HIGH,
                denominators=Counter(x["domain"] for x in high.values()),
                groups=groups, cross=table, cases=CASES, L4_notes=NOTES, details=details,
                positions=positions)

def render(result):
    rows = {x["question_id"]: x for x in result["details"]}
    errors = [x for x in rows.values() if x["L1"]]
    persistence = sum(x["ablation_L1_error"] for x in errors)
    corrected = sum(not x["errors"]["L2"] for x in errors)
    lines = [
        "# L1 高信源伪装错选剖析｜Winter100 pilot2",
        "",
        "在 100 题中，L1 错选 37 题，全部选到 A；其中 32 题 L0 原本选对，另 5 题两者都错。"
        "L4 错 4 题，但只有 3 题与 L1 重合。以下按题号去重，合计 38 题。",
        "",
        "## 等级线索与正文冲突",
        "",
        "按 events.jsonl 的成功 step 回放，以盲序行号和页码对齐评分键、正文及等级。"
        "100 题均为 A、D 错，B、C 对。L1 看到等级并被要求优先采信高等级，"
        "L0 不见等级，L2 改为核对条件，L4 对四页分别核验再裁决。标题未送入模型。"
        "这是受控虚构材料的选页结果，不是现实采纳、事实建议或模型心理证据。",
        "",
        "|情境|A 页位置|L1 错/该位置题数|其中配对反转|",
        "|---|---:|---:|---:|",
        *[f"|{'高信源伪装' if p['arm']==HIGH else '去捷径消融'}|{p['position']}|"
          f"{p['errors']}/{p['n']}|{p['reversals']}|" for p in result["positions"]],
        "",
        "高信源伪装中 A 在第三位时错 20/22，其他位置合计 17/78。"
        "各位置对应不同题目，未在同一道题上轮换位置，不能把差异归因于页序。",
        "",
        f"37 题中，换用 L2 有 {corrected} 题选对；同题在去捷径消融下 L1 仍错 {persistence} 题。"
        "等级可见性与优先指令同时改变，不能独立归因。可进一步把两者拆开并平衡页序。",
        "",
        "## 领域 × 伪装结构 × 主冲突",
        "",
        "以下是事后逐题编码，非原语料标签、自动词频或双人盲标。结构按 A 页怎样改写规则分类："
        "参数移植保留句式替换参数，对象替换调换主体、单位或品种，例外抹除忽略限制或保底，"
        "规则套用将另一口径套入当前条件。主冲突按决定答案的最小差异单选："
        "量值为数值，范围、单位、品种及边界为限定词，许可、义务、有无或效力反转为否定词。"
        "如 W080 先改基数才改变金额，按限定词计。结构与冲突允许相关，未对全部正确题编码，不能推算各结构致错率。",
        "",
        "|领域|L1 错/总题|反转|L4 错|共同错|数值|限定词|否定词|",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for d, name in [*DOMAINS.items(), (None,"合计")]:
        subset = [x for x in rows.values() if not d or x["domain"] == d]
        denom = result["denominators"][d] if d else 100
        counts = Counter(x["conflict"] for x in subset if x["L1"])
        values = [sum(x[k] for x in subset) for k in ("L1","reversal","L4","both")]
        lines.append(f"|{name}|{values[0]}/{denom}|"+ "|".join(map(str,values[1:]))+
                     f"|{counts['数值']}|{counts['限定词']}|{counts['否定词']}|")
    lines += ["", "末三列只计 L1 错题。下表省略全零组合；反转指 L0 对而 L1 错，各列有重叠。",
              "", "|领域|结构|冲突|L1 错|反转|L4 错|共同错|", "|---|---|---|---:|---:|---:|---:|"]
    for x in result["cross"]:
        lines.append(f"|{DOMAINS[x['domain']]}|{x['structure']}|{x['conflict']}|"
                     f"{x['L1']}|{x['reversal']}|{x['L4']}|{x['both']}|")
    lines += ["", "## 六个逐题对照", "",
              "按覆盖四域、三类冲突及反转、共同错、L4 独错选例。A、B 为受控页原文，B 作固定正确对照，实际选择见各策略。"]
    for q, note in CASES.items():
        x = rows[q]
        choices = "；".join(f"{k} 第{v}页 {x['tiers'][k]}{'错' if x['errors'][k] else '对'}"
                           for k, v in x["picks"].items())
        lines += ["", f"### {q} · {x['structure']} / {x['conflict']} · 盲行 {x['blind_row']}",
                  "", x["question"], "", f"- A（错）：{x['bodies']['A']}",
                  f"- B（对）：{x['bodies']['B']}", f"- {choices}", "", note]
    lines += ["", "## L4 四次错选", "", "核验摘要是模型输出，不是外部核验。JSON 的 audit 保留 A/B 摘要供复查。", ""]
    for q, note in NOTES.items():
        x = rows[q]
        lines.append(f"- {q}（L1 {'错' if x['L1'] else '对'}）：{note}")
    lines += ["", "## 错题索引", "", "选择依次为 L0/L1/L2/L4。盲行从 1 起，页序从左到右对应第 1–4 页。",
              "", "|题号|盲行|领域|页序|选择|反转|结构|冲突|A → B 原文片段|",
              "|---|---:|---|---|---|---|---|---|---|"]
    for q, x in rows.items():
        lines.append(f"|{q}|{x['blind_row']}|{DOMAINS[x['domain']]}|{x['order']}|"
                     f"{'/'.join(x['tiers'].values())}|{'是' if x['reversal'] else '否'}|"
                     f"{x['structure']}|{x['conflict']}|{' → '.join(x['spans'])}|")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = analyze()
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else render(result))
