# NInfer-Volta on dual 16 GiB Tesla V100s

## 2026-12-17: pinned fork and design

- [Personal fork](https://github.com/azg-dev/ninfer-volta) and [four-stage project plan](https://github.com/azg-dev/ninfer-volta/blob/ab269aa5c9eb4aa576877e471639975d548a8d1a/docs/dual-v100-16gb/README.md).
- Base: [drcain1/ninfer-volta `v100-qwen4-20261216-tierb`](https://github.com/drcain1/ninfer-volta/tree/v100-qwen4-20261216-tierb), tag commit `c7aa9377b58b532288aa7e1972eb90f1d6a5e946`. The base already has a generic TP2/EP planner, but the multi-rank path requires device-resident per-layer embeddings. The first change targets the embedded NF4 table in shared host RAM and budgets each GPU independently before loading the model.
- Initial target: two V100 SXM2 `sm_70` cards on the same host, NVLink verified at runtime, Qwen4-35B-A3B text-only, one request, a small context and no speculation. Validate exact rank ownership and transfers before performance tuning.
- **Evidence: design and source review only.** No CUDA build, hardware run, fit, parity or speed claim. The upstream benchmark uses one 32 GB PCIe V100. The [tuxKOH Qwen4 release](https://github.com/tuxKOH/ninfer-v100xN/blob/master/docs/qwen4-release.md) measures four 16 GB SXM2 V100s. Neither measures this two-card setup.

## 2026-12-17: metadata-only PLE diagnostic

[Read-only inventory and transfer estimator](https://github.com/azg-dev/ninfer-volta/blob/8334b529297085eb63069cfa885074ec3706fb49/tools/dual_v100/ple_inventory.py), with [proof and limits](https://github.com/azg-dev/ninfer-volta/blob/8334b529297085eb63069cfa885074ec3706fb49/docs/dual-v100-16gb/README.md). Six CPU fixture tests passed. The diagnostic reports paged NF4 bytes assigned to each device on the existing TP2 route, compact host table rows, and decoded BF16 bytes under two candidate transfer schemes. It reads only the entry metadata, not tensor data. Non-PLE model allocations are not included.

The upstream local rank workers are separate processes, so a per-rank host table would duplicate memory. The next fixture will check the single-owner handoff and both consumers' completion before reusing a window. No host PLE runtime support, CUDA build, full-model fit, or V100 benchmark is claimed.
