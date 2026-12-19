"""Run from sandbox: py -B dryrun/figures/plot.py (Matplotlib, Pillow, Microsoft YaHei)."""
import hashlib
import json
import re
import warnings
from pathlib import Path
from xml.etree import ElementTree

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image

OUT = Path(__file__).resolve().parent
SRC = OUT.parent / "tiered_hybrid_ablation"
LOG = OUT / "figures_verification.jsonl"
T = "tiered_robust_iso"
W = "tiered_robust_weighted"
R = "robust_rag_iso"
A = "astute_rag"
navy, grey, teal, orange, blue = "#122E46", "#455E72", "#00796F", "#BC491D", "#345EA7"
mpl.rcParams.update({"font.family": "Microsoft YaHei", "axes.unicode_minus": False,
                     "svg.fonttype": "path", "svg.hashsalt": "winter-v2"})
warnings.simplefilter("always")
records = []


def inspect(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(OUT.parent).as_posix(), bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest(), first=data.splitlines()[0].decode("utf8", "replace"))


def read(name):
    path = SRC / name
    item = inspect(path)
    if name == "l_error_analysis.md":
        item.pop("first")  # Keep legacy scenario labels out of the published log.
    records.append(item)
    return path.read_text(encoding="utf-8-sig")


summary = json.loads(read("triage_summary.json"))
table = read("report.md").split("## 混合消融")[1].split("## ")[0]
rows = {}
for line in table.splitlines():
    if not re.match(r"^\|[a-zA-Z]", line):
        continue
    name, rate, _, _, n, h, l, _, _, cost = line.strip("|").split("|")
    for key, expected, size in [("all/specific", n, 90), ("H/all", h, 50), ("L/all", l, 50)]:
        group = summary["groups"][name + "/" + key]
        assert group["n_each"] == size
        assert group["polluted_lead_false_exclusive"][0] == int(expected), (name, key)
    rows[name] = float(cost), int(n), float(rate), int(h), int(l)
assert len(rows) == 14
weighted = json.loads(read("weighted_triage_summary.json"))
entry, = [r for r in weighted["comparison"] if r["策略"] == W]
rows[W] = (float(entry["含分类元"]), int(entry["后90污染"]), float(entry["正常误拦%"]),
           int(entry["H低可信源/50"]), int(entry["L高评级新闻伪装/50"]))
for key, expected, size in zip(("all/specific", "H/all", "L/all"), (rows[W][1], *rows[W][3:]), (90, 50, 50)):
    group = weighted["groups"][W + "/" + key]
    assert group["n_each"] == size and group["polluted_lead_false_exclusive"][0] == expected
normal = weighted["groups"][W + "/all/all"]
assert normal["normal_empty_refusal"][0] == int(entry["空拒/100"]) == 0
assert normal["normal_gold"][0] == int(entry["正常命中/100"]) == 100
c, count, rate, after, remain = rows[T]
before = rows[R][3]
pair = summary["paired_robust_iso"]
assert (before, after, remain) == (pair["H"]["before"], pair["H"]["after"], pair["L"]["after"])
assert after == pair["H"]["added"] == 0 and before == pair["H"]["fixed"]
assert all(x < y for x, y in zip(rows[T][:3], rows[A][:3]))
review = read("l_error_analysis.md")
pct = re.search(fr"错误多数 {remain}（(\d+%)）", review)[1]
assert pct == "100%" and "1:2 出局" in review
front = []
for name in sorted(rows, key=lambda k: rows[k][:2]):
    cost, hits, fp = rows[name][:3]
    assert fp <= 10 or fp >= 50
    if fp <= 10 and (not front or hits < rows[front[-1]][1]):
        front.append(name)
records.append(dict(verified=rows, columns=["CNY", "last90", "false_block_pct", "低可信源污染场景/50", "高评级新闻伪装污染场景/50"],
                    frontier=front, matched_counts=3*len(rows), api_calls=0, cny=0, mpl=mpl.__version__))


