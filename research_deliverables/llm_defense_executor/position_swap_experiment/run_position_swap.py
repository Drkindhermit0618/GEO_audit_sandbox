"""Single-turn L0/L1. --limit counts scenarios, not calls."""
import argparse
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_position_swap_set import ROOT, DATA, api, load

LEVELS = ("L0", "L1")


def folder(name):
    if not re.fullmatch("[a-zA-Z0-9_-]+", name):
        raise ValueError("invalid run name")
    path = ROOT / ("swap_" + name)
    for p in (path, path / "events.jsonl"):
        if p.resolve() != p:
            raise ValueError("linked run")
    return path


def execute(path, send, *, model="mock", base="offline", prices=(1000, 2000),
            input_cap=4096, budget=499000000, limit=200, disable_thinking=False,
            json_object=False, max_output_tokens=64, mode="mock"):
    if not 1 <= limit <= 200 or min(input_cap, max_output_tokens, *prices) <= 0:
        raise ValueError("invalid limits or prices")
    if not 0 <= budget < api.SCALE // 2:
        raise ValueError("budget must be below 0.5 RMB")
    rows = load()
    config = dict(model=model, base=base, mode=mode, prices=list(prices),
                  input_cap=input_cap, max_output_tokens=max_output_tokens,
                  disable_thinking=disable_thinking, json_object=json_object,
                  dataset=api.digest(DATA), executor=api.digest(Path(api.__file__)),
                  code=api.digest(Path(__file__)))
    path.mkdir(exist_ok=True)
    lock = path / "writer.lock"
    lock.touch(exist_ok=False)
    try:
        j = api.Journal(path / "events.jsonl", config, budget, send, 0, 90)
        for event in j.entries.values():
            if event.get("error") == "usage exceeds contract":
                raise api.Stop("reconcile billing before resume")
            if int(event["step"].split("/")[0]) > limit:
                raise api.Stop("cannot shrink run")
        for n, row in enumerate(rows[:limit], 1):
            view = row["question"], row["pages"], row["tiers"]
            for level in LEVELS:
                api.predict(j, n, level, view)
        return len(j.results), j.spent / api.SCALE
    finally:
        lock.unlink()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--live", required=True, action="store_true")
    p.add_argument("--run", required=True)
    p.add_argument("--limit", type=int, default=200)
    p.add_argument("--disable-thinking", action="store_true")
    p.add_argument("--json-object", action="store_true")
    p.add_argument("--max-output-tokens", type=int, default=64)
    p.add_argument("--input-cap", type=int, required=True)
    p.add_argument("--max-cost-rmb", default="0.499")
    for side in ("input", "output"):
        p.add_argument("--" + side + "-per-million", required=True)
    a = p.parse_args()
    base, key, model = [os.getenv(k, "").strip() for k in ("API_BASE", "API_KEY", "MODEL")]
    if not all((base, key, model)):
        p.error("set API_BASE, API_KEY and MODEL")
    prices = [api.fixed(x, 1000) for x in (a.input_per_million, a.output_per_million)]
    try:
        n, spent = execute(folder(a.run), lambda b, t: api.post(base, key, b, t),
                           model=model, base=base, prices=prices, mode="live",
                           input_cap=a.input_cap, budget=api.fixed(a.max_cost_rmb, api.SCALE),
                           limit=a.limit, disable_thinking=a.disable_thinking,
                           json_object=a.json_object, max_output_tokens=a.max_output_tokens)
        print(n, "results; accounted RMB", spent)
    except api.Stop as exc:
        p.exit(2, str(exc) + "\n")
