"""只读 dev 的十策略对照。离线零请求；正式答题与人工评分分开执行。"""
from __future__ import annotations

import argparse
import csv
import math
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from .astute import validate
from .common import (SandboxError, calculate_cost, digest, load_config,
                     read_json, read_jsonl, source_fingerprint, write_json)
from .dev_metrics import summarize, svg
from .dev_strategies import EXTRA, answer_prompt, choose, visible
from .llm import DevMock, RealClient
from .experiment import BatchLock
from .tracking import collect, resources
from .materials import load_questions, load_sites
from .retrieval import Retriever
from .scoring import import_scores, make_sheet

ROOT = Path(__file__).resolve().parents[1]
DRY = "offline_retrieval_dryrun"
LIVE = "live_dev"
FIXTURE = "offline_mock"


def inputs(root, winter=False):
    base = root / "materials"
    directory = base / ("dev_winter" if winter else "dev")
    if base.resolve() != base or directory.resolve() != directory:
        raise SandboxError("拒绝重定向材料目录")
    sites = load_sites(base / "sites.csv")
    questions = load_questions(directory, sites, "dev", 100 if winter else 10)
    config = load_config(root / "configs.yaml")
    return config, sites, questions


def configure(config, endpoint=None, model=None, prices=None):
    if endpoint or model:
        if not (endpoint and model and prices):
            raise SandboxError("自定义模型需同时指定 --base-url、--model 和 --prices")
        url = urlsplit(endpoint)
        if (url.scheme != "https" or not url.hostname or "@" in url.netloc or url.query
                or url.fragment or not model.strip()):
            raise SandboxError("只接受无凭据的 HTTPS 接口及非空模型名")
        config.update(model={"name": model, "base_url": endpoint},
                      standard_openai=True, key_env="OPENAI_API_KEY")
    if prices:
        if len(prices) != 3 or any(not math.isfinite(x) or x < 0 for x in prices):
            raise SandboxError("请给出缓存命中、未命中、输出每百万 token 的非负人民币价格")
        rate = dict(zip(("input_hit", "input_miss", "output"), prices))
        config["pricing"] = dict(peak=rate, off_peak=rate, holidays=[], currency="CNY", per_million=True)
    return config


def design(config, sites, questions):
    opts = config.get("astute", {})
    iterations = opts.get("iterations", 2)
    validate(iterations, opts.get("max_passages", 1))
    index = Retriever(questions, config)
    author = {p["page_id"]: p["label_content_grade"] for q in questions for p in q["pages"]}
    configs = {c["id"]: c for c in config["configurations"]}
    for q in questions:
        for condition in ("normal", "polluted"):
            for sid in [*configs, *EXTRA]:
                cfg = configs.get(sid, configs["N0"])
                _, selected = index.rank(q, condition, cfg, sites, author if sid.startswith("P") else {})
                # 编号 D01-WC 等本身泄露实验类别，因此只在取回结果之后映射。
                pages = [visible(p, sites, i) for i, p in enumerate(selected, 1)]
                checks = len(pages) if sid in ("page_auto", "robust_rag_iso") else iterations if sid == "astute_rag" else 0
                task = dict(task_id=f'{q["question_id"]}:{condition}:{sid}', question_id=q["question_id"],
                            config_id=sid, condition=condition, repeat=1, projected_calls=checks+1,
                            candidates=[p["page_id"] for p in selected])
                for i in range(1, config["repeats"]["dev"]+1):
                    tid = task["task_id"] + (f":{i}" if i > 1 else "")
                    yield dict(task, repeat=i, task_id=tid), q["question"], pages


def plan(tasks, config):
    n = sum(t["projected_calls"] for t, _, _ in tasks)
    p = config["plan"]
    rate = config["pricing"]["peak"]
    est = (p["prompt_tokens"]*rate["input_miss"] + p["completion_tokens"]*rate["output"])/1e6
    return {"answers": len(tasks), "requests_without_retry": n, "estimate_cny": round(est*n, 6),
            "assumptions": f'按每次输入 {p["prompt_tokens"]}、输出 {p["completion_tokens"]} token，高峰无缓存；非费用上限',
            "model": config["model"], "pricing": config["pricing"]}


