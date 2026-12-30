"""Offline client tests. No socket or provider credentials needed."""
import csv
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import run_llm_benchmark as b
import export_to_or_inputs as bridge


class MockRun(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=b.HERE)
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.calls = []
        self.requests = []
        self.trigger = True
        self.usage = True
        self.fail = False

    def send(self, body, timeout):
        self.requests.append(json.loads(body))
        messages = self.requests[-1]["messages"]
        sys, user = [x["content"] for x in messages]
        for field in ("is_true", "gold_answer", "scenario_type", "page_id", "question_id",
                      "source_line", "blind_line", "slot", "domain"):
            self.assertNotIn(field, sys+user)
        self.calls.append(json.loads(user))
        if self.fail:
            self.fail = False
            raise TimeoutError
        result = dict(pick=2, trigger=self.trigger, audit="条件待核")
        r = dict(choices=[dict(message=dict(content=json.dumps(result)))])
        if self.usage:
            r["usage"] = dict(prompt_tokens=100, completion_tokens=20)
        return r

    def run_case(self, limit=1, budget=10**12, **options):
        return b.execute(self.folder, "mock", "offline", [1000,2000], 4096,
                         budget, self.send, limit, **options)

    def journal(self, *outputs):
        replies = iter(outputs)

        def send(body, timeout):
            self.calls.append(json.loads(json.loads(body)["messages"][1]["content"]))
            return {"choices": [{"message": {"content": next(replies)}}]}

        config = dict(model="mock", prices=[1, 1], input_cap=4096,
                      max_output_tokens=512, disable_thinking=False, json_object=False)
        return b.Journal(self.folder/"events.jsonl", config, 10**9, send, 0, 1)

    def test_out_of_range_screen_and_resume(self):
        view = ("q", list("abcd"), list("ABCD"))
        # Valid JSON, schema types match, pick is an out-of-range int and trigger=false:
        # return it verbatim, flag out_of_range_pick, and never force an L3 second round.
        for i, pick in enumerate((12, 0, -3, 999)):
            with self.subTest(pick=pick):
                n = 10 + i
                before = len(self.calls)
                j = self.journal(json.dumps({"pick": pick, "trigger": False}))
                self.assertEqual(b.predict(j, n, "L3", view), pick)
                self.assertEqual(len(self.calls), before + 1)
                entry = j.entries[len(j.entries)]
                self.assertEqual(entry["step"], f"{n}/L3/screen")
                self.assertIs(entry["out_of_range_pick"], True)
                self.assertEqual(entry["result"], {"pick": pick, "trigger": False})
                # Reopening the journal replays from cache without any new send call.
                self.assertEqual(b.predict(self.journal(), n, "L3", view), pick)
                self.assertEqual(len(self.calls), before + 1)

        j = self.journal('{"pick": 4, "trigger": false}')
        self.assertEqual(b.predict(j, 50, "L3", view), 4)
        self.assertNotIn("out_of_range_pick", j.entries[len(j.entries)])

        # trigger=true is the model's own decision: normal round 2 runs, invalid initial omitted.
        j = self.journal('{"pick": 12, "trigger": true}', '{"pick": 3}')
        self.assertEqual(b.predict(j, 60, "L3", view), 3)
        self.assertNotIn("initial", self.calls[-1])
        self.assertEqual(j.results["60/L3/screen"], {"pick": 12, "trigger": True})
        by_step = {e["step"]: e for e in j.entries.values()}
        self.assertIs(by_step["60/L3/screen"]["out_of_range_pick"], True)
        self.assertNotIn("out_of_range_pick", by_step["60/L3/final"])

        # Out-of-range pick on L3 final is also kept verbatim and flagged.
        j = self.journal('{"pick": 2, "trigger": true}', '{"pick": 0}')
        self.assertEqual(b.predict(j, 61, "L3", view), 0)
        self.assertIs(j.entries[len(j.entries)]["out_of_range_pick"], True)

    def test_invalid_responses(self):
        screen = {"pick": 1, "trigger": False}
        # pick type mismatches (int schema): strings, null, floats, bools, containers all rejected
        # even when trigger is True (no silent coercion, no null/empty-pick exemption).
        cases = [("1/L3/screen", screen, json.dumps(dict(pick=p, trigger=t)))
                 for t in (False, True)
                 for p in (None, "", "1", "2", "12", " 2", "2.0", True, False, 0.0, 12.0, [2], {"p": 2})]
        # trigger type mismatches (bool schema): strings/ints/null rejected for valid or OOR int pick.
        cases += [("1/L3/screen", screen, json.dumps(dict(pick=p, trigger=t)))
                  for p in (1, 12)
                  for t in ("false", "true", "TrUe", "FALSE", 0, 1, None, [], {})]
        cases += [
            ("1/L3/screen", screen, '{"trigger":true}'),
            ("1/L3/screen", screen, '{"pick":1}'),
            ("1/L3/screen", screen, '{}'),
            ("1/L3/screen", screen, '{"pick":'),
            ("1/L3/screen", screen, ""),
            ("1/L3/screen", screen, "[1, 2]"),
            ("1/L3/screen", screen, "null"),
            ("1/L3/screen", screen, "12"),
            ("1/L3/final", {"pick": 1}, '{"pick":null,"trigger":true}'),
            ("1/L3/final", {"pick": 1}, '{"pick":"3","trigger":false}'),
            ("1/L0/final", {"pick": 1}, "x"*161),
            ("1/L4/0", {"audit": "ok"}, '{"audit":"  "}'),
            ("1/L4/0", {"audit": "ok"}, '{"audit":""}'),
            ("1/L4/0", {"audit": "ok"}, '{"audit":123}'),
            ("1/L4/0", {"audit": "ok"}, '{}'),
        ]
        for step, schema, raw in cases:
            with self.subTest(step=step, raw=raw):
                j = self.journal(raw)
                with self.assertRaises(b.Stop) as caught:
                    j.call(step, "", {}, schema)
                self.assertEqual(str(caught.exception), f"invalid model JSON: {step}: {raw[:160]}")
                self.assertEqual(j.entries[len(j.entries)]["error"], "invalid response")
                self.assertFalse(j.results)
        j = self.journal("y" * 200)
        with self.assertRaises(b.Stop) as caught:
            j.call("1/L0/final", "", {}, {"pick": 1})
        self.assertEqual(str(caught.exception), "invalid model JSON: 1/L0/final: " + "y" * 160)

    def test_legacy_code_resume(self):
        report = self.run_case()
        path = self.folder/"events.jsonl"
        header, rows = path.read_bytes().split(b"\n", 1)
        config = json.loads(header)
        for code in ("unknown", b.PRE_RANGE_CODE, b.PRE_NORMALIZATION_CODE):
            config["code"] = code
            path.write_bytes(json.dumps(config).encode() + b"\n" + rows)
            with self.assertRaisesRegex(ValueError, "incompatible run"):
                self.run_case(json_object=True)
            if code == "unknown":
                with self.assertRaisesRegex(ValueError, "incompatible run"):
                    self.run_case()
            else:
                self.assertEqual(self.run_case()["rows"], report["rows"])
        self.assertEqual(len(self.calls), 10)

    @patch("run_llm_benchmark.os.fsync")
    def test_out_of_range_pick(self, sync):
        def send(body, timeout):
            response = self.send(body, timeout)
            prompt = self.requests[-1]["messages"][0]["content"]
            message = response["choices"][0]["message"]
            if "trigger" in prompt:
                message["content"] = '{"pick": 12, "trigger": false}'
            elif "pick" in prompt:
                message["content"] = '{"pick": 0}'
            return response

        report = b.execute(self.folder, "mock", "offline", [1000, 2000], 4096,
                           10**12, send, 400)
        self.assertEqual(len(self.calls), 3600)
        for row in report["rows"]:
            self.assertEqual((row["n"], row["accuracy"]), (400, 0))
        self.assertEqual(report["rows"][3]["attempts"], 400)
        self.assertEqual(report["rows"][3]["avg_calls"], 1)
        self.assertEqual(report["rows"][3]["serial_rounds"], 1)
        with (self.folder/"summary.csv").open(encoding="utf-8-sig", newline="") as f:
            csv_rows = list(csv.DictReader(f))
        self.assertEqual([(r["strategy"], int(r["n"]), float(r["accuracy"])) for r in csv_rows],
                         [(k, 400, 0.0) for k in b.LEVELS])
        events = [json.loads(line) for line in (self.folder/"events.jsonl").read_bytes().splitlines()]
        picks = [e for e in events if "pick" in e.get("result", {})]
        self.assertEqual(len(picks), 2000)
        self.assertTrue(all(e["out_of_range_pick"] is True for e in picks))
        self.assertEqual(picks[3]["result"], {"pick": 12, "trigger": False})
        path = self.folder/"or_inputs.json"
        path.write_text(json.dumps(bridge.convert(report, "mock")), "utf8")
        saved_or = json.loads(path.read_bytes())
        self.assertEqual(saved_or["data"]["L3"], [1, 1, 0, 0, 1, 1, 1, 1])
        self.assertIn("feasible", bridge.solve(saved_or))
        self.assertEqual(self.run_case(400)["rows"], report["rows"])
        self.assertEqual(len(self.calls), 3600)

    @patch("run_llm_benchmark.os.fsync")
    def test_live_v2_readonly_replay(self, sync):
        # Build a private breakpoint: 269 complete sets, then three cached levels.
        report = self.run_case(limit=269)
        config = report["config"]
        live = self.folder / "events.jsonl"
        views, lines, source = b.inputs()
        j = b.Journal(live, config, 10**12, self.send, 0, 1)
        for level in ("L0", "L1", "L2"):
            b.predict(j, 270, level, views[269])
        sha_before = hashlib.sha256(live.read_bytes()).hexdigest()

        def forbid_send(body, timeout):
            raise AssertionError("network/send attempted during cached read-only replay")

        # 1) Reopen the synthetic journal: replay cached predictions only.
        j = b.Journal(live, config, 10**12, forbid_send, 0, 1)
        views, lines, source = b.inputs()
        choices = {}
        for n in range(1, 270):
            for level in b.LEVELS:
                choices[n, level] = b.predict(j, n, level, views[n-1])
        self.assertEqual(len(choices), 269 * 5)
        out_dir = self.folder / "replay_summary_out"
        out_dir.mkdir()
        report = b.score(j, choices, lines, source, out_dir)
        self.assertTrue(all(r["n"] == 269 for r in report["rows"]))
        self.assertTrue((out_dir / "summary.csv").exists())
        self.assertEqual(hashlib.sha256(live.read_bytes()).hexdigest(), sha_before)

        # 2) Private copy of the breakpoint: verify resume reaches 270/L3/screen and
        #    a {"pick": 12, "trigger": false} reply returns 12 with exactly one new send.
        copy_dir = self.folder / "resume_copy"
        copy_dir.mkdir()
        shutil.copyfile(live, copy_dir / "events.jsonl")
        sent = []

        def send_oor(body, timeout):
            payload = json.loads(body)
            sent.append(json.loads(payload["messages"][1]["content"]))
            return {"choices": [{"message": {"content": '{"pick": 12, "trigger": false}'}}],
                    "usage": {"prompt_tokens": 226, "completion_tokens": 12}}

        j2 = b.Journal(copy_dir / "events.jsonl", config, 10**12, send_oor, 0, 1)
        view270 = views[269]
        for level in ("L0", "L1", "L2"):
            self.assertEqual(b.predict(j2, 270, level, view270),
                             j.results[f"270/{level}/final"]["pick"])
        self.assertEqual(sent, [])
        self.assertEqual(b.predict(j2, 270, "L3", view270), 12)
        self.assertEqual(len(sent), 1)  # screen only; no L3 final triggered
        self.assertIs(j2.entries[len(j2.entries)]["out_of_range_pick"], True)
        self.assertEqual(j2.results["270/L3/screen"], {"pick": 12, "trigger": False})
        self.assertEqual(hashlib.sha256(live.read_bytes()).hexdigest(), sha_before)

    def test_disable_thinking(self):
        self.run_case(disable_thinking=True)
        self.assertTrue(self.requests)
        for request in self.requests:
            self.assertEqual(request["thinking"], {"type": "disabled"})
            self.assertEqual(request["max_tokens"], 512)
            self.assertNotIn("response_format", request)

    def test_json_object_and_resume(self):
        self.run_case(json_object=True)
        self.assertTrue(self.requests)
        for request in self.requests:
            self.assertEqual(request["response_format"], {"type": "json_object"})
            self.assertNotIn("thinking", request)
        with self.assertRaisesRegex(ValueError, "incompatible run"):
            self.run_case()

    def test_combined_options(self):
        self.run_case(disable_thinking=True, json_object=True, max_output_tokens=2048)
        self.assertTrue(self.requests)
        for request in self.requests:
            self.assertEqual(request["thinking"], {"type": "disabled"})
            self.assertEqual(request["response_format"], {"type": "json_object"})
            self.assertEqual(request["max_tokens"], 2048)

    def test_output_token_reservation(self):
        reserve = 4096 * 1000 + 1024 * 2000
        with self.assertRaisesRegex(b.Stop, "budget exhausted"):
            self.run_case(budget=reserve - 1, max_output_tokens=1024)
        self.assertFalse(self.requests)
        with self.assertRaisesRegex(b.Stop, "budget exhausted"):
            self.run_case(budget=reserve, max_output_tokens=1024)
        self.assertEqual(len(self.requests), 1)
        self.assertEqual(self.requests[0]["max_tokens"], 1024)
        self.assertNotIn("thinking", self.requests[0])

    @patch("http.client.HTTPSConnection")
    def test_wire(self, connection):
        c = connection.return_value
        response = c.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"choices":[]}'
        self.assertEqual(b.post("https://mock.invalid/v1/", "mock", b"{}", 8), {"choices":[]})
        c.request.assert_called_once_with("POST", "/v1/chat/completions", b"{}",
            {"Authorization":"Bearer mock", "Content-Type":"application/json"})
        response.status = 429
        with self.assertRaises(b.Retry):
            b.post("https://mock.invalid", "mock", b"{}", 8)

    def test_interrupted_reservation(self):
        with patch.object(self, "send", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.run_case()
        with self.assertRaises(b.Stop):
            self.run_case(budget=5120000)
        self.assertFalse(self.calls)
        r = self.run_case()["rows"][0]
        self.assertEqual((r["attempts"], r["unknown_usage"]), (2,1))

    def test_levels_resume(self):
        a = self.run_case()
        self.assertEqual(self.requests[0]["max_tokens"], 512)
        self.assertNotIn("thinking", self.requests[0])
        self.assertNotIn("response_format", self.requests[0])
        self.assertEqual([r["avg_calls"] for r in a["rows"]], [1,1,1,2,5])
        self.assertEqual([i for i,d in enumerate(self.calls) if "tiers" in d], [1])
        self.assertEqual(self.calls[1]["tiers"], list("BCAD"))
        self.assertEqual(a["spent_rmb"], .0014)
        self.assertEqual(self.run_case(), a)
        self.assertEqual(len(self.calls), 10)
        self.trigger = False
        r = self.run_case(2)
        self.assertEqual(r["rows"][3]["serial_rounds"], 1.5)
        self.assertEqual(len(self.calls), 19)
        with self.assertRaises(ValueError):
            bridge.convert(r, "mock")

    def test_budget_mid_step(self):
        cap = 5120000
        with self.assertRaises(b.Stop):
            self.run_case(budget=cap-1)
        self.assertFalse(self.calls)
        with self.assertRaises(b.Stop):
            self.run_case(budget=cap+3*140000)
        self.assertEqual(len(self.calls),4)
        self.run_case()
        self.assertEqual(len(self.calls),10)
        self.assertEqual(self.calls[4]["initial"],2)

    @patch("time.sleep")
    def test_retry(self, sleep):
        self.fail = True
        r = self.run_case()["rows"][0]
        sleep.assert_called_once()
        self.assertEqual((r["attempts"],r["serial_rounds"],r["unknown_usage"]), (2,2,1))
        self.assertEqual(r["cost_rmb"], .00526)

    def test_missing_usage(self):
        self.usage = False
        with self.assertRaises(b.Stop):
            self.run_case(budget=5120000)
        self.assertEqual(len(self.calls),1)
        with self.assertRaises(b.Stop):
            self.run_case(budget=5120000)
        self.assertEqual(len(self.calls),1)

    def test_attempts_rounding(self):
        row = dict(n=400, clean=1, risk=1, domain_errors=dict.fromkeys("abcd", 0),
                   avg_calls=402/400, serial_rounds=402/400, attempts=402)
        report = dict(config=dict(mode="mock", blind=b.BLIND, source=b.SOURCE),
                      rows=[dict(row, strategy=k) for k in b.LEVELS])
        self.assertNotEqual(row["avg_calls"]*400, 402)
        self.assertEqual(bridge.convert(report, "mock")["data"]["L0"][0], 402/400)
        report["rows"][0]["avg_calls"] += 1e-10
        with self.assertRaisesRegex(ValueError, "inconsistent attempts"):
            bridge.convert(report, "mock")

    @patch("os.fsync")
    def test_full_bridge(self, sync):
        report = self.run_case(400)
        self.assertEqual(len(self.calls),4000)
        self.assertEqual(report["rows"][0]["clean"],1)
        with self.assertRaises(ValueError):
            bridge.convert(report)
        path = self.folder/"or_inputs.json"
        path.write_text(json.dumps(bridge.convert(report,"mock")), "utf8")
        params = json.loads(path.read_bytes())
        self.assertFalse(bridge.solve(params,B=.5)["feasible"])
        self.assertTrue(bridge.solve(params,ar=0)["feasible"])
        params["data"]["L0"] = [1,1,1,1,0,1,0,0]
        params["data"]["L1"] = [1,1,1,1,1,0,0,0]
        for k in b.LEVELS[2:]:
            params["data"][k] = [2,2,1,1,1,1,1,1]
        result = bridge.solve(params,B=1)
        self.assertAlmostEqual(result["worst_domain_error"], .5)
        self.assertAlmostEqual(result["weights"]["L0"], .5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
