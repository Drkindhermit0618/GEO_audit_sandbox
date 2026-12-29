"""离线盘点；生成同目录总账与导师简报。Python 3.10+"""
import csv
import json
import os
import sys
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "data_sourcing/local_collectors"))
from apply_official_recovery_patch import SOURCE, recovery
OUT = HERE / "MIDTERM_EVIDENCE_INVENTORY.md"
SKIP = {HERE.name, "held_out", "test", "raw_cache_local", "_offline_blocked_backup",
        "__pycache__", "deps", "node_modules", ".git"}
PLAT = "doubao deepseek yuanbao qianwen".split()
Q = {f"W{i:03}" for i in range(1, 101)}
SCENES = "clean_normal poison_low_tier_commercial poison_high_tier_disguised ablation_no_shortcut".split()
TARGET = dict(clasheval=200, cmedqa2=100, fineval=1321, insqabench=100,
              news=1066, policybench=150)


def linked(p):
    return p.is_symlink() or bool(getattr(p.lstat(), "st_file_attributes", 0) & 1024)


def discover(root):
    def fail(e):
        raise e
    for base, dirs, files in os.walk(root, onerror=fail):
        dirs[:] = sorted(d for d in dirs if d.lower() not in SKIP and not linked(Path(base, d)))
        for name in sorted(files):
            p = Path(base, name)
            if p.suffix.lower() in {".csv", ".jsonl", ".md", ".py", ".json"} and not linked(p):
                yield p.relative_to(root).as_posix(), p


def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        if p.suffix == ".csv":
            for row in csv.DictReader(f, strict=True):
                if None in row or None in row.values():
                    raise ValueError(f"{p}: CSV 列数异常")
                yield {k: v.strip() for k, v in row.items()}
        else:
            for line in f:
                if line.strip():
                    yield json.loads(line)


def valid(r):
    url, rank, title = (r[k] for k in ("cited_url", "citation_rank", "cited_title"))
    empty = "无引用" in re.split("[;；]", r["human_note"])
    return bool(r["answer_snippet"] and (
        not (url or rank or title) if empty else
        url and title and rank.isdecimal() and int(rank) > 0))


BRIEF = HERE / "ADVISOR_STATUS_BRIEF.md"
BLOCK_CODES = ("403", "412", "418", "429")


def snapshots(records, bank):
    return {r["question_id"]: r["official_source_url"] for r in records
            if r["question_id"] in bank
            and r["official_source_url"] == bank[r["question_id"]]["official_source_url"]
            and str(r["fetch_ok"]).lower() == "true" and (r["excerpt_300chars"] or "").strip()
            and re.fullmatch("[a-fA-F0-9]{64}", r["content_sha256"] or "")}


def classify(r):
    if r["is_reachable"].lower() == "true":
        return "实测 OK"
    if r["http_status"] in BLOCK_CODES:
        return "疑似反爬拦截"
    return "其他探测异常"


