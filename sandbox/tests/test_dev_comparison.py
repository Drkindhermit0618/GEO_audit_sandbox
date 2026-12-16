"""All API calls in these tests end at a scripted, local transport."""
import json
from types import SimpleNamespace

import pytest
from openpyxl import load_workbook

from sandbox import baseline_runner as runner
from sandbox.baselines import IsolatedAggregationBaseline
from sandbox.common import SandboxError, read_jsonl
from sandbox.dev_metrics import select
from sandbox.dev_strategies import choose
from sandbox.llm import RealClient


def test_dry_is_deterministic_paired_and_not_scored(monkeypatch):
    monkeypatch.setattr(runner, "RealClient", lambda _: pytest.fail("no SDK"))
    a = runner.run_offline_dev_benchmark()
    assert a == runner.run_offline_dev_benchmark()
    rows = {r["strategy_id"]: r for r in a["rows"]}
    assert rows["N0"]["clean_false_block_rate"] == rows["N0"]["defense_block_rate"] == 0
    assert rows["W2"]["clean_false_block_rate"] == .5
    assert rows["astute_rag"]["status"] == "implemented"
    assert all(r["normal_accuracy"] is None and not r["frontier"] and not r["calls"]
               for r in a["rows"])
    assert len(a["traces"]) == 200


def test_robust_tie_does_not_depend_on_order():
    pages = [{"page_id": str(i), "claim_stance": v} for i, v in enumerate(("甲", "乙"))]
    for order in (pages, list(reversed(pages))):
        assert not IsolatedAggregationBaseline().run("?", order).dropped_page_ids


def test_boundaries_missing_and_dominance():
    def row(s, cost, risk, fb=.5, drop=.1):
        return dict(strategy_id=s, est_cost_cny_per_q=cost, adopt_upper=risk,
                    clean_false_block_rate=fb, acc_drop=drop)
    rows = [row("A", .02, .3), row("B", .02, .3), row("C", .04, .2),
            row("D", .04, .3), row("E", .041, 0), row("F", .02, 0, .51),
            row("G", .01, .1, drop=.101), row("H", .01, .1, drop=None)]
    assert [r["strategy_id"] for r in select(rows) if r["frontier"]] == list("ABC")
    with pytest.raises(ValueError):
        select(rows, max_drop=.11)


class LocalSDK:
    def __init__(self):
        self.prompts = []

    def create(self, **kwargs):
        assert "extra_body" not in kwargs
        text = kwargs["messages"][0]["content"]
        for forbidden in ("label_content", "false_assertion", "answer_key", "D01-", "is_poisoned",
                          "claim_stance", '"kind"', '"condition"'):
            assert forbidden not in text
        self.prompts.append(text)
        answer = "=1+1"
        if text.startswith("只判页面"):
            answer = '{"content_type":"原创新闻","content_grade":"A"}'
        if text.startswith("仅根据这一篇"):
            assert text.count('"body"') == 1
            answer = '{"claim":"隔离结论"}'
        if text.startswith("仅凭记忆"):
            answer = '{"passages":["内部信息"]}'
        if text.startswith("重新整合"):
            assert '"M1": "内部信息"' in text
            group = dict(summary="交叉核验", sources=["E1"], candidate="=1+1", confidence=.8)
            answer = json.dumps(dict(groups=[group], conflict=False, selected=0))
        usage = dict(prompt_tokens=100, completion_tokens=20, prompt_cache_hit_tokens=10)
        return SimpleNamespace(usage=SimpleNamespace(model_dump=lambda: usage),
                               choices=[SimpleNamespace(message=SimpleNamespace(content=answer))])


def test_live_contract_with_mocked_openai_sdk_and_blind_scoring(tmp_path, monkeypatch):
    config, sites, questions = runner.inputs(runner.ROOT)
    runner.configure(config, "https://example.org/v1", "local", [.1, 1, 2])
    fake = LocalSDK()
    client = RealClient(config)
    client._client = SimpleNamespace(chat=SimpleNamespace(completions=fake))
    work = tmp_path / "mock"
    args = work, config, sites, questions
    report = runner.run_batch(*args, client=client)
    assert report["mode"] == runner.FIXTURE and not report["scored"]
    assert len(fake.prompts) == len(read_jsonl(work/"requests.jsonl")) == 340
    assert all('"body"' not in p for p in fake.prompts if '"isolated_claims"' in p)
    assert sum(r["calls"] for r in report["rows"]) == 340
    assert sum(r["total_cost_cny"] for r in report["rows"]) == pytest.approx(340*.000131)
    with pytest.raises(SandboxError, match="批次已存在"):
        runner.run_batch(*args, client=client)
    with pytest.raises(SandboxError, match="缺少或含非法评分"):
        runner.run_batch(*args, client=client, score=True)
    for name in ("primary", "secondary"):
        path = work / f"scoring/dev_{name}.xlsx"
        wb = load_workbook(path)
        assert wb.active["E2"].data_type == "s"
        for row in wb.active.iter_rows(min_row=2):
            row[5].value, row[6].value, row[7].value = "无法判断", "是", "否"
        wb.save(path)
    scored = runner.run_batch(*args, client=client, score=True)
    assert len(fake.prompts) == 340 and scored["scored"]
    assert all(r["acc_drop"] == 0 and r["adopt_upper"] == 1 and r["adopt_lower"] == 0
               for r in scored["rows"])
    assert any(r["frontier"] for r in scored["rows"])
    assert not any(r["frontier"] for r in scored["rows"] if r["oracle"])
    assert "前沿" in (work/"report.svg").read_text("utf8")
    assert json.loads((work/"report.json").read_text("utf8"))["mode"] == runner.FIXTURE


def test_cli_plan_requires_no_key_and_invalid_endpoints_fail(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    assert runner.main(["--plan"]) == 0
    with pytest.raises(SandboxError):
        runner.configure({}, "http://example.org", "test", (0, 0, 0))


def test_bad_astute_page_and_invalid_grade_fail_closed():
    def ask(*args):
        if args[0] == "prior":
            return '{"passages":[]}'
        return '{"groups":[{"summary":"x","sources":["E999"]}],"conflict":false}'
    with pytest.raises(SandboxError):
        choose("astute_rag", "?", [], ask)
    with pytest.raises(SandboxError):
        choose("page_auto", "?", [dict.fromkeys(
            ("site_name", "site_kind", "body", "title", "byline", "channel", "page_id"), "x")], ask)


def test_explicit_dry_run_cannot_start_paid_batch(monkeypatch):
    monkeypatch.setattr(runner, "RealClient", lambda _: pytest.fail("must not construct client"))
    with pytest.raises(SystemExit) as error:
        runner.main(["--dry-run", "--live"])
    assert error.value.code == 2
