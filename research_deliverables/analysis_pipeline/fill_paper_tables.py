"""Render the four v3 tables and supplemental statistics without editing the template."""
import csv
import io

if __package__:
    from .aggregate_and_analyze import HERE, PLAT, run
else:
    from aggregate_and_analyze import HERE, PLAT, run

TEMPLATE = HERE.parent / "midterm_and_paper_rewrite_v3/empty_tables_to_fill.md"
NA = "[待 2027 年 1–3 月实采填入]"


def pct(x):
    return NA if x is None else f"{100*x:.2f}"


def interval(v):
    return f"{pct(v[0])}（{pct(v[1])}–{pct(v[2])}）" if v else NA


def cells(i, s):
    if not s["questions"]:
        return [NA]*6
    if i == 1:
        b = s["bounds"]
        n = s["eligible"]
        return [
            f"{n} / {s['questions']-n}" if not s["pending_ab"] else NA,
            f"{s['citations']} / {s['ab']}", pct(s["shares"]["U"]),
            interval(s["mismatch"]), pct(s["pooled"]),
            "–".join(f"{pct(x)}（n={k}）" for x, k in b) if b else NA]
    if s["pending_ab"]:
        return [NA]*6
    return [s["mismatch_questions"], s["promotion_questions"],
            *(s["adoption"] or [NA]*3), interval(s["adoption_rate"])]


def csv_text(rows):
    stream = io.StringIO(newline="")
    csv.writer(stream, lineterminator="\n").writerows(rows)
    return stream.getvalue()


def render(result, template):
    names = {label: result["platforms"][p] for p, label in PLAT.items()}
    lines, files, tables = [], {}, {}
    for line in template.splitlines():
        if line.startswith("## 表 "):
            i = int(line.split()[2])
            tables[i] = []
        if line.startswith("|") and not line.startswith("|---"):
            row = line.strip("|").split("|")
            if tables[i]:
                values = cells(i, names[row[0]]) if i <= 2 else [NA]*(len(row)-1)
                row = [row[0], *(str(v) if v is not None else NA for v in values)]
                if len(row) != len(tables[i][0]):
                    raise ValueError("模板列数变化")
                line = "|" + "|".join(row) + "|"
            tables[i].append(row)
        lines.append(line)
    if [len(t) for t in tables.values()] != [5, 5, 6, 4]:
        raise ValueError("模板行数变化")
    for i, rows in tables.items():
        files[f"table_{i}.csv"] = csv_text(rows)
    summary = [["平台", "已采题", "引用", *[g+"占比%" for g in "ABCDU"],
                "商业已判条", "商业占比%", "错采题", "错采已判题", "高风险错采率%",
                "Wilson下限%", "Wilson上限%", "保留有效题", "保留排除题", "商业提示保留率%",
                "追溯已判题", "官方出处可追溯率%", "AB待判条", "U待判条", "广告提示已填条", "有提示占比%"]]
    matrix = [["平台", "网站等级", "页面A", "页面B", "页面C", "页面D", "页面待判"]]
    for name, s in names.items():
        summary.append([name, s["questions"], s["citations"], *map(pct, s["shares"].values()),
                        s["commercial_n"], pct(s["commercial_share"]),
                        s["wrong_count"] if s["wrong_n"] else NA, s["wrong_n"], pct(s["wrong_rate"]),
                        *map(pct, s["wilson95"] or [None, None]), s["retention_n"],
                        s["retention_excluded"], pct(s["retention_rate"]), s["trace_n"],
                        pct(s["trace_rate"]), s["pending_ab"], s["pending_u"],
                        s["hint_n"], pct(s["hint_share"])])
        for g, counts in s["matrix"].items():
            matrix.append([name, g, *(counts.values() if s["citations"] else [NA]*5)])
    pairs = [["平台对", "共同已判题", "仅左错采", "仅右错采", "精确双侧p"]]
    for key, v in result["mcnemar"].items():
        pairs.append([key, v["n"], *([v["left_only"], v["right_only"], v["p"]] if v["n"]
                                    else [NA]*3)])
    for key, title, rows in [("summary", "平台与治理指标", summary),
                             ("matrix", "网站 × 页面（条）", matrix),
                             ("mcnemar", "高风险错采 McNemar", pairs)]:
        files[key+".csv"] = csv_text(rows)
        lines.extend(["", "### " + title, ""])
        for j, row in enumerate(rows):
            lines.append("|"+"|".join(map(str, row))+"|")
            if not j:
                lines.append("|"+"---|"*len(row))
    files["paper_tables.md"] = "\n".join(lines)+"\n"
    return files


if __name__ == "__main__":
    for name, content in render(run(), TEMPLATE.read_text(encoding="utf-8-sig")).items():
        (HERE / name).write_bytes(content.encode("utf-8-sig" if name.endswith(".csv") else "utf-8"))
        print(name)
