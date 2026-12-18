# Local inference trials: Caldera, Radiance and Basalt host KV

2026-12-18. Source review and offline checks, not hardware validation or changes to a stable setup. The three lanes are independent; benchmark numbers are not cross-engine comparisons.

| Lane | Published trial | What was verified | Next gate |
|---|---|---|---|
| RX 7900 XTX / native Windows HIP | [Caldera evaluation](https://github.com/azg-dev/caldera/blob/main/EVALUATION.md), pinned upstream `bbeae31928bf82994026685098fd44c06ea490c0` | Linux installer syntax and isolated synthetic `.basalt` container fixture; HIP configuration stopped at missing ROCm SDK | Separate gfx1100 source build, then matched single-stream, no-draft Linux and native Windows trials. Not an MI50 lane. |
| Dual 16 GiB MI50 / gfx906 | [Radiance evaluation](https://github.com/azg-dev/radiance/blob/main/EVALUATION.md), pinned v2.10.1 commit `fb0b4a3cfdf4f810592f1bdb3d02dd1f10fa8949` | Vendored and dashboard hashes, shell syntax, no-HIP CMake configure, strict C11 ABI header compile. Grouped host-suite build did not finish within its run limit. | Verify device/plugin/peer behavior, then exact Gemma 4 26B-A4B pack TP2, short context, drafting off. No MI50 results. |
| RTX 5090 / Qwen4-35B-A3B | [Basalt v0.7.3 host-KV A/B kit](https://github.com/azg-dev/basalt/blob/experiment/qwen4-host-kv-ab/experiments/qwen4-host-kv-ab/README.md), pinned upstream `fc721dec25adfb0ea7fb1dcbc2bd05c6508599af` | Four-client loopback SSE fixture and mismatch rejection; no CUDA or Qwen4 run | Keep stable 0.6.2 unchanged. Run matched pairs on the 5090, starting without drafts. |

## Caldera: read the matching rows

The [pinned table](https://github.com/yassinsolim/caldera/blob/bbeae31928bf82994026685098fd44c06ea490c0/docs/benchmarks/index.md) gives the author's 7900 XTX + Linux ROCm 7.2 Qwen4 prefill at 4K/16K: NVFP4 **4,113/5,831 tok/s**, STQ 3-bit **4,069/5,833**. The previously cited 537/525 is not supported by this pin and setup. That table is not a reproduction, Windows result, or reason to replace a stable engine. The source snapshot drops inherited CI and the optional helper that opted in to remote model code. It ships no binary.

## Radiance: per-card VRAM is the constraint

[PR #1082](https://codeberg.org/StillDeadCode/radiance/pulls/1082) reports **two 32 GiB MI60s** with Gemma 4 26B-A4B TP2, not 16 GiB MI50s: **13.6 GiB/card** plain and **17.7 GiB/card** with its DFlash configuration. That leaves a nominal 2.4 GiB/card on an empty 16 GiB card for the plain figure, and is over capacity by 1.7 GiB/card for the DFlash figure. Reserve actual free memory, topology, workspaces and context must be checked before claiming a fit. The documented prebuilt image does not target gfx906; the evaluation points to native source, with deployment wrappers out of the first trial. It ships no binary.

## Basalt: compare one thing at a time

Use the same pack hash, NVFP4 KV, and GPU/build/settings. A vs B is `--kv-resident 0` vs `20480`, not v0.6.2 vs v0.7.3. For 32K/262K/512K, stage 1/4/16 then 32 clients with speculation off before repeating qualified cells with DFlash2. A queued client is not an active decoder. Shared-pool admission and per-card/host allocation logs decide fit; no promise of full concurrent 32×512K. Track host RSS and pinning separately, PCIe RX/TX, per-stream decode, and p95 TTFT. Keep SSE chunk gaps separate from real p95 token ITL, which is N/A without token timestamps. Upstream [#2081](https://github.com/jesdga95/basalt/issues/2081) is fixed for its reproduced dual-5060 Ti setup, not proof of coverage for the reasons stable remains at 0.6.2.

## Matched Qwen4 rig A/B: dual MI50 vs one 5090

[Runbook and collector](../bench/qwen4-rig-ab/README.md): one pinned Strata q4_lite source, the same IQ3_XXS trunk and Q8_0 PLE, INT8 KV and drafting off. Run 1/4/8, capturing aggregate/per-stream throughput, TTFT, context occupancy and wall power. Separate from the Basalt host-KV experiment, with no changes to production Basalt or the MI50 cards. Patch-apply and loopback fixtures verified; hardware runs pending.

### Community dual-MI50 input review, not deployment

- [omgraae/strata-gfx906-qwen4](https://github.com/omgraae/strata-gfx906-qwen4) had 2 stars at the check. The sample configuration and systemd unit expose `0.0.0.0:8080` with no API key. Do not deploy that recipe. Its guide names a Strata base but the clone example does not pin it. The existing matched kit instead pins Strata v0.2.29's peeled commit and the exact patch hash, uses loopback only, and does not install a system service.
- [LianHe-BI/dual-mi50-strata-x99](https://github.com/LianHe-BI/dual-mi50-strata-x99) had 21 stars. Its `x99-api-tap` binds `0.0.0.0:3000` and forwards credentials unchanged to its upstream New API service; the tap's credential lookup labels the request and does not establish authorization. No live authentication test was performed. Its full host installer changes sysctls, journald and services and introduces a manual binary without a repository-provided checksum. Do not run it for this A/B or repeat its hardware modifications on borrowed devices.

Both repositories are MIT and remain reference-only, not forked. Performance and context claims in those repositories are **author-reported** on different configurations. These are not results from the matched kit or proof of fit on another pair of 16 GiB cards.
