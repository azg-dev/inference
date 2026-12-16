# Formic V2 Flash: 5060 Ti candidate check

Status as of December 16, 2026. This is a comparison candidate, not an adoption decision or a benchmark on Ash's hardware.

## Bottom line

Formic V2 Flash is a separate model package for the Formic Nest engine. Its custom `.fe8` format is not a Basalt pack, and the vendor's model card says it must run with Formic Nest. This work adds no Basalt loader or conversion.

No Formic V2 Flash run on an RTX 5060 Ti 16 GB or at 262K context was found in the checked sources. The base Qwen4 model card's native one-million-token context does not prove the quantized package can fit or run at that length on a particular GPU.

## Engine fork and pin

- Personal public fork: [azg-dev/Formic-Nest](https://github.com/azg-dev/Formic-Nest)
- Upstream: [Ulycorp/Formic-Nest](https://github.com/Ulycorp/Formic-Nest), branch `main`
- Upstream pin: [commit `419d13e5cf1000d551ed4b79184df3ba70e5a61b`](https://github.com/Ulycorp/Formic-Nest/commit/419d13e5cf1000d551ed4b79184df3ba70e5a61b)
- Fork head after adding a provenance and candidate-status note: `5c293e8ed4840e9f799734dc3f92621ac2cc9a13`
- The engine source is Apache-2.0. Formic V2 Flash's weights are distributed separately and are not included in the fork.

The upstream repo was created on December 13, 2026. At this check it had 0 stars, one fork (this one), 0 open issues, one listed contributor and no releases. Its README says the engine is still in beta and currently runs on NVIDIA GPUs. These are early-project signals, not proof that the code is unsafe; no security audit was done here.

## Format and footprint

The [separate model card](https://huggingface.co/Ulycorp/Formic-V2-Flash) describes a LUMEN quantization of Qwen4-35B-A3B. Its matrices use `.fe8`, not GGUF or safetensors, and the card directs users to Formic Nest. Basalt support is not advertised or added by this fork.

The card's 14.00 GB number is the GPU-resident core, not the full package. It also lists a 10.24 GB PLE table and other files, about 24.52 GB total, plus a machine-specific cache and roughly 100 GB disk recommendation. The engine README recommends a 24 GB GPU, though it describes offloading on smaller NVIDIA cards. Neither statement establishes fit at the user's 5060 Ti 16 GB and 262K target.

## Vendor-reported speed and quality

The vendor's public sources report different speeds, so the figures should not be combined or treated as a single benchmark:

| Source | Reported results |
|---|---|
| Current [model card](https://huggingface.co/Ulycorp/Formic-V2-Flash), one request at a time with sampling and MTP drafts enabled, at each listed card's maximum context | RTX 5090: 185 tok/s at 378K; RTX 3090: 107 tok/s at 155K; RTX 3060: 41 tok/s at 131K; RTX 3060 Ti: 36 tok/s at 66K |
| [Engine README](https://github.com/Ulycorp/Formic-Nest) | RTX 5090: up to 290 tok/s; RTX 3090: 124 tok/s at 155K. It separately reports 106-122 tok/s on a 3090 limited to 16 GB VRAM and 42-45 tok/s on a 3060. |
| [r/unsloth launch thread](https://www.reddit.com/r/unsloth/s/K7veRWLaLt) | RTX 5090: 227 tok/s; RTX 3090: 130 tok/s; RTX 3060: 67 tok/s; RTX 3060 Ti: 41 tok/s. Its details are not sufficient to reconcile these figures with the current model card. |

These are vendor-published or launch-post claims, not independent replications. The 3060 Ti results are not results for the newer RTX 5060 Ti 16 GB. The current model card reports quality scores on GPQA Diamond, MMMU-Pro, HumanEval+, MBPP+ and BFCL; those are vendor measurements, not independent results for this note.

A targeted search found no independent Formic benchmark or 5060 Ti/262K result in the sources checked. The model card's Hugging Face metadata showed 0 downloads and 0 likes at the time of the API check; those counters can change and are only an early-adoption signal.

## Test status

No engine installation, weight download, Basalt conversion, or runtime test was performed. Keep this as an unverified comparison candidate. Do not describe it as adopted, Basalt-compatible, or proven to fit the 5060 Ti at 262K.

## Sources

- [Formic Nest engine](https://github.com/Ulycorp/Formic-Nest) and [exact upstream pin](https://github.com/Ulycorp/Formic-Nest/commit/419d13e5cf1000d551ed4b79184df3ba70e5a61b)
- [Formic V2 Flash model card](https://huggingface.co/Ulycorp/Formic-V2-Flash)
- [r/unsloth announcement](https://www.reddit.com/r/unsloth/s/K7veRWLaLt)
- [Qwen4-35B-A3B base model card](https://huggingface.co/Qwen/Qwen4-35B-A3B)
- [NVIDIA RTX 5060 family product page](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/)
