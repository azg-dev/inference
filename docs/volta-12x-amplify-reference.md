# Volta 12X AmPLIfy: DeepSeek V4.1 Flash 1214 reference

2026-12-18. [Upstream kit](https://github.com/ProprietaryLegal/Volta-12X-AmPLIfy-DeepSeek-V4.1-Flash-1214-NVFP4-12xV100-SXM2-PP3xTP4), observed at `3e700d6fef96f0b7adad782f06ec29ca7862e9ee`; [author's r/LocalAIServers write-up](https://www.reddit.com/r/LocalAIServers/s/Nh8HHnZmLF). Apache-2.0 for original kit files, 6 stars and 0 forks at check. Reference only: no fork, installation, hardware purchase, or independent reproduction.

**Why keep it:** it is a future option if low-cost electricity becomes available in Johor Bahru (JB). That is a condition, not a verified tariff or a claim the build is economical today. Twelve GPUs at the reported 190 W/card cap total **2.28 kW in GPU power caps alone**; host, storage, PSU losses and cooling sit outside that figure. Use metered wall draw, local tariff and facility limits if assessing the economics later. Don't treat a configured cap as measured consumption.

## What the author ran

- **12× V100-SXM2 32 GB** with three four-card NVLink islands and 1 TB host RAM. Pipeline parallel 3 × tensor parallel 4; pipeline handoffs cross PCIe. It uses a specialized `sm_70` build from a fork of 1Cat-vLLM and DSpark speculation. The author's deployment loads all 15,360 routed experts from its NVFP4 pack into GPU memory; Volta unpacks the quantized weights in software. This is not full precision and does not imply native FP4 hardware.
- With DeepSeek V4.1 Flash 1214, cold input, greedy generation, thinking off and 1,024 output tokens, one run per cell: at **128K**, reported **17.8 s TTFT**, **7,375 code-input tok/s prefill**, **201 code / 106 prose tok/s decode**. Across 1K–256K the author reports roughly **174–227 code / 96–106 prose tok/s decode**. These are workload-specific author readings, not this hub's benchmark.
- In the author's 32K-concurrency test, three simultaneous code requests reached **489 tok/s aggregate** (157–169 per stream), four reached **487**; do not extrapolate to eight. The kit documents up to eight slots and 524,288 tokens per request, not peak speed at all eight or proof that all were filled in that table. Reported quality results for model version 1017 are not a quality evaluation of 1214. The DGX Spark comparison is not a controlled A/B.

## Use the measurement design, not the installer

Separate cold prefill, TTFT, code vs prose decode, individual streams, aggregate throughput and actual concurrency. Record precision, draft mode, input/output counts, topology, expert residency and wall watts; repeat cells before comparing tails. This is a design reference and a long-term power-dependent option. The present 5090 + 5060 Ti, dual MI50, and smaller NVIDIA host setups do not match this all-experts-resident memory budget or the three Volta NVLink islands. Do not copy its speed into those lanes.
