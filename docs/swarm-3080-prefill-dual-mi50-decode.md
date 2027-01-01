# Custom swarm build: 3080 prefill, dual-MI50 decode, ~1M-token RAM KV pool (design draft)

Status: DESIGN DRAFT with a tested CPU envelope fixture, nothing box-tested. Custom project, not a Strata branch or Slack mirror.
Home: this GitHub hub. The [dual-MI50 bring-up runbook](https://github.com/azg-dev/Strata/blob/mixed-arena-3080-7900xtx/docs/mi50-gfx906-bringup.md) has landed; it is a characterization substrate, not the custom backend or a hardware result. The [matched MI50/5090 rig kit](../bench/qwen4-rig-ab/README.md) is a separate experiment and can supply MI50 baseline data once run.

Target (Ash, 2026-12-10): 3080 10 GB prefills for the dual-MI50 decode rig on cold prompts;
when prefill is idle the 3080 runs its own decode path. Multi-agent swarm on the
Threadripper 1920X / 128 GB box, ~1M-token aggregate RAM-resident KV context.
Hardware: 2x MI50 16 GB (gfx906, 1-year loan, 32 GB HBM2 total, matches the thread-proven
config) + RTX 3080 10 GB (Ampere), 128 GB DDR4.

## Topology

```
                cold prompt
                     |
              [RTX 3080 10GB]  prefill lane (CUDA / llamAmpere candidate)
                     |  KV pages -> pinned RAM pool
                     v
   [MI50 gfx906]  [MI50 gfx906]   custom HIP decode lane (Strata only as bring-up baseline)
        16 GB        16 GB        layer/expert split across the pair
                     |
        [Threadripper 1920X, 128 GB DDR4]
        RAM-resident paged KV pool (all agents), routing, orchestration

3080 when prefill is idle: its own decode path (small model, per docs/3080.md)
```

## KV budget: does 1M tokens fit in 128 GB?

**Dec 18 design correction.** The old estimate of ~46 GiB per 1M was for a different, dense-style layer/head geometry and does not apply here. At [Strata `q4_lite` v0.2.29](https://github.com/Niko1221/Strata/blob/v0.2.29/docs/QWEN4_35B.md#5-not-yet) only 10 of 40 layers keep full attention K/V, with 2 KV heads of width 256. `INT8 K/V + FP16 scale per 64 elements` gives 10 × 2 × 2 × 256 = 10,240 bytes of values plus 320 bytes of scales = **10,560 bytes/token**. That is just attention K/V. An example 128-wide pooled QSA index at one FP32 entry per coordinate per four tokens adds ~1,280 bytes/token across ten layers where that representation is used. See [pinned index allocation code](https://github.com/Niko1221/Strata/blob/v0.2.29/engine/src/q4lite/q4_attn.cu); full index/tail buffers and rounding are backend-specific, so this is a sizing example, not a serialization layout.

| Aggregate occupied tokens | INT8 K/V + scales | With example pooled QSA index |
|---|---:|---:|
| 32,768 | 0.32 GiB | 0.36 GiB |
| 131,072 | 1.29 GiB | 1.45 GiB |
| 262,144 | 2.58 GiB | 2.89 GiB |
| 1,000,000 | 9.83 GiB | 11.03 GiB |
| 1,048,576 | 10.31 GiB | 11.56 GiB |

Additional budget: per-sequence recurrent/conv state, full QSA state and last-token boundary, copies across engines, rounded pages and allocator metadata, quantized model/PLE and expert staging, client/router, OS, scratch and genuinely free RAM. Measure these at idle and under load alongside GPU-free bytes and page-fault/pinned allocation counters. Capacity in host RAM is plausible; this is not proof of comfortable 1M residency under real load, and not a 2M ceiling. Keep authoritative historical pages pageable at first and use a **bounded pinned staging ring**. Two 4,096-token staging buffers cost ~92.5 MiB for the example KV+index payload only; do not pin the whole pool or assume one pinned pointer is recognized by both runtimes. Cap real pinned bytes from measurements, not `MemTotal`.

QEngine inspiration: [community swarm](https://www.reddit.com/r/LocalLLaMA/comments/1yeu0pt/) used a host KV pool, GPU hot cache and warm-prefix routing. Reuse the idea, not the reported memory multiplier or CUDA pack, and not a compatibility claim with Vega 20. The [H100 → MI300X experiment](https://www.neureality.ai/one-model-two-gpu-vendors-disaggregated-inference-from-h100-to-mi300x/) demonstrates a different, CPU-staged cross-vendor path on newer GPUs and a modified vLLM connector. It is precedent for a first host-staged proof, not software support for this Ampere/Vega hybrid model.

## Prefill scheduling and 3080's idle decode lane

1. First measure a cold and a warm **HIP-only** baseline (fixed model/quant/workload). Cold work routed to the same MI50 engine is a safe v0. The 3080 can decode its own small model independently during v0, but a different model warming a prompt cannot reduce the target model's prefill or provide usable state.
2. Once handoff works, use one priority scheduler on the 3080. For cold prefill, admit at most one chunk job at a time, with a per-request queue deadline, memory reservation and cancel token. Stop admitting idle decode work when the prefill queue becomes nonempty. Existing decode yields only after a committed token/window and only if its state can really be checkpointed/resumed. If that isn't supported, finish or reject bounded idle requests; do not cancel user sessions as preemption. Serialize residency changes until measured. Bound pause by measured safe chunk time plus checkpoint/spill/reload cost. One long full-prompt job is not a meaningful bound.
3. Benchmark 512/1,024/2,048-token chunks first at safe memory limits, report queue delay separately from work, track time to next token on the idle decode lane, and switch only when `queue + CUDA prefill + export/copy + HIP import + first decode` beats HIP-only cold TTFT. Include near-saturation and cold model reload; do not multiply one published tok/s rate by the target prompt size and call it a latency guarantee. Reserve space for both models or count unload/reload in the tradeoff. Start with no speculative drafts across the boundary.

## Transport: admitted state, not GPU pointers

Use a same-host CPU-staged interface first, with independent per-runtime bounded buffers and completion events. CUDA publishes a committed snapshot only after the D2H copy completes; the CPU validates it, then HIP copies into inactive staging and publishes state to the chosen decoder only when the entire import completes. GPU cache block IDs, GPU pointers, allocator metadata and CUDA/HIP events don't belong in the wire representation. No P2P, RDMA or cross-runtime zero-copy assumption at this stage.

- Freeze one exact weight/quant/converter and tokenizer/template revision, RoPE/positions, KV scales and group size/layout, offsets, endianness, logical sequence/layer IDs and token prefix hash. Use a versioned, bounded CPU manifest and canonical byte arrays. Identical INT8 labels alone are not compatibility.
- A Qwen4 transfer needs attention K/V, QSA index/tail or a proved exact rebuild, per-layer GDN recurrent state, convolution history, logical positions and the data needed to compute the first decode token exactly once. A prefix with the last token not fed must not import as fully fed. The [pinned engine interface](https://github.com/Niko1221/Strata/blob/v0.2.29/engine/src/q4lite/q4_engine.hpp) distinguishes these states; stock checkpoint/restore is not a portable import contract.
- Stage contract tests: CPU envelope with truncated/mismatched/checksum-invalid data rejected; same runtime export/import and 1/4/32-step greedy parity with one short text fixture; CUDA→host→HIP on the same model, fixed short prompts and compare to HIP-only output/state before expanding. If a section differs, regenerate on matching hardware or explicitly repack and test it; never silently ignore it. If import fails, fall back to HIP-only prefill and account for elapsed time. Only then try 4K, 32K, 128K and multi-agent loads, with memory and timing traces.

**Dec 25 CPU milestone.** The [state-envelope fixture](../bench/swarm-state-envelope/README.md)
validates five explicit state sections, the admission identity, the fully fed boundary, and
manifest and section checksums before staging. Cancellation suppresses a result even after
private staging, and a rejected import selects a fresh baseline prefill rather than using
partial state. Fixed synthetic bytes passed 17 CPU tests, including decoding in a separate
Python process. The fixture does not serialize real tensors or test CUDA/HIP compatibility.

**Jan 1 layout milestone.** The fixture's five sections now have an exact geometry from one
pinned engine, Strata `v0.2.29` `engine/src/q4lite` (Qwen4-35B-A3B, 30 GatedDeltaNet + 10
QSA layers): `bench/swarm-state-envelope/layouts.py` derives each section's shape, dtype and
byte count from that tag's `q4_attn.cu` / `q4_gdn.hpp` arithmetic and rejects a frame whose
lengths disagree, and its digest replaces the synthetic contract ID. Attention KV is 1,056 B
per cell per QSA layer (int8 K/V plus one fp16 scale per 64 columns each), 10,560 B per
token over ten layers, matching the KV budget above; the indexer's pooled keys add 128 B
per token per layer. One sequence at 262,144 tokens is 2.95 GiB of state without logits,
and at 1,048,576 tokens 11.62 GiB, of which the fixed 60 MiB recurrent state plus 2.8 MiB
of convolution history is paid once per sequence regardless of context. Two consequences
for this design: the v1 envelope caps (1 MiB per section, 4 MiB payload) are 16x below the
smallest real envelope, so a v2 needs limits from a measured capture; and the page table is
excluded from the transfer because it is device-local. Everything here is source arithmetic,
not a measurement: no HIP build of this geometry has been made for gfx906, and no CUDA/HIP
state has been compared. 22 new CPU tests (39 total) cover the arithmetic, the format and
context dependence of the digest, and rejection of off-by-one, wrong-format and
wrong-section-set frames.

## Routing

Keep an engine-neutral local router. Route warm requests to their current trusted session if model, template and prefix match. Cold requests initially go HIP-only; use CUDA prefill after the handoff passes benchmarks and a bounded queue has room. Use least-busy measured load, not GPU count; a timeout or buffer limit routes to the baseline. Keep separate session namespaces and validate actual prefix hash before reuse. Budget ~1M as **aggregate** occupancy and reserve output headroom; e.g. four 256K-cap slots or eight 128K-cap slots can sum to ~1M capacity, but do not promise all filled/active, and idle retained prefixes count against RAM. Measure per-stream TTFT, cold/warm handoff bytes and active slots separately from total configured occupancy.

## Critical dependency: Qwen4-35B thinking fix (Strata #9245)

When enabling thinking on the affected Strata Qwen4-35B profile, use the documented #9245 fix: `qwen4_strict_thinking: true` and `--eos-ids 248046`. The affected profile could terminate on `<|endoftext|>` (248044) with an empty answer; see the [fork note](strata-qwen4-thinking-eos-9245.md). For the eventual custom server, verify the exact tokenizer/template and test terminators rather than copying IDs to a different pack. The initial handoff experiment is greedy, text-only and thinking off.

## Open questions

1. Does the MI50 pair decode Qwen4-35B-A3B GSQ-RCO at the thread's 112.5 tok/s 2-way on
   THIS box? (M1 runbook + Ash's validation.)
2. KV layout byte-compatibility between Strata CUDA and HIP int8 paged KV (source audit).
3. 3080 prefill tok/s for a 35B-class model on 10 GB + DDR4 spill (community figure is for
   Qwen3.8-Flash; 35B prefill on 10 GB may be too slow to beat the HIP-only baseline).
4. Threadripper 1920X PCIe lane budget: 2x MI50 + 3080 = 3 cards; check bifurcation and
   slot power.

## Next gates

- M1 runbook is present; actual stock-VBIOS dual-MI50 measurements and exact local PCIe enumeration are the gate. Obtain short no-draft cold/warm baseline without changing loaner firmware or host drivers.
- Engine lane chosen for the contract: Strata `v0.2.29` q4lite at Qwen4-35B-A3B int8 KV, with the state geometry pinned in `layouts.py`. Remaining before any CUDA-to-HIP step: build the producer and importer adapters that read and write these five sections on one backend, then run the same-backend two-process 1/4/32-step greedy parity test with a short text fixture. The producer must be able to say which sections it cannot regenerate (attention KV for a prefix is recoverable only by replay; the indexer's pooled keys likewise), and the importer must refuse a partially fed prefix. No physical tests were performed in this design session.
- Idle decode remains its own optional lane; characterize it separately before enabling scheduler preemption. This project remains a paced custom build, not a deployment of a Strata service.
