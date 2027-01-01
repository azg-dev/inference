# Community inference benchmark watchlist

Last screened 2026-12-25. Active watch rule: a project with at least 100 stars on its exact repository does not need a repeat mention. Below 100 stars, start watching only after two separate occasions of interest in that same project; follow-ups in one discussion count once. A fork or unmerged patch does not inherit the upstream repo's stars. Eligibility is independent of benchmark verification: this page records reported claims, not tested results.

## Stock Basalt 0.11.0: dual-5090 tensor vs peer

**Reported:** On NemoChonk-Nano-95B-A7B, two 5090s reportedly negotiated Gen5 x16 with P2P. The community chart reports tensor vs peer values of 26,097 vs 19,968 at 16K prefill, 33,392 vs 20,194 at 64K, and 1,352 vs 969.5 in the decode row. The chart does not label units, concurrency, quant, KV or power. Do not treat the decode row as single-stream tok/s, or the reported 456 Gbit/s link rate as application throughput or latency. No one-card or P2P-off control. Tensor shards work inside a layer; layer split places whole layers; peer places experts on the second card.

**Watch for:** raw logs and units, exact pack and draft, KV settings, power, configured and occupied context, decode concurrency, and a same-link comparison with one-card and P2P-off controls. Relevance to mixed-card x4 rigs is unverified. No local reproduction was run.

