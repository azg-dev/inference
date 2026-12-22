# Muse Glimmer 1.5 30B: Unsloth Studio vs Basalt on one RTX 5090

**Ready for a box run. No GPU measurements yet.** This tests the two stacks as you would use them, not just their kernels. Unsloth's `UD-Q4_K_XL` comes from Meta's INT4 checkpoint; Basalt's pack comes from Meta's NVFP4 checkpoint. The default drafters and KV implementations differ too. Report a **stack** winner, not a quantization or engine-only winner.

## Set up the two arms

Use one Linux guest and one RTX 5090. Record driver, OS, free VRAM, temperatures, clocks/power limit and exact build versions. Leave the daily Basalt install alone. Select only the 5090 (use its GPU UUID in `CUDA_VISIBLE_DEVICES` before starting either test process; Basalt sees it as GPU 0). Stop other jobs on that card first, with the operator's approval. Run only one test server at a time, one slot, one request in flight, and no other prompt/agent traffic.

| Arm | Target and draft | How to launch |
| --- | --- | --- |
| `unsloth-auto` | Studio `UD-Q4_K_XL` with the default `dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf` sidecar when Auto chooses it | Studio build containing [Auto DFlash2 merge #24487](https://github.com/unslothai/unsloth/pull/24487) (`98fec1f5fe9cefcead437a11fa533002e9f0ea85`) or later. Load `unsloth/Muse-Glimmer-1.5-30B-GGUF`, choose `UD-Q4_K_XL`, Auto speculation, one slot and the cap below. Set Q8_0 K/V if supported; record actual formats. Copy the resolved llama-server command (redact secrets) and verify its actual GPU layers, slot cap, `--spec-type draft-dflash`, and sidecar. If Auto falls back to ngram or lowers the cap, record why; the run cannot count as a DFlash2 pair at that cap. |
| `basalt-dflash` | `Muse-Glimmer-1.5-30B-NVFP4.basalt`, embedded NVFP4 DFlash2 | Separate tagged [Basalt v0.10.0](https://github.com/jesdga95/basalt/tree/v0.10.0) build (`a4cfc94f798402d9895a55a68fdd3fafcc6ec429`). Verify the [pack SHA-256 on the model card](https://huggingface.co/jesdga/Muse-Glimmer-1.5-Basalt). Launch as below. |

```bash
# Repeat with CAP set to 262144 only after the 64K gate passes.
CAP=65536
/path/to/basalt/bin/basalt serve /path/to/Muse-Glimmer-1.5-30B-NVFP4.basalt \
  --gpu 0 --host 127.0.0.1 --port 8080 --max-context "$CAP" --max-running 1 --kv int8 --spec 16
```

Use the loopback OpenAI-compatible endpoint of each arm and fetch the exact model ID via `GET /v1/models`. If Studio's API proxy strips llama-server `timings`, use the locally bound llama-server child from the *same Studio-managed launch*, if reachable with the local API key; label this as direct child, not proxy timing. Otherwise preserve the Studio launch and scrape matching server-side request summaries from its logs. Do not expose ports or disable auth to get counters. If required metrics remain unavailable, publish the validated metrics with that gap, not a fabricated split or zero draft acceptance.

## Run the matched prompts

| Stage | Configured cap on both | Actual prompt-token targets |
| --- | ---: | --- |
| smoke / short / 64K | 65,536 | 1,024 (smoke), 8,192, 32,768, 63,488 |
| long (after both pass) | 262,144 | 250,000 |
| optional, separately gated | 524,288 | 500,000 |

Each cell has two synthetic workloads (chat and code), five distinct paired repeats, identical messages across arms. Fixed single-user-turn text, greedy, thinking off, same 256-token output ceiling, no tools or images. The filler is intentionally synthetic; this tests occupied-context speed, not long-context retrieval quality. Run a distinct untimed warmup to settle kernels each time you start an engine. Keep caches cold *per measured prompt*; the fixture varies its early prefix and requests no prompt cache, but native cache behavior must still be checked. Persistent across-request caching or a silent context shift invalidates a cold row. The keys and input are synthetic; don't add personal prompts.

Start with Basalt to generate the immutable input bundle using its reference tokenizer (server must have the model loaded); keep and reuse the **same** bundle for both sides:

```bash
cd bench/muse-glimmer-studio-ab
python3 probe.py prepare --base http://127.0.0.1:8080 \
  --occupied 1024 8192 32768 63488 --trials 5 > /tmp/glimmer-fixtures.jsonl
# Start small. Substitute the model ID returned for the active server.
python3 probe.py run --base http://127.0.0.1:8080 --model YOUR_MODEL_ID \
  --arm basalt-dflash --cap 65536 --occupied 1024 --fixtures /tmp/glimmer-fixtures.jsonl \
  > /tmp/basalt-smoke.jsonl
```

Repeat the smoke with `--arm unsloth-auto`, its actual `--base` and `--model`, and a different output file. Some Studio installs need a local key: supply `GLIMMER_BENCH_KEY` through your usual secure local mechanism (not in commands or results). For measured 64K-stage work use `--occupied 8192 32768 63488`. Alternate engine order by block across the stages/runs and record the order. For each higher stage regenerate once with only that stage's longer `--occupied` target, and pass the same higher cap and fixture file to both engines. Watch for OOM, fallback, truncation, context shifts, or offload. Record failures rather than silently lowering one side. Promote 512K only if both arms work at 262K with the intended modes; rerun independent fit checks at 512K.

## What counts and what to commit

- Check the prompt SHA-256 matches for each pair. Verify reported effective cap is identical with one slot. Actual occupied prompt count must be within `max(192, 0.5% of target)` **and** paired counts must agree within that tolerance. Counts include chat formatting. Check raw logs for zero reuse where API cache details are absent; never silently treat missing as zero. Reject truncation/shift and unexpected reasoning. A `length` finish at 256 is allowed and must be labeled. Do not directly compare total generation times for materially unequal output lengths; report lengths and decode rates. Spot-check generated text for coherence and do not run model-generated code on your host.
- Save server prefill milliseconds and tokens/sec, server decode milliseconds and tokens/sec, client TTFT (first streamed content or reasoning), and client total wall time through stream end. TTFT includes queuing/API overhead and is **not** prefill. Record offered and accepted draft tokens (ratio = accepted / offered; zero offers or missing counts = N/A), actual speculation mode, finish reason, generated tokens, and peak GPU memory (sample with `nvidia-smi`) plus any CPU/offload. Counters use each engine's own draft policy; don't treat equal acceptance percentages as equal work. The probe preserves raw `usage` and `timings` for auditing.
- Report medians and individual run spread by arm × occupied prompt × workload, with valid pair count out of five. If only one arm runs or falls back, list the failure/mode difference, not a head-to-head winner. For a draft-off control, rerun the same cells with Basalt `--spec 0` and Studio's explicit no-spec setting verified in the child command. Turning Auto DFlash off alone can leave ngram on. Keep controls separate. Optional closer matched-weight follow-up: Unsloth's NVFP4 target + NVFP4 drafter vs Basalt NVFP4 with fixed draft-off first. Unsloth still has a Q8_0 embedding conversion, so that is not bit-for-bit engine isolation.
- Put a scrubbed results note next to this README as `results-YYYY-MM-DD.md` with versions, GPU and launch settings, actual mode, run counts, failures and links to safe evidence. If publishing JSONL, review it for hostnames, tokens, paths, machine IDs, and private content first. Do not commit weights, fixture data, keys, unreviewed logs or private prompts. Suggested row: `arm | workload | cap | median prompt tokens | valid pairs | median prefill ms / tok/s | median decode ms / tok/s | median TTFT ms | median wall ms | accepted / proposed | peak MiB | notes`.

## Source notes

- [Unsloth's Glimmer guide](https://unsloth.ai/docs/models/muse-glimmer): quant and sidecar differences. [Auto PR #24487](https://github.com/unslothai/unsloth/pull/24487): 5090 baseline and fit/fallback rules. [GGUF model card](https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF): record the exact revision and local SHA-256 on the box.
- [Basalt PR #3307](https://github.com/jesdga95/basalt/pull/3307) and [tagged model guide](https://github.com/jesdga95/basalt/blob/v0.10.0/docs/models/museglimmer.md): native support and DFlash/KV settings. [Pack card](https://huggingface.co/jesdga/Muse-Glimmer-1.5-Basalt): embedded drafter and file checksum.
- Related, not a substitute: [stock llama.cpp vs Basalt long-context runbook](../../docs/glimmer-basalt-llamacpp-long-context.md).
