"""Offline client tests. No socket or provider credentials needed."""
import json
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
