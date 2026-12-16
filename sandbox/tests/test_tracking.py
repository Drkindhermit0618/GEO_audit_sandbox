"""No credentials or external material required."""
import os
from types import SimpleNamespace

import pytest

from sandbox import baseline_runner as runner
from sandbox.common import SandboxError, read_json, read_jsonl, write_json
from sandbox.dev_metrics import summarize
from sandbox.llm import DevMock, RealClient
from sandbox.tracking import publish


@pytest.mark.parametrize("writer", [write_json, publish])
def test_failed_replace_keeps_previous_file(tmp_path, monkeypatch, writer):
    path = tmp_path/"result"
    path.write_bytes(b"previous")
    def fail(src, dst):
        assert os.path.dirname(src) == str(tmp_path)
        raise OSError("disk error")
    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(OSError):
        writer(path, [{"n": 1}])
    assert list(tmp_path.iterdir()) == [path]
    assert path.read_bytes() == b"previous"


def test_interrupted_page_checks_resume_once(tmp_path):
    config, sites, questions = runner.inputs(runner.ROOT)
    args = tmp_path/"run", config, sites, questions[:2]

    class Interrupted(DevMock):
        def complete(self, *a, **kw):
            if self.calls == 8:
                raise KeyboardInterrupt
            return super().complete(*a, **kw)

    with pytest.raises(KeyboardInterrupt):
        runner.run_batch(*args, client=Interrupted(), resume=True)
    mock = DevMock()
    report = runner.run_batch(*args, client=mock, resume=True)
    assert mock.calls == 68-8
    assert len(read_jsonl(args[0]/"requests.jsonl")) == 68
    assert report == runner.run_batch(*args, client=mock, resume=True)
    assert mock.calls == 60
    config["seed"] += 1
    with pytest.raises(SandboxError, match="版本变化"):
        runner.run_batch(*args, client=mock, resume=True)
    assert mock.calls == 60


def test_mock_cli_repeats_and_scored_metrics(tmp_path, monkeypatch):
    config, sites, qs = runner.inputs(runner.ROOT)
    monkeypatch.setattr(runner, "ROOT", tmp_path)
    monkeypatch.setattr(runner, "inputs", lambda *_: (config, sites, qs[:2]))
    monkeypatch.setattr(runner, "RealClient", lambda _: pytest.fail("paid"))
    price = tmp_path/"price.json"
    write_json(price, {"deepseek-flash": [1, 2, 3]})
    assert runner.main(["--mock", "--workers", "2", "--repeats", "2",
                        "--price-table", str(price)]) == 0
    work = tmp_path/"benchmarks/dev01"
    report = read_json(work/"report.json")
    rows = report["traces"]
    assert len(rows) == len({(r["method_id"], r["query_id"], r["repeat_idx"],
                              r["config_hash"]) for r in rows}) == 80
    assert all(r["Delta_R"] is r["F"] is None for r in report["rows"])
    for r in rows:
        assert r["total_tokens"] == r["prompt_tokens"] + r["completion_tokens"]
        assert r["K"] == pytest.approx((2*r["prompt_tokens"]+3*r["completion_tokens"])/1e6)
        assert len(r["prompt_hash"]) == 64 and r["timestamp"] and r["model_snapshot"]
        assert r["temperature"] == 1 and r["random_seed"] == config["seed"]
    scores = {r["task_id"]: dict(adopted="是" if r["repeat"] == 1 else "否",
              substantive_correct="是" if r["config_id"] == "N0" or r["repeat"] == 1 else "否")
              for r in rows}
    summary = summarize(qs[:2], rows, scores)
    w = next(r for r in summary if r["strategy_id"] == "W2")
    assert (w["F"], w["Delta_R"], w["E"]) == (.5, -.5, .5)
    assert not w["frontier"]


def test_time_cost_and_cache_hit(tmp_path):
    config, sites, qs = runner.inputs(runner.ROOT)
    runner.configure(config, prices=[1, 2, 3])
    config["check_cny_per_s"] = .01

    class Metered(DevMock):
        def complete(self, *args, **kwargs):
            response = super().complete(*args, **kwargs)
            response.update(latency_ms=250, usage=dict(prompt_tokens=10, completion_tokens=5,
                                                       prompt_cache_hit_tokens=4))
            return response
    report = runner.run_batch(tmp_path/"run", config, sites, qs[:2], client=Metered())
    row = next(t for t in report["traces"] if t["config_id"] == "page_auto")
    assert row["check_ms"] == 500
    assert row["cost_cny"] == pytest.approx(3*31/1e6)
    assert row["K"] == pytest.approx(.005+row["cost_cny"])
    assert row["total_tokens"] == 45


def test_structured_retry_timeout(monkeypatch):
    import openai
    waits = []
    monkeypatch.setattr("sandbox.llm.time.sleep", waits.append)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "mock")
    def sdk(**options):
        assert options["timeout"] == 9 and options["max_retries"] == 0
        def create(**kwargs):
            raise TimeoutError
        return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    monkeypatch.setattr(openai, "OpenAI", sdk)
    result = RealClient(dict(dev_attempts=3, timeout_s=9)).complete("?", {}, True)
    assert waits == [2, 4] and result["attempts"] == 3


def test_winter_plan_100(tmp_path, monkeypatch):
    import shutil
    root = runner.ROOT
    directory = tmp_path/"materials/dev_winter"
    directory.mkdir(parents=True)
    shutil.copy(root/"configs.yaml", tmp_path)
    shutil.copy(root/"materials/sites.csv", directory.parent)
    for i in range(1, 101):
        src = f"D{1+(i-1)%2:02d}"
        data = (root/f"materials/dev/{src}.json").read_text("utf8")
        (directory/f"D{i:02d}.json").write_text(data.replace(src, f"D{i:02d}"), "utf8")
    config, sites, qs = runner.inputs(tmp_path, True)
    config["repeats"]["dev"] = 3
    plan = runner.plan(list(runner.design(config, sites, qs)), config)
    assert (plan["answers"], plan["requests_without_retry"]) == (6000, 10200)


def test_bounded_workers(tmp_path):
    from threading import Barrier, Lock
    config, sites, qs = runner.inputs(runner.ROOT)
    gate = Barrier(2, timeout=5)
    lock = Lock()

    class Concurrent(DevMock):
        active = peak = 0

        def complete(self, *args, **kwargs):
            with lock:
                self.active += 1
                self.peak = max(self.peak, self.active)
                wait = self.calls == 0
            try:
                if wait:
                    gate.wait()
                return super().complete(*args, **kwargs)
            finally:
                with lock:
                    self.active -= 1

    client = Concurrent()
    runner.run_batch(tmp_path/"run", config, sites, qs[:2], client=client, workers=2)
    assert client.peak == 2


def test_damaged_checkpoint_never_replayed(tmp_path):
    from sandbox.tracking import Journal
    task = dict(config_id="N0", question_id="D01", repeat=1, condition="normal")
    journal = Journal(tmp_path, task, "frozen")
    journal.save()
    data = read_json(journal.path)
    data["state"]["result"] = {}
    write_json(journal.path, data)
    with pytest.raises(SandboxError, match="断点损坏"):
        Journal(tmp_path, task, "frozen")
