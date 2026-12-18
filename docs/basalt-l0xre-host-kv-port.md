# Basalt: L0xRE-KV-inspired host admission

**2026-12-19 kickoff.** The goal is to make more active Qwen4 context practical without guessing how much pinned host memory the engine can commit. Basalt already streams active attention KV; this is a bounded memory admission and observability experiment, not a new attention backend or an install upgrade.

- [Experiment branch, README and test](https://github.com/azg-dev/basalt/tree/experiment/l0xre-host-kv/experiments/l0xre-host-kv): Basalt v0.8.0 source at `bb70ebecd4fa0a0413aceaa42922f36b3fe810b7`. A standalone C++ policy for padded aggregate host KV bytes, reserve, optional remaining pin allowance and overflow passed 14 CPU-only cases. It is not wired into CUDA yet.
- [Donor v0.1.0](https://github.com/seanyourhighness/L0xRE-KV/releases/tag/v0.1.0): `1b1ba9e12e8a45e27100fe5b38e15b6b163693d8`, MIT. Borrowed design goals, no copied source, wheel or model files. Its reported 5M 5090 result is aggregate across 16 requests, not single-context capacity or a Basalt benchmark.
- [Earlier v0.7.3 A/B](https://github.com/azg-dev/basalt/blob/experiment/qwen4-host-kv-ab/experiments/qwen4-host-kv-ab/README.md): resident vs Basalt's already-existing host backing with the same pack and NVFP4 KV. This project's comparison adds an arm on the newer isolated pin: native host streaming plus the proposed admission controls, at the same active residency and precision as the native host-streaming control.

## Why this is not a second host-KV backend

Basalt's [QSA allocation code](https://github.com/jesdga95/basalt/blob/bb70ebecd4fa0a0413aceaa42922f36b3fe810b7/src/models/qwen4exp/decode/layer.cpp) already puts authoritative K/V in device-mapped pinned RAM and limits GPU hot pages, with a 20,480-cell minimum per QSA layer when streaming. At/below the threshold the context stays resident. The [resolver](https://github.com/jesdga95/basalt/blob/bb70ebecd4fa0a0413aceaa42922f36b3fe810b7/src/models/qwen4exp/kernels/kv_stream.cu) already moves selected pages and counts lookups/misses. The gap to test is aggregate admission before the backing allocations, covering simultaneous slots and staged overlap on that path. Basalt already has a host conversation checkpoint pool; only add a recurrent-only tier if a matched measurement shows a separate problem it does not address. No page-selection or quantization change in the first phase.

## Checkpoints (SGT)

| Date | Gate |
| --- | --- |
| Dec 26 | Opt-in preflight and accounting wired to existing layout only after its lifetime/error behavior checks; defaults unchanged. |
| Jan 2 | Single 5090, same Qwen4 pack and NVFP4 KV, native streaming vs candidate; compare with resident where it fits. Get matching first/follow-up retrieval and deterministic output before speed. |
| Jan 9 | Capture actual overlapping clients, cancel/resume, host/VRAM peaks and PCIe traffic. Test recurrent-tier need against the existing checkpoint pool before coding one. |
| Jan 16 | Compare cold/warm TTFT, p95 and throughput at matched precision and occupancy. Separate DFlash2 and later peer-card feasibility from the plain single-GPU trial. |
| Jan 19 | Close with code, measured results and unresolved gates called out separately. |

No CUDA compile, physical GPU check, quality result, dual-card claim or throughput measurement at kickoff. Production Basalt 0.6.2 remains unchanged. No upstream write or device change.
