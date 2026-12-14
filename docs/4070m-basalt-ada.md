# Basalt-Ada laptop Qwen4 research lead

Status: community reference, not reproduced here. This is separate from the Inkling two-tier KV and LoopMax work.

- [Public Basalt-Ada laptop fork](https://github.com/azg-dev/qwen4-ad107-forge). The upstream commit below is the reference for this note.

- [Qwen4 AD107 Forge upstream](https://github.com/nethangabrielb/qwen4-ad107-forge), pinned to [`caaf70a3edfea9d96fb11380b655e6cbc86410d3`](https://github.com/nethangabrielb/qwen4-ad107-forge/commit/caaf70a3edfea9d96fb11380b655e6cbc86410d3). The repository has an MIT license; model and dependency terms are separate.
- [Original Reddit report](https://www.reddit.com/r/LowEndLocalAI/s/etXY7henTf) and [author's benchmark logs](https://github.com/nethangabrielb/qwen4-ad107-forge/blob/main/docs/BENCHMARKS.md).
- Measured by the author on native Windows 11 with a 6 GB RTX 4050 Laptop GPU, i5-13420H, one 16 GB DDR5 DIMM, and PCIe 4 NVMe. At a 64K window with about 58K prompt tokens: 1,006–1,061 tok/s prefill (~54 s), 32.1 tok/s conversational decode and 35.1 tok/s structured decode. The separately reported 106 tok/s was structured decode at 16K, not 64K chat.
- The published setup uses patched Basalt-Ada, an Unsloth UD-IQ2_S backbone, a standalone Q8_0 NVMe Engram, and DFlash2 speculation. It depends on GPU memory, host RAM and storage rather than fitting the full model in VRAM. The 64K run's three needle recalls test retrieval only, not coding quality or general long-context reasoning.
- RTX 4070 Laptop is listed in the project's Ada Windows target family. It is a replication candidate, not a measured result. Match the reference quant/runtime first, start at 16K and log free VRAM, RAM, pagefile, input throughput, and conversational versus structured decode separately before attempting 64K. Keep the 4050-specific cache sizing and Intel-specific tuning out of the starting assumptions.
