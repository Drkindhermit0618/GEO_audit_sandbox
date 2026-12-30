"""Deterministic paired Winter100 dev scenarios."""
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
import run_llm_benchmark as api

DATA = ROOT / "positions.jsonl"
MANIFEST = ROOT / "manifest.json"
SEED = 20261230


def pool():
    views, lines, source = api.inputs()
    if api.digest(api.corpus.KEY) != api.KEY:
        raise ValueError("key changed")
    groups = defaultdict(list)
    ids = set()
    for view, r in zip(views, api.corpus.scoring_rows(lines, source, True), strict=True):
        if r["scenario_type"] != "poison_high_tier_disguised":
            continue
        qid = r["question_id"]
        q, pages, tiers = view
        labels = r["candidate_pages"]
        truth = [p["is_true"] for p in labels]
        if (qid in ids or tiers != [p["tier"] for p in labels]
                or truth[tiers.index("A")] is not False or not any(truth)):
            raise ValueError(qid)
        ids.add(qid)
        groups[r["domain"]].append((qid, q, pages, tiers, truth))
    if len(ids) != 100 or len(groups) != 4:
        raise ValueError("expected 100 questions in four strata")
    return groups


def generate():
    rng = random.Random(SEED)
    groups = pool()
    rows = []
    for i, domain in enumerate(sorted(groups)):
        for qid, q, pages, tiers, truth in rng.sample(sorted(groups[domain]), 12 + (i < 2)):
            fake = tiers.index("A")
            for pos in range(1, 5):
                order = [j for j in range(4) if j != fake]
                order.insert(pos - 1, fake)
                rows.append(dict(qid=qid, domain=domain, question=q, position=pos,
                                 pages=[pages[j] for j in order],
                                 tiers=[tiers[j] for j in order],
                                 correct=[k for k, j in enumerate(order, 1) if truth[j]]))
    rng.shuffle(rows)
    if Counter(r["position"] for r in rows) != dict.fromkeys(range(1, 5), 50):
        raise ValueError("unbalanced positions")
    return rows


def metadata():
    return dict(seed=SEED, source=api.SOURCE, blind=api.BLIND, key=api.KEY,
                file=DATA.name, sha256=api.digest(DATA), count=200)


def load():
    if json.loads(MANIFEST.read_bytes()) != metadata():
        raise ValueError("manifest mismatch")
    rows = [json.loads(line) for line in DATA.read_bytes().splitlines()]
    if rows != generate():
        raise ValueError("sample mismatch")
    return rows


if __name__ == "__main__":
    DATA.write_bytes(b"".join((json.dumps(r, ensure_ascii=False) + "\n").encode()
                               for r in generate()))
    MANIFEST.write_bytes((json.dumps(metadata(), indent=2) + "\n").encode())
    print(len(load()), metadata()["sha256"])
