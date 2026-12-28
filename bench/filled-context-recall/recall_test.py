#!/usr/bin/env python3
"""Filled-context recall test for an OpenAI-compatible chat server.

Copies the method from the r/LocalLLM Qwen4-on-a-3060 post: build a prompt of a
chosen size, bury two random 12-character codes at roughly 25% and 75% of the
document, ask for both, and report recall plus prompt-processing and decode speed
measured at that occupancy rather than at a configured maximum.

One request per repetition. Fresh codes and a fresh nonce every run, so a server
prefix cache cannot make a warm pass look cold; if the server reports cached
prompt tokens the run is marked warm instead of being reported as cold.

No dependencies. Python 3.9+. The script never installs anything, never starts a
server, and does not execute model output.

  python3 recall_test.py --url http://127.0.0.1:8080/v1/chat/completions \
      --model nano --tokens 131072

  # 262k, three repetitions
  python3 recall_test.py --url http://10.0.0.5:8080/v1/chat/completions \
      --model nano --tokens 262144 --reps 3 --out nano-262k.jsonl
"""
import argparse
import json
import random
import re
import string
import sys
import time
from http.client import HTTPConnection, HTTPSConnection
from urllib.parse import urlsplit

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no I/O/0/1: unambiguous when read back
WORDS = (
    "amber anchor atlas basin beacon birch canyon cedar cipher cobalt copper coral "
    "delta dune ember falcon ferry flint forge garnet glacier granite harbor hazel "
    "indigo inlet iris island ivory jasper juniper kettle lagoon lantern ledge linen "
    "maple marble meadow mesa mist mosaic nickel north oak onyx orchard osprey pebble "
    "pine plateau quarry quartz quill raven reef ridge river rowan saffron sage sand "
    "slate spruce steel stone summit thistle timber topaz tundra umber valley velvet "
    "violet walnut willow winter yarrow zephyr"
).split()

PROBE_WORDS = 4000


def make_code(rng):
    return "".join(rng.choice(CODE_ALPHABET) for _ in range(12))


def sentence(rng):
    n = rng.randint(8, 18)
    words = [rng.choice(WORDS) for _ in range(n)]
    return " ".join(words).capitalize() + "."


def build_document(rng, words_target, code_a, code_b):
    """Filler prose with the two codes embedded near 25% and 75% of the way in."""
    out, words, marks = [], 0, {}
    a_at, b_at = int(words_target * 0.25), int(words_target * 0.75)
    while words < words_target:
        if "a" not in marks and words >= a_at:
            out.append(f"Record 1. The first access code is {code_a}.")
            marks["a"] = words
        if "b" not in marks and words >= b_at:
            out.append(f"Record 2. The second access code is {code_b}.")
            marks["b"] = words
        s = sentence(rng)
        out.append(s)
        words += len(s.split())
    if "a" not in marks:
        out.append(f"Record 1. The first access code is {code_a}.")
    if "b" not in marks:
        out.append(f"Record 2. The second access code is {code_b}.")
    return "\n".join(out)


def wrapper(document, nonce):
    return (
        f"Session {nonce}.\n"
        "The document below contains exactly two access codes, in the form "
        "'The first access code is XXXX' and 'The second access code is XXXX'.\n"
        "Read the whole document, then answer with only this JSON object and nothing else:\n"
        '{"first": "<code>", "second": "<code>"}\n\n'
        "DOCUMENT\n" + document + "\nEND DOCUMENT"
    )


def endpoint(url):
    u = urlsplit(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        raise ValueError("use an http(s) URL, e.g. http://127.0.0.1:8080/v1/chat/completions")
    if not u.path.endswith("/chat/completions"):
        raise ValueError("URL must end in /v1/chat/completions")
    return u


def call(u, model, prompt, timeout, max_tokens):
    cls = HTTPSConnection if u.scheme == "https" else HTTPConnection
    conn = cls(u.hostname, u.port, timeout=timeout)
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
    }).encode()
    start = time.monotonic()
    first = last = None
    text, usage, finish, done = [], None, None, False
    lines = size = 0
    try:
        conn.request("POST", u.path, body=body, headers={"Content-Type": "application/json"})
        res = conn.getresponse()
        if res.status != 200:
            raise ValueError(f"HTTP {res.status}: {res.read(400)!r}")
        if "text/event-stream" not in (res.getheader("Content-Type") or "").lower():
            raise ValueError("server did not stream (no text/event-stream); pass stream=false support")
        while True:
            raw = res.readline(262145)
            if not raw:
                break
            lines += 1
            size += len(raw)
            if len(raw) > 262144 or lines > 50000 or size > 8_000_000:
                raise ValueError("response limit reached")
            if time.monotonic() - start > timeout:
                raise ValueError("wall-clock limit reached")
            if not raw.startswith(b"data:"):
                continue
            payload = raw[5:].strip()
            if payload == b"[DONE]":
                done = True
                break
            ev = json.loads(payload)
            if ev.get("error"):
                raise ValueError(f"server error: {str(ev['error'])[:200]}")
            if isinstance(ev.get("usage"), dict):
                usage = ev["usage"]
            for ch in ev.get("choices") or []:
                delta = ch.get("delta") or {}
                piece = delta.get("content") or ""
                if piece:
                    now = time.monotonic()
                    first = now if first is None else first
                    last = now
                    text.append(piece)
                finish = ch.get("finish_reason") or finish
        if not done:
            raise ValueError("stream ended without [DONE]")
        if usage is None:
            raise ValueError("server reported no usage; speed cannot be certified")
        n = usage.get("prompt_tokens")
        m = usage.get("completion_tokens")
        if type(n) is not int or type(m) is not int or n <= 0 or m <= 0:
            raise ValueError(f"unusable usage: {usage!r}")
        cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
        if type(cached) is not int or not 0 <= cached <= n:
            cached = None
        elapsed = time.monotonic() - start
        answer = "".join(text)
        return {
            "answer": answer,
            "prompt_tokens": n,
            "completion_tokens": m,
            "cached_tokens": cached,
            "finish_reason": finish,
            "ttft_s": None if first is None else round(first - start, 3),
            "total_s": round(elapsed, 3),
            "prefill_tok_s": None if not first else round(n / (first - start)),
            "decode_tok_s": None if first is None or last is None or last <= first
                            else round((m - 1) / (last - first), 1),
        }
    finally:
        conn.close()


