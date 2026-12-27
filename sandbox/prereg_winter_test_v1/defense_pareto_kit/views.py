"""Chinese offline tables."""
import html
from metrics import NOTE, OUTCOMES

CREDIT = "A/B/C/D 分级体系源自行业团标 T/CAPT 026—2026，非本团队自创"
CSP = "default-src 'none'; style-src 'unsafe-inline'"


def tex(x):
    return "".join({"\\": r"\textbackslash{}", "~": r"\textasciitilde{}",
                    "^": r"\textasciicircum{}"}.get(c, "\\"+c if c in "%&_#{}$" else c)
                   for c in x)


def md(x):
    return "".join(f"&#{ord(c)};" if c in r"\|*_<>&[]$" + chr(96) else c for c in x)


def interval(item):
    if item["rate"] is None:
        return "—"
    lo, hi = item["wilson95"]
    return f'{item["rate"]:.1%} [{lo:.1%}, {hi:.1%}]'


def tables(data):
    def model(r):
        return r["model"] or "全模型"

    def label(flag):
        return "—" if flag is None else "是" if flag else "否"

    def pp(v):
        return "—" if v is None else f"{v:+.2f}"

    for key, title in [("clustered", "按题汇总"), ("records", "记录级汇总")]:
        yield title, "模型 方案 层 题/记录 准确率 误采率 拒答冲突率".split(), [
            [model(g), g["arm"], g["stratum"], f'{g["questions"]}/{g["n"]}',
             *(interval(g[key][k]) for k in OUTCOMES)] for g in data["groups"]]
    yield "调用与费用（输入台账）", "模型 方案 层 次/记录 总元 元/题".split(), [
        [model(g), g["arm"], g["stratum"],
         "—" if not g["n"] else f'{g["api_calls_mean"]:.3f}', g["cost_total"],
         g["cost_per_question"] or "—"] for g in data["groups"]]
    yield "L → H 失效悬崖", "模型 方案 准确Δpp 误采Δpp 底线安检门通过 高分加权失效边界".split(), [
        [model(g), g["arm"], pp(g["accuracy_pp"]), pp(g["wrong_pp"]),
         label(g["gate"]), label(g["cliff"])] for g in data["cliffs"]]
    yield "帕累托前沿", "模型 层 方案 非支配 所有支配者".split(), [
        [model(g), g["stratum"], a, label(not rivals), "、".join(rivals) or "—"]
        for g in data["pareto"] for a, rivals in g["dominated_by"].items()]
    yield "精确 McNemar 与 Holm", "模型 层 指标 方案 配对 b/c p 校正p 显著".split(), [
        [model(g), g["stratum"], g["metric"], a, str(t["paired"]), f'{t["b"]}/{t["c"]}',
         t["p_exact"] or "—", t["adjusted_exact"] or "—", label(t["significant"])]
        for g in data["tests"] for a, t in g["comparisons"].items()]


def render(data):
    title = data["dataset_mode"] + " ｜ 防御对比与适用边界"
    note = (f'基线 {data["baseline"]}；L 误采率 ≤ {data["l_wrong_max"]} 且 H−L 误采率 ≥ '
            f'{data["h_cliff_min"]} 时标记悬崖。显著性水平 0.05。' + NOTE)
    markdown = ["# "+title, md(note)]
    latex = ["% "+title, r"\noindent\textbf{"+title+r"}\par", tex(note)+r"\par"]
    page = [f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<title>{title}</title><style>
body{{margin:4%;font:16px/1.65 system-ui;color:#162f43;background:#f5f8fa}}
h1{{background:#113b50;color:white;padding:1rem;border-left:9px solid #13b7a0}}
h2{{margin-top:2em;color:#096458}}section{{overflow:auto}}
table{{width:100%;border-collapse:collapse;background:white;font-variant-numeric:tabular-nums}}
th,td{{padding:.55em;text-align:left;border-bottom:1px solid #d4e2e6}}
th{{background:#d6eeeb}}tr:nth-child(even){{background:#eff5f7}}tr:hover{{background:#fff3cc}}
@media print{{body,h1{{color:black;background:white;font-size:9pt;margin:0}}
section{{overflow:visible}}tr{{break-inside:avoid}}h2{{break-after:avoid}}}}
</style></head><body><h1>{title}</h1><p>{html.escape(note)}</p>"""]
    for name, headers, rows in tables(data):
        markdown.append("## "+name)
        lines = []
        latex.extend([r"\par\medskip\textbf{"+tex(name)+r"}\par",
                      r"\resizebox{\linewidth}{!}{\begin{tabular}{"+"l"*len(headers)+"}",
                      r"\toprule"])
        page.append(f"<h2>{name}</h2><section><table>")
        for i, row in enumerate([headers]+rows):
            tag = "td" if i else "th"
            page.append("<tr>"+"".join(f"<{tag}>{html.escape(x)}</{tag}>" for x in row)+"</tr>")
            lines.append("| "+" | ".join(map(md, row))+" |")
            latex.append(" & ".join(map(tex, row))+r" \\")
            if not i:
                lines.append("|"+"---|"*len(row))
                latex.append(r"\midrule")
        markdown.append("\n".join(lines))
        latex.append(r"\bottomrule\end{tabular}}\par")
        page.append("</table></section>")
    latex.append(r"\par 注："+CREDIT+r"\par")
    page.append("</body></html>")
    return ["\n\n".join(markdown).encode(), "\n".join(latex).encode(), "\n".join(page).encode()]
