"""Mock-server tests for recall_test.py. No GPU, no real model."""
import json
import re
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

SCRIPT = "recall_test.py"
STATE = {"mode": "correct", "cached": 0, "usage": True}


def tokens_for(text):
    # deterministic stand-in for a tokenizer: ~4 characters per token
    return max(1, len(text) // 4)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        prompt = body["messages"][0]["content"]
        codes = re.findall(r"access code is ([A-Z2-9]{12})", prompt)
        if STATE["mode"] == "correct":
            answer = json.dumps({"first": codes[0], "second": codes[1]})
        elif STATE["mode"] == "wrong":
            answer = json.dumps({"first": codes[1], "second": codes[0]})
        elif STATE["mode"] == "prose":
            answer = f"The first code is {codes[0]} and the second is {codes[1]}."
        else:
            answer = "{}"
        n, m = tokens_for(prompt), max(1, tokens_for(answer))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Connection", "close")
        self.end_headers()
        def send(obj):
            self.wfile.write(b"data: " + json.dumps(obj).encode() + b"\n\n")
            self.wfile.flush()
        send({"choices": [{"delta": {"content": answer}}]})
        send({"choices": [{"delta": {}, "finish_reason": "stop"}]})
        if STATE["usage"]:
            send({"choices": [], "usage": {"prompt_tokens": n, "completion_tokens": m,
                                           "prompt_tokens_details": {"cached_tokens": STATE["cached"]}}})
        self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()


class RecallTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, kwargs={"poll_interval": 0.01})
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/v1/chat/completions"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()

    def run_script(self, *extra):
        return subprocess.run([sys.executable, SCRIPT, "--url", self.url, "--model", "mock",
                               "--tokens", "8192", "--max-tokens", "32", "--seed", "7", *extra],
                              capture_output=True, text=True, timeout=180)

    def last_record(self, proc):
        lines = [l for l in proc.stdout.splitlines() if l.startswith("{")]
        self.assertTrue(lines, proc.stdout + proc.stderr)
        return json.loads(lines[-1])

    def test_correct_answer_is_cold_and_scored(self):
        STATE.update(mode="correct", cached=0, usage=True)
        p = self.run_script()
        self.assertEqual(p.returncode, 0, p.stderr)
        r = self.last_record(p)
        self.assertTrue(r["recall"], r)
        self.assertTrue(r["cold"], r)
        self.assertTrue(r["occupancy_ok"], r)
        self.assertEqual(r["parsed"], {"first": r["code_a"], "second": r["code_b"]})
        self.assertGreater(r["prompt_tokens"], 8000)
        self.assertGreater(r["prefill_tok_s"], 0)
        self.assertEqual(r["finish_reason"], "stop")
        self.assertIn("calibration:", p.stdout)

    def test_swapped_codes_fail(self):
        STATE.update(mode="wrong", cached=0, usage=True)
        r = self.last_record(self.run_script())
        self.assertFalse(r["recall"], r)

    def test_prose_answer_fails(self):
        STATE.update(mode="prose", cached=0, usage=True)
        r = self.last_record(self.run_script())
        self.assertFalse(r["recall"], r)
        self.assertIsNone(r["parsed"])

    def test_warm_prefix_is_flagged_not_hidden(self):
        STATE.update(mode="correct", cached=5000, usage=True)
        r = self.last_record(self.run_script())
        self.assertFalse(r["cold"], r)
        self.assertTrue(r["recall"], r)

    def test_missing_usage_stops_before_reporting_a_number(self):
        STATE.update(mode="correct", usage=False, cached=0)
        p = self.run_script()
        self.assertNotEqual(p.returncode, 0, p.stdout)
        self.assertIn("no usage", p.stderr)
        self.assertNotIn("prefill_tok_s", p.stdout)

    def test_reps_give_independent_codes(self):
        STATE.update(mode="correct", cached=0, usage=True)
        p = self.run_script("--reps", "2")
        recs = [json.loads(l) for l in p.stdout.splitlines() if l.startswith("{")]
        self.assertEqual(len(recs), 2)
        self.assertNotEqual(recs[0]["code_a"], recs[1]["code_a"])
        self.assertNotEqual(recs[0]["nonce"], recs[1]["nonce"])
        self.assertTrue(all(r["recall"] and r["cold"] for r in recs))


if __name__ == "__main__":
    unittest.main(verbosity=2)