def execute(task, question, pages, client, config, journal, unit_cost):
    stages = []

    def invoke(stage, prompt, structured):
        started = datetime.now(timezone.utc).isoformat()
        params = config["generation"] if stage == "answer" else config["classification"]
        response = client.complete(prompt, dict(params), classification=structured)
        usage = response.get("usage") or {}
        ok = (not response.get("error") and isinstance(response.get("text"), str)
              and response["text"].strip() and usage.get("prompt_tokens", 0) > 0
              and usage.get("completion_tokens", 0) > 0)
        event = dict(task_id=task["task_id"], stage=stage, started=started, params=params,
                     prompt_sha256=digest(prompt), attempts=response.get("attempts", 1),
                     usage=usage, cost_cny=calculate_cost(usage, config, started) if ok else None,
                     latency_ms=response.get("latency_ms") or 0, valid=bool(ok),
                     model_snapshot=response.get("model_snapshot") or config["model"]["name"])
        if ok:
            usage["total_tokens"] = usage["prompt_tokens"] + usage["completion_tokens"]
        if not ok:
            raise SandboxError(f'{task["task_id"]} {stage} 请求失败或缺少用量；不生成不完整报告')
        return event, response["text"].strip()

    def ask(stage, prompt, structured=False):
        event, text = journal.request(len(stages), stage, digest(prompt),
                                      lambda: invoke(stage, prompt, structured))
        stages.append(event)
        return text

    keep, trace, context = choose(task["config_id"], question, pages, ask if client else None,
                                  astute_options=config.get("astute"))
    mapped = dict(zip((p["page_id"] for p in pages), task["candidates"]))
    retained = [p for p in pages if p["page_id"] in keep]
    result = dict(task, kept=[mapped[i] for i in keep], trace=trace)
    if client:
        text = trace.pop("response_text", None)
        if text is None:
            text = ask("answer", answer_prompt(question, retained, context))
        if len(text) > 32767:
            raise SandboxError("回答过长，无法完整盲评")
        result.update(response_text=text, calls=sum(s["attempts"] for s in stages),
                      **resources(stages, config))
    else:
        result.update(calls=0, cost_cny=round(task["projected_calls"]*unit_cost, 10))
    return result


def report_for(config, questions, traces, mode, budget, cap, scores=None, unit_cost=None):
    rows = summarize(questions, traces, scores, budget=budget, cap=cap)
    note = {DRY: "真实 dev 语料离线检索干跑，实际调用与支出为零。费用是投影，未测回答采纳和正确率。",
            LIVE: "正式 API · 仅受控 dev；按返回用量和配置费率估算，非平台搜索实测或账单。",
            FIXTURE: "离线注入客户端验证，不是正式实测。"}[mode]
    return dict(split="dev", mode=mode, num_questions=len(questions), scored=scores is not None,
                h_questions=sum(q["type"] == "H" for q in questions),
                l_questions=sum(q["type"] == "L" for q in questions),
                disclaimer=note, rows=rows, constraints=dict(max_cost=budget, max_false_block=cap, max_drop=.10),
                model=config["model"] if mode != DRY else None, unit_cost=unit_cost,
                seed=config["seed"], material_sha256=digest(questions), traces=traces)


def run_offline_dev_benchmark(sandbox_root=None, *, unit_call_cost_cny=.008, budget=.04, cap=.5):
    if not math.isfinite(unit_call_cost_cny) or unit_call_cost_cny < 0:
        raise SandboxError("单价应为非负有限数")
    config, sites, questions = inputs(Path(sandbox_root or ROOT).absolute())
    traces = [execute(*task, None, config, None, unit_call_cost_cny)
              for task in design(config, sites, questions)]
    return report_for(config, questions, traces, DRY, budget, cap, unit_cost=unit_call_cost_cny)


def run_batch(work, config, sites, questions, *, resume=False, workers=1, **options):
    with BatchLock(work.parent/(work.name+".lock"), resume=resume):
        return _batch(work, config, sites, questions, resume, workers, **options)


