# Sophontic 124M Hexagon benchmark: current status

Status as of December 16, 2026, 12:54 SGT. This note separates the exact device-test target from larger Artificial Analysis comparators.

## Exact model under test

- Release: [Sophontic Geometric Reasoner 124M v1.0.0](https://github.com/SophonticAI/Geometric-Reasoner-124M/releases/tag/v1.0.0)
- Checkpoint: `sophontic-reasoner-phase4b-step1000.safetensors`
- SHA-256: `07ec2e4489b3bfdfaf5aa19e5b39221908ae73eae186ea2b7148fb35c78ce843`
- The release manifest describes a 12-layer, 12-head, 768-wide GPT-2-family backbone. Its runtime adds special latent-token rows, updates four latent positions in sequence, runs a final fifth forward pass, and reads the answer logits at a designated position. A stock GPT-2 forward or ordinary GGUF conversion is not an equivalent run.
- The earlier [CPU reproduction](sophontic-124m-cpu-reproduction.md) remains partial and does not establish mobile or NPU performance.

## Backend and run status

| Path | Result so far |
| --- | --- |
| `haozixu/llama.cpp-npu` custom HTP fork | Pinned fork created from `htp-backend` commit `57e34a34e0293894bd026280875703561c0106ef`. Its documented converter covers some Qwen and Llama models, not this GPT-2-family latent-feedback runtime. No inference run on this path. |
| Upstream llama.cpp Hexagon backend | Experimental and not shown to test this checkpoint or its five-pass answer path. No inference run on this path. |
| Qualcomm AI Hub / QNN | The fixed-shape export matched the source CPU runtime on one official MiniBench request to max absolute logit difference `2.29e-5` and returned the same `True` label. The QNN DLC compile completed for a hosted Samsung Galaxy S24 (Snapdragon 8 Gen 3 / Hexagon v75), with FP16 HTP precision requested. Its first compile attempt rejected int64 I/O; the retry used Qualcomm's documented `--truncate_64bit_io` option. The profile-enabled inference attempt failed with a device-memory-limit error and returned no peak-memory value. A separate real-input job was submitted with profiling disabled and `compute_unit=npu`; AI Hub marked it failed with `QNN_COMMON_ERROR_GENERAL`. Its runtime log shows the QNN HTP backend and graph loaded, then graph execution failed after a DMA transport error on the skel side (error 1100). There was no output or timing, so this does not establish a successful full-model Hexagon run. |
| Local CPU smoke | One request through the official runtime returned `True` in 0.8 seconds on the task host. This is a single CPU smoke check, not a benchmark and not a phone result. |

The fork status and reproducibility gate are in the [testing repo](https://github.com/azg-dev/llama.cpp-npu-sophontic-testing/blob/sophontic-124m-npu-status/benchmarks/sophontic-124m-hexagon-status.md); its [fixed-shape exporter](https://github.com/azg-dev/llama.cpp-npu-sophontic-testing/blob/sophontic-124m-npu-status/benchmarks/export_sophontic_v1.py) checks the release hash and CPU parity. No checkpoint weights are included in the fork.

## Artificial Analysis comparison context

Artificial Analysis' Tiny open-weights page covers up to 4B parameters. Its rendered table shows 12 of 52 models; the entries below are the ones in that view whose reported **total** parameter count is strictly under 3B. Scores are its **Progress Index v1**, not Intelligence Index v5.0.2, and not results for Sophontic.

| Model | Reported total parameters | AA Progress Index v1 |
| --- | ---: | ---: |
| LFM3-1.7B | 1.7B | 229 |
| MiniCPM5-2B | 2.6B | 222 |
| Qwen3.5 2B (Reasoning) | 2.3B | 178 |
| LFM3-VL-2B | 1.9B | 174 |
| LFM2.5-2.6B | 2.7B | 172 |
| Exaone 4.0 1.2B (Reasoning) | 1.3B | 172 |
| Qwen3.5 2B (Non-reasoning) | 2.3B | 172 |

These are score and size references only; the listed models are not our same benchmark task or Hexagon runs. The displayed table is not an exhaustive extraction of all 52 entries.

A separate MoE example is MiniCPM5-15B-A2.5B: Artificial Analysis reports 2.77B active parameters per token, 15B total, and Intelligence Index 11 (current index version v5.0.2). It qualifies as under 3B active, not under 3B total. Active parameters do not tell us the storage requirement: all 15B total weights, the KV cache, and runtime overhead still matter. This is not a phone-fit claim.

Artificial Analysis' mobile-phone measurements use its own model builds, task suite, runner, and physical phones. They are useful methodology context, not direct comparisons with this QNN job or the Sophontic synthetic tests. No Artificial Analysis score for Sophontic appears in the cited Tiny table, so none is assigned here.

## Sources

- [Sophontic model manifest](https://github.com/SophonticAI/Geometric-Reasoner-124M/blob/v1.0.0/demo/models/manifest.json)
- [Sophontic latent-chain runtime](https://github.com/SophonticAI/Geometric-Reasoner-124M/blob/v1.0.0/demo/models/pytorch/holodiff/v5_chain_forward.py)
- [Custom HTP backend](https://github.com/haozixu/llama.cpp-npu/tree/htp-backend)
- [Merged experimental upstream Hexagon backend](https://github.com/ggml-org/llama.cpp/pull/16547)
- [Qualcomm AI Hub device list documentation](https://workbench.aihub.qualcomm.com/docs/hub/devices.html) and [Workbench FAQ](https://workbench.aihub.qualcomm.com/docs/hub/faq.html)
- [Artificial Analysis Tiny models](https://artificialanalysis.ai/models/open-source/tiny)
- [MiniCPM5 MoE profile](https://artificialanalysis.ai/models/minicpm5-15b-a2-5b) and [AA MoE analysis](https://artificialanalysis.ai/articles/openbmb-s-minicpm5-15b-a2-5b-scores-the-highest-of-any-open-weights-model-under-4b-active-parameters)
- [Artificial Analysis mobile benchmark methodology](https://artificialanalysis.ai/articles/mobile-phone-intelligence-inference)
