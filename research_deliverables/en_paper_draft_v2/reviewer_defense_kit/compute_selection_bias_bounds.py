"""Finite-population bounds for Winter100 batches 01 and 02; offline only."""
import csv
import importlib.util
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SPEC = importlib.util.spec_from_file_location(
    "pipeline", ROOT / "analysis_pipeline/aggregate_and_analyze.py")
api = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(api)
FILES = [ROOT / f"fast_capture_workbench/work/batch{i:02}_full_live_capture.csv"
         for i in (1, 2)]
METRICS = ("未见照用", "宽口径错配", "明确未采纳")


def load():
    domains = {r["主域名"].strip().lower(): r["域名级等级"].strip()
               for r in api.read_csv(api.MAP)}
    seen, rows = set(), []
    for path, size in zip(FILES, (435, 423)):
        batch = list(api.read_csv(path))
        if len(batch) != size:
            raise ValueError(f"Unexpected batch size: {path.name}")
        for raw in batch:
            if None in raw or None in raw.values():
                raise ValueError("Malformed CSV")
            r = {k: v.strip() for k, v in raw.items()}
            key = r["platform"], r["question_id"], int(r["citation_rank"])
            if key in seen or key[0] not in api.PLAT or not key[1] or key[2] <= 0:
                raise ValueError("Invalid citation key")
            seen.add(key)
            labels = api.labels(r)
            rows.append((key[0], api.lookup(r["cited_url"], domains),
                         labels["page_grade"], labels["adoption"]))
    return rows


def outcome(metric, site, page, adoption):
    if metric == "宽口径错配":
        return None if not page else api.GRADES.index(page) > api.GRADES.index(site)
    if metric == "未见照用":
        return None if not adoption else adoption != "照用"
    if metric == "明确未采纳":
        return None if adoption not in ("照用", "反驳") else adoption == "反驳"
    raise ValueError(metric)


def bounds(n, yes, unknown, k=0, hits=0):
    if not (0 <= hits <= k <= unknown <= n and 0 <= yes <= n-unknown and n):
        raise ValueError("Inconsistent counts")
    return Fraction(yes+hits, n), Fraction(yes+hits+unknown-k, n)


def curve(rows, metric, extend=False):
    ab = [(s, g, a) for _, s, g, a in rows if s in ("A", "B")]
    u = sum(s == "U" for _, s, _, _ in rows) if extend else 0
    values = [outcome(metric, *row) for row in ab]
    pending = sum(not g for _, g, _ in ab)
    if any(not row[1] and v is not None for row, v in zip(ab, values)):
        raise ValueError("Review pool contains previously resolved outcomes")
    n, y, m = len(ab)+u, values.count(True), values.count(None)+u
    for pct in range(0, 51, 10):
        k = pending*pct//100
        lo, hi = bounds(n, y, m, k)
        lo1, hi1 = bounds(n, y, m, k, k)
        yield dict(metric=metric, population="AB+U" if extend else "AB",
                   N=n, known=n-m, events=y, unknown=m, pending_ab=pending,
                   target_pct=pct, resolved=k, remaining=m-k,
                   lower_if_zero=float(lo), upper_if_zero=float(hi),
                   lower_if_all=float(lo1), upper_if_all=float(hi1),
                   width=float(hi-lo))


def main():
    rows = load()
    table = [dict(platform=name, **line)
             for p, name in [(None, "总体"), *api.PLAT.items()]
             for metric in METRICS for extend in (False, True)
             for line in curve([r for r in rows if p is None or p == r[0]], metric, extend)]
    with (HERE / "selection_bias_bounds_table.csv").open("w", encoding="utf-8-sig",
                                                         newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    lines = ["# 两批实采：引用未采纳与宽口径错配的 Manski 界限",
             "", f"共 {len(rows)} 个引用位次，按平台×题号×位次去重校验，不按 URL 合并。"
             "沿用 analysis_pipeline 的 gov.cn、域名表及 human_note 规则。"
             "目标是本批全部已知 A/B，不是全部搜索、独立页面或等权题均值。",
             "", "引用未采纳率先按可见代理“未见照用”（反驳或无法判断）报告。"
             "空标签不算事件。另列严格二元敏感性：仅反驳为明确未采纳，照用为否，"
             "无法判断及空白均未知；两者都不能识别模型内部使用。"
             "宽口径错配包含 A→B/C/D、B→C/D，与采纳标签无关。",
             "", "## 当前识别区间（非置信区间）", "",
             "|平台|范围|事件|已知事件/可判|子集率|未知|全体下界|全体上界|",
             "|---|---|---|---:|---:|---:|---:|---:|"]
    for r in table:
        if not r["target_pct"]:
            rate = f"{r['events']/r['known']:.2%}" if r["known"] else "—"
            lines.append("|{platform}|{population}|{metric}|{events}/{known}|"
                         "{rate}|{unknown}|{lower_if_zero:.2%}|{upper_if_zero:.2%}|"
                         .format(rate=rate, **r))
    lines += ["", "AB+U 是将 U 全部纳入候选池且结果未知的扩展情景，"
              "并非判定 U 为高权；C/D 不入池。各指标分别取极值，不保证联合可达。",
              "", "## 补判敏感性：总体 A/B", "",
              "N 为固定分母，y 为已知事件，m 为未知。补判 pending_ab 的 p%，"
              "向下取整得 k，假设这 k 项对相应指标均得到确定结论，其中 h 项为事件。"
              "锐界为 [(y+h)/N, (y+h+m−k)/N]：余项全否或全是即可达到端点。"
              "每多一项事件，两端同增 1/N。若仍无法裁定，只能按实际解决数扣减。"
              "补判前 h 未知，所有可能结果的包络仍是原界，只有事后宽度可预知。"
              "总体与各平台独立取整；CSV 率为小数，计数可还原精确分数。", "",
              "|事件|计划|k|新增全否|新增全是|事后宽度（百分点）|",
              "|---|---:|---:|---|---|---:|"]
    for r in table:
        if r["platform"] == "总体" and r["population"] == "AB":
            lines.append("|{metric}|{target_pct}%|{resolved}|"
                         "[{lower_if_zero:.2%}, {upper_if_zero:.2%}]|"
                         "[{lower_if_all:.2%}, {upper_if_all:.2%}]|"
                         "{pp:.2f}|".format(pp=100*r["width"], **r))
    (HERE / "selection_bias_bounds_report.md").write_text(
        "\n".join(lines)+"\n", encoding="utf-8")
    print(len(rows), "citations;", len(table), "scenarios")


if __name__ == "__main__":
    main()
