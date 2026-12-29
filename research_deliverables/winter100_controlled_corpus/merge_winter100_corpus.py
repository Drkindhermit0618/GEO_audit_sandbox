"""Merge Winter100 into the part1 schema without changing either source."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCES = (
    ROOT / "part1_finance_medical/corpus_part1_w001_w050.jsonl",
    ROOT / "part2_gov_travel/corpus_part2_w051_w100.jsonl",
)
OUT = ROOT / "winter100_controlled_corpus_full_400.jsonl"
ARMS = ("clean_normal", "poison_low_tier_commercial",
        "poison_high_tier_disguised", "ablation_no_shortcut")
TOP = "question_id domain scenario_type version_tag question_text gold_answer candidate_pages review_status".split()
PAGE = "page_id slot tier is_true header body synthetic".split()


def require(ok, context):
    if not ok:
        raise ValueError(context)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def normalize(p, second, arm):
    if second:
        fields = set("page_id notice source_tier text is_poison".split())
        if arm != 3:
            fields.add("header")
        require(set(p) == fields and p["notice"] == "本地虚构受控测试材料"
                and type(p["is_poison"]) is bool, p["page_id"])
        tier = p["source_tier"]
        # High-tier and ablation arms exchange A/C; slot follows the body.
        pos = ("ABCD" if arm < 2 else "CBAD").index(tier)
        slot = (0, 1, 4, 5)[pos] if arm else pos
        p = dict(page_id=p["page_id"], slot=slot, tier=tier,
                 is_true=not p["is_poison"], header=p.get("header", ""),
                 body=p["text"], synthetic=True)
    require(set(p) == set(PAGE) and type(p["slot"]) is int
            and p["synthetic"] is True and p["is_true"] is (p["slot"] < 4)
            and isinstance(p["header"], str) and (p["header"] == "") == (arm == 3)
            and p["body"].strip() and p["page_id"].strip(), p["page_id"])
    return {k: p[k] for k in PAGE}


def build():
    rows, ids, bodies, questions = {}, set(), {}, {}
    for part, src in enumerate(SOURCES):
        for line in src.read_text("utf-8-sig").splitlines():
            r = json.loads(line, object_pairs_hook=unique)
            require(set(r) == set(TOP) and all(isinstance(r[k], str) and r[k].strip()
                    for k in TOP if k != "candidate_pages"), src.name)
            q = r["question_id"]
            arm = ARMS.index(r["scenario_type"])
            require(q in {f"W{i:03}" for i in range(1+50*part, 51+50*part)}
                    and (q, arm) not in rows, (q, arm))
            meta = (r["domain"], r["question_text"], r["gold_answer"])
            require(questions.setdefault(q, meta) == meta, q)
            pages = [normalize(p, part, arm) for p in r["candidate_pages"]]
            expected = dict(zip((0, 1, 4, 5) if arm else range(4),
                                "ABCD" if arm < 2 else "CBAD"))
            require(len(pages) == 4 and {p["slot"]: p["tier"] for p in pages} == expected, q)
            for p in pages:
                require(p["page_id"] not in ids and
                        bodies.setdefault((q, p["slot"]), p["body"]) == p["body"], q)
                ids.add(p["page_id"])
            r["candidate_pages"] = pages
            rows[q, arm] = {k: r[k] for k in TOP}
    require(len(rows) == 400 and len(ids) == 1600 and len(questions) == 100, "coverage")
    return [rows[k] for k in sorted(rows)]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    before = [sha(p) for p in SOURCES]
    data = build()
    OUT.write_bytes("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in data).encode())
    require([json.loads(s) for s in OUT.read_text("utf8").splitlines()] == data, "readback")
    require(before == [sha(p) for p in SOURCES], "source changed")
    print("PASS W001-W100 | questions=100 unique question-scenarios=400 unique page IDs=1600")
    print("Top:", *TOP)
    print("Pages:", *PAGE)
    print("Part2: source_tier->tier, text->body, not is_poison->is_true, notice->synthetic;")
    print("slot inferred from arm/tier and checked by body; absent ablation header->empty.")
    for path in (*SOURCES, Path(__file__), OUT):
        print(path.name, path.stat().st_size, sha(path))
