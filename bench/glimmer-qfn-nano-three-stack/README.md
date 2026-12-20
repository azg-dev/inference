# Long-context three-stack test: Strata QFN, Pyroclast Nano, Basalt Glimmer

One card and one worker per arm. Test cold prompt processing and visible correctness near 262K before judging decode. This compares **usable stacks**, not just engines or GPU architectures; OS, tokenizer, quant, memory placement, hardware and speculative decoding differ. It does not replace the running QFN/Nano A/B or the pinned Glimmer Basalt-vs-llama.cpp trial.

| Arm | Setup | Current status |
| --- | --- | --- |
| `qfn-strata-xtx` | One RX 7900 XTX, Linux HIP, Strata v0.2.9, ISTA-DASLab Qwen3.8-Flash-Next 125B-A6B IQ3_S, accounted host experts | Pinned, documented; local runtime pending. Prefer the known-tested tagged build, not an unreviewed faster fork. |
| `nano-pyroclast-xtx` | One RX 7900 XTX, native Windows HIP, Pyroclast source snapshot; author's modified NemoChonk Nano 95B MXFP4_MOE/Q8_0 with host experts | **Held for provenance and isolation.** The kit will not launch or send a request to this arm. There is no verified Linux baseline or silent replacement. See [supply-chain.md](supply-chain.md). |
| `glimmer-basalt-5090` | One RTX 5090, Linux CUDA, Basalt v0.10.0 stock Muse Glimmer 1.5 30B NVFP4, INT8 KV | Pinned, documented; local runtime pending. |

Exact engine/model refs and expected SHA-256s are in [arms.json](arms.json). The QFN GGUF is split and needs roughly 77.9 GiB total on disk before any engine conversion; that is neither GPU allocation nor minimum host RAM. Basalt and Strata profiles intentionally start draft-off. If later testing native DFlash 2 or QFN MTP, make a separate settings receipt (and draft artifact fingerprint, or the whole pinned Basalt pack hash when the draft is embedded), then rerun both stages. Keep all generation settings and placement stable within each lane. Do not claim matching effort labels across architectures; set short non-thinking behavior where supported, record effective behavior, and treat differences as stack effects. The probe requests temperature zero, no tools, max 256 generated tokens, not identical engine arithmetic.

## What the literature does and doesn't say

