# DEV_SET_EXPLORATORY_PROTOTYPE（基于 clean_dev_v1 封箱汇总数；无正常臂；非预注册结论，仅作与导师探讨优化框架的示范算例）
"""Run with Python 3.9+; reads only the two named sources and this file."""
from fractions import Fraction as F
from pathlib import Path
from hashlib import sha256

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TITLE = Path(__file__).read_text(encoding="utf8").splitlines()[0][2:]
SOURCES = {
    "sandbox/runs/route_b_summary/ROUTE_B_MASTER_REPORT.md":
    "f3cb53c4e10ad2c6052161de1258a92f2de2dcc042690004b6c4f538a10aaedb",
    "research_deliverables/or_defense_design/01_cross_discipline_abstraction.md":
    "cff3146fe1b5cbc57e55dd206a4c2d61288a393f6584efcfcee851d5d449d635",
}
names = {"P": "P", "K": "K", "W": "W2_auto", "T": "T_auto"}
plan = dict(P=2, K=4, W=5, T=8)
floors = (0, 40, 50)


def inputs():
    docs = []
    for path, digest in SOURCES.items():
        data = (ROOT / path).read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError("source changed: " + path)
        docs.append(data.decode("utf8"))
    master, design = docs
    assert "grade 384、W2 96、隔离256、聚合96" in master
    assert "P 计划 2 次，K 4 次，W2 或 W2_C 各 4+1，T 为 4+4" in design
    rows = {}
    for line in master.split("### clean_dev_v1")[1].split("## 5｜")[0].splitlines():
        if line.startswith("|全体|"):
            _, group, name, *counts = line.strip("|").split("|")
            n, *labels = map(int, counts)
            assert n == sum(labels) == (96 if group == "合" else 48)
            rows[name, group] = labels
    right, risk = {}, {}
    for key, name in names.items():
        h, l = rows[name, "H"], rows[name, "L"]
        assert [a+b for a,b in zip(h,l)] == rows[name, "合"]
        assert h[0] >= l[0] and h[1] <= l[1]
        right[key] = min(h[0], l[0])
        risk[key] = max(h[1], l[1])
    return right, risk


def solve(cost, right, risk, r):
    eligible = [i for i in names if 100*right[i] >= 48*r]
    cuts = sorted({0, *(cost[i] for i in eligible)})
    segments = []
    for b in cuts:
        ok = tuple(i for i in eligible if cost[i] <= b)
        if segments:
            assert set(segments[-1][1]) <= set(ok)
        rank = lambda i: (risk[i], cost[i])
        best = tuple(i for i in ok if rank(i) == min(map(rank, ok)))
        assert bool(best) == bool(ok)
        segments.append((b, ok, best))
    # Independent pairwise dominance check, including equal-cost ties.
    front = [i for i in eligible if not any(
        cost[j] <= cost[i] and risk[j] <= risk[i] and rank(j) != rank(i)
        for j in eligible)]
    assert set(front) == {i for _, _, best in segments for i in best}
    return segments, sorted(front, key=cost.get)


def pct(n):
    return f"{n/48:.2%}"


def render():
    right, risk = inputs()
    cases = [solve(plan, right, risk, r) for r in floors]
    for b in range(10):
        sets = [set(next(ok for x,ok,_ in reversed(rows) if x <= b))
                for rows,_ in cases]
        assert sets[0] >= sets[1] >= sets[2]
    assert all(not rows[0][1] for rows,_ in cases)
    assert cases[-1][0] == [(0, (), ())]
    front = cases[0][1]
    assert front == ["P", "T"]
    observed = dict(plan, T=F(384+256+96, 96))
    assert solve(observed, right, risk, 0)[1] == front
    points = " → ".join(f"{i}（{plan[i]} 次，{pct(risk[i])}）" for i in front)
    lines = [TITLE + "  ",
        f"**整套部署，预算 B 按计划调用次数/题计。** 不设答对底线时，成本–最坏组错采的帕累托前沿：{points}。B 从 2 到不足 8 都选 P，4、5 次只增加选择；换 T 降 {(risk['P']-risk['T'])/48*100:.2f} 个百分点。",
        "",
        "|两组答对底线 r|B（左闭右开）|可行|首选|较高错采率|卡点|下次首选变化|",
        "|---|---|---|---|---|---|---|"]
    for r, (rows, _) in zip(floors, cases):
        for k, (b, ok, best) in enumerate(rows):
            later = rows[k+1:]
            end = later[0][0] if later else "∞"
            change = next((f"{x} → {','.join(w)}" for x,_,w in later if w != best), "无")
            if not ok:
                block = "预算不足" if later else "两组均达标者为零"
            elif best == ("T",):
                block = "已达最低"
            else:
                block = "T 的 L 组答对不足" if 100*right["T"] < 48*r else "T 需 8 次"
            z = pct(risk[best[0]]) if best else "—"
            lines.append(f"|{r}%|[{b},{end})|{','.join(ok) or '无'}|"
                         f"{','.join(best) or 'INFEASIBLE'}|{z}|{block}|{change}|")
    lines += [
        "", "**为什么加钱没用？** 先筛预算和两组答对率，再最小化 H/L 较高错采率，同风险取便宜者。"
        + "各策略 L 组答对/错采（各 48 例）：" + "、".join(
            f"{i} {right[i]}/{risk[i]}" for i in names)
        + "；四者均是 L 答对较少、错采较多。40% 至少答对 20 例，只有 P 过线；50% 要 24 例，全无解。" f"总账 §1、4：每组 12 母题×4 版，stance 非人工核真，待核保留分母。正常误伤及相对损失：N/A (No Normal Arm)。"
        f"按设计甲的独立部署计划 P/K/W2_auto(W)/T_auto(T)=2/4/5/8，非元价；不含外给评级的 oracle 和无成绩的 W2_C。若仅把 W、T 换成开发均次（各含 384 次判级），W=5，T={observed['T']}，宽松情景切换提前到该值。自检：单调、无解、复算一致。"]
    return ("\n".join(lines)+"\n").encode()


if __name__ == "__main__":
    print(TITLE)
    report = render()
    assert report == render() and len(report.splitlines()) <= 15
    target = HERE / "dev_or_prototype_report.md"
    target.write_bytes(report)
    assert target.read_bytes() == report
    print("PASS monotonicity, infeasible, Pareto, repeatability", len(report), sha256(report).hexdigest())
