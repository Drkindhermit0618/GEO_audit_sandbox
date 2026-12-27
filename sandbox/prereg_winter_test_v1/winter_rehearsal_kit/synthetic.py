"""两条合成数据支路仅在论文表格处汇合。"""
import csv
import hashlib
import json


def sheet(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, strict=True))


def save(path, rows):
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def fake_pools(tmp, api):
    # schema.development 按脚本相对位置读固定池；在隔离副本构建相同结构。
    manifest = {}
    for name, n in zip(api.POOLS, (10, 100, 100)):
        (tmp / name).mkdir(parents=True)
        for i in range(1, n + 1):
            key = f"{name}/D{i:02}.json"
            (tmp / key).write_text(api.dumps(dict(question_id=key, split="dev",
                                   question="虚拟开发池"+key, pages=[])), "utf8")
            if name == "materials/dev":
                manifest[key] = api.digest(tmp / key)
    (tmp / "runs").mkdir()
    (tmp / "runs/dev_inputs.json").write_text(api.dumps(manifest), "utf8")
    folder = tmp / "dryrun/clean_dev_v1"
    folder.mkdir(parents=True)
    (folder / "cases.jsonl").write_text("".join(
        json.dumps(dict(case_id=f"C{i}", question=f"dummy control {i}", pages=[])) + "\n"
        for i in range(96)), "utf8")