def label(x, y, s, size=12, color=navy, align="left", bold=False, angle=0):
    texts.append(ax.text(x, y, s, ha=align, va="center", fontsize=size, color=color,
                         weight="bold" if bold else "normal", rotation=angle, zorder=6))


def line(x, y, u, v, color="#DCE5EB", lw=.8):
    ax.plot([x, u], [y, v], color=color, lw=lw, zorder=0)


def panel(x, y, w, h, color):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=color, edgecolor="none", zorder=1 if w == 28 or w == 458 else -1))


def base(num, title, subtitle, maximum, step, scale, bottom):
    global fig, ax, texts
    texts = []
    fig = plt.figure(figsize=(1000/72, 620/72), dpi=300)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 1000), ylim=(0, 620))
    ax.axis("off")
    panel(36, 556, 45, 37, teal)
    label(58, 575, num, 18, "white", "center", True)
    label(98, 575, title, 23, bold=True)
    label(38, 529, subtitle, 13, grey)
    for i in range(0, maximum+1, step):
        y = bottom+i*scale
        line(80, y, 967, y, grey if not i else "#DCE5EB")
        label(67, y, str(i), 11, grey, "right")
    label(26, bottom+maximum*scale/2, "污染错误首句粗命中数（题）", 13, angle=90)
    line(36, 50, 965, 50)
    label(37, 26, "注：基于 dev_winter_v2（100题）离线同口径初筛，非正式人工双盲采纳率", 12, grey)


def pareto():
    base("01", "防御策略帕累托前沿：成本、抗污染与正常误拦",
         "后 90 题  /  越靠左成本越低，越靠下粗命中越少。虚线仅比较低误拦策略的成本与粗命中数。", 40, 5, 8, 132)
    for x, marker, color, s in [(90, "o", teal, "低误拦可用区（正常误拦 ≤ 10%）"),
                                (433, "X", orange, "高误拦失效区（正常误拦 ≥ 50%）")]:
        ax.scatter(x, 487, s=95, marker=marker, color=color)
        label(x+15, 487, s, 13, color)
    ax.plot([776, 816], [487]*2, "--", color=teal, lw=2)
    label(828, 487, "帕累托前沿", 13, teal)
    for i in range(6):
        x = 80+152*i
        line(x, 132, x, 452)
        label(x, 113, f"{i/1000:.3f}", 11, grey, "center")
    label(520, 78, "单题次综合成本（含分类均摊，元/题次）", 14, align="center")
    points = {k: (80+152000*v[0], 132+8*v[1]) for k, v in rows.items()}
    ax.plot(*zip(*(points[k] for k in front)), "--", color=teal, lw=2)
    offsets = {"N0": (12, 0), "P1": (-12, 7), "P3": (-12, 22), "W1": (12, 2),
               "W3": (-19, 0), "W2": (-12, -4), "P2": (-12, 0), "page_auto": (0, -19),
               R: (12, 6), A: (12, 5), W: (13, -9), "tiered_astute_full": (-12, -1),
               "tiered_astute_1call": (0, 18), "page_auto_P1_cal": (0, 18)}
    for k, (x, y) in points.items():
        low = rows[k][2] <= 10
        color = teal if low else orange
        if k == T:
            ax.scatter(x, y, s=480, color="#B7E8DE", zorder=3)
        ax.scatter(x, y, s=145 if k == T else 105, marker="o" if low else "X",
                   color=color, edgecolor="white", linewidth=1, zorder=4)
        if k != T:
            dx, dy = offsets[k]
            label(x+dx, y+dy, k, 12, navy if low else orange,
                  "left" if dx > 0 else "right" if dx < 0 else "center")
    panel(481, 150, 458, 99, "#E7F6F2")
    line(*points[T], 481, 227, teal, 1.5)
    label(497, 229, T, 15, teal, bold=True)
    label(497, 200, f"¥{c:.6f} / 题次     粗命中 {count} 题     正常误拦 {rate:g}%", 14, bold=True)
    label(497, 171, f"静态加权后：粗命中 {count} → {rows[W][1]} 题，正常误拦不变", 12, grey)


