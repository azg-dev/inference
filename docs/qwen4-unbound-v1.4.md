# Qwen4-35B-A3B Unbound v1.4

**Status:** Candidate for a local 5090 coding and tool-use A/B. Not a new engine, not the daily default, and not benchmarked here. This is separate from the [gfx1100 Qwen4 plan](gfx1100-qwen4-35b.md); the Basalt NVFP4 pack is for Blackwell and cannot stand in for that exact GGUF comparison.

## Evidence

- NoKeep's [v1.4 BF16 report](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound/blob/v1.4/docs/BENCHMARKS.md) lists Tool-Eval-Bench 569 to 600 points out of 654 across three matched runs, correct clarifications 11 to 15 out of 23, and low-effort LiveCodeBench 64 to 73 out of 150. BFCL was 95 to 94 out of 100 from v1.3 to v1.4. Against stock BF16, v1.4 scored 600 vs 618 on Tool-Eval-Bench (paired interval includes zero), but won BFCL 94 vs 88 on the publisher subset. The 13% reduction was in mean high-effort completion tokens including reasoning (8,556 to 7,482) versus v1.3 on the reported workload, not decode speed. These are publisher results on BF16, not independent or known to carry through quantization.
- The [native pack card](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-Basalt) reports a text-only smoke test on an RTX PRO 6000 Blackwell Server Edition with [Basalt 0.7.3](https://github.com/jesdga95/basalt/releases/tag/v0.7.3) and 8,192-token settings. No local 5090 fit, throughput, vision, long-context or drafting claim. The 34.38 GB IQ4_NL PLE pack is the first candidate; file size does not determine VRAM use. The larger Q8_0 PLE pack is a separate test.
- Candidate: [Qwen4-35B-A3B-Unbound by nokeep](https://nokeep.ai), native Basalt revision `379b092470d8424b25ec62049c96654acb3dac1f`, file `Qwen4-35B-A3B-Unbound-NVFP4.basalt`, SHA-256 `5cbfb2aba314fc95888a42e55f51942cabee3f11578f1cbbf7d2b26c0bf7f6ec`. The publisher's [license notice](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-Basalt/resolve/v1.4/NOTICE) addresses redistribution and hosted attribution. No weights are redistributed here.

## Next test

Use a separate loopback-only model entry on the pinned 0.7.3 runtime, one GPU, INT8 KV, 8K context and drafting off. Compare against the [stock Basalt Qwen4 NVFP4/IQ4_NL pack](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt), revision `fde27ca96fb02865c677d689a453ae23e826ddfb`. Keep prompts, sampling, output budgets, device and runtime fixed. Record exact mock tool calls, clarification, coding test passes, incomplete answers, TTFT, end-to-end latency, decode and token counts, and peak memory. Supply no live side-effecting tools. Treat optional drafting and longer context as later test cells. Do not change routing or defaults before measurement.

The [Basalt experiment branch](https://github.com/azg-dev/basalt/tree/experiment/qwen4-unbound-v1.4) pins the 0.7.3 runtime and provides the optional configuration. It does not replace stock defaults.
