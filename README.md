# Inference

Main index for my local-inference boxes: what runs where, and the forks behind each setup.

| Box | Cards | Role |
|---|---|---|
| Main rig | RTX 5090 32 GB + RTX 5060 Ti 16 GB, 128 GB RAM | Daily driver, Basalt |
| Standalone | RTX 3080 10 GB (Ampere) | Small-model / offload experiments |
| RDNA3 box | RX 7900 XTX 24 GB (gfx1100) | AMD engine testing |

Engine-by-GPU benchmark matrix (sourced community rows): [gpu-engine-compare](https://azjhf-dev.github.io/gpu-engine-compare) ([repo](https://github.com/azjhf-dev/gpu-engine-compare)).

RTX 5090 32 GB: [engines that run on it](docs/5090.md), with QEngine, the measured Basalt numbers on this box, and the full list of personal forks and mirrors.


[Community benchmark watchlist](docs/community-benchmark-watchlist.md): provisional claims, source caveats, and what would count as a comparable rerun. Separate from tested results.

Benchmark replications: [DaisyRose-27B vs Qwen3.8-27B](docs/daisyrose-bbw-replication.md) - extract of the Bob-Bench Wide video run plus a runnable replica pack ([bench/daisyrose-replica](bench/daisyrose-replica)); needs runs on the 5090 / 7900 XTX.

RTX 4070 Laptop / Ryzen 9 7940HS: [PolyStrata vs Basalt Ada A/B kit](docs/4070m-basalt-ada.md#polystrata-vs-basalt-ada-4070-laptop--7940hs-trial) staged and fixture-tested, no laptop results.

Dec 18 source trials: [Caldera on gfx1100, Radiance on dual MI50, and Basalt v0.7.3 host-KV A/B](docs/infer-trials-2026-12-18.md). Staged and checked offline; no hardware runs.

Dec 19: [Basalt L0xRE-KV-inspired host admission](docs/basalt-l0xre-host-kv-port.md), isolated Qwen4 port project through Jan 19. CPU budget prototype passed tests; no CUDA or rig results yet.

Dec 19: [Basalt switch and A/B: v0.6.2 QFN vs v0.9.0 Nano](docs/basalt-qfn-nano-switch-ab.md). Isolated pins, rollback and CPU-tested latency probe; rig validation pending.

Dec 21: [Glimmer and Nano on one RTX 5090 (k3s)](docs/basalt-k3s-glimmer-nano-swap.md). Single-pod sequential swap kit; offline checks passed, GPU and k3s run pending.

Dec 21: [Glimmer 1.5 Basalt vs llama.cpp on Linux, 262K first](docs/glimmer-basalt-llamacpp-long-context.md). One 5090, independent 512K gates; hardware checks pending.

Dec 21: [Three-stack cold-context test: XTX Strata QFN vs XTX Pyroclast Nano vs 5090 Basalt Glimmer](bench/glimmer-qfn-nano-three-stack/README.md). 262K target, smoke and fit gates; Pyroclast held for provenance and isolation. No hardware runs.

Dec 21: [One-shot C++ coding and 3D scene visual-QA eval](bench/cpp-one-shot-scene-eval/README.md). Original test fixtures and small editable-camera preview; offline checks passed, no model runs.

Dec 22: [Muse Glimmer 1.5: Unsloth Studio vs Basalt on one RTX 5090](bench/muse-glimmer-studio-ab/README.md). GPU results pending.

Own-host voice client: [Hermes Gadget SDK / Waveshare 1.75C source evaluation](docs/hermes-gadget-charm-evaluation.md), experimental, hardware unverified.

Volta lab reference: [12× V100 SXM2 DeepSeek V4.1 Flash 1214](docs/volta-12x-amplify-reference.md), author-reported only; revisit if low-cost JB power becomes available.

## RTX 5090 + RTX 5060 Ti

Basalt is the main engine here ([fork](https://github.com/azjhf-dev/basalt)).

- **Current setup: two models at once, one per card.** Qwen3.8-Flash-Next as ISTA GSQ-RCO
  IQ3_S on the 5090, Inkling 2 Mini on the 5060 Ti. Guide, pack-conversion steps and the
  dual-server launcher: [basalt @ qfn-iq3s-5090-inkling2-5060ti](https://github.com/azjhf-dev/basalt/tree/qfn-iq3s-5090-inkling2-5060ti).
- **Swift vs base Inkling 2 Mini head-to-head** on the 5060 Ti: does the Swift fine-tune really
  cut thinking tokens at flat quality? A/B harness (tokens-to-answer, tok/s, loop markers) on the
  same branch - [swift-inkling2-headtohead](https://github.com/azjhf-dev/basalt/blob/qfn-iq3s-5090-inkling2-5060ti/docs/models/swift-inkling2-headtohead.md).
  Needs a run on the box.
- **Tenet Inkling 2 Mini Unslop on the 5060 Ti** (~103 tok/s decode reported, self-reported by
  the packager): native .basalt pack, replication plan on the same branch -
  [tenet-inkling2-5060ti-replication](https://github.com/azjhf-dev/basalt/blob/qfn-iq3s-5090-inkling2-5060ti/docs/models/tenet-inkling2-5060ti-replication.md).
  Needs a run on the box.
- **Dual-card Qwen3.8-Flash-Next** (both cards on one model): prefill crash fix on
  [fix-qwen4exp-mmq-preload](https://github.com/azjhf-dev/basalt/tree/fix-qwen4exp-mmq-preload),
  verified 8/8 on this box (~642-660 tok/s at 512K ctx / 128). Measured: 5090 alone 240 tok/s,
  5090 + 5060 Ti 360 tok/s (NVFP4).
- **Runtime LoRA** for Basalt (Harness-style adapters): [lora-adapter](https://github.com/azjhf-dev/basalt/tree/lora-adapter).
- **Inkling 2 Mini** design doc + scaffolding: [inkling2-mini](https://github.com/azjhf-dev/basalt/tree/inkling2-mini)
  (upstream v0.6.0 now runs it natively, including 64-way batching on one 5090).
- **ERNIE 5.5 Flash port**: [ernie55-flash-port](https://github.com/azjhf-dev/basalt/tree/ernie55-flash-port).
- **DeepSeek V4.1 Flash pruned-experts**: [deepseek41-pruned-experts](https://github.com/azjhf-dev/basalt/tree/deepseek41-pruned-experts).
- **vLLM fork** (FP8 W8A16 for SM120): [vllm @ inkling2-mini-sm120-fp8](https://github.com/azjhf-dev/vllm/tree/inkling2-mini-sm120-fp8).
- **HyperInkling for Blackwell**: [HyperInkling @ blackwell-sm120](https://github.com/azjhf-dev/HyperInkling/tree/blackwell-sm120).
- **NInfer QAD converter override**: [ninfer-qad](https://github.com/azjhf-dev/ninfer-qad).

## RTX 3080 10 GB (Ampere)

- **Qwen3.8-Flash-Next IQ3_S on Strata**: community-proven usable on this exact class of box
  (>40 tok/s bursts with 64 GB DDR4, experts on disk; 8 GB VRAM data points too).
  Numbers and sources: [docs/3080.md](docs/3080.md).
- **Tundra, a Strata rebuild for Ampere**: prebuilt Linux/Windows builds for `sm_86`/`sm_80` that take plain
  GGUFs, `--offload ram|nvme` and `--tp`. Every published number is a 3090 24 GB; the 3080 is listed as
  "compact quant plus RAM offload" with no 10 GB result, and the binaries are not audited here.
  Same page: [docs/3080.md](docs/3080.md#tundra-a-strata-rebuild-for-ampere-2026-12-26).
- **Inkling 2 Mini on 10 GB: llamAmpere v0.8 vs atomic-engine head-to-head** - llamAmpere's
  `--preset 10ink` + new 3.7 bpw small-card file is the front-runner (author-measured 86 tok/s
  decode at ~100K prompts on a 3090 Ti capped to 10 GB); the SSD-streaming fork
  ([atomic-engine @ inkling2-cuda-ampere](https://github.com/azjhf-dev/atomic-engine/tree/inkling2-cuda-ampere),
  est. 5-10 tok/s) drops to fallback for low-RAM boxes. Plan, evidence and one-command bench:
  [docs/3080-llamampere-vs-atomic-engine.md](docs/3080-llamampere-vs-atomic-engine.md).
  Not yet run on the card.

- **Qwen4-35B-A3B on an 8 GB card via Avalon** (r/ROCm post, 2026-12-10, vetted 2026-12-10): author
  measured 71 tok/s decode / ~1.8-2.0k tok/s prefill at 19K prompt, 41 tok/s at 250K, on a rented RTX 3060 Ti 8 GB
  (262K ctx, 5.09 bpw hybrid, experts in RAM, MTP drafting; one run each, author-reported, not replicated here).
  Engine: [freriadoc/Avalon](https://github.com/freriadoc/Avalon) (MIT, 565 stars, since 2026-10, no advisories, no release binaries);
  model: [freriadoc/Qwen4-35B-A3B-Avalon-GGUF](https://huggingface.co/freriadoc/Qwen4-35B-A3B-Avalon-GGUF) (GGUF, no pickle files).
  Closest to this 10 GB card; needs a run here. Source: [r/ROCm thread](https://www.reddit.com/r/ROCm/comments/1yh06ui/).

## RX 7900 XTX (gfx1100)

- **Engine comparison for Qwen3.8-27B (dense)**: Hipfire fastest at 8K-64K, Strata second,
  llama.cpp baseline, Avalon not in this race. Full numbers and sources: [docs/gfx1100.md](docs/gfx1100.md).
- **Pyroclast** ([repo](https://github.com/AlienTekOrigin/Pyroclast)): Rust + HIP engine for RDNA 3, one card, five MoE
  families (Nano 95B, Qwen4-35B, Glimmer, Flash-Next, DeepSeek V4.1). Developer's own runs on one 7900 XTX: Qwen4 4-bit
  298 tok/s, 1.90x Avalon, but parity at 32K. Noncommercial licence, Windows first with a community Linux port, no dense
  27B row, no safety read yet: [docs/gfx1100.md](docs/gfx1100.md#pyroclast-moe-families-not-the-dense-27b-ranking).
- **Inkling 2 Mini on RDNA3**: launch profile on [lucebox @ rdna3-7900xtx](https://github.com/azjhf-dev/lucebox/tree/rdna3-7900xtx);
  engine leaderboard repo azjhf-dev/inkling2-mini-7900xtx (private, parked pending ROCm-box tests).
- **Avalon** ([repo](https://github.com/azjhf-dev/Avalon)): Inkling 2 Mini arch + per-head-mask flash
  attention for CUDA and HIP (RDNA3 at upstream parity, needs a ROCm box to test) on
  [inkling2-mini](https://github.com/azjhf-dev/Avalon/tree/inkling2-mini) and
  [inkling2-upstream-sync-1124](https://github.com/azjhf-dev/Avalon/tree/inkling2-upstream-sync-1124).
- **Watch: Carnelian** ([android-imdad/Carnelian](https://github.com/android-imdad/Carnelian)) - unproven,
  19 stars as of 2026-12-10. Fork of [Niko1221/Strata](https://github.com/Niko1221/Strata); under the
  100-star bar, so watching stars and activity before any adoption.

## EXL3 engines (ExLlamaV3 format)

Checked 2026-12-01. EXL3 is CUDA-first, so this applies to the 5090 and the 5060 Ti 16 GB;
nothing here is run on the boxes yet. Surfaced via an r/LocalLLaMA post on the Inkling 2 Mini
quants below.

- **ExLlamaV3** ([turboderp-org/exllamav3](https://github.com/turboderp-org/exllamav3), MIT,
  created 2025-04, ~1.9k stars, maintained by turboderp): the engine behind the EXL3 trellis
  format. Latest release **v1.6.7** (2026-11-13); Inkling 2 Mini support needs **v1.6.8, not
  yet released** - use the `dev` branch (head 58ae302, 2026-11-29) until then.
- **TabbyAPI** ([theroyallab/tabbyAPI](https://github.com/theroyallab/tabbyAPI), AGPL-3.0,
  ~1.5k stars): the standard OpenAI-compatible server front end for ExLlamaV3.
- **Inkling 2 Mini EXL3 quants** ([turboderp/Inkling-2-Mini-exl3](https://huggingface.co/turboderp/Inkling-2-Mini-exl3),
  published 2026-11-28 by the ExLlamaV3 author): SC quants at 2.10 / 2.60 / 3.10 / 3.60 / 4.10 /
  5.10 bpw, card requires v1.6.8 or `dev`. The 26B MoE at 4-5 bpw should sit comfortably on the
  5060 Ti 16 GB; untested. Fresh upload (141 downloads at check) - treat as experimental until
  community runs confirm quality.
- **tqLLM** ([turbo-tan/tqllm](https://github.com/turbo-tan/tqllm), Apache-2.0, created
  2026-10-02, 159 stars, active; latest tag v1.9.4, main at 61d5f42 2026-11-26): C++ CUDA/Metal
  engine that also loads EXL3 folders (trellis kernels credited to ExLlamaV3). EXL3 paths:
  Qwen3.8-27B on NVIDIA 16 GB+ (both cards here in principle) and GLM-5.3-Flash /
  MiniMax-M3.1-Flash on one 128 GB GB10 (not these boxes). Its published 5060 Ti / 3090 numbers
  are for its own TurboQuant formats, **not EXL3** - no EXL3 5060 Ti speed figures published
  anywhere yet. All numbers author-reported.
- **Adoption flags**: ExLlamaV3 + TabbyAPI are the established pair (multi-year, ~1.9k / ~1.5k
  stars). tqLLM is unproven: two months old, effectively one author, self-reported benchmarks.
- **Supply chain**: light check only. ExLlamaV3 compiles CUDA/C++ extensions at install,
  TabbyAPI is Python on top. tqLLM also ships release binaries - prefer building from the tagged
  source. No binary audit or hash verification done.
- **RDNA3 note**: EXL3 on the 7900 XTX is unproven (ExLlamaV3 has a `dev_rocm_test` branch).
  The only gfx1100 EXL3 numbers so far are the dual-7900-XTX fork rows on
  [gpu-engine-compare](https://azjhf-dev.github.io/gpu-engine-compare) (single r/ROCm source).

## Notes

- Forks stay forks: fixes are not sent upstream by default.
- Nothing here is GPU-tested unless a section says so; most branches are compile/CPU-checked
  and wait on runs on the boxes above.

## Staged inference experiments

- **Fish Realtime1-Mini + S2-Pro:** author-reported 30.2/31.8 GiB at 64K on an R9700; 5090 component tests only. Sanitized local client landed, separate GPU backend still unverified. [Fit and progress note](docs/fish-realtime1-mini-parley.md).

- **Dual 16 GiB Tesla V100 (NInfer-Volta):** pinned Qwen4 TP2 development with per-rank memory budgeting and host PLE. Design only; no two-card fit or speed claims. [Project log](docs/dual-v100-ninfer-volta.md).

- **Formic V2 Flash (comparison candidate only):** custom `.fe8` weights require Formic Nest; this is not a Basalt pack or support claim. Vendor speed reports differ, and no 5060 Ti or 262K result is verified. [Candidate note](docs/formic-v2-flash-candidate.md), [engine fork](https://github.com/azg-dev/Formic-Nest), [separate model card](https://huggingface.co/Ulycorp/Formic-V2-Flash).

- **Sophontic Geometric Reasoner 124M (v1.0.0):** partial CPU-only reproduction of a
  synthetic MiniBench subset (95 published pairs, 190/190 answers correct, with outputs
  byte-identical to the archive) plus 36 fresh L3 same-family pairs (72/72 correct). A
  small check across different task families scored 9/14. This is a narrow result,
  not general-reasoning evidence. No Android or phone speed, memory, or compatibility
  test was run; the roughly 622 MiB checkpoint is a candidate for device-specific
  testing, not proof of mobile fit or performance. [Test scope and rerun caveats](docs/sophontic-124m-cpu-reproduction.md); [v1.0.0 release](https://github.com/SophonticAI/Geometric-Reasoner-124M/releases/tag/v1.0.0).
- **Separate PDHyperMix reference, not the custom Qwen4 swarm:** the [3080 short-context branch](https://github.com/azg-dev/PDHyperMix-Strata-gfx906/tree/3080-short-context) and [smoke guide](https://github.com/azg-dev/PDHyperMix-Strata-gfx906/blob/3080-short-context/docs/3080-short-context-smoke.md) document a text-only CUDA-prefill / dual-MI50 HIP-decode test based on the Qwen3.8-Flash-Next IQ3_S reference. `bash -n` and `git diff --check` passed; it has not been built or GPU-tested, so there is no local performance result.
- **Qwen4-35B-A3B NVFP4 workflow:** use the [Basalt-native BF16-to-calibrated-NVFP4 workflow](docs/qwen4-35b-a3b-three-way-basalt-test.md#nvfp4-workflow-recommendation) by default. That note records the community-reported NVIDIA ModelOpt repack comparison and keeps the untouched NVIDIA-export route marked unverified, per-model, and subject to benchmarking before adoption. The three-way test plan remains separate from this default workflow.
- [Shifter on 680M and 780M](docs/shifter-radeon-igpu.md): separate source pins for the two Radeon iGPU paths.
- [Qwen4 Unbound v1.4 on Basalt](docs/qwen4-unbound-v1.4.md): opt-in single-GPU A/B plan; hardware run pending.
- **Nonhuman v1.2 coding-agent prompt skill (vetted, author numbers only):** ~620-token system-prompt skill claiming ~30% lower DeepSeek 1214 API cost on 16 SWE-Bench Pro hard tasks. Static audit clean; published raw data recomputes exactly (0.696x cost, 13/16 vs 12/16 solved); author-reported, n=1 per arm, not replicated here, no live run (paid API, no spend authorized). Trial-only as an opt-in prompt. Mirror + audit: [azg-dev/nonhuman](https://github.com/azg-dev/nonhuman); notes: [docs/nonhuman-skill-vetting.md](docs/nonhuman-skill-vetting.md).
- **DeepSeek 1214 Unix runbook eval:** does a short Unix runbook around hosted DeepSeek V4.1 Flash 1214 beat the plain model on six deterministic offline Unix fixtures? Scaffold comparison (plain vs runbook prompt), not weight training. Generated shell is never executed: scoring uses a non-executing restricted fixture runner (fail-closed, bounded input; host-shell path removed outright). Built and fixture-validated; no free 1214 API route exists, a live run spends Ash's API balance and is his call with his own key. Fork: [azg-dev/eval-hillclimb-unix1214](https://github.com/azg-dev/eval-hillclimb-unix1214); notes: [docs/deepseek-1214-unix-runbook-eval.md](docs/deepseek-1214-unix-runbook-eval.md).
- **AtomicChat 1214 2-bit Basalt vs Magnitude:** full seven-shard IQ2_XXS with IQ4_NL Engram, 384 experts. Source headers and Basalt converter layout checked; no full conversion, engine run, parity or timing result. [Pinned plain-decode A/B](docs/atomicchat-1214-basalt-magnitude-parity.md).
- [LoopMax source pin](https://github.com/azg-dev/LoopMax/tree/experiment/inference-pin) and [Inkling verifier prototype](https://github.com/azg-dev/basalt/tree/experimental/inkling-loopmax-verifier): host-only planning, no runtime or throughput claim.
- **Sophontic 124M Hexagon experiment:** the exact v1.0.0 checkpoint was evaluated through a custom five-pass latent path. A fixed-shape export matches the CPU reference for one request; QNN compilation succeeded. A profile-enabled inference exceeded the device memory limit; a separate profile-off run loaded the QNN HTP graph but failed during graph execution with a DMA transport error. There is no NPU output or timing. The note keeps AA model-size/quality comparisons separate from this target: [status](docs/sophontic-124m-hexagon-status.md), [testing fork](https://github.com/azg-dev/llama.cpp-npu-sophontic-testing/tree/sophontic-124m-npu-status).
