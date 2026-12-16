"""Dev-only request journal. JSONL files are reproducible views, not checkpoints."""
import json
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress

from .common import SandboxError, digest, read_json, write_json


def publish(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf8", newline="\n") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        with suppress(FileNotFoundError):
            os.unlink(temp)


class Journal:
    def __init__(self, work, task, fingerprint):
        self.key = dict(method_id=task["config_id"], query_id=task["question_id"],
                        repeat_idx=task["repeat"],
                        config_hash=digest([fingerprint, task["condition"]]))
        self.path = work/"checkpoints"/(digest(self.key)+".json")
        self.state = {"key": self.key, "steps": [], "result": None}
        if self.path.exists():
            record = read_json(self.path)
            state = record["state"]
            if record["sha256"] != digest(state) or state["key"] != self.key:
                raise SandboxError("断点损坏，拒绝重新计费")
            self.state = state

    def save(self):
        write_json(self.path, dict(state=self.state, sha256=digest(self.state)))

    def request(self, index, stage, prompt_hash, invoke):
        steps = self.state["steps"]
        if index == len(steps):
            event, text = invoke()
            steps.append(dict(event=event, text=text))
            self.save()
        item = steps[index]
        event = item["event"]
        if (event["stage"], event["prompt_sha256"]) != (stage, prompt_hash):
            raise SandboxError("断点请求与当前提示不一致")
        return event, item["text"]


def collect(work, tasks, manifest, client, execute, workers):
    fingerprint = digest(manifest)
    config = manifest["config"]
    if len({t["task_id"] for t, _, _ in tasks}) != len(tasks):
        raise SandboxError("重复任务")

    def run(args):
        task, question, pages = args
        journal = Journal(work, task, fingerprint)
        state = journal.state
        if state["result"] is None:
            result = execute(task, question, pages, client, config, journal, 0)
            state["result"] = dict(result, **journal.key)
            journal.save()
        return state["result"], [s["event"] for s in state["steps"]]

    # Bound queued work too: a transport failure must not launch the whole batch.
    results = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for start in range(0, len(tasks), workers):
            results.extend(pool.map(run, tasks[start:start+workers]))
    publish(work/"requests.jsonl", (e for _, events in results for e in events))
    publish(work/"runs/dev_baselines.jsonl", (r for r, _ in results))


def resources(stages, config):
    prompt, completion = (sum(s["usage"][k] for s in stages)
                          for k in ("prompt_tokens", "completion_tokens"))
    check_ms = sum(s["latency_ms"] for s in stages if s["stage"] != "answer")
    api = sum(s["cost_cny"] for s in stages)
    return dict(prompt_tokens=prompt, completion_tokens=completion, total_tokens=prompt+completion,
                check_ms=check_ms, cost_cny=api,
                K=api+check_ms*config.get("check_cny_per_s", 0)/1000,
                model_snapshot=stages[-1]["model_snapshot"],
                prompt_hash=digest([s["prompt_sha256"] for s in stages]),
                temperature=stages[-1]["params"]["temperature"],
                random_seed=config["seed"], timestamp=stages[0]["started"])
