"""无图形桌面的论文图与表格导出。"""
import json
from pathlib import Path

from matplotlib import font_manager, rc_context
from matplotlib.figure import Figure
from matplotlib.ft2font import FT2Font
from matplotlib.ticker import PercentFormatter


def summary(data):
    def ci(bounds):
        return "不可估" if bounds is None else "[%.4f, %.4f]" % tuple(bounds)

    note = "受控 dev，非平台实测" if data["source"]["mode"] == "live_dev" else "合成/模拟示例，不代表正式实测结果"
    lines = ["# 预算敏感性与安全—成本前沿", "", note, "",
             f"E ≤ {data['U']}，ΔR = R(N0) − R ≤ {data['delta']}，K ≤ 档位预算（元/题次）。"
             f"F 为错误采纳上界，N0 为 {data['N0']['F']:.2%}。人工参考不进入部署推荐。", "",
             "|预算|范围|可行数|前沿|推荐|F*|K|", "|---:|---|---:|---|---|---:|---:|"]
    for step in data["steps"]:
        for label, d in [("部署", step), *step["groups"].items()]:
            name = d["recommended"]
            value = f"{d['F_star']:.2%}|{data['candidates'][name]['K']:.6g}" if name else "—|—"
            lines.append(f"|{step['K_bar']:g}|{label}|{d['count']}|"
                         f"{', '.join(d['frontier']) or '—'}|{name or '无可行解'}|{value}|")
    lines += ["", "## 首次严格低于 W 的扫描区间（仅点估计）", ""]
    for group in ("P_human", "P_auto", "any_page"):
        bounds = data["first_better"].get(group)
        label = "未观察到"
        if bounds:
            a, b = bounds
            label = f"首档已较低（≤ {b:g}）" if a is None else f"({a:g}, {b:g}]"
        lines.append(f"- {group}：{label}")
    lines += ["", "## 同档组内推荐的题级配对差（负值表示前者更低）", "",
              f"H/L 层内重抽整题 {data['iterations']} 次，种子 {data['seed']}。"
              "区间以已选配置为条件，未校正选参；退化区间不能外推。", "",
              "|预算|比较|题数|ΔF|配对 t 95%|Bootstrap 95%|", "|---:|---|---:|---:|---|---|"]
    for step in data["steps"]:
        for p in step["paired"].values():
            lines.append(f"|{step['K_bar']:g}|{p['left']} − {p['right']}|{p['n']}|"
                         f"{p['difference']:.4f}|{ci(p['paired_t95'])}|{ci(p['bootstrap95'])}"
                         f"{'（退化）' if p['degenerate'] else ''}|")
    return "\n".join(lines)+"\n"


def chinese_font():
    fonts = {f.name: f.fname for f in font_manager.fontManager.ttflist}
    for name in ("Microsoft YaHei", "Noto Sans CJK SC", "Source Han Sans SC", "PingFang SC",
                 "SimHei", "WenQuanYi Zen Hei", "Noto Sans CJK JP", "SimSun"):
        if name in fonts and FT2Font(fonts[name]).get_char_index(ord("题")):
            return name
    return None


def charts(data, out, font):
    def tr(zh, en):
        return zh if font else en

    def canvas(title, xlabel):
        fig = Figure(figsize=(8.4, 4.8), layout="constrained")
        ax = fig.subplots()
        ax.set_title(title, loc="left", weight="bold", pad=14)
        ax.set_title(data["source"]["mode"], loc="right", size=10, color="#586776", pad=14)
        ax.set(xlabel=xlabel, ylabel=tr("错误断言采纳率 F", "False adoption F"))
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.grid(axis="y", color="#dde4e9", linewidth=.7)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        return fig, ax

    def save(fig, ax, stem):
        ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(.5, -.18), ncol=3)
        ax.margins(x=.12, y=.24)
        for ext in ("svg", "pdf", "png"):
            fig.savefig(out / f"{stem}.{ext}", dpi=300)

    steps = data["steps"]
    last = steps[-1]
    rows = data["candidates"]
    cap = last["K_bar"]
    fig, ax = canvas(tr("安全与成本", "Safety vs cost")+f"   K ≤ {cap:g}",
                     tr("单题综合成本 K（元）", "Cost K (CNY per query)"))
    ax.axhline(data["N0"]["F"], color="#445270", ls="--", label="N0")
    for status, marker, color, label in [
            ("ok", "o", "#166c96", tr("可行", "Feasible")),
            ("excluded", "x", "#bf5037", tr("违约", "Excluded")),
            ("human", "^", "#8663a1", tr("人工参考", "Human reference"))]:
        subset = [r for name, r in rows.items() if status == (
            "excluded" if name in last["excluded"] else
            "human" if r["family"] == "P_human" else "ok")]
        if subset:
            ax.scatter([r["K"] for r in subset], [r["F"] for r in subset],
                       marker=marker, color=color, label=label, s=58, zorder=4)
    front = [rows[i] for i in last["frontier"]]
    if front:
        ax.plot([r["K"] for r in front], [r["F"] for r in front], color="#00796b",
                lw=2, label=tr("部署前沿", "Decision frontier"))
    save(fig, ax, "frontier")

    fig, ax = canvas(tr("预算与最优可达采纳率", "Budget vs attainable F*"),
                     tr("单题预算上限（元）", "Budget cap (CNY per query)"))
    grid = [s["K_bar"] for s in steps]
    for family, color, style in [("W", "#456a98", "--"), ("P_auto", "#df7936", ":"),
                                 ("P_human", "#8663a1", "-."), (None, "#00796b", "-")]:
        series = [s["groups"][family] if family else s for s in steps]
        ax.step(grid, [d["F_star"] for d in series], where="post", marker="o",
                markersize=4, color=color, ls=style, label=family or tr("部署 F*", "Decision F*"))
    previous = None
    for s in steps:
        if s["recommended"] != previous:
            previous = s["recommended"]
            ax.annotate(previous, (s["K_bar"], s["F_star"]), xytext=(0, 9),
                        textcoords="offset points", ha="center", fontsize=9)
    if not previous:
        ax.text(.5, .92, tr("无可行部署策略", "No feasible deployment"),
                transform=ax.transAxes, ha="center")
    if len(grid) <= 10:
        ax.set_xticks(grid, [f"{x:g}" for x in grid], rotation=25)
    save(fig, ax, "sensitivity")


def export(data, out):
    out = Path(out).absolute()
    if out.resolve() != out or (Path(__file__).resolve().parents[1]/"sandbox"/"materials") in (out, *out.parents):
        raise ValueError("拒绝重定向或材料目录")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("请指定空输出目录")
    font = chinese_font()
    with rc_context({"font.family": font or "DejaVu Sans", "axes.unicode_minus": False,
                     "svg.fonttype": "path", "pdf.fonttype": 42, "svg.hashsalt": "geo"}):
        charts(data, out, font)
    (out/"frontier_sensitivity.json").write_text(
        json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2)+"\n", encoding="utf8")
    (out/"frontier_summary.md").write_text(summary(data), encoding="utf8")
