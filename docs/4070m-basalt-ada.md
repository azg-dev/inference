# Basalt-Ada laptop Qwen4 research lead

Status: community reference, not reproduced here. This is separate from the Inkling two-tier KV and LoopMax work.

- [Public Basalt-Ada laptop fork](https://github.com/azg-dev/qwen4-ad107-forge). The upstream commit below is the reference for this note.

- [Qwen4 AD107 Forge upstream](https://github.com/nethangabrielb/qwen4-ad107-forge), pinned to [`caaf70a3edfea9d96fb11380b655e6cbc86410d3`](https://github.com/nethangabrielb/qwen4-ad107-forge/commit/caaf70a3edfea9d96fb11380b655e6cbc86410d3). The repository has an MIT license; model and dependency terms are separate.
- [Original Reddit report](https://www.reddit.com/r/LowEndLocalAI/s/etXY7henTf) and [author's benchmark logs](https://github.com/nethangabrielb/qwen4-ad107-forge/blob/main/docs/BENCHMARKS.md).
- Measured by the author on native Windows 11 with a 6 GB RTX 4050 Laptop GPU, i5-13420H, one 16 GB DDR5 DIMM, and PCIe 4 NVMe. At a 64K window with about 58K prompt tokens: 1,006–1,061 tok/s prefill (~54 s), 32.1 tok/s conversational decode and 35.1 tok/s structured decode. The separately reported 106 tok/s was structured decode at 16K, not 64K chat.
- The published setup uses patched Basalt-Ada, an Unsloth UD-IQ2_S backbone, a standalone Q8_0 NVMe Engram, and DFlash2 speculation. It depends on GPU memory, host RAM and storage rather than fitting the full model in VRAM. The 64K run's three needle recalls test retrieval only, not coding quality or general long-context reasoning.
- RTX 4070 Laptop is listed in the project's Ada Windows target family. It is a replication candidate, not a measured result. Match the reference quant/runtime first, start at 16K and log free VRAM, RAM, pagefile, input throughput, and conversational versus structured decode separately before attempting 64K. Keep the 4050-specific cache sizing and Intel-specific tuning out of the starting assumptions.

## PolyStrata vs Basalt Ada: 4070 Laptop / 7940HS trial

**Run kit staged, no laptop result.** The [4060 Laptop comparison](https://www.reddit.com/r/LowEndLocalAI/s/ALrVgzTmG4) used 64 GB of RAM and different engine/quant/draft combinations. Its 87.3 tok/s PolyStrata row was about 165K actual input inside a 256K window on repetitive text, not a 256K non-repeating prompt. Basalt NVFP4 completed throughput tests but went 0/6 on 1M recall; the Q4_K_M recall success was a different run.

The kit pins PolyStrata (the source's reported commit), the separately selected Basalt-Ada base and Forge patches, and the exact Unsloth GGUF/Engram revisions and file hashes. It uses deterministic synthetic requests, independent timing and exact-recall tests, and a loopback-only client. Both Forge patches passed applicability checks. The strict same-GGUF Ada dry run rejected Q8_0 projections requiring BF16; `--compat-bf16` is a conversion, not a byte-preserving engine-only test. The fallback compares different engine + quant + Engram stacks. No full conversion, build, or real model inference ran; six local fixture tests passed. The source's configs archive was not used.

Next on the laptop, when authorized: confirm OS, VRAM, RAM, SSD and AC/TGP profile; start with ~4K actual input inside 16K, drafts off; log cold prefill, decode, exact recall and thermal/memory telemetry separately. Advance to ~12K, then ~58K in 64K only if both stacks fit, pass recall and have no throttling or truncation. No 256K/1M claim or hardware change.

[Run kit and pinned weight manifest](https://github.com/azg-dev/qwen4-ad107-forge/blob/59a06385523a5693a5ce62593d7a29ffae93c8b4/bench/laptop-ab/README.md).