- **QFN:** the [single-XTX Strata A/B report](https://github.com/Niko1221/Strata/issues/5113) gives **3,060 prefill / 68.4 decode tok/s** around 250K for the official engine 0.1.55 with IQ3_S and drafting, and **3,174 / 82.7** for a separate RDNA3 fork. Those are source-reported, not baseline expectations for draft-off, and the fork is not the default here.
- **Nano:** the [Pyroclast author](https://github.com/AlienTekOrigin/Pyroclast) reports **3,734 / 133.8 tok/s** paired at 16,361 actual input on Windows with 96 GB RAM, and a separate [249,554-token read](https://github.com/AlienTekOrigin/Pyroclast/blob/main/docs/bench-results/2026-12-20-pictures-and-long-chat/README.md) in **100.9 s** with all three facts retrieved. There is no paired long decode value there. These are modified-checkpoint source results, not results for stock Nano or a Linux port. Do not choose infrastructure based on them alone.
- **Glimmer:** [Basalt's community submission](https://github.com/jesdga95/basalt/pull/3555) reports **259,750 actual input / 56.4 s cold TTFT**, 268.3 decode, NVFP4/INT8/DFlash2, one 575 W 5090 in its reported load. Different prompt, settings and memory profile. That motivates the long-cap lane without predicting the ranking.

## Run only ready arms, when the rig is idle

1. Use the upstream [Strata v0.2.9](https://github.com/Niko1221/Strata/releases/tag/v0.2.9) docs/setup reference and already reviewed exact one-card HIP QFN build, or the existing [Basalt Linux Glimmer runbook](../../docs/glimmer-basalt-llamacpp-long-context.md). Verify identity and binaries against the [review](supply-chain.md). Basalt config should use alias `glimmer-three-stack-lab`, one visible 5090, `kv: int8`, `spec: 0`, `prompt-cache: 0`, one slot, a 16,384 cap first, and a separate auth key file. For Strata use the exact reviewed IQ3_S two-shard input configuration, single gfx1100, one slot, INT8 KV, draft off and model ID observed locally from its `/v1/models`; use the tagged CLI/locally reviewed config. Do not reuse a production port or blindly use a setup script. Bind to loopback, one idle local process, no exposed endpoint. Check legacy endpoint usage fields during preflight; if cold cached-token counts are not emitted, this client cannot certify that arm and the result remains unscored until resolved.
2. From this directory load the [profile example](profile.example.json) and fill fields **from observed evidence**. `rig_id` is a private identifier for the same rig across stages; `settings_id` is the SHA-256 of your redacted settings record excluding the planned context-cap change (include model paths/placements, driver, power, draft, template, and quant). Actual cap, hashes and placement need log/readback, not just config. Set `local_preflight_passed` only after startup, 1 GPU/slot, correct weights and an independent short protocol smoke. Don't include key contents, private host paths or sensitive tickets in published receipts.
3. Generate the **same synthetic prompt bytes** for the active arms and keep its oracle separate. Calibrate locally before the long timed run using trusted native tokenizer/log data. The row counts below are starting points, not token claims; trim or extend one shared fixture then freeze it. Aim for ~10K input at smoke and 250–260K at long; accepted actual rendered ranges are 8,000–16,128 and 245,000–261,888. If tokenizers put one arm outside the range, do not silently use a different prompt and rank it. Document a noncomparable cell, or generate a fresh shared fixture.

```sh
python3 probe.py fixture --rows 600 --seed 3141 --prompt small.txt --oracle small-oracle.json
python3 probe.py run --stage smoke --profile profile-smoke.json --port 18162 \
  --prompt small.txt --key-file "$LAB_KEY_FILE" --out small-result.json
python3 probe.py receipt-id small-result.json
python3 probe.py grade --receipt small-result.json --oracle small-oracle.json --fit small-fit.json
```

The port is an example; use your isolated local port, not a live service. Key file is optional only for an approved auth-free isolated test. The [fit example](fit.example.json) starts false and requires a separate human review of load, prefill and decode logs: card UUID, placement, observed VRAM minimum, RAM/cgroup, no paging, and a bound evidence ID. On failure capture the reason and stop, never swap quants, drop input or enable spill silently. Keep timeout or rejected receipts in the denominator, separately classified. The one-GiB sampled headroom is a conservative lab threshold, not a hardware minimum.

4. Before any long request, require a passing small result on that arm with the **same engine, binary, settings, rig and draft**. After the cap change, recheck placement and free memory on the idle rig. Move to 262,144 only after that startup review. Run one engine at a time. The long request is blocked without the smoke receipt, oracle and fit review. The same grader independently checks exact visible three-location retrieval and carton-count arithmetic. Neither hidden reasoning nor an open port counts as a pass.

```sh
python3 probe.py fixture --rows 15000 --seed 8917 --prompt long.txt --oracle long-oracle.json
python3 probe.py run --stage long --profile profile-long.json --port 18162 \
  --prompt long.txt --key-file "$LAB_KEY_FILE" --out long-result.json \
  --smoke small-result.json small-oracle.json small-fit.json
python3 probe.py grade --receipt long-result.json --oracle long-oracle.json --fit long-fit.json
```

## Report without mixing metrics

- **Cold lane:** after known startup, full new prompt, zero reused prompt tokens confirmed in streamed usage or no grade. Record actual prompt/output tokens, server PP tok/s if exposed, client first generated and first visible times, total client time, physical card/OS, and GPU/host/disk placement. A parsed timing label is optional evidence, not equivalent to wall-clock PP. If strings arrive in bursts, don't infer per-token latency from the chunk count.
- **Warm lane:** measure a subsequent short edit on the identical session separately only after confirming the reused-prefix count from engine logs. Report cached and newly read tokens, TTFT and total separately; this client grades only cold runs. Separate cold model load (startup and initial experts) from cold conversation prefix. Repeat and alternate as rigs allow; publish medians only among comparable successful receipts, not the best outlier.
- **Correctness and task time:** keep the synthetic retrieval/arithmetic oracle hidden from each engine. For real coding, use the same small benign parser/refactor ticket in clean copies and the same private acceptance tests. Measure elapsed time from task submission until tests verify success, plus turns/retries and failures. No automated tool, generated code or test is run by this probe. A high decode rate or correct synthetic answer is not a coding win.
- Use [results-template.md](results-template.md). Row comparison needs the same fixture fingerprint and lane label. Record actual occupied context and any meaningful token-count difference. If Pyroclast remains held, report two pending/measurable lanes and one held, not a three-way winner. Do not plan 512K as part of this first test.

Offline checks: `python3 -B -m unittest discover -s bench/glimmer-qfn-nano-three-stack -v` from the repo root. Source and fixture/protocol checks only: no weights, GPUs, engines, build, deployment or user system changes were performed for this kit.
