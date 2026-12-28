# Filled-context recall test

One file, no dependencies, runs against any OpenAI-compatible chat server. It copies the measurement method from the r/LocalLLM post about Qwen4-35B on a 12 GB 3060: build a prompt of a chosen size, bury two random 12-character codes at roughly 25% and 75% of the document, ask for both, and report recall with prompt-processing and decode speed measured **at that occupancy** instead of at a configured maximum.

Written for Mistral 5 Nano on a 5090, but nothing in it is model-specific.

```sh
python3 recall_test.py --url http://127.0.0.1:8080/v1/chat/completions --model nano --tokens 131072
python3 recall_test.py --url http://<box>:8080/v1/chat/completions --model nano --tokens 262144 --reps 3 --out nano-262k.jsonl
```

## What one run does

1. **Calibration request.** Sends about 4,000 words of the same filler to learn this server's tokens per word, then sizes the real document so the prompt lands on `--tokens`. Cheap, and it keeps the target honest across tokenizers.
2. **One measured request.** Fresh random codes and a fresh `Session <nonce>` line every run, so no prefix cache can serve the prompt.
3. **Reports** one JSON line: `recall` (both codes, in document order), `prompt_tokens`, `cached_tokens`, `cold`, `occupancy_ok`, `ttft_s`, `total_s`, `prefill_tok_s`, `decode_tok_s`, `finish_reason`, and the answer.

`prefill_tok_s` is `prompt_tokens / time to first content token`, so it includes queueing and network. `decode_tok_s` is `(completion_tokens - 1) / (last token - first token)`, measured at the client. Both are comparable across engines on the same machine and link; neither is the engine's own internal rate.

## What it refuses to do

- **No usage, no number.** If the server does not return `prompt_tokens` and `completion_tokens`, the run stops instead of estimating.
- **No warm runs passed off as cold.** If the server reports `cached_tokens > 0`, the line is marked `"cold": false` and counted as a failure.
- **No prose grading.** The answer must be the JSON object asked for; a sentence that happens to contain both codes fails, which is the point of asking for exact output.
- It never installs anything, never starts a server, and never executes model output.

## What it does not test

- **Fresh process per tier.** The post used a new process for each context size. This script cannot restart your server; run `--reps 1` per server start if you want that, and concatenate the JSONL files.
- **Real reasoning.** Two buried codes measure retrieval at depth. They say nothing about answer quality, tool use or coding.
- **Per-token latency.** Only time to first token and total decode are measured; no inter-token series, no p95.
- **Engine internals.** For a server-side prefill or decode figure, read the engine's own log next to this.
- **Prefill at 262k in one shot** on engines that chunk prompts internally: the reported rate is end-to-end for the whole prompt, whatever the engine did inside.

`test_recall.py` runs the script against a mock server: correct answer, swapped codes, prose answer, warm cache, missing usage, and two repetitions with independent codes. `python3 -m unittest -v test_recall.py`.