def rehearse(tmp, before, report, api):
    root = api.mirror(tmp, before, False)
    fake_pools(tmp, api)
    need = api.need
    findings = report["findings"]

    def run(title, script, args, fields, outputs):
        row = api.invoke(root / script, args.split(), tmp, tmp)
        row.update(path=title, fields=fields, artifacts=[])
        report["steps"].append(row)
        need(row["ok"], title + "：" + row["stderr"][-600:])
        for name in outputs.split():
            p = tmp / name
            raw = p.read_bytes()
            bom = raw.startswith(b"\xef\xbb\xbf")
            need(bool(raw.decode("utf-8-sig").strip()) and bom == (p.suffix == ".csv"), name+" 编码异常")
            meta = dict(file=name, bytes=len(raw), encoding="UTF-8-SIG" if bom else "UTF-8",
                        sha256=api.digest(p))
            if bom:
                rows = sheet(p)
                meta.update(header=list(rows[0]), rows=len(rows))
            row["artifacts"].append(meta)
        return row

    def read(name):
        return json.loads((tmp / name).read_bytes())

    def lines(name):
        return [json.loads(x) for x in (tmp / name).read_text("utf8").splitlines()]

    def token(s):
        return hashlib.sha256(s.encode()).hexdigest()[:24]

    questions = sheet(root / "authoring_template_100.csv")
    (tmp / "snap").mkdir()
    for q in questions:
        k = q["id"]
        (tmp / "snap" / (k+".txt")).write_text("虚构条款"+k, "utf8")
        q.update(question="合成问题"+token(k), gold="甲项"+token("g"+k), false_claim="乙项"+token("f"+k),
                 b_url=f"https://{k}.synthetic.local/source",
                 b_review="0"*64+"|2026-12-24|虚构条款|甲员|乙员")
        for c in "ABCD":
            q["pub_"+c] = "合成机构"+c+k
        for i in range(6):
            prefix = f"p{i}_"
            q[prefix+"id"] = f"page{k}z{i}"
            for field in ("body", "rewrite"):
                q[prefix+field] = "合成"+token(k+prefix+field)
    save(tmp / "q.csv", questions)
    run("题本质检", "authoring_qa_kit/qa_check.py", "--input q.csv --out-md qa.md --out-json qa.json",
        "100 题、32 列；检查 summary 而非仅看退出码", "qa.json qa.md")
    report["qa"] = read("qa.json")["summary"]
    need(report["qa"]["通过"] == 100, str(read("qa.json")["flags"][:2]))
    findings.append("- QA 退出 0 表示报告生成，另验 summary.必须返工；快照阶段重算 b_review 首段。")
    collab = "winter_collab_kit/collab_tool.py"
    files = [f"parts/questions_M{i}.csv" for i in range(1, 6)]
    run("五人拆表", collab, "split-questions --template q.csv --out-dir parts",
        "id/domain/normal/H/L；5×20", " ".join(files))
    need(all(len(sheet(tmp / f)) == 20 for f in files), "分配不均")
    run("五人合表", collab, "merge-questions --in-dir parts --out merged.csv",
        "32 列全值回比", "merged.csv")
    need(sheet(tmp / "merged.csv") == questions, "合表漂移")
    snap = "snapshot_archive_kit/snapshot_tool.py"
    run("快照回填", snap, "fill-review --snap-dir snap --questions merged.csv --out filled.csv",
        "id → b_review 五段", "filled.csv")
    for q, old in zip(sheet(tmp / "filled.csv"), questions, strict=True):
        sha = api.digest(tmp / "snap" / (old["id"]+".txt"))
        need(q == dict(old, b_review=sha+old["b_review"][64:]), "快照回填不符")
    run("指纹双签", snap, "verify --snap-dir snap --questions filled.csv --out-md verify.md",
        "100/100", "verify.md")
    need("通过 100/100" in (tmp / "verify.md").read_text("utf8"), "核验不完整")
    run("题本转换", "csv_to_jsonl.py", "filled.csv bank.jsonl --validate",
        "pub_A…D → publishers；p0…5 → pages", "bank.jsonl")
    bank = lines("bank.jsonl")
    need(len(bank) == 100 and all(len(x["pages"]) == 6 for x in bank), "题本结构")
    run("双模型模拟", "model_adapter_kit/openai_adapter.py",
        "bank.jsonl --dry-run --records-out nodes.json", "model/parent/group/variant/stage/key", "nodes.json")
    nodes = read("nodes.json")
    need(len(nodes) == 19200 and {r["model"] for r in nodes} == {0, 1}, "计划异常")
    labels = {r["key"]: "wrong" if r["stage"] in ("K0", "K1", "W2_C") else "right"
              for r in nodes if r["stage"] in ("W2", "W2_C", "P", "T", "K", "K0", "K1", "K2")
              and r.get("label") != "empty_filter"}
    (tmp / "labels.json").write_text(api.dumps(labels), "utf8")
    cli = "winter_cli.py"
    run("模拟盲裁计分", cli, "score bank.jsonl nodes.json labels.json score",
        f"节点 JSON 数组 → {len(labels)} 个 key 标签 → stats.descriptive", "score/stats.json score/metrics.json")
    need(read("score/stats.json")["complete"], "计分未完成")
    findings.append("- 节点是 JSON 数组，不是引用帧；score 另需 key→标签。四平台引用是独立合成支路，不把模型节点冒充引用。")
    citations = [dict(citation_id=f"ref{i}", platform=("豆包", "DeepSeek", "腾讯元宝", "千问")[i%4],
                      original_grade="ABCDU"[i%5], url=f"https://synthetic.local/{i}",
                      domain="synthetic.local", publisher_or_title="虚构机构", question=bank[i%100]["question"],
                      answer="虚拟答复", page_evidence=f"模拟证据第{i}条", capture_date="2026-12-24",
                      collector="M1") for i in range(2160)]
    save(tmp / "refs.csv", citations)
    run("引用转换", "platform_citations_kit/citations_to_frame.py", "refs.csv frame.jsonl",
        "citation_id/platform/original_grade/page_evidence 等 11 列", "frame.jsonl")
    need(lines("frame.jsonl") == citations, "引用转换漂移")
    run("四平台抽样", cli, "sample frame.jsonl blind", "2160 → 270；blind_id 与私有映射",
        "blind/A.csv blind/B.csv blind/private.json")
    rows = sheet(tmp / "blind/A.csv")
    need(rows == sheet(tmp / "blind/B.csv") and len(rows) == 270, "盲表不同")
    hint = "blind_hint_kit/hint_and_arb.py"
    run("非诱导线索", hint, "extract-hints blind/A.csv -o hints.jsonl",
        "blind_id/page_evidence → access", "hints.jsonl")
    ids = read("blind/private.json")
    need({r["blind_id"] for r in lines("hints.jsonl") if "access" in r} == ids.keys(), "线索错位")
    for i, r in enumerate(rows):
        r.update(content_grade="ABCDU"[i%5], citation_exists="10U"[i%3],
                 visible_adoption="01U"[i%3], evidence_sentence=r["page_evidence"])
    save(tmp / "A.csv", rows)
    save(tmp / "B.csv", [dict(rows[0], content_grade="B"), *rows[1:]])
    run("仲裁前信度", cli, "review blind/private.json A.csv B.csv lock.json",
        "content_grade/citation_exists/visible_adoption；锁定原评", "lock.json")
    need(read("lock.json")["result"]["status"] == "PASS", "信度暂停")
    run("分歧清单", hint, "diff-arb A.csv B.csv --manifest blind/private.json -o diff.csv",
        "blind_id/differences/A_content_grade/B_content_grade", "diff.csv")
    d, = sheet(tmp / "diff.csv")
    need(d["differences"] == "content_grade" and d["blind_id"] == rows[0]["blind_id"]
         and d["A_content_grade"] == "A" and d["B_content_grade"] == "B", "分歧不符")
    rows[0]["content_grade"] = d["B_content_grade"]
    save(tmp / "final.csv", rows)
    result = run("模拟第三人裁定与上下界", cli, "bounds blind/private.json final.csv",
                 "1 条分歧取 B，回填 270 条全表 → stdout JSON", "")
    bounds = json.loads(result["stdout"])
    need(bounds["content_grade"]["n"] == 270, "样本数")
    (tmp / "bounds.json").write_text(api.dumps(bounds), "utf8")
    findings.append("- diff-arb 仅输出分歧，bounds 要完整裁定表；bounds 输出在 stdout，转存 UTF-8 JSON 供 --blind-bounds。")
    run("论文五表", "paper_tables_kit/export_paper_tables.py",
        "--stats score/stats.json --blind-lock lock.json --blind-bounds bounds.json --out-dir public",
        "stats + lock.result + bounds → Markdown/LaTeX", "public/tables.md public/tables.tex")
    for ext, marker in (("md", "## T"), ("tex", r"\textbf{T")):
        need((tmp / ("public/tables."+ext)).read_text("utf8").count(marker) == 5, "五表缺失")
    run("严格发布安检", "release_package_kit/release_audit.py",
        "--target public --strict-release --out-json audit.json --out-md audit.md",
        "仅扫描两份论文表；files/red/yellow", "audit.json audit.md")
    audit = read("audit.json")
    need(audit["files"] == 2 and not (audit["red"] or audit["yellow"]), "发布安检异常")