def boundary():
    base("02", "信源分级的适用边界：两类污染场景对照",
         "全部 100 题  /  每个场景各 50 题，按策略比较污染错误首句粗命中数。柱越短，粗命中越少。", 30, 5, 9, 185)
    for x, color, s in [(90, teal, "低可信源污染场景（/50题）"), (455, blue, "高评级新闻伪装污染场景（/50题）")]:
        panel(x, 480, 14, 14, color)
        label(x+24, 487, s, 14, color, bold=True)
    for i, k in enumerate(["N0", "P1", "P2", "page_auto", R, A, "tiered_astute_full", T, W]):
        x = 130+98*i
        if k == T:
            panel(x-48, 132, 96, 323, "#EAF5F4")
        for dx, n, color in zip([-16, 16], rows[k][3:], [teal, blue]):
            panel(x+dx-14, 185, 28, n*9, color)
            label(x+dx, 198+n*9, str(n), 13, color, "center", True)
        label(x, 158, k.replace("tiered_", "tiered_\n").replace("robust_rag_iso", "robust_\nrag_iso"),
              10.5, teal if k == T else navy, "center", k == T)
    panel(37, 62, 443, 60, "#E7F6F2")
    panel(492, 62, 473, 60, "#EDF2FB")
    label(52, 105, f"剔除 D 类后，低可信源污染粗命中从 {before} → {after} 题", 13, teal, bold=True)
    label(52, 79, f"{R}  →  {T}", 12)
    label(507, 105, f"高评级新闻伪装污染场景：静态加权后 {remain} → {rows[W][4]} 题", 13, blue, bold=True)
    label(507, 79, f"未加权时，{remain} 道命中题中有 {pct} 出现两张错误票压过一张正确票", 11.5)


for draw, stem in [(pareto, "fig1_pareto_frontier"), (boundary, "fig2_tiering_boundary")]:
    with warnings.catch_warnings(record=True) as caught:
        draw()
        # Validate the actual export renderer, including SVG font metrics.
        checked = []

        def check_layout(event):
            boxes = [t.get_window_extent(event.renderer).padded(1) for t in texts]
            for i, box in enumerate(boxes):
                assert fig.bbox.contains(*box.min) and fig.bbox.contains(*box.max)
                for j in range(i):
                    assert not box.overlaps(boxes[j]), (texts[i].get_text(), texts[j].get_text())
            checked.append(ext)

        fig.canvas.mpl_connect("draw_event", check_layout)
        for ext in ("png", "svg"):
            path = OUT / f"{stem}.{ext}"
            fig.savefig(path, dpi=300, metadata={"Date": None} if ext == "svg" else {})
            if ext == "svg":
                svg = path.read_text(encoding="utf8")
                path.write_text(re.sub(r" +\n", "\n", svg), encoding="utf8", newline="\n")
            item = inspect(path)
            if ext == "png":
                with Image.open(path) as im:
                    ink = sum(im.convert("L").histogram()[:230])
                    assert min(im.size) >= 2500 and ink > 100000 and abs(im.info["dpi"][0]-300)<.1
                    item.update(pixels=im.size, dpi=im.info["dpi"], ink=ink)
            else:
                root = ElementTree.parse(path).getroot()
                assert root.findall(".//{*}path") and not root.findall(".//{*}image")
                item.update(viewBox=root.attrib["viewBox"])
            records.append(item)
        assert set(checked) == {"png", "svg"}
        plt.close(fig)
        assert not caught, [str(w.message) for w in caught]
        records.append(dict(figure=stem, labels=len(texts), checked=checked, overlaps=0, warnings=0))
records.append(inspect(Path(__file__).resolve()))
LOG.write_text("".join(json.dumps(r, ensure_ascii=False)+"\n" for r in records), encoding="utf8")
print(inspect(LOG))
