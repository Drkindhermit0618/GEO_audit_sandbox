"""Offline integration tests. No credentials, network or persistent run."""
import io
import json
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_position_swap_set as build
from run_position_swap import api, execute
from analyze_position_swap import analyze, markdown


class LiveSnapshot(unittest.TestCase):
    def test_replay(self):
        import summarize_live as live
        reports = json.loads((live.HERE / "position_swap_live_summary.json").read_bytes())
        self.assertEqual(live.render(reports), (live.HERE / "position_swap_live_analysis.md").read_text("utf8"))
        paths = [live.HERE / f"swap_{m}_position01" for m in ("ds", "qwen", "glm4")]
        if all(p.exists() for p in paths):
            self.assertEqual(analyze(paths), reports)
        expected = [((14,46,70,34), 1, 0, 5), ((20,68,88,78), 1, 0, 3),
                    ((92,66,72,62), 142/146, 4, 2)]
        for r, (rates, share, l0, l1) in zip(reports[:-1], expected, strict=True):
            self.assertEqual(len(r["tests"]), 24)
            high = [x for x in r["table"] if x["domain"]=="ALL" and x["level"]=="L1"]
            self.assertEqual([x["error_rate"] for x in high[1:]], [v/100 for v in rates])
            self.assertEqual(high[0]["fake_given_error"], share)
            for level, count in (("L0", l0), ("L1", l1)):
                self.assertEqual(sum(x["significant"] for x in r["tests"]
                                     if x["metric"]=="error" and x["level"]==level), count)
        first = {x["domain"]: (x["n"], x["error_rate"]) for x in reports[2]["table"]
                 if x["level"]=="L1" and x["position"]==1}
        self.assertEqual(first["finance_payment"], (13, 1))
        self.assertEqual(first["medical_health"], (12, 1))
        pooled = [x for x in reports[-1]["table"] if x["domain"]=="ALL"]
        self.assertEqual([x["error_rate"] for x in pooled[1:5]], [v/150 for v in (40,38,20,11)])
        self.assertEqual(pooled[5]["error_rate"], 355/600)
        self.assertEqual(pooled[5]["fake_given_error"], 351/355)


class Swap(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "one"
        self.calls = []
        guard = patch.object(api, "post", side_effect=AssertionError("network"))
        guard.start()
        self.addCleanup(guard.stop)

    def send(self, body, timeout):
        payload = json.loads(body)
        data = json.loads(payload["messages"][1]["content"])
        self.calls.append((payload, data))
        pick = 1 if "tiers" in data else -7
        return dict(choices=[dict(message=dict(content=json.dumps(dict(pick=pick))))],
                    usage=dict(prompt_tokens=100, completion_tokens=8))

    def test_balance(self):
        rows = build.load()
        self.assertEqual(rows, build.generate())
        self.assertEqual(Counter(r["position"] for r in rows), dict.fromkeys(range(1, 5), 50))
        domains = Counter(r["domain"] for r in rows if r["position"] == 1)
        self.assertEqual(sorted(domains.values()), [12, 12, 13, 13])

    def test_alignment(self):
        src = {r[0]: r[1:] for g in build.pool().values() for r in g}
        seen = defaultdict(list)
        for r in build.load():
            q, pages, tiers, truth = src[r["qid"]]
            self.assertEqual(q, r["question"])
            self.assertEqual([t for t in r["tiers"] if t != "A"], [t for t in tiers if t != "A"])
            self.assertEqual(r["tiers"][r["position"]-1], "A")
            for i, tier in enumerate(r["tiers"]):
                self.assertEqual(r["pages"][i], pages[tiers.index(tier)])
                self.assertEqual(i+1 in r["correct"], truth[tiers.index(tier)])
            seen[r["qid"]].append(r["position"])
        self.assertEqual(len(seen), 50)
        for positions in seen.values():
            self.assertEqual(sorted(positions), [1, 2, 3, 4])

    def test_resume_and_blinding(self):
        opts = dict(disable_thinking=True, json_object=True)
        execute(self.path, self.send, limit=2, **opts)
        with self.assertRaisesRegex(ValueError, "incomplete"):
            analyze([self.path])
        with self.assertRaisesRegex(ValueError, "incompatible"):
            execute(self.path, self.send, limit=3)
        execute(self.path, self.send, limit=3, **opts)
        self.assertEqual(len(self.calls), 6)
        for i, (payload, data) in enumerate(self.calls):
            self.assertEqual(set(data), {"pages", "question"} | ({"tiers"} if i%2 else set()))
            self.assertEqual(payload["thinking"]["type"], "disabled")
            self.assertEqual(payload["response_format"]["type"], "json_object")

    def test_budget(self):
        for budget, count in [(1, 0), (4224000, 1)]:
            with self.assertRaises(api.Stop):
                execute(self.path, self.send, budget=budget)
            self.assertEqual(len(self.calls), count)
        execute(self.path, self.send, limit=1)
        self.assertEqual(len(self.calls), 2)
        with self.assertRaises(ValueError):
            execute(self.path, self.send, budget=500000000)

    def test_full_analysis_and_range(self):
        self.assertEqual(execute(self.path, self.send)[0], 400)
        self.assertEqual(len(self.calls), 400)
        log = (self.path / "events.jsonl").read_bytes().splitlines()
        self.assertEqual(json.loads(log[2])["result"]["pick"], -7)
        self.assertTrue(json.loads(log[2])["out_of_range_pick"])
        other = self.path.parent / "two"
        execute(other, self.send, model="second")
        first, second, pooled = analyze([self.path, other])
        self.assertEqual(first["table"], second["table"])
        self.assertEqual(len(first["table"]), 50)
        self.assertEqual(pooled["table"][0]["n"], 400)
        self.assertFalse(pooled["tests"])
        for row in first["table"]:
            if row["level"] == "L0":
                self.assertEqual((row["invalid"], row["error_rate"], row["fake_rate"]),
                                 (row["n"], 1, 0))
            elif row["position"] == 1:
                self.assertEqual(row["fake_given_error"], 1)
            else:
                self.assertEqual(row["fake_rate"], 0 if row["position"] else .25)
        self.assertEqual(len(first["tests"]), 24)
        for t in first["tests"]:
            if t["metric"] == "fake" and t["level"] == "L1" and t["pair"].startswith("1"):
                self.assertEqual(t["p"], 2**-49)
                self.assertTrue(t["significant"])
            if t["level"] == "L0":
                self.assertEqual(t["holm"], 1)
        with redirect_stdout(io.StringIO()) as out:
            markdown([first])
        self.assertIn("|ALL|L1|1|50|100.00%|100.00%|", out.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
