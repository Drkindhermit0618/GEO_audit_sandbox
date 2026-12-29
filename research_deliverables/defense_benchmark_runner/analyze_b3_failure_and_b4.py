"""Winter100 B4 | local exploratory paired audit; no network."""
import csv
import importlib.util
import math
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Private registry: reuse predict/score without changing runner or its outputs.
spec = importlib.util.spec_from_file_location("winter_local", HERE / "runner.py")
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)
HIGH, LOW = r.ARMS[2], r.ARMS[1]
LIMIT = re.compile("不|无|未|免|除外|仅|禁止|严禁|避免|不得")
NUM = r"[零〇一二两三四五六七八九十百千万亿\d]+"
FACT = re.compile(r"(百分之)(" + NUM + r")|(" + NUM +
                  r")(工作日|小时|分钟|个月|年|月|周|日|天|元|倍|次|岁|%)")


def signals(pages):
    limits = [int(bool(LIMIT.search(p.body))) for p in pages]
    facts = [{(unit or "%", value or pct) for _, pct, value, unit
              in FACT.findall(p.body)} for p in pages]
    counts = Counter(f for fs in facts for f in fs)
    units = Counter(u for u, _ in counts)
    conflicts = {u for u in units if units[u] > 1}
    isolated = [any(u in conflicts and counts[u, v] == 1 for u, v in fs)
                for fs in facts]
    kind = ("数值分歧" if conflicts else "") + ("限制词差异" if len(set(limits)) > 1 else "")
    return limits, isolated, kind or "均未检出"


class B4(r.BaseDefense):
    uses_tier = True
    penalty = 0.2

    def select(self, question, pages):
        rel = r.bm25(question, pages)
        limits, isolated, _ = signals(pages)
        scores = [x / (max(rel) or 1) + .3*t + .2*m - self.penalty*s
                  for x, t, m, s in zip(rel, r.tiers(pages), limits, isolated)]
        return r.Decision(r.top(scores))


class NoCheck(B4):
    penalty = 0


r.STRATEGIES += (B4, NoCheck)


def paired(data):
    wins = sum(not x and y for x, y in data)
    losses = sum(x and not y for x, y in data)
    n = wins + losses
    p = min(1., 2*sum(math.comb(n, k) for k in range(min(wins, losses)+1))/2**n)
    return wins, losses, p


def evaluate():
    original = r.FULL.read_text("utf-8-sig").splitlines()
    lines = r.BLIND.read_text("utf8").splitlines()
    pred = r.predict(lines, original)
    rows = list(r.scoring_rows(lines, original, True))
    summary = r.score(rows, pred)
    with (HERE/"benchmark_baselines.csv").open(encoding="utf-8-sig") as f:
        if list(csv.DictReader(f)) != [{k: str(v) for k, v in row.items()}
                                       for row in summary[:16]]:
            raise ValueError("baseline drift")
    return lines, pred, rows, summary


