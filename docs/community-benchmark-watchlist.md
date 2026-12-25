# Community inference benchmark watchlist

Baseline checked 2026-12-25. Five claim groups below are **reported, not reproduced here**. A linked result verifies what its author published, not that the run is comparable, an engine is safe to install, or the numbers hold on another rig. This is a watchlist, separate from the GPU benchmark matrix and the hub's validated results. No installs or runs were performed for this baseline.

## 1. SSDamn: storage-limited prefill and decode

**Reported:** On one 16 GB RTX 5070 Ti at 300 W (Gen5 x16), 7800X3D, 64 GB DDR5, two striped Gen5 NVMe drives and Linux, SSDamn compared with Basalt on the same host with RAM reserved to leave 28, 24 or 12 GiB free. For the 59 GB Mistral 5 Nano native MXFP4 pack at a **configured** 262,144-token window, Basalt → SSDamn (tok/s):

| Free RAM at start | Conversation | Essay | 16K prompt read |
|---|---:|---:|---:|
| 28 GiB | 37.1 → 104.4 | 54.5 → 117.3 | 1,013 → 6,953 |
| 24 GiB | no Basalt arm → 92.7 | no Basalt arm → 104.3 | no Basalt arm → 6,459 |
| 12 GiB | 15.2 → 47.5 | 19.8 → 58.9 | 734 → 5,313 |

**Boundary:** Author measurements; three alternating runs except the Basalt 12 GiB arm, which ran once. Free RAM is simulated on that one host, not proof for a real 16/32 GB machine. A configured 262K window isn't decode at 262K occupancy. The README also tests DeepSeek-V4.1-Flash-1214 separately; the Mistral figures must not be assigned to it. No useful match to an unpublished 4090 comment or a peer-link change. Do not run the optional privileged module for this watch.

**Watch for:** genuinely RAM-limited hosts, single-drive versus striped-drive controls, disk bytes/read bandwidth, actual prompt occupancy, and raw matching Basalt/SSDamn runs with the exact model and storage conditions.

