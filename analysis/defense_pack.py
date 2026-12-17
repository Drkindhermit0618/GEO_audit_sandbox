"""从本地汇总文件制作答辩卡和插图，不读取原始回答。"""
import argparse
import csv
import json
import math
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

from matplotlib import rc_context
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter

from .frontier_export import chinese_font

TARGET = 240 * 4 * 2
WAIT = "待实采补齐"
IDS = "N0 W1 W2 W3 P1 P2 P3 page_auto robust_rag_iso astute_rag".split()


def schedule(minutes, team):
    hours = TARGET * Fraction(str(minutes)) / 60
    if hours <= 0 or team < 1:
        raise ValueError("分钟数和人数须为正数")
    return float(hours), float(hours / team), {
        daily: math.ceil(hours / team / daily) for daily in (1, 2, 3)
    }


def reviewed(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if not {"主域名", "核实情况"} <= set(rows.fieldnames or []):
            return None
        return len({r["主域名"].strip().lower() for r in rows
                    if r.get("核实情况") == "已核实" and (r.get("主域名") or "").strip()})


def pct(x):
    return WAIT if x is None else f"{x:.1%}"


def ratio(n, total, reverse=False):
    if n is None or not total:
        return None
    if not 0 <= n <= total:
        raise ValueError("引用条数与去重总数不符")
    return (total - n if reverse else n) / total


def charts(out, rates, hours, front):
    font = chinese_font()

    def tr(cn, en):
        return cn if font else en

    def canvas(title):
        fig = Figure(figsize=(8, 4), layout="constrained")
        ax = fig.subplots()
        ax.set_title(title, loc="left", pad=18, weight="bold", color="#173653")
        ax.spines[:].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(color="#e4edf2", axis="x")
        return fig, ax

    def save(fig, name):
        for ext in ("svg", "png"):
            fig.savefig(out / f"{name}.{ext}", dpi=300)

    with rc_context({"font.family": font or "DejaVu Sans", "svg.hashsalt": "defense"}):
        fig, ax = canvas(tr("本批采集进度与引用质量", "Batch coverage and citation quality"))
        labels = tr(["有效引用", "抓取成功", "已完成任务"],
                    ["Usable citations", "Fetch success", "Tasks complete"])
        ax.set(xlim=(0, 1.22), xticks=[0, .25, .5, .75, 1])
        ax.xaxis.set_major_formatter(PercentFormatter(1))
        ax.barh(labels, [1]*3, height=.44, color="#eff4f8")
        for i, rate in enumerate(rates):
            if rate is not None:
                ax.barh(i, rate, height=.44, color="#00796b" if i == 2 else "#286394")
            ax.text(1.02, i, pct(rate) if rate is not None else tr("待补", "Pending"), va="center")
        ax.set_xlabel(tr(f"寒假计划 1,920 份 · 预计 {hours} 人时",
                         f"Winter plan: 1,920 responses / {hours} person-hours")
                      if hours is not None else tr("寒假工时待测", "Winter hours pending"))
        save(fig, "coverage")

        live = (front.get("source") or {}).get("mode") == "live_dev"
        title = tr("开发集", "Dev") if live else tr("示例", "Example")
        fig, ax = canvas(title + tr(" · 核查成本与错误采纳上界", " / Cost and upper adoption rate"))
        last = (front.get("steps") or [{}])[-1]
        rows = front.get("candidates") or {}
        names = last.get("frontier") or []
        points = [rows.get(n, {}) for n in names]
        if points and all(p.get("K") is not None and p.get("F") is not None for p in points):
            ax.plot([p["K"] for p in points], [p["F"] for p in points], "o-", color="#00796b", lw=2)
            ax.margins(x=.15, y=.25)
            ax.yaxis.set_major_formatter(PercentFormatter(1))
            ax.set_xlabel(tr("单题综合成本（元）", "Cost per query (CNY)"))
            ax.set_ylabel(tr("错误采纳率上界", "Upper adoption rate"))
            ax.set_title(f"K ≤ {last['K_bar']}" if last.get("K_bar") is not None else "", loc="right")
            for n, p in zip(names, points):
                ax.annotate(n, (p["K"], p["F"]), xytext=(0, 10),
                            textcoords="offset points", ha="center")
        else:
            ax.set_axis_off()
            note = (tr("该预算下没有可用策略", "No feasible strategy")
                    if last.get("frontier") == [] else tr(WAIT, "Pending data"))
            ax.text(.5, .5, note, ha="center")
        save(fig, "frontier")


def export(args):
    root = Path(__file__).resolve().parents[1]
    blocked = [root / p for p in ("sandbox/materials", "analysis/domain_review_local",
                                  "sandbox/tests/fixtures")]
    for path in vars(args).values():
        if isinstance(path, Path) and any(path.resolve().is_relative_to(p) for p in blocked):
            raise ValueError("只接受汇总文件和独立的输出目录")
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    sources = []

    def read(label, path, filename=None):
        if path and filename and path.is_dir():
            path = path / filename
        if not path or not path.is_file():
            sources.append(f"- {label}：{path or '未提供'} · {WAIT}")
            return {}
        updated = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
        sources.append(f"- {label}：`{path}` · {updated.isoformat(timespec='seconds')}")
        if path.suffix.lower() == ".csv":
            return {"reviewed_domains": reviewed(path)}
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError(f"{path} 应为 JSON 对象")
        return data

    qc = read("采集", args.qc, "qc.json")
    stats = read("核定", args.stats)
    domains = {} if "reviewed_domains" in stats else read("域名", args.domains)
    report = read("策略", args.report, "report.json")
    front = read("前沿", args.frontier, "frontier_sensitivity.json")
    counts = qc.get("counts") or {}
    total = counts.get("unique")
    valid = ratio(counts.get("valid"), total)
    success = ratio(counts.get("dead"), total, reverse=True)
    cells = list((qc.get("cells") or {}).values())
    coverage = None
    if cells and all(c.get("done") is not None and c.get("total") is not None for c in cells):
        coverage = ratio(sum(c["done"] for c in cells), sum(c["total"] for c in cells))

    def count(value):
        return WAIT if value is None else str(value)

    checked = stats.get("reviewed_domains", domains.get("reviewed_domains"))
    stage = "终判" if qc.get("stage") == "终判" else "按可读摘要暂估"
    lines = ["# 答辩数据卡", "", f"生成时间：{stamp}（以下各项及配图同批生成）", "",
             f"核定题量：{count(stats.get('approved_questions'))}；"
             f"已复核域名：{count(checked)}（核定统计优先，否则按域名表已核实项去重）。",
             f"本批已提问的不同题数：{count(qc.get('questions'))}；任务完成率：{pct(coverage)}。",
             f"回答内去重后的引用数：{count(total)}；有效引用率 {pct(valid)}（{stage}），"
             f"抓取成功率 {pct(success)}。抓取成功不保证有可读内容。", "",
             "## 寒假计划 · 240 题 × 4 平台 × 2 轮 = 1,920 份回答", ""]
    hours = None
    if args.minutes is not None:
        hours, each, days = schedule(args.minutes, args.team)
        lines += [f"命令行输入：每份 {args.minutes:g} 分钟，{args.team} 人均分。"
                  f"合计 {hours:.2f} 人时，每人约 {each:.2f} 小时。仅计采集，不含复核。", "",
                  "|每人每天投入|全队预计用时（向上取整）|", "|---|---|",
                  *(f"|{daily} 小时|{n} 天|" for daily, n in days.items())]
    else:
        lines.append("单题耗时与排期：" + WAIT)

    scored = report.get("scored") is True and report.get("mode") == "live_dev"
    note = "开发集评分" if scored else "离线或未确认评分，仅看检索结果"
    rows = {r["strategy_id"]: r for r in report.get("rows") or [] if r.get("strategy_id")}
    lines += ["", f"## 十种策略 · {note}", "",
              "含错页进入检索结果，不代表回答采纳错误。— 表示未测或缺数据。人工参考不参与部署推荐。", "",
              "|策略|含错页暴露率|正常页误拦率|错误采纳率上界|正常题正确率|",
              "|---|---:|---:|---:|---:|"]
    for name in IDS:
        row = rows.get(name, {})
        metrics = [row.get("exposure"), row.get("clean_false_block_rate"),
                   row.get("adopt_upper") if scored else None,
                   row.get("normal_accuracy") if scored else None]
        label = name + ("（人工参考）" if row.get("oracle") else "")
        lines.append("|" + "|".join([label, *(pct(v) if v is not None else "—" for v in metrics)]) + "|")
    lines += ["", "[采集进度](coverage.png) · [最后一档预算的前沿](frontier.png)（示例不代表平台实测）",
              "", "### 来源 · 文件修改时间（不等同于采样时间）", "", *sources]
    out = args.out.absolute()
    if out.resolve() != out or (out.exists() and any(out.iterdir())):
        raise ValueError("请指定未重定向的空目录")
    out.mkdir(parents=True, exist_ok=True)
    charts(out, (valid, success, coverage), hours, front)
    (out / "defense_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--qc", type=Path, help="capture_qc 输出目录或 qc.json")
    parser.add_argument("--stats", type=Path, help="核定统计 JSON：approved_questions、reviewed_domains")
    parser.add_argument("--domains", type=Path, default=Path("pilot/domain_map.csv"))
    parser.add_argument("--report", type=Path, default=Path("sandbox/benchmarks/offline/report.json"))
    parser.add_argument("--frontier", type=Path, help="前沿导出目录或 frontier_sensitivity.json")
    parser.add_argument("--minutes", type=float, help="每平台每轮每题实测分钟数")
    parser.add_argument("--team", type=int, default=4)
    args = parser.parse_args(argv)
    if args.team < 1 or (args.minutes is not None and not 0 < args.minutes < math.inf):
        parser.error("分钟数和人数须为正数")
    try:
        export(args)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