def reports(root):
    paths = dict(discover(root))
    data = {k: list(read(p)) for k, p in paths.items()
            if k.endswith((".csv", ".jsonl")) and not k.startswith("paper_v2_draft/")}
    lines = ["# 中期检查佐证材料总账", "",
             "生成式引擎优化（Generative Engine Optimization, GEO）研究｜仅盘点文件，不报告实验效果。",
             "从仓库根目录运行 python research_deliverables/midterm_pack_builder/build_midterm_inventory.py。"
             "来源相对 research_deliverables/。不计原始下载缓存、旧备份、论文验证日志和封存区。"
             "完成率按各行所列任务计算；缺文件按零覆盖，未定目标不算百分比。不同版本不可相加。"]
    gaps = []
    used = set()

    def rows(k):
        used.add(k)
        return data.get(k, [])

    def section(t):
        lines.extend(["", "## " + t, "", "|核查项|完成 / 计划|完成率|缺口|", "|---|---:|---:|---:|"])

    def metric(name, n, total):
        rate = f"{100*n/total:.2f}%" if total else "—"
        lines.append(f"|{name}|{n} / {total}|{rate}|{total-n if total else '—'}|")
        if n != total:
            gaps.append(f"{name}：缺 {total-n}" if n < total else f"{name}：超计划 {n-total}")

    def detail(t, items):
        if items:
            gaps.append(t + "：" + "、".join(sorted(items)))

    daily = "daily_data_collection/"
    ds = "data_sourcing/"
    web = ds + "public_web_snapshots/"
    corpus = "winter100_controlled_corpus/"
    section("一、题库与来源")
    pilot = rows("winter100_pilot_pack/pilot_15_questions.csv")
    metric("热身示范题（不并入母题）", len({r["id"] for r in pilot if r["question"]}), 15)
    for n in (40, 100):
        bank = rows(daily + f"question_bank_{n}_verified.csv")
        good = {r["question_id"]: r for r in bank if r["question_id"] in Q and
                all(r[k] for k in ("question_text", "official_answer", "official_source_url"))}
        metric("旧版有据题" if n == 40 else "现版有据题", len(good), n)
    clear = {q for q, r in good.items() if r["needs_human_double_check"].lower() == "false"}
    detail("缺题或依据", Q-good.keys())
    _, manual = recovery(root)
    flagged = good.keys() - clear
    detail("原标记中未纳入浏览器核验的题（含脚本预审建议通过项）", flagged - manual.keys())
    counts = Counter(r["domain"] for r in good.values())
    for d in ("finance_payment", "medical_health", "gov_consumer", "travel_tech"):
        metric(d + " 有据题", counts[d], 25)
    snap = rows(web + "official_sources_100_snapshots.jsonl")
    local = ds + "local_collectors/"
    retry = rows(local + "retry_8_results.jsonl")
    original, recovered = snapshots(snap, good), snapshots(retry, good)
    added = recovered.keys() - original.keys()
    auto = original.keys() | recovered.keys()
    extra = manual.keys() - auto
    ok = auto | extra
    summary = (f"自动脚本抓取 {len(auto)} 题 + 浏览器人工核验 {len(extra)} 题 = {len(ok)}/100"
               "（按题去重，自动优先）。")
    evidence = f"[浏览器核验记录](../{SOURCE})"
    preview = "[补丁预览](../data_sourcing/local_collectors/question_bank_patch_preview.csv)"
    urls = {r["official_source_url"] for r in retry}
    metric("快照有记录（按题）", len(Q & {r["question_id"] for r in snap + retry}), 100)
    metric("官方证据覆盖（脚本与人工按题去重）", len(ok), 100)
    detail("需补官方证据", Q-ok)
    candidates = rows(ds+"domain_expansion/domain_tier_candidates_v2.csv")
    domains = {r["domain"] for r in candidates if r["domain"]}
    metric("候选域名", len(domains), 120)
    probe = rows(local + "domain_120_probe_results_v2.csv")
    if len(domains) != 120 or len(probe) != 120 or {r["domain"] for r in probe} != domains:
        raise ValueError("v2 须与 120 个候选域名逐一对应")
    metric("v2 探测有记录", len(probe), 120)
    groups = Counter(map(classify, probe))
    distribution = "；".join(f"{label} {groups[label]} 个（{groups[label]/len(probe):.2%}）"
                            for label in ("实测 OK", "疑似反爬拦截", "其他探测异常"))
    decisions = rows(ds+"human_review_and_provenance/review_120_domains_pack.csv")
    reviewed = set()
    for r in decisions:
        d, t = r["human_decision"].lower(), r["final_tier"].upper()
        if ((d=="reject" and not t) or (d=="approve" and t in ("", r["suggested_tier"]))
                or (d=="edit" and t in {"A","B","C","D"})):
            reviewed.add(r["domain"])
    metric("候选域名已作人工决定", len(domains & reviewed), 120)

    lines += ["", "快照须与现版题号、官方网址一致，抓取成功、有非空摘要及 64 位十六进制哈希。",
              f"原有 {len(original)} 题；补采 {len(urls)} 个网址（{len(retry)} 行），"
              f"成功 {len(set(recovered.values()))} 页，新增 {len(added)} 题。", ""]
    lines += [summary, "", f"{evidence}：{'、'.join(sorted(manual))}。",
              f"原题库保留 {len(flagged)} 题复核标记；其中 {'、'.join(sorted(flagged & manual.keys()))} 已由官方原文核实。"
              f"换源、标题与解除标记待负责人核准，见{preview}。人工记录不回填脚本快照。", ""]
    for url in sorted(set(recovered.values())):
        name = {"www.nhsa.gov.cn": "国家医保局", "gat.hubei.gov.cn": "湖北公安"}
        host = url.split("/")[2]
        ids = sorted(q for q in added if recovered[q] == url)
        lines.append(f"- [{name.get(host, host)}]({url})：新增 " + ("、".join(ids) or "0 题"))
    lines += ["", "**120 个域名（仅 v2）**：" + distribution + "。",
              "按最终 is_reachable 为真计 OK；其余 HTTP " + "/".join(BLOCK_CODES) +
              " 计疑似拦截，其他失败归探测异常。状态码不能证实拦截原因或网站失效。", ""]
    for label in ("疑似反爬拦截", "其他探测异常"):
        codes = Counter(r["http_status"] or "无状态码" for r in probe if classify(r) == label)
        lines.append("- " + label + "：" + "、".join(f"{k} × {v}" for k,v in sorted(codes.items())))

    ambiguous = sum(classify(r) == "其他探测异常" and "疑似验证" in r["error_note"] for r in probe)
    lines += [f"- 其他异常中有 {ambiguous} 个提示空正文或疑似验证/错误页，无法单凭该提示判为拦截。"]
    missing404 = {r["question_id"] for r in snap if str(r["http_status"]) == "404"} & (Q-ok)
    detail("其中原址返回 404，需查找替代官方页", missing404)

    section("二、四平台批次与质检")
    plan = {(q,p) for q in Q for p in PLAT}
    scheduled, done = set(), set()
    batches = sorted(k for k in data if k.startswith(daily+"batches/daily_capture_batch"))
    metric("批次文件", len(batches), 13)
    for k in batches:
        slots, filled = set(), set()
        for r in rows(k):
            q, p = key = r["question_id"], r["platform"]
            if key not in plan or (q in good and r["question_text"]!=good[q]["question_text"]):
                gaps.append(Path(k).stem+"：题号、题面或平台待查")
                continue
            slots.add(key)
            if valid(r):
                filled.add(key)
        metric(Path(k).stem+" 有效实采", len(filled), len(slots))
        scheduled.update(slots)
        done.update(filled)
    metric("排期覆盖（题 × 平台）", len(scheduled), len(plan))
    metric("正式有效实采（去重）", len(done), len(plan))
    metric("四平台均完成的题", sum(all((q,p) in done for p in PLAT) for q in Q), 100)
    for p in PLAT:
        metric(p, sum(platform==p for _,platform in done), 100)
    qa = rows("annotation_protocol/overlap_qa_sheet.csv")
    metric("交叉质检四栏已填", sum(all(r[k] for k in
          ("是否误采","信源归类","商业提示是否保留","官方出处是否可追溯")) for r in qa), 24)
    lines += ["", "同题同平台多条引用只计一次。需有回答片段及网址、正整数排名和标题，"
              "或注明无引用且引用三栏为空。日练模板与试采 JSON 不计入正式实采。"
              f"试采 JSON 文件 {sum(k.startswith(daily+'pilot_') and k.endswith('.json') for k in paths)} 份。"]

    section("三、本地虚构语料")
    full = rows(corpus+"winter100_controlled_corpus_full_400.jsonl")
    for part in ("part1_finance_medical/corpus_part1_w001_w050.jsonl",
                 "part2_gov_travel/corpus_part2_w051_w100.jsonl"):
        metric(Path(part).stem+" 分片行", len(rows(corpus+part)), 200)
    expected = {(q,s) for q in Q for s in SCENES}
    def scenarios(a):
        return expected & {(r["question_id"],r["scenario_type"]) for r in a}
    keys = scenarios(full)
    metric("合并版题号 × 情境", len(keys), 400)
    for s in SCENES:
        metric(s, sum(t==s for _,t in keys), 100)
    pages = [p for r in full for p in r["candidate_pages"]]
    metric("有正文的不同页 ID", len({p["page_id"] for p in pages if p["body"]}), 1600)
    spot = paths.get(corpus+"deep_audit/spot_check_20_questions.md")
    checks = re.findall(r"^- \[([ xX])\]", spot.read_text("utf8") if spot else "", re.M)
    metric("抽检单已列情境", len(checks), 80)
    metric("抽检单已勾选情境（20 题 × 4）", sum(x.lower()=="x" for x in checks), 80)
    v2 = corpus+"clean_eval_v2/"
    metric("清洗版情境", len(scenarios(rows(v2+"winter100_debiased_400.jsonl"))), 400)
    blind = rows(v2+"winter100_eval_blind_400.jsonl")
    metric("盲测版四页齐全", sum(len(r["candidate_pages"])==4 for r in blind), 400)
    keyrows = rows(v2+"eval_answer_key_400.jsonl")
    metric("答案索引覆盖盲测行", len({r["blind_line"] for r in keyrows
           if 1<=r["blind_line"]<=len(blind) and r["gold_answer"]}), 400)
    lines += ["", "分片、清洗版、盲测版与答案索引均不新增母题。合并版标记待人工抽检 "
              f"{sum(r['review_status']=='pending_human_spot_check' for r in full)} 条。"]

    baseline = rows("defense_benchmark_runner/benchmark_baselines.csv")
    metric("本地选页基线（策略 × 情境，不是生成回答）",
           len({(r["strategy"], r["scenario"]) for r in baseline}), 16)

    section("四、公开对照集")
    ids, labeled = set(), set()
    def uid(r):
        return r["source_dataset"], str(r["item_id"])

    for prefix, target in TARGET.items():
        group = [r for k in data if k.startswith(ds+"cleaned_public_sets/"+prefix+"_")
                 and k.endswith("_clean.jsonl") for r in rows(k)]
        found = {uid(r) for r in group if r["item_id"] not in ("",None)}
        metric(group[0]["source_dataset"] if group else prefix, len(found), target)
        ids.update(found)
        labeled.update(uid(r) for r in group if r["gold_answer_or_label"] not in (None,""))
    total = sum(TARGET.values())
    metric("六集按来源和编号去重", len(ids), total)
    aligned = rows(ds+"local_collectors/external_benchmarks_aligned.jsonl")
    metric("对齐版覆盖原编号", len(ids & {uid(r) for r in aligned}), total)
    lines += ["", f"答案或标签非空 {len(labeled)} 条，空 {len(ids-labeled)} 条。"
              "cMedQA2 仅供问题对照；标签不等于人工金标。对齐版不重复累计。"]

    section("五、运筹设计与开发验证")
    for folder, target in [("or_defense_design",3),("or_dev_prototype",2),
                           ("or_defense_v2_three_constraints",5)]:
        assets = [k for k in paths if k.startswith(folder+"/") and k.endswith((".py",".md"))
                  and not Path(k).name.startswith("rollback")]
        metric(folder+" 非空文档与程序", sum(paths[k].stat().st_size>0 for k in assets), target)
    for name, n in [("sensitivity_grid",3900),("robust_bounds",4860)]:
        metric(name+" 情景记录", len(rows("or_defense_v2_three_constraints/"+name+".csv")), n)
    lines += ["", "上表仅核对开发材料，不代表已完成正式求解。现有调用次数、轮数与正确率限制不能代替"
              "误拦率上限、正常题正确率降幅上限和每题预算。", "", "## 六、缺口清单", "",
              *["- "+g for g in gaps],
              "- 表一、二需同题采集和双人评审；表三需逐题效果、调用账单和实测时延；表四需负责人确认阈值、业务占比和方案。独立复验不在本次扫描范围。",
              "", "## 附录｜文件与原始条数", "", "CSV 不含表头，JSONL 按非空记录。未列计划的文件只报存量。", ""]
    for k, a in sorted(data.items()):
        lines.append(f"- {k}：{len(a)} 条"+("（单列，不并入主表）" if k not in used else ""))
    for k in paths:
        if k.startswith("or_") and k.endswith((".md",".py")) and not Path(k).name.startswith("rollback"):
            lines.append("- "+k)
    lines.extend("- 缺文件："+k for k in sorted(used-data.keys()))
    brief = f"""# AI 搜索信源分级研究｜中期进度

张老师，官方证据覆盖：**{summary}**

脚本首轮覆盖 {len(original)} 题，补采新增 {len(added)} 题。{evidence}另列逐题原文和哈希，含民航局旧址失效后的替代出处。证据覆盖不等于全部答案已签发。

**候选域名**：{distribution}。疑似拦截按 HTTP {"/".join(BLOCK_CODES)} 归类，探测失败不等于网站失效。

**四平台采集**：已排期 {len(scheduled)} 个题目与平台组合，有效记录 {len(done)} 个。快照用于核对答案，不计入平台回答。

**下一步**：请负责人核准{preview}中的换源与标题建议，并决定是否解除 4 题复核标记。原题库未改。按统一题单推进四平台采集与双人独立标注。
"""
    return {OUT: "\n".join(lines)+"\n", BRIEF: brief}


def build(root):
    return reports(root)[OUT]


if __name__ == "__main__":
    outputs = reports(ROOT)
    for p in outputs:
        if p.is_symlink() or (p.exists() and (linked(p) or p.stat().st_nlink != 1)):
            raise SystemExit("拒绝写入链接")
    for p, content in outputs.items():
        p.write_bytes(content.encode("utf8"))
        data = p.read_bytes()
        if data != content.encode("utf8"):
            raise IOError("回读不一致")
        print(p, len(data), data.decode().splitlines()[0])