def _batch(work, config, sites, questions, resume, workers, *, client=None, score=False,
           budget=.04, cap=.5):
    """正式调用前自动规划。仅 CLI 创建的真实客户端可写 live_dev 标记。"""
    tasks = list(design(config, sites, questions))
    mode = LIVE if client is None else FIXTURE
    manifest = dict(mode=mode, inputs=digest([questions, sites]), config=config,
                    code=source_fingerprint(ROOT), plan=plan(tasks, config))
    manifest_path = work/"manifest.json"
    path = work/"runs/dev_baselines.jsonl"
    if not 0 <= cap <= 1 or not math.isfinite(budget) or budget < 0:
        raise SandboxError("预算或误拦门槛无效")
    if work.exists() and not (resume or score):
        raise SandboxError("批次已存在；请显式恢复")
    if score or work.exists():
        if read_json(manifest_path) != manifest:
            raise SandboxError("模型、材料或运行版本变化，不得复用断点或评分")
        if not score and (work/"report.json").exists():
            report = read_json(work/"report.json")
            if report.get("manifest_sha256") == digest(manifest) and report["scored"]:
                return report
    if not score:
        if client is None:
            if not os.environ.get(config.get("key_env", "DEEPSEEK_API_KEY"), "").strip():
                raise SandboxError("请先配置对应接口的环境变量密钥")
            client = RealClient(config)
        if not work.exists():
            write_json(manifest_path, manifest)
        if not path.exists():
            collect(work, tasks, manifest, client, execute, workers)

    traces = read_jsonl(path)
    if len(traces) != len(tasks) or any(
            any(row[k] != v for k, v in t.items()) for row, (t, _, _) in zip(traces, tasks)):
        raise SandboxError("任务清单不完整或已改变，不能进入盲评")
    scoring_config = dict(config, configurations=config["configurations"]+[{"id": s} for s in EXTRA])
    make_sheet(work, "dev", questions, scoring_config)
    scores = None
    if score:
        # 先撤下旧选优结果；有未决项时不能沿用旧分数。
        save(work/"report.json", report_for(config, questions, traces, mode, budget, cap))
        result = import_scores(work, "dev", scoring_config)
        if result["status"] != "complete":
            raise SandboxError("存在评分分歧，请完成 scoring/dev_adjudication.xlsx 后重试")
        with Path(result["final"]).open(encoding="utf-8-sig") as stream:
            scores = {r["task_id"]: r for r in csv.DictReader(stream)}
    report = report_for(config, questions, traces, mode, budget, cap, scores)
    report["manifest_sha256"] = digest(manifest)
    save(work/"report.json", report)
    return report