Sources: [repo and primary benchmark table](https://github.com/selimsengil/ssdamn), [thread](https://www.reddit.com/r/LocalLLM/s/6YLkUSzXQQ).

## 2. Basalt 0.11.0: dual-5090 tensor vs peer, and #3245

**Reported:** On NemoChonk-Nano-95B-A7B, two 5090s reportedly negotiated Gen5 x16 with P2P. The community chart reports tensor vs peer values of 26,097 vs 19,968 at 16K prefill, 33,392 vs 20,194 at 64K, and 1,352 vs 969.5 in the decode row. The chart does not label units, concurrency, quant, KV or power. Do not treat the decode row as single-stream tok/s, or the reported 456 Gbit/s link rate as application throughput or latency. No one-card or P2P-off control. Tensor shards work inside a layer; layer split places whole layers; peer places experts on the second card.

**Separate observations:** In the thread a different dual-5090 setup (second card Gen4 x4, no P2P) reports ~3.6K → ~23K tok/s on a 64K read with open #3245 plus the contributor overlap work. Not an isolated #3245 effect, not decode, and not a 5090 + 5060 Ti result. The published PR's separate four-card test reports 1,880.5 → 4,514.0 tok/s on 16K with 4×5060 Ti 16 GB, 150 W per card and FP8 KV; the PR discussion has additional mixed-placement and rounding evidence, not one combined result. The overlap is now in the PR history at `0b28dcf`; no claim that this commit reproduces the exact Reddit run. The thread's 5090+5080 uneven tensor, workstation-card P2P comparisons, and Nano with a configured 1M window each use different conditions and are not x4 peer proof.

**Watch for:** original logs and workload settings, a same-link/no-P2P control on a mismatched pair, #3245 or successor merge and named release, plus paired numerical/quality checks. Measure link generation and width under load; assess Gen4 x4 versus Gen5 x4 only after controlling build and placement.

Sources: [chart and replies](https://www.reddit.com/r/LocalLLM/s/rML9yq2qb6), [v0.11.0 GPU modes](https://github.com/jesdga95/basalt/blob/v0.11.0/docs/configuration/gpus.md), [PR #3245 and evidence](https://github.com/jesdga95/basalt/pull/3245), [published overlap commit](https://github.com/jesdga95/basalt/commit/0b28dcfe453b30f8f65f76acec9cb30f3ef27e5a), [uneven-tensor code](https://github.com/neuromaniacMD/basalt/compare/4c838ede9...glimmer-uneven-tensor).

## 3. Basalt-4090: one Ada card, moving baseline

**Reported:** Basalt-4090's author, one RTX 4090 / Ryzen 7950X / 64 GB DDR5: Qwen3.8 Flash Next 125B chat at 90K went 150 → 177 tok/s vs the author's Basalt-Ada baseline; 90K prefill 7,256 → 9,142 tok/s. A separate README run on Windows 11/CUDA 13.5/450 W with GSQ-RCO IQ3_XXS, INT8 KV and drafting reports 16K prefill 6,341 ± 1,026 tok/s and conversation 177 tok/s; about 105 decode without drafting. Do not combine that README run with the chart. Glimmer 1.5's original chart is historical: after Basalt-Ada updated, the OP said decode was about tied, with claimed ~80% faster prefill from 8K onward and no replacement chart.

**Boundary:** One author/one card. Unofficial MIT fork (four stars, zero forks when rechecked); Linux was not tested in the README. No proof for a 5090, 5060 Ti, or peer mode. Qwen4 support is not established by these tests.

**Watch for:** exact pinned current Ada and 4090 builds with matching packs and launch flags, an updated Glimmer chart or raw runs, and verification on a second host. Treat changes to the comparison baseline as material even if the fork itself does not change.

Sources: [fork and README](https://github.com/antoinewakim/Basalt-4090), [original and edited thread](https://www.reddit.com/r/LocalLLM/s/bSuDbXiJ7H).

## 4. chonk.cpp v2.4.1: Hy4.1-flash on one 5090

**Reported:** V3sr's v2.4.1 release lists **101.13 cold / 108.32 warm tok/s decode** on one RTX 5090, with **17.53 tok/s** as the same-fork untuned-CPU-offload/no-draft baseline. Cold is a geometric mean of three unseen prompts; warm uses cached experts. Tuned runs use DFly2.1 Q4_K_M draft and the Hy4.1-flash 220B IQ2_M-Q6p pack: 53.25 GiB main file, 33.19 GiB disk-mapped CPU Engram, and about 501 MiB draft separately. No direct NVMe expert reads reported. Different GPU rows came from separate rented hosts. This is not an A/B isolating either the draft or the engine versus stock llama.cpp. No quant-vs-BF16 quality comparison was found for this run.

**Context correction:** **32,768 is the pinned launcher's default for the large-model 32 GB CUDA tier** when no override is supplied. Neither the launch configuration of the exact row nor the lengths of the three cold decode prompts were published in the checked report. The release separately lists **571.8 tok/s PP5.6K**; that is a prompt-processing test, not the context occupied by the 101.13 decode figure. No filled-32K or 262K claim.

**#infer engine review, separate from the benchmark:** Public MIT source derived from llama.cpp, 359 stars and 29 forks at check, GitHub preflight CI runs and pinned tag `v2.4.1` (`654312d0192932a4abcab2043c8fa10ca48a52e4`). The tag has Linux/Windows CUDA/Vulkan binaries with GitHub asset digests and a same-publisher SHA-256 manifest. Read-only inspection of the tag's Linux/Windows installers found release-archive fetching, digest checks before extraction, and replacement of an existing install directory; those checks protect against download corruption, not a compromised publisher. No published GitHub advisory or security policy was shown at check; that is not assurance. Didn't build, install, review all dependencies, or independently establish binary-to-source provenance. **Pass as a source worth tracking and an isolated reproduction candidate, not as a trusted binary, installed engine or production choice.** If pursued later, use a pinned source build or authenticate the release before a least-privilege isolated run. Don't pipe the current branch's installer directly into a shell.

**Watch for:** a complete receipt for the 101.13 row (config, prompt lengths, K/V and exact pack/draft hashes), same-pack no-draft/draft isolation, independent 5090 rerun and comparable quant quality. Recheck release pins and artifacts only if proposing adoption.

Sources: [Reddit report](https://www.reddit.com/r/LocalLLaMA/s/PHYcEq2JD6), [original chart](https://i.redd.it/xsir8xfw5o9i1.png), [v2.4.1 benchmark and assets](https://github.com/V3sr/chonk.cpp/releases/tag/v2.4.1), [pinned launcher](https://github.com/V3sr/chonk.cpp/blob/v2.4.1/chonk_launch.py), [exact-pack model card](https://huggingface.co/V3sr/Hy4.1-flash-chonk-GGUF), [repository](https://github.com/V3sr/chonk.cpp), [security overview](https://github.com/V3sr/chonk.cpp/security).

## 5. Paiton: DeepSeek V4.1 Flash 1214 on dual R9700

**Reported:** Paiton release `deepseek-v41-flash-1214-rdna4-rocm10-vllm029-20261223-r1`: **77.3 tok/s** weighted greedy short-prompt BetterBench 0.6.1 decode (77.54 / 77.09 on two fresh servers), one request at a time, built-in MTP. Two 32 GB R9700s at 300 W each on separate Gen4 x16 root ports, Threadripper 3960X, 256 GB DDR4-2666. The pack mixes 2- and 3-bit expert weights (~2.63 bpw including scales), with nonresident experts computed in host RAM. Separate cold TTFT medians on actual 4,031 / 16,104 / 63,863-token prompts: **2.79 / 7.20 / 23.20 s**; maximum prompt + answer 65,600 tokens. This was not 77 tok/s decode at 64K.

**Boundary:** Author team only. No concurrent requests, prefix cache, image input, or `response_format` in this release; initial weights are about 400 GB. At check, the lower-RAM variant was a follow-up, not a released or measured 128 GB/64 GB config. The optional long-input shortcut changes the computation; don't count its faster TTFT as exact. Release notes disclose rare early PCIe reads in a synthetic transfer test and potential silent output differences. Published quality results were on R9700S; do not silently join them to the exact R9700 performance row. Plugin source and proprietary compiler are distinct; no installation recommended by this entry.

**Watch for:** actual lower-RAM package and tested host configuration, independent same-pack reproduction with full logs, comparable decode at known occupied context, and an upstream fix with regression evidence for the PCIe exchange issue. Track same settings and do not merge results from different engines/quantization.

Sources: [Reddit report and follow-up](https://www.reddit.com/r/ROCm/s/rC2ZuffFaU), [pinned release and run conditions](https://github.com/Eliovp-BV/paiton-vllm-plugin/releases/tag/deepseek-v41-flash-1214-rdna4-rocm10-vllm029-20261223-r1), [weight pack](https://huggingface.co/EliovpAI/DeepSeek-V4.1-Flash-1214-IQ2-Paiton-RDNA4).

## Maintenance

Append dated changes with exact source links. Reopen an item only for an independent replication with useful settings, raw evidence filling an identified gap, a correction, a release that changes the relevant path, or a practical change to fit, safety or applicability. Ignore stars alone, general release churn, and uncited speed anecdotes. Record engine/commit, GPU/link, CPU/RAM/SSD if relevant, pack and KV, draft, concurrency, configured context, actually occupied/uncached tokens, prompt stage, repetitions and quality baseline. When fields are missing, keep them unknown. Promote nothing to a validated result without a reproduction or documented receipt that supports that exact claim. Never install or run the candidates merely to monitor them.
