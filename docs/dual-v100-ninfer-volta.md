# NInfer-Volta on dual 16 GiB Tesla V100s

## 2026-12-17: pinned fork and design

- [Personal fork](https://github.com/azg-dev/ninfer-volta) and [four-stage project plan](https://github.com/azg-dev/ninfer-volta/blob/ab269aa5c9eb4aa576877e471639975d548a8d1a/docs/dual-v100-16gb/README.md).
- Base: [drcain1/ninfer-volta `v100-qwen4-20261216-tierb`](https://github.com/drcain1/ninfer-volta/tree/v100-qwen4-20261216-tierb), tag commit `c7aa9377b58b532288aa7e1972eb90f1d6a5e946`. The base already has a generic TP2/EP planner, but the multi-rank path requires device-resident per-layer embeddings. The first change targets the embedded NF4 table in shared host RAM and budgets each GPU independently before loading the model.
- Initial target: two V100 SXM2 `sm_70` cards on the same host, NVLink verified at runtime, Qwen4-35B-A3B text-only, one request, a small context and no speculation. Validate exact rank ownership and transfers before performance tuning.
- **Evidence: design and source review only.** No CUDA build, hardware run, fit, parity or speed claim. The upstream benchmark uses one 32 GB PCIe V100. The [tuxKOH Qwen4 release](https://github.com/tuxKOH/ninfer-v100xN/blob/master/docs/qwen4-release.md) measures four 16 GB SXM2 V100s. Neither measures this two-card setup.

## 2026-12-17: metadata-only PLE diagnostic

[Read-only inventory and transfer estimator](https://github.com/azg-dev/ninfer-volta/blob/8334b529297085eb63069cfa885074ec3706fb49/tools/dual_v100/ple_inventory.py), with [proof and limits](https://github.com/azg-dev/ninfer-volta/blob/8334b529297085eb63069cfa885074ec3706fb49/docs/dual-v100-16gb/README.md). Six CPU fixture tests passed. The diagnostic reports paged NF4 bytes assigned to each device on the existing TP2 route, compact host table rows, and decoded BF16 bytes under two candidate transfer schemes. It reads only the entry metadata, not tensor data. Non-PLE model allocations are not included.

The upstream local rank workers are separate processes, so a per-rank host table would duplicate memory. The next fixture will check the single-owner handoff and both consumers' completion before reusing a window. No host PLE runtime support, CUDA build, full-model fit, or V100 benchmark is claimed.

## 2026-12-18: CPU host PLE handoff fixture

[Reference fixture](https://github.com/azg-dev/ninfer-volta/blob/706d228cb47f8a4d9f2ea503c1b2c8eb6fbd129d/tools/dual_v100/ple_handoff.py) and [tests and limits](https://github.com/azg-dev/ninfer-volta/blob/706d228cb47f8a4d9f2ea503c1b2c8eb6fbd129d/docs/dual-v100-16gb/README.md). Five handoff tests and the six inventory tests pass on CPU. One producer computes each live position; both simulated ranks see the same BF16 words and exact positive-zero padding. The fixture checks both-rank retirement, stale generations and cancellation before slot reuse. No actual cross-process transfer, host-table integration, CUDA build or fit claim.

A [separate Lapilli result](https://www.reddit.com/r/v100/comments/1ynl8h6/i_never_expected_to_run_multiple_coding_agents_on/) is a useful dual-SXM2 comparison, not NInfer validation. Its [peer transfer proposal](https://github.com/chris83-dev/lapilli-v100/pull/30) keeps pinned-host handoffs as baseline and treats peer transfer as optional and hardware-qualified.

## 2026-12-19: per-rank VRAM ledger

[Manual ledger and test notes](https://github.com/azg-dev/ninfer-volta/blob/ef5dc65232daa74a762947a1b4f0ae6c661e42e7/docs/dual-v100-16gb/README.md#2026-12-19-manual-per-rank-vram-ledger). Startup and serving are budgeted separately on each device, no pooling, and an unknown allocation remains unknown. Five new CPU tests passed, 16 total. This is arithmetic on supplied figures, not an engine memory dump or fit check. Next: connect the accounting to NInfer's materialization and capacity plans.

## 2026-12-20: offline NInfer report adapter

[Report adapter and evidence limits](https://github.com/azg-dev/ninfer-volta/blob/2cd1a51c318d867b2e926af7ee96dd3381ec1cbf/docs/dual-v100-16gb/README.md#2026-12-20-bring-existing-engine-reports-into-the-memory-review). Four synthetic CPU tests passed, 20 total. The tool extracts separate rank allocations, startup budget and a post-load free-memory sample from a saved server report. It does not treat overlapping counters as disjoint or substitute post-load free memory for the pre-load budget. No real report, CUDA build or fit check.

## 2026-12-21: two-process CPU handoff fixture

[Fixture evidence](https://github.com/azg-dev/ninfer-volta/commit/df517820f9414f3bdc09f498104497384dc8ac9d): two separate local CPU workers returned byte-exact BF16 fixture windows over pipes across two generations, and one acknowledgement alone could not release an occupied slot. All 21 CPU tests passed. This is test transport and producer bookkeeping, not the NInfer worker protocol or GPU validation.

## 2026-12-22: NInfer input sender CPU fixture

[CPU C++ fixture](https://github.com/azg-dev/ninfer-volta/commit/2520a9622c75d3afda26810b701f478f09ce87e1): NInfer’s existing input sender split a shared buffer into bounded chunks for both ranks under simulated backpressure and kept its owner until both transport acknowledgements. Receiver-side storage still needs a separate device-retirement signal. All 21 prior Python tests also passed. No engine receiver, actual model or CUDA run.

## 2026-12-23: CPU receiver contract

[CPU C++ receiver fixture](https://github.com/azg-dev/ninfer-volta/commit/21d426f8bd341f66454627ddc4204aca7610b8e6) validates a preallocated receive buffer for both PLE widths and rejects stale IDs, out-of-order chunks, partial windows and nonzero padding. It uses the NInfer byte codec but is not running in the worker. No GPU build, fit or performance result.

## 2026-12-24: offline rank geometry screen

[Metadata-only TP2 shape screen](https://github.com/azg-dev/ninfer-volta/commit/ac2586dd1f262224dfd415296a96e8428f107a86) reports rank counts under EP1 and EP2, flags invalid partition widths, and keeps current device PLE shard parity separate. Four new CPU fixture tests passed, 25 total. No encoded slice, CUDA path or memory fit has been established.

## 2026-12-25: NVFP4 shard-byte oracle

[CPU reference](https://github.com/azg-dev/ninfer-volta/commit/73f42aafeadf6131434941eb2402e460fd476eb8) checks row and column slices for both ranks on synthetic NVFP4 bytes. It compares packed codes, swizzled scales and the unchanged matrix scalar against a separate loop-based packer. Three new tests passed, 28 total. The engine materializer, Volta dispatch and GPU fit remain untested.

## 2026-12-26: native NVFP4 copy-plan cross-check

[CPU C++ fixture and Python byte-oracle check](https://github.com/azg-dev/ninfer-volta/commit/60c58a6d4d043ca4d84475bdf0bf24dbbf20315f): the real artifact reader and encoded-copy planner matched exact bytes for a retained tensor, both TP2 ranks on each split axis, and a recomposed 64-row scale-tile seam. The planner rejected an incomplete destination. The build used buffered file I/O only; no runtime materializer, Volta repack, worker integration, CUDA or GPU test ran. The 28 Python unit tests still pass. Next: check collective shapes and lifecycle per rank.

## 2026-12-27: collective shape and byte ledger

[Metadata-driven ledger](https://github.com/azg-dev/ninfer-volta/commit/46997d904c726e9ce244bd3dfae4ed0eba83fc1b) prints the collectives the two-rank Qwen4 path enqueues, the ranges the engine declares for them, whether each call is inside a range under the engine's own rule, and the payload bytes per layer and per step. Eleven new CPU tests passed, 39 total. No CUDA, weight payload or hardware was used.

Two source facts narrow the design. Sequence parallel exists only on the Spark target (`workspace.cpp:19-22` against `cmake/NinferPlatform.cmake`), so two V100s get no ReduceScatter, AllGather or per-column Broadcast and every prefill column crosses the full residual all-reduce. The same macro gates the native backend, so NCCL is the only collective route there. With a synthetic 2048-wide, 40-layer, 2048-word PLE geometry, one decode step is about 164 KiB of payload per rank while one 2048-column prefill chunk is about 328 MiB, 8 MiB of it the device PLE merge. Prefill, not decode, is where the transport choice matters, and the host-PLE plan removes 8 MiB from each chunk. Lifetimes are unchanged: calls enqueue on the caller's stream, vocabulary and PLE buffers are persistent, and the only cross-stream guards are the PLE lookup's wait and record. Next: hardware-free checks are near their limit for this gate, so the remaining work is the real artifact's metadata and, later, measured transfers.

## 2026-12-28: two-rank V100 run sheet

[Run sheet from the engine's own build, launch and planner code](https://github.com/azg-dev/ninfer-volta/commit/910a35bd4dc77e3a2d58f517fad1a0464124ec95). Distributed is an opt-in build (`NINFER_ENABLE_DISTRIBUTED=ON`) that requires NCCL headers and library, and on the V100 target NCCL is the only collective route because the native backend and sequence parallel are Spark-only. The coordinator spawns one worker per rank and passes the bootstrap over stdin, so a single host with two cards is one node and two ranks on devices 0 and 1. On more than one rank the planner forces device PLE and splits the table shards across ranks, so host placement is not reachable by configuration and each step pays the full-width merge; DFlash2 is rejected outright on two GPUs. Qwen4 also carries a Volta-specific path with its own GDN fold stream, which a latency reading must account for. Nothing was compiled or run: the open items are the accepted KV dtype on V100, actual free VRAM, whether the cards have a peer path, and whether split PLE plus weights fit in 16 GiB each.

## 2026-12-29: what the Volta path covers for Qwen4

[Source audit of the V100 weight and execution path](https://github.com/azg-dev/ninfer-volta/commit/521bdf0b2ba599261878afd8f375f4abd19f26e1), nothing compiled or run. Qwen4 repacks eligible matrices into the Volta group-major layout at load, but eligibility is narrow and the layout demands full alignment: NVFP4 needs rows divisible by 128 and columns by 128, FP8 needs rows by 32 and columns by 128. A Volta fragment can be neither sliced nor row-viewed, so each rank's shard has to be taken from the artifact layout before prepacking, and an unaligned shard silently stays on the generic path. The larger finding is that the fused Volta ops, capped at 16 tokens, are wired into Qwen3.5 from 11 sites and into Qwen4 from none: on V100, Qwen4 runs generic quantized linears in every phase including single-token decode. The kernels are prebuilt and not in the tree, so sm_70 dispatch coverage and the size of that gap remain measurement questions.

## 2026-12-30: the fused Volta path is Qwen3.5-shaped

[Correction and scope for the fused Volta ops](https://github.com/azg-dev/ninfer-volta/commit/3a9b70701c0a9f488c3508eaf78cfd3b9b38af7d). The previous day called a Qwen4 decode port bounded work; reading the header in full shows half of it is. The group-major linear ops and the BF16-to-group-major staging take the contraction width as an argument and accept 1 to 16 tokens, so they can be called with Qwen4's widths. The norm and control fusions are hard-coded to Qwen3.5 geometry (D=5120, H=48, K=6144, control widths 96 and 48), so a Qwen4 port needs new kernel variants for those shapes, which is real kernel work rather than wiring. The 16-token cap also means this helps decode and small batches only, never prefill. On the compiler: nvcc 12.6.68 runs from a 28 MB userspace conda tarball, but the CUDA header packages in that channel are metapackages and the variants holding the real headers were not reachable at the paths tried, so no engine source has been compiled yet.

## 2026-12-31: compile checks move to CI, CUDA 12.8 or 12.9 required

[Harness and constraint](https://github.com/azg-dev/ninfer-volta/commit/f74804fd). The V100 target refuses any CUDA below 12.8 or at or above 13.0 at configure time, with the engine's own message that Core uses CUDA 12.8 APIs and CUDA 13 removes sm_70, which matches what the independent upstream V100 reports say. Compile-only checking therefore runs as a GPU-free CI job in the CUDA 12.9 devel image, building the model execution library for sm_70, with a second non-blocking stage that tries the distributed library and shows whether NCCL is available there. Three harness failures are recorded so they are not repeated: the 12.6 image fails configure, the container shell is dash so pipefail aborts, and a full parallel build is OOM-killed on the hosted runner. The scoped build was still running at the time of writing, so this entry records the harness and the version constraint, not a compile result.

## 2026-12-31 (later): Qwen4 sources and the NCCL library compile for sm_70

[Compile evidence](https://github.com/azg-dev/ninfer-volta/commit/46b690e5). Run 52933205844 on commit 5b7a4337, inside the CUDA 12.9.1 devel image with CUDA 12.9.86 and NCCL 2.27.3 and no GPU attached: eight Qwen4 translation units compiled for sm_70 (load, parallel plan and weights, program planning, PLE driver, execution text and MTP, startup), and the distributed library built and linked `libninfer_distributed_cuda.so` against NCCL. An earlier full-library attempt compiled 456 of 914 targets with no compiler error before the hosted runner ran out of memory and killed nvcc on the fp8 causal-attention unit. So the branch now has evidence that its own model code compiles for the V100 target; the ops kernel library has not been built to completion, and nothing has been executed.

## 2027-01-01: the ops kernel library compiles for sm_70, except one attention unit

[Sharded compile evidence](https://github.com/azg-dev/ninfer-volta/commit/63f4cbc3). The ops library was split into four CI shards of 109 object targets each, one object at a time on separate 16 GiB runners. Three shards compiled everything for `sm_70`, 327 targets with no compiler errors across the attention, RMSNorm, RoPE, GEMV and PLE kernel families. The fourth compiled 91 of 109 and then the runner killed nvcc on the k8v4 causal-attention unit, the same class of unit that killed the earlier full build, so that is memory on the hosted runner rather than a source problem. With the eight Qwen4 units from the same run, 418 of 436 ops objects and all eight model objects now compile for the V100 target on CUDA 12.9.86. Nothing has been executed.

## 2027-01-02: which experts and which intermediate slice each rank owns

[Per-rank ownership arithmetic](https://github.com/azg-dev/ninfer-volta/commit/942b160c3651912f4cac06f2d9368b14b1a14ac7). The two-rank MoE split in the planner has two regimes that both get called expert parallelism. Under EP2 the expert ids are the split axis: rank `r` takes ids `r, r+2, r+4, ...`, each id remapped through the layer priority when the artifact carries one and the list sorted, and every rank keeps the full intermediate width for its own experts. Under EP1 the width is the axis: both ranks keep every expert and take one contiguous half of the intermediate. The new tool computes both from the v3 text config and reports coverage as named gaps, covering ids exactly once under EP2 and a gapless tiling of the width under EP1, plus the per-rank expert count and column count that a placement or memory-fit question starts from. Six new CPU tests, 45 in the suite, all passing. It does not read weights, predict bank placement or offload, recover the priority table from a real artifact, or assign the shared expert and router. Nothing was compiled or run on a GPU.

## 2027-01-02 (later): 426 of 436 ops objects compile, the last ten are one unit and its queue

[Run 53270700280 and the fix](https://github.com/azg-dev/ninfer-volta/commit/34afa47b4a2ebf48ef27321ddfaf77fb1493be03) on commit `582c937b`. The `compile` job passed in under three minutes and ops shards 0, 1 and 2 passed again, taking the ops count to 426 of 436 objects with sm_70 compile evidence. Shard 3 reached object 92 of 109 and the runner killed nvcc on the same unit as yesterday, `softmax_attention/dense/causal_cache/k8v4/launch.cu`, after about seventy minutes. A new job rebuilt the 18 targets behind that point, got through eight, and was killed on the same unit again at position nine, which shows the earlier stop was the unit churning until the kernel's OOM killer took it rather than a slow failure.

The ten objects still without evidence are that unit and the nine targets behind it in serial order: causal-cache int4 v100 launch, dense context plan, kpool_mla indexer and sparse_mla, QSA indexer, prepare and sparse_gqa v100 launch, relative-attention plan, and sliding-window attention. The tail job now builds those nine with `ninja -k 0` so one kill cannot hide the queue, and retries the killed unit alone with `-Xptxas -O0` under its own timeout, which is the cheapest change that might bring it inside a 16 GiB hosted runner. Both stay non-blocking. If `-O0` still does not fit, the unit needs a bigger runner or a local build, and that is a gate note rather than a source problem. Nothing was executed, and none of this is a correctness or speed claim.

## 2027-01-02 (evening): 435 of 436 ops objects compile, the last one is a memory question

[Run 53279136175](https://github.com/azg-dev/ninfer-volta/commit/be4d460750d9ff086a9ad749abc4191841ae440e) on commit `ddb348c4`. The CI tail job rebuilt every ops target that sat behind the killed attention unit, using `ninja -k 0` so a single kill could not stop the queue, and all of them compiled for `sm_70`. That puts 435 of 436 ops objects on record with sm_70 compile evidence; the only one missing is `softmax_attention/dense/causal_cache/k8v4/launch.cu`, which the 16 GiB hosted runner has killed on every attempt.

The first attempt at retrying that unit with ptxas optimisation off did not reach the compiler: the step rewrote ninja's command line by hand and lost the build directory, so nvcc failed at once on its dependency file. It now passes `NVCC_APPEND_FLAGS="-Xptxas -O0"` to ninja under a timeout, which leaves the command intact. Whether the unit fits at `-O0` is still open; if it does not, the unit needs a larger runner or a local build, and the gate is a resource question rather than a source problem. Nothing was executed.

## 2027-01-02 (night): the last ops object is slow at -O0, not rejected by it

[Run 53284054225](https://github.com/azg-dev/ninfer-volta/commit/ea2a8ceaafb4f314247580d36c135afefb8e33c0) on commit `be4d4607`. The queue step compiled all 17 targets behind the killed attention unit again, so 435 of 436 ops objects have sm_70 compile evidence. The retry with `-Xptxas -O0`, this time handed to nvcc through `NVCC_APPEND_FLAGS` so ninja keeps its own command line, was not killed at all: it compiled for the full thirty minutes of its timeout and was still running when the timeout fired, with no `Killed` line in the log.

That reframes the unit. At default ptxas effort the runner's OOM killer takes it; at `-O0` it fits in memory but needs more than half an hour of compilation. The retry now gets seventy-five minutes inside a 150-minute job, which is the last cheap attempt. If it still does not finish, the honest conclusion is that this unit needs a larger runner or a local build, and that is a resource gap rather than a source problem. Nothing was executed.

## 2027-01-02 (close of day): the compile gate closes at 435 of 436, the last one is a runner limit

[Run 53291517947](https://github.com/azg-dev/ninfer-volta/commit/c029d9643354109ab66759b025fe7f45f9671520) on commit `ea2a8cea`. With seventy-five minutes at `-Xptxas -O0` the k8v4 causal-attention unit was killed again, twice in the log, with `FAILED:` on the object and `Killed` and no compiler diagnostic. Lowering ptxas effort did not make it fit; it only made the unit take longer to exhaust the runner, which kills it after roughly seventy minutes at default effort and after more than thirty at `-O0`. The limit is memory on a 16 GiB hosted machine, not the source.

So the gate closes where it can: 435 of 436 ops objects and all eight Qwen4 translation units have sm_70 compile evidence on CUDA 12.9.86, and the single exception is named, reproduced and explained. The retry step now sits behind a `workflow_dispatch` input that is off by default, so ordinary pushes no longer spend an hour on it, and it stays for a larger runner or a toolchain change.

What remains is a decision, not another retry: build that unit on a machine with more RAM, reduce its cost at the source with a smaller tile instantiation set for the k8v4 cache path, or accept and state the gap. Nothing was executed on a GPU.