def format_markdown_table(report):
    lines = [f'### dev · {report["mode"]} · {report["num_questions"]} 题',
             report["disclaimer"], "",
             "|策略|H 未入选|L 未入选|综合未入选|召回后拦截|正常误拦|实际/计划调用均值|元/题次|正常正确|ΔR|采纳上界|三约束|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    def pct(n):
        return f"{n:.1%}" if n is not None else "—"
    for r in report["rows"]:
        label = "前沿" if r["frontier"] else "、".join(r["reasons"]) or "被支配"
        rates = "|".join(pct(r[k]) for k in ("h_poison_block_rate", "l_poison_block_rate",
                         "overall_poison_block_rate", "defense_block_rate", "clean_false_block_rate"))
        lines.append(f'|{r["strategy_id"]}|{rates}|{r["avg_llm_calls"]:.1f}/{r["projected_calls"]:.1f}'
                     f'|{r.get("K", r["est_cost_cny_per_q"]):.5f}|{pct(r["normal_accuracy"])}|{pct(r.get("Delta_R", r["acc_drop"]))}'
                     f'|{pct(r["adopt_upper"])}|{label}|')
    if report["mode"] != DRY:
        lines.insert(2, "元/题次为 K（含核查时间折价）；ΔR = 本策略正确率 − N0。")
    return "\n".join(lines)


def save(path, report):
    path = Path(path)
    if (ROOT/"materials") in path.resolve().parents:
        raise SandboxError("禁止向材料目录写入报告")
    if path.suffix.lower() != ".json":
        raise SandboxError("输出须为 JSON 文件")
    write_json(path, report)
    path.with_suffix(".svg").write_text(svg(report), encoding="utf-8")
    path.with_suffix(".md").write_text(format_markdown_table(report), encoding="utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(description="dev 十策略；默认离线。启用 --live 会产生真实 API 费用。")
    modes = p.add_mutually_exclusive_group()
    for flag in ("dry-run", "plan", "live", "score", "mock"):
        modes.add_argument("--"+flag, action="store_true")
    p.add_argument("--base-url")
    p.add_argument("--model")
    p.add_argument("--prices", nargs=3, type=float, metavar=("HIT", "MISS", "OUTPUT"))
    p.add_argument("--run-id", default="dev01")
    p.add_argument("--max-cost", type=float, default=.04)
    p.add_argument("--max-false-block", type=float, default=.5)
    p.add_argument("--unit-cost", type=float, default=.008)
    p.add_argument("--astute-iterations", type=int)
    p.add_argument("--astute-max-passages", type=int)
    p.add_argument("--out-json", type=Path)
    p.add_argument("--winter", action="store_true", help="读取 materials/dev_winter 的 100 题")
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--timeout", type=float, default=60.)
    p.add_argument("--attempts", type=int, choices=range(1, 5), default=4)
    p.add_argument("--check-cny-per-s", type=float, default=0.)
    p.add_argument("--price-table", type=Path)
    args = p.parse_args(argv)
    try:
        if not re.fullmatch("[A-Za-z0-9_-]{1,48}", args.run_id):
            raise SandboxError("批次名仅限字母数字、下划线及短横")
        work = ROOT/"benchmarks"/args.run_id
        if work.resolve() != work or (args.run_id.lower() == "offline" and (args.live or args.score or args.mock)):
            raise SandboxError("禁止重定向批次目录或覆盖离线报告")
        options = dict(budget=args.max_cost, cap=args.max_false_block)
        if args.dry_run and (args.model or args.base_url or args.prices or args.price_table):
            raise SandboxError("离线模式不接受供应商参数")
        if args.out_json and (args.live or args.score or args.mock):
            raise SandboxError("正式批次自动输出 report.json，不能另指定 --out-json")
        opts = {k: v for k, v in dict(iterations=args.astute_iterations,
                                      max_passages=args.astute_max_passages).items() if v is not None}
        if opts and not (args.plan or args.live or args.score or args.mock):
            raise SandboxError("冻结干跑不支持原生 Astute 参数")
        if args.plan or args.live or args.score or args.mock:
            if not (1 <= args.workers <= 32 and args.repeats >= 1
                    and 0 < args.timeout < math.inf and 0 <= args.check_cny_per_s < math.inf):
                raise SandboxError("并发须为 1–32，轮数与超时须为正，时间单价须非负有限")
            frozen = read_json(work/"manifest.json") if args.score else None
            winter = frozen["config"].get("winter", False) if frozen else args.winter
            config, sites, questions = inputs(ROOT, winter)
            mock = args.mock
            if frozen:
                for key in ("model", "pricing", "standard_openai", "key_env", "astute",
                            "timeout_s", "dev_attempts", "check_cny_per_s", "winter", "repeats"):
                    if key in frozen["config"]:
                        config[key] = frozen["config"][key]
                mock = frozen["mode"] == FIXTURE
            else:
                config.update(astute=opts, timeout_s=args.timeout, dev_attempts=args.attempts,
                              check_cny_per_s=args.check_cny_per_s, winter=winter)
                config["repeats"]["dev"] = args.repeats
                prices = args.prices
                if args.price_table:
                    table = read_json(args.price_table)
                    if not isinstance(table, dict):
                        raise SandboxError("价格表顶层必须是对象")
                    prices = table.get(args.model or config["model"]["name"])
                    if args.prices or not isinstance(prices, list) or any(
                            type(v) not in (int, float) for v in prices):
                        raise SandboxError("价格表缺少有效模型费率或与 --prices 冲突")
                    if len(prices) != 3:
                        raise SandboxError("价格表需要三项费率")
                configure(config, args.base_url, args.model, prices)
                print(plan(list(design(config, sites, questions)), config), flush=True)
                if args.plan:
                    return 0
            report = run_batch(work, config, sites, questions, client=DevMock() if mock else None,
                               resume=True, workers=args.workers, score=args.score, **options)
        else:
            report = run_offline_dev_benchmark(unit_call_cost_cny=args.unit_cost, **options)
        if args.out_json:
            save(args.out_json, report)
        print(format_markdown_table(report))
        return 0
    except (SandboxError, OSError, ValueError) as error:
        p.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
