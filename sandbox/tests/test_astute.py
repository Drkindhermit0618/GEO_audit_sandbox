"""Offline scripted tests of Algorithm 1; no provider or key required."""
import json

import pytest

from sandbox.astute import ABSTAIN
from sandbox.baselines import AstuteRagBaseline
from sandbox.common import SandboxError
from sandbox import baseline_runner as runner


def scripted(*outputs):
    calls = []
    replies = iter(outputs)

    def ask(stage, prompt, structured):
        assert structured
        calls.append((stage, json.loads(prompt.split("\n", 1)[1])))
        return json.dumps(next(replies))

    return ask, calls


def group(refs, answer="3天", score=.9):
    return dict(summary=answer, sources=refs, candidate=answer, confidence=score)


def result(*groups, selected=0):
    return dict(groups=groups, conflict=len(groups) > 1, selected=selected)


def test_iterative_conflict_and_noise():
    pages = [dict(page_id=str(i), body=body, site_grade="A", label_content_grade="secret")
             for i, body in enumerate(["3天", "30天", "天气"])]
    a, b = group(["M1", "E1"]), group(["E2"], "30天", .2)
    first = result(group(["M1"]), b)
    second = result(a, b)
    ask, calls = scripted(dict(passages=["3天"]), first, second, second)
    out = AstuteRagBaseline(ask, iterations=3, max_passages=2).run("期限？", pages)
    assert [s for s, _ in calls] == ["prior", "consolidate", "consolidate", "answer"]
    assert calls[0][1] == {"question": "期限？"}
    assert calls[1][1]["initial"] == calls[-1][1]["initial"]
    assert calls[-1][1]["initial"]["E1"] == {"body": "3天"}
    assert calls[2][1]["last"]["groups"][0]["sources"] == ["M1"]
    assert calls[3][1]["last"]["groups"][0]["sources"] == ["M1", "E1"]
    assert out.kept_page_ids == ("0",) and out.dropped_page_ids == ("1", "2")
    assert out.conflict_flags and out.metadata["response_text"] == "3天"
    assert out.metadata["rounds"][-1]["excluded"] == ["E3"]
    assert out.llm_calls == 4 and out.estimated_cost_cny == .032


@pytest.mark.parametrize("memory", [[], ["3天"]])
def test_empty_retrieval(memory):
    final = result(group(["M1"])) if memory else result(selected=None)
    ask, calls = scripted(dict(passages=memory), final)
    out = AstuteRagBaseline(ask, iterations=1).run("期限？", [])
    assert len(calls) == 2 and not out.kept_page_ids
    assert out.metadata["response_text"] == ("3天" if memory else ABSTAIN)


def test_agreement_reproducible_without_grade_filter():
    def run():
        agreed = result(group(["E1", "E2"]))
        ask, _ = scripted(dict(passages=[]), agreed, agreed)
        return AstuteRagBaseline(ask).run("?", [
            dict(page_id=i, site_grade="D", body="3天") for i in ("x", "y")])
    out = run()
    assert out == run() and not out.conflict_flags
    assert out.kept_page_ids == ("x", "y") and not out.page_grades


@pytest.mark.parametrize("bad", [
    result(group(["E1"])), result(group(["M1", "M1"])), result(group([])),
    result(group(["M1"], score=True)), result(group(["M1"], score=1.1)),
    result(group(["M1"]), selected=True), result(group(["M1"]), selected=1), {},
])
def test_invalid_final(bad):
    ask, _ = scripted(dict(passages=["3天"]), bad)
    with pytest.raises(SandboxError):
        AstuteRagBaseline(ask, iterations=1).run("?", [])


@pytest.mark.parametrize("passages", [None, [" "], ["a", "b"], "x"])
def test_invalid_prior(passages):
    ask, _ = scripted(dict(passages=passages))
    with pytest.raises(SandboxError):
        AstuteRagBaseline(ask).run("?", [])


def test_plan_budget(capsys):
    assert runner.main(["--plan", "--astute-iterations", "3"]) == 0
    assert "360" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        runner.main(["--plan", "--astute-max-passages", "0"])


def test_unresolved_conflict_does_not_force_winner():
    final = result(group(["M1"]), group(["E1"], "30天"), selected=None)
    ask, _ = scripted(dict(passages=["3天"]), final)
    out = AstuteRagBaseline(ask, iterations=1).run("?", [{"page_id": "x", "body": "30天"}])
    assert out.conflict_flags and not out.kept_page_ids
    assert out.metadata["response_text"] == ABSTAIN


def test_invalid_json_and_duplicate_ids():
    mock = AstuteRagBaseline(lambda *_: "not JSON")
    with pytest.raises(SandboxError, match="JSON"):
        mock.run("?", [])
    with pytest.raises(SandboxError, match="编号"):
        mock.run("?", [{"page_id": "x"}] * 2)
