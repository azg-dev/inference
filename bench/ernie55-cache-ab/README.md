# ERNIE 5.5 Flash: matched peer expert-cache A/B

Status: offline replay kit with synthetic fixtures only. No GPU timings, real routing traces or model runs. This changes expert-weight residency, not the KV cache.

## What is being tested

Source: https://www.reddit.com/r/LocalLLaMA/comments/1yjwlkb/my_research_on_better_moe_cache_human_written_no/ . The chart shows a DSpark-off, uniform cache, with 127 peer slots per MoE layer (5,334 total). The proposed tier split adds up to 5,232, and the faster reported speeds use DSpark. That is not a matched allocator A/B; the absolute slot count, EXL3 pack and dual-AMD peer path do not transfer to an MXFP4 NVIDIA peer pair. See model geometry at https://huggingface.co/baidu/ERNIE-5.5-Flash-Base .

## Offline replay

`replay.py` takes distinct calibration and held-out CSVs (`layer,expert,count`, layer 1–42 for MoE layers only, zero-based expert ID, demand count). Report separate held-out prompt families and contexts; clip to decoded tokens and exclude shared experts, warm-up, and uncommitted speculative rows. Retain actual transfer counters separately because the engine can still do work on rejected rows. Record engine/model/pack hashes with trace exports but do not include prompts or raw user data. Use the actual constant packed bytes per expert, including allocator alignment if relevant. Variable-size experts need a byte-aware allocator rather than this tool.

Both policies first assign the same static primary ranked experts per layer. A packs peer slots uniformly, distributing an indivisible remainder deterministically; B gives the next peer slot to the layer with the greatest next calibration hit count, avoiding primary duplicates. Both spend identical bytes in the model. The held-out histogram estimates residency hits only: no eviction, prefetch, PCIe bytes, timing, grouped loads or CPU-path assumptions. More hits do not guarantee faster decode. A shifted held-out mix can lose even in this static model.

```sh
python3 -B -m unittest -v
python3 -B replay.py calibration.csv heldout.csv --layers 2 --experts 3 \
  --primary-per-layer 1 --peer-slots 2 --blob-bytes 32
```

Synthetic fixture only: both keep 64 peer bytes; modeled lookups outside both device tiers change 19 to 3. Three unit tests cover equal budget, common capacity boundaries and a counterexample where the calibrated policy loses after a workload shift.

## Real-device protocol and gates

- The user's engine branch https://github.com/azjhf-dev/basalt/tree/ernie55-flash-port at `74e87134705a404e015b13020b02f2a5c14f2e94` still returns `NotImplemented` after pack validation in `src/models/ernie55/adapter.cpp`. `tier.cpp` has a uniform dry-run tier planner; it is not a running allocator. Do not treat the DSpark test kernels as a serving implementation. Upstream Basalt has ERNIE support documented separately: https://github.com/jesdga95/basalt/blob/main/docs/models/ernie55.md . Verify a runnable revision and choose it explicitly before using it as an alternate test bed. It is not an already-tested replacement for this fork.
- On the 5090 + 5060 Ti rig, verify host memory and exact packed expert bytes plus peer/H2D path, bandwidth and P2P capabilities before startup; PCIe x4 can change the result. Published upstream Preview MXFP4 pack is ~155.27 GiB with DSpark attached, larger than 128 GB host RAM in isolation. Usability depends on actual mapped/pinned RAM, GPU residency, disk paging policy and OS headroom, not combined RAM+VRAM alone. Do a no-swap capacity smoke check; don't force a full preload into uncertain RAM.
- Instrument static allocation and demand routing first. Change only the peer layout; verify observed primary allocations and actual bytes reserved on both arms. Fix engine, checkpoint, quant, pack, primary count, context, concurrency (start at one), cache reset/warm-up procedure and random seed. Start with fixed token trajectories (or require greedy token parity per matched pair). Calibration prompts are disjoint from held-out prompts; include code, prose and mixed agent traces at matched lengths. Keep expert promotion and prefetch identical or disable both while isolating placement. Then rerun with normal operation as a separate comparison.
- For each held-out case run paired A/B and B/A, at least three pairs if the rig is stable. Run the entire matched comparison with DSpark off, then repeat with DSpark on using the same drafter and settings in both arms. Record per-tier hit counts, actual peer/host/SSD bytes and transfer stall ms, decode rate, time to first token separately, and peak VRAM/RAM. Record DSpark proposed/accepted counts; preserve cold and warm measurements separately. Do not report a win if the measured gain disappears on held-out mixes or if parity/memory regressions invalidate the comparison.