Sources: [original chart](https://www.reddit.com/r/LocalLLM/s/rML9yq2qb6), [stock Basalt repository](https://github.com/jesdga95/basalt), [v0.11.0 GPU modes](https://github.com/jesdga95/basalt/blob/v0.11.0/docs/configuration/gpus.md).

## chonk.cpp v2.4.1: Hy4.1-flash on one 5090

**Reported:** V3sr's v2.4.1 release lists **101.13 cold / 108.32 warm tok/s decode** on one RTX 5090, with **17.53 tok/s** as the same-fork untuned-CPU-offload/no-draft baseline. Cold is a geometric mean of three unseen prompts; warm uses cached experts. Tuned runs use DFly2.1 Q4_K_M draft and the Hy4.1-flash 220B IQ2_M-Q6p pack: 53.25 GiB main file, 33.19 GiB disk-mapped CPU Engram, and about 501 MiB draft separately. No direct NVMe expert reads reported. Different GPU rows came from separate rented hosts. This is not an A/B isolating either the draft or the engine versus stock llama.cpp. No quant-vs-BF16 quality comparison was found for this run.

**Context correction:** **32,768 is the pinned launcher's default for the large-model 32 GB CUDA tier** when no override is supplied. Neither the launch configuration of the exact row nor the lengths of the three cold decode prompts were published in the checked report. The release separately lists **571.8 tok/s PP5.6K**; that is a prompt-processing test, not the context occupied by the 101.13 decode figure. No filled-32K or 262K claim.

**#infer engine review, separate from the benchmark:** Public MIT source derived from llama.cpp, 359 stars and 29 forks at check, GitHub preflight CI runs and pinned tag `v2.4.1` (`654312d0192932a4abcab2043c8fa10ca48a52e4`). The tag has Linux/Windows CUDA/Vulkan binaries with GitHub asset digests and a same-publisher SHA-256 manifest. Read-only inspection of the tag's Linux/Windows installers found release-archive fetching, digest checks before extraction, and replacement of an existing install directory; those checks protect against download corruption, not a compromised publisher. No published GitHub advisory or security policy was shown at check; that is not assurance. Didn't build, install, review all dependencies, or independently establish binary-to-source provenance. **Pass as a source worth tracking and an isolated reproduction candidate, not as a trusted binary, installed engine or production choice.** If pursued later, use a pinned source build or authenticate the release before a least-privilege isolated run. Don't pipe the current branch's installer directly into a shell.

**Watch for:** a complete receipt for the 101.13 row (config, prompt lengths, K/V and exact pack/draft hashes), same-pack no-draft/draft isolation, independent 5090 rerun and comparable quant quality. Recheck release pins and artifacts only if proposing adoption.

Sources: [Reddit report](https://www.reddit.com/r/LocalLLaMA/s/PHYcEq2JD6), [original chart](https://i.redd.it/xsir8xfw5o9i1.png), [v2.4.1 benchmark and assets](https://github.com/V3sr/chonk.cpp/releases/tag/v2.4.1), [pinned launcher](https://github.com/V3sr/chonk.cpp/blob/v2.4.1/chonk_launch.py), [exact-pack model card](https://huggingface.co/V3sr/Hy4.1-flash-chonk-GGUF), [repository](https://github.com/V3sr/chonk.cpp), [security overview](https://github.com/V3sr/chonk.cpp/security).

## Paiton: DeepSeek V4.1 Flash 1214 on dual R9700

**Reported:** Paiton release `deepseek-v41-flash-1214-rdna4-rocm10-vllm029-20261223-r1`: **77.3 tok/s** weighted greedy short-prompt BetterBench 0.6.1 decode (77.54 / 77.09 on two fresh servers), one request at a time, built-in MTP. Two 32 GB R9700s at 300 W each on separate Gen4 x16 root ports, Threadripper 3960X, 256 GB DDR4-2666. The pack mixes 2- and 3-bit expert weights (~2.63 bpw including scales), with nonresident experts computed in host RAM. Separate cold TTFT medians on actual 4,031 / 16,104 / 63,863-token prompts: **2.79 / 7.20 / 23.20 s**; maximum prompt + answer 65,600 tokens. This was not 77 tok/s decode at 64K.

**Boundary:** Author team only. No concurrent requests, prefix cache, image input, or `response_format` in this release; initial weights are about 400 GB. At check, the lower-RAM variant was a follow-up, not a released or measured 128 GB/64 GB config. The optional long-input shortcut changes the computation; don't count its faster TTFT as exact. Release notes disclose rare early PCIe reads in a synthetic transfer test and potential silent output differences. Published quality results were on R9700S; do not silently join them to the exact R9700 performance row. Plugin source and proprietary compiler are distinct; no installation recommended by this entry.

**Watch for:** actual lower-RAM package and tested host configuration, independent same-pack reproduction with full logs, comparable decode at known occupied context, and an upstream fix with regression evidence for the PCIe exchange issue. Track same settings and do not merge results from different engines/quantization.

Sources: [Reddit report and follow-up](https://www.reddit.com/r/ROCm/s/rC2ZuffFaU), [pinned release and run conditions](https://github.com/Eliovp-BV/paiton-vllm-plugin/releases/tag/deepseek-v41-flash-1214-rdna4-rocm10-vllm029-20261223-r1), [weight pack](https://huggingface.co/EliovpAI/DeepSeek-V4.1-Flash-1214-IQ2-Paiton-RDNA4).

## L0xRE-NEXT v0.2.2: Glimmer 1.5 Low on RTX 30/40/50

**Status: author-reported, unverified.** Sources: [Reddit post and charts](https://www.reddit.com/r/LocalLLM/comments/1yt0jem/3060_is_the_new_3090_92_ts_glimmer_15/), [exact project](https://github.com/seanyourhighness/L0xRE-Runtime), [v0.2.3 release notes](https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.2.3).

- **Decode, short prompts, single user, v0.2.1 → v0.2.2:** RTX 3060 12 GB: 47.8 → 62.3 (prose), 72.4 → 90.2 (code) tok/s; RTX 4090: 130 → 156, 212 → 228; RTX 5090: 170 → 200, 271 → 301. The chart does not show 92, a matched RTX 3090 run, or a matched Basalt run.
- **Separate prefill and memory:** 83K prompt read on the 3060: 933 → 1,063 tok/s; low-memory setting used 11,175 MiB after that prompt. Neither result shows decode at 83K or fit on a 10 GB card. The separate Qwen4 Low comparison measures divergence from BF16 (mean KLD 0.10511 over 16,376 tokens, 9.94 GiB core excluding its engram), not coding quality or total memory.
- **v0.2.3 stability update:** no claimed single-user speed increase. The author reports four Glimmer slots on one 3060 at 103 tok/s combined with 12.5K histories each, or 97 combined at 40K each, using the low-memory setting. Long prompts are read serially; RTX 50 archives were not run on a GPU for v0.2.3.
- **Watch for:** an independent repeat and a matched Basalt comparison at filled context, with cold time-to-first-token, decode rate, and coding correctness reported separately.

## Penny Royal 3.5.0: LeChonk Nano on one RTX PRO 6000 Blackwell

**Status: author-reported, unverified.** Sources: [Reddit post](https://www.reddit.com/r/BlackwellPerformance/s/CrvJumaAWK), [source release](https://github.com/jpezzulli/pennyroyal/releases/tag/pennyroyal-v3.5.0), [qualification overview](https://github.com/jpezzulli/pennyroyal).

- **Measured setup:** one 96 GB RTX PRO 6000 Blackwell, official NemoChonk Nano 95B A7B Preview (MXFP4), MXFP8 expert prefill, B12x sparse attention, native MTP/W4 verification, and FP8 target/draft KV. The 4,453,184-token GPU KV pool is shared; 1,048,576 per request. Nano TP2 was checked in source/CPU only, not measured on dual GPUs.
- **Different benchmarks:** 891.32 tok/s is aggregate decode at eight clients with a shared 98K warm coding prefix and capped outputs; 227.69 tok/s at one coding client. One million uncached tokens took 82.98s for prefill (84.06s client TTFT) with 3/3 planted keys recovered. This is not decode at a million tokens, or a broad reasoning-quality test at that context.
- **End-to-end suite:** Nano finished the author's blind-graded sequential suite in 9m19s versus 13m56s for Qwen3.8 Flash-Next, despite lower single-request long-form decode (184.31 vs 208.46 tok/s). Scores and output lengths differ; the models use different tokenizers.
- **Watch for:** independent repeat; native LeChonk on a 32 GB RTX 5090 with documented VRAM/host RAM, quant, context occupancy and correctness; matched Basalt comparison. A 5090 derivative for Qwen is not a LeChonk port or fit receipt.

## Maintenance

Append dated, sourced updates for independent reproduction, full receipts that fill a gap, material corrections, or changes to the measured path. Keep author-reported results labeled. Do not put figures in the tested-results matrix without a verified run that supports that exact claim.

## 2027-01-01 screen

Versions moved on all five active sources since the 2026-12-25 screen. Only one produced a
comparable measured delta; none produced an independent reproduction or a matched Basalt
comparison.

- **Paiton (dual R9700, DeepSeek 1214): r3 supersedes the r1 row.** Release
  `deepseek-v41-flash-1214-rdna4-rocm10-vllm029-20261228-r3` (2026-12-27) reports **81 tok/s**
  decode against r2's 77, "measured both finished images in turn on the same day, two fresh
  servers each". Prompt reading is unchanged within noise (TTFT between 0.6% below and 1.1%
  above r2). It also says r3 **starts on a 64 GB RAM machine**, where r1 needed 256 GB. The
  watched 77.3 tok/s figure is r1 and should be read as superseded, not as the current number.
  Author-reported, same hardware class, same pack family; still no independent run.
  Source: https://github.com/Eliovp-BV/paiton-vllm-plugin/releases/tag/deepseek-v41-flash-1214-rdna4-rocm10-vllm029-20261228-r3
- **Penny Royal 3.5.4 (2026-12-30): cache-recovery fix on the long-context path.** With 192,384
  tokens in cache it reports a first token in **0.43 s instead of 10.46 s**. The published 3.5.4
  qualification tables are a different protocol from the watched rows (63.9K prompts, Unbound
  204.05 tok/s single / 791.37 mean over 8 streams), so the 98K warm aggregate of 891.32 and the
  1M prefill of 82.98 s are not superseded, only sitting on a path that changed. No native
  LeChonk port or 5090 fit has appeared; the 96 GB RTX PRO 6000 remains the only measured box.
  Source: https://github.com/jpezzulli/pennyroyal/releases/tag/pennyroyal-v3.5.4
- **L0xRE-NEXT v0.3.3 to v0.3.5 (2026-12-30/31): new 4090 and 3060 numbers, a prefill parity fix,
  still no 5090 row.** v0.3.5 reports hill-climb speed promotions on RTX 4090 and RTX 3060
  (**823.0 aggregate tok/s at 8 users on qwen4-mid-1m**, **175.0 aggregate at 4 users on
  glimmer-low**) and a ragged direct-bank hybrid MoE prefill bugfix restoring `d_lp_tok0 = 0.0`
  parity on qwen4-8gb and qwen4-mid-12gb. v0.3.3 rebuilt V3-Mid-QSA-v2 at 13.55 GB for a clean
  16 GB desktop fit. No RTX 5090 Glimmer row and no matched Basalt run yet.
  Source: https://github.com/seanyourhighness/L0xRE-Runtime/releases/tag/l0xre-v0.3.5
- **chonk.cpp v2.6.0 (2026-12-28): fixes a crash it introduced, does not re-measure the row.**
  v2.5.0 and v2.5.1 shipped a `GGML_ASSERT` startup crash on `chonk run nemochonk`, fixed in
  v2.6.0 (#28) and verified on Linux with an RTX 5090. v2.6.0 also adds one-command DeepSeek
  1214 support and opt-in RAM reuse during NVMe prefill; the new engine flags stay off by
  default. No new receipt for the watched 101.13 cold / 108.32 warm Hy4.1 row.
  Source: https://github.com/V3sr/chonk.cpp/releases/tag/v2.6.0
- **Stock Basalt moved 0.11.0 to 0.12.0 (2026-12-28).** LoRA adapters and control vectors beside
  the base model, Hy4.1-flash support, Qwen4-35B-A3B about 7% faster on one card, and a Mistral
  5 Nano long-prompt crash fix. No new dual-5090 tensor-versus-peer chart or receipt, so the
  watched row still comes from a 0.11.0 chart with no units, concurrency, quant or power labels.
  Source: https://github.com/jesdga95/basalt/releases/tag/v0.12.0

Still open across the set: an independent reproduction of any active row, a matched Basalt
comparison at filled context, and a LeChonk Nano fit on a 32 GB 5090.