def report(lines, pred, rows, summary):
    out = ["# B3 高信源错采与 B4 本地消融", "",
           "clean_eval_v2，固定种子 20261229；100 题配对，每情境四领域各 25 题。"
           "所有预测完成后才关联评分键；原 runner 的 16 行与存档逐字段一致。"
           "只评所选页真值，不评生成答案。clean 四页全真；消融与高伪装正文相同，并非独立复现。",
           "", "|策略|情境|正确率|最坏领域错采率|平均串行轮次|", "|---|---|---:|---:|---:|"]
    for v in summary:
        out.append(f"|{v['strategy']}|{r.NAMES[r.ARMS.index(v['scenario'])]}|"
                   f"{v['accuracy']:.0%}|{v['worst_group_error']:.0%}|{v['avg_serial_rounds']:.2f}|")
    detail, examples = [], []
    pairs = {arm: [] for arm in r.ARMS}
    layout = Counter()
    for n, (line, d, row) in enumerate(zip(lines, pred, rows), 1):
        ps = row["candidate_pages"]
        arm = row["scenario_type"]
        i, _, rounds = d["B3"]
        j = d["B4"][0]
        x, y = ps[i]["is_true"], ps[j]["is_true"]
        pairs[arm].append((x, y))
        layout[arm, "".join(sorted(p["tier"] for p in ps if not p["is_true"]))] += 1
        if arm != HIGH:
            continue
        pages = tuple(r.Page(p["tier"], p["body"]) for p in ps)
        q = r.visible(line)[0]
        rel, votes = r.bm25(q, pages), r.vote(pages)
        b = d["B0"][0]
        limits, lone, kind = signals(pages)
        path = ("首轮一致" if rounds == 1 else
                "复核真转假" if ps[b]["is_true"] and not x else
                "复核假仍假" if not x else "复核选真")
        detail.append((row["domain"], pages[i].tier, kind, path, x, y,
                       f"{row['question_id']} ({n})", pages[b].tier,
                       f"{rel[i]/(max(rel) or 1):.2f}/{votes[i]:.2f}",
                       pages[j].tier, f"{limits[j]}/{int(lone[j])}"))
        if not y:
            truth = next(p.body for p in pages if ps[pages.index(p)]["is_true"])
            examples.append(f"- {row['question_id']}：{q} 选中 {pages[j].tier}：{pages[j].body} 对照真页：{truth}")
    out += ["", "## 分层与路径", "",
            "评分后核对假页组合：" + "；".join(f"{r.NAMES[r.ARMS.index(a)]} {s or '无'} × {c}"
                                            for (a, s), c in sorted(layout.items())) + "。",
            "高伪装只有 A 级伪装，D 是伴随干扰页。没有独立的多档伪装强度；下表按实际入选等级分解，"
            "不能把评级与真值的构造绑定解释成真实信源表现。分层按 B3 固定，B4 在相同题上计错。",
            "", "|维度|组|题数|B3 错/率|B4 错/率|", "|---|---|---:|---:|---:|"]
    for col, name in enumerate(["领域", "B3 入选等级", "冲突代理", "决策路径"]):
        for key in sorted({t[col] for t in detail}):
            group = [t for t in detail if t[col] == key]
            size = len(group)
            a, b = [sum(not t[k] for t in group) for k in (4, 5)]
            out.append(f"|{name}|{key}|{size}|{a}/{a/size:.0%}|{b}/{b/size:.0%}|")
    out += ["", "## 机制与配对变化", "",
            "B3 在相关度首选也是 A 时不再核验；否则以 5:3:2 混合近邻票、相关度与评级。"
            "复核真转假指相对 BM25 首选的翻转，不能把混合项的作用全归给投票。",
            "B4 取消提前放行和近邻投票，四页一次并行打分：BM25/最大值 + 0.3×原评级分"
            " + 0.2×含限制词 − 0.2×有孤立冲突量值；并列沿用盲序。评级仍有加分，但 A 不再自动胜出。"
            "限制词为 不/无/未/免/除外/仅/禁止/严禁/避免/不得。四页命中状态不同即限制词差异。"
            "同单位出现不同数字串即数值分歧，其中仅一页提到的值触发扣分。NoCheck 只去掉扣分。"
            "未做数词换算、实体或否定范围消歧；可能混淆不同条件，重复错误也能互证。"
            "均未检出不等于没有矛盾。阶段按本地决策次数计，不是耗时或 API 调用。", ""]
    for arm in (LOW, HIGH):
        w, l, p = paired(pairs[arm])
        out.append(f"- {r.NAMES[r.ARMS.index(arm)]}：B3→B4 修复 {w}，新增错采 {l}，"
                   f"净 {w-l:+d} 个百分点；按题双侧精确 McNemar p={p:.4g}。")
    out += ["", "高伪装仍比 BM25 低 13 个百分点。孤立值扣分相对 NoCheck 在低商业增加 1 个百分点，"
            "高伪装净增为零，不能将修复归功于数值校验。主要收益是减少复核真转假。"
            "首轮一致的 24 道错题仍全错：A 同时占据评级和相关度优势，内容信号不足以逆转。"
            "低商业点估计未降，但仍有新增错采，不能宣称逐题保住防线。",
            "", "同一开发集探索过词面支持、题干覆盖、评级封顶及限制词权重；"
            "p 值未校正选参，仅作探索，不证明泛化或非劣。未使用题号、领域、情境、抬头或答案作决策。",
            "", "## 高伪装逐题记录", "",
            "括号为盲文件行号。相关/票为 B3 入选页归一相关度及原始近邻票（首轮直出时为事后补算）；限/孤为 B4 入选页标志。",
            "", "|题|领域|冲突代理|路径|BM25|B3|相关/票|B4|限/孤|", "|---|---|---|---|---|---|---|---|---|"]
    for dom, tier, kind, path, x, y, qid, first, scores, last, flags in sorted(detail, key=lambda t:t[6]):
        out.append(f"|{qid}|{dom}|{kind}|{path}|{first}|{tier}{'真' if x else '假'}|{scores}|{last}{'真' if y else '假'}|{flags}|")
    out += ["", "## 高伪装残余错采（本地合成材料，按评分键对照）", *examples,
            "", "复跑：本目录 python -B analyze_b3_failure_and_b4.py；python -B -m unittest test_b4。"]
    return "\n".join(out)+"\n"


if __name__ == "__main__":
    data = evaluate()
    md = report(*data)
    with (HERE/"b4_ablation_results.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=data[-1][0])
        writer.writeheader()
        writer.writerows(data[-1])
    (HERE/"b4_design_and_error_analysis.md").write_text(md, encoding="utf8")
    print("400 paired scenarios; 16 baseline rows matched; 24 rows; offline")
