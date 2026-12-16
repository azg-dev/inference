# AtomicChat 1214 2-bit A/B: staged, not benchmarked

The candidate is the full, unpruned AtomicChat 1214 GSQ-RCO `IQ2_XXS` with **IQ4_NL Engram**. Pin both engines to one identical [seven-shard revision](https://huggingface.co/AtomicChat/DeepSeek-V4.1-Flash-1214-GSQ-RCO-GGUF/tree/b2a70d8f89091a067b597504f0c937904c83813a/IQ2_XXS). Magnitude gets the original GGUF shards; Basalt gets a conversion of those same bytes. Keep all 384 routed experts and turn drafting off on both. This is separate from the 1214 Unix runbook eval.

**Verified:** the first shard's SHA-256 and all seven shard headers, including 384 experts/top 6 and the IQ4_NL Engram. The `IQ2_XXS` label covers a mix of IQ1_M, IQ2_XXS and IQ2_XS expert tensors. Basalt's header-only dry run planned a text-only pack (~249.61 GB) with no drafter or projector. Its synthetic DeepSeek converter suite passed 46 tests; no full model pack was written. See the test branch for the weight manifest and the pinned converter's full byte-verification command.

**Still open:** exact Magnitude load, full Basalt conversion and weight-byte verification, output/logit parity and performance. The [community conversion](https://lcz.me/topic/3910) is useful evidence, not our runtime result. There is no measured speed or quality winner for this revision or Ash's rig. Different quant, storage tier, prompt or drafter settings invalidate a direct comparison with published speed claims.

**Next test:** on one controlled 5090 setup, verify all shard hashes, convert and byte-check the Basalt pack, and prove both engines load in plain decode. Then run matching short greedy prompts and fixed continuations before timing 4K and, if both pass, 64K. Log actual token counts, cache settings, expert placement, RAM/VRAM, TTFT, prefill and decode. No change to the installed Basalt pin.

[Reproducible test plan and manifest](https://github.com/azg-dev/basalt/blob/c8f4e36422a3538d1b4448479654bd9342a1250b/experiments/atomicchat-1214-parity/README.md).