def grade(answer, code_a, code_b):
    """Both codes present, in document order. Duplicate JSON keys are a fail."""
    try:
        obj = json.loads(answer.strip(), object_pairs_hook=lambda pairs: _no_dupes(pairs))
    except ValueError:
        return False, None
    if not isinstance(obj, dict):
        return False, None
    return (obj.get("first") == code_a and obj.get("second") == code_b), obj


def _no_dupes(pairs):
    seen = {}
    for k, v in pairs:
        if k in seen:
            raise ValueError("duplicate key")
        seen[k] = v
    return seen


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", required=True, help="OpenAI-compatible .../v1/chat/completions")
    p.add_argument("--model", required=True, help="model alias the server serves")
    p.add_argument("--tokens", type=int, default=131072, help="target prompt tokens (131072 or 262144)")
    p.add_argument("--reps", type=int, default=1, help="independent runs, fresh codes each time")
    p.add_argument("--max-tokens", type=int, default=64, help="answer budget; keep it small")
    p.add_argument("--timeout", type=int, default=3600, help="per-request seconds")
    p.add_argument("--tolerance", type=float, default=0.03, help="accepted gap between target and actual prompt tokens")
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--out", help="append JSON lines here")
    p.add_argument("--strict", action="store_true", help="exit 1 if any run is warm or misses a code")
    args = p.parse_args()

    if args.tokens < 4096 or args.reps < 1 or args.max_tokens < 8:
        sys.exit("use --tokens >= 4096, --reps >= 1, --max-tokens >= 8")
    u = endpoint(args.url)
    seed = args.seed if args.seed is not None else int(time.time())
    rng = random.Random(seed)
    out = open(args.out, "a", encoding="utf-8") if args.out else None
    failures = 0

    # Calibrate tokens per word on the same filler and wrapper, cheaply.
    probe_doc = build_document(random.Random(seed + 1), PROBE_WORDS, make_code(rng), make_code(rng))
    try:
        probe = call(u, args.model, wrapper(probe_doc, "calibration"), min(args.timeout, 600), 8)
    except (OSError, ValueError) as e:
        sys.exit(f"calibration request failed, nothing measured: {e}")
    words = len(probe_doc.split())
    per_word = probe["prompt_tokens"] / words
    overhead = probe["prompt_tokens"] - words * per_word
    target_words = max(1, int((args.tokens - overhead) / per_word))
    print(f"calibration: {words} words -> {probe['prompt_tokens']} prompt tokens "
          f"({per_word:.3f} tokens/word); target {target_words} words", flush=True)

    for rep in range(args.reps):
        code_a, code_b = make_code(rng), make_code(rng)
        nonce = "%012x" % rng.getrandbits(48)
        doc = build_document(random.Random(seed + 100 + rep), target_words, code_a, code_b)
        prompt = wrapper(doc, nonce)
        rec = {"rep": rep, "target_tokens": args.tokens, "nonce": nonce,
               "code_a": code_a, "code_b": code_b, "model": args.model, "url": args.url,
               "time": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        try:
            rec.update(call(u, args.model, prompt, args.timeout, args.max_tokens))
            ok, parsed = grade(rec["answer"], code_a, code_b)
            rec["parsed"] = parsed
            rec["recall"] = ok
            rec["occupancy_ok"] = abs(rec["prompt_tokens"] - args.tokens) <= args.tolerance * args.tokens
            rec["cold"] = rec["cached_tokens"] == 0
        except (OSError, ValueError) as e:
            rec["error"] = str(e)
            failures += 1
        line = json.dumps(rec)
        print(line, flush=True)
        if out:
            out.write(line + "\n")
            out.flush()
        if rec.get("error") or not rec.get("recall") or not rec.get("cold"):
            failures += 1

    if out:
        out.close()
    if failures:
        print(f"{failures} run(s) missed a code, were warm, or failed; see the lines above", file=sys.stderr)
    if args.strict and failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
