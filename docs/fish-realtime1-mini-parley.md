# Fish Realtime1-Mini + S2-Pro on one 32 GiB GPU

**2026-12-17 | Community fit result; local client preview; hardware validation pending.**

[Parley review fork](https://github.com/azg-dev/parley-voice-agent) · [pinned review and hardware test gates](https://github.com/azg-dev/parley-voice-agent/blob/5b042e0b5a6e4b83fa9a5402cd98813f148bc7ce/docs/fit-and-review.md) · [original r/ROCm report](https://www.reddit.com/r/ROCm/comments/1ymfrly/got_fish_realtime1mini_fullduplex_s2pro_running/)

## What changed

The [official BF16 Thinker](https://huggingface.co/fishaudio/realtime1-mini-thinker) still takes **67.37 GiB in weights alone**. The [community build](https://github.com/abhinand5/parley-voice-agent/commit/7f414db921f3ced982a7c18b8ba654683005a7ee) is different: about 20.5 GiB for the EXL3 35B-A3B Thinker at 64K, 4.4 GiB for the INT4 sparse turn detector and 5.3 GiB for S2-Pro Q4_K TTS. The author reported all three active on a **Radeon AI PRO R9700 at 30.2/31.8 GiB**, with ROCm for Thinker/turn detection and Vulkan for TTS. The [quant collection](https://huggingface.co/collections/abhinand/fish-audio-realtime1-mini-32gb-full-duplex-6b21175e6ed2a6141d6a768a) is cited for provenance; this is not an install recommendation.

The RTX 5090 32 GB is a sensible first test. The author tested the quants on a rented 5090 and reported warm S2-Pro time to first audio of 46–65 ms, plus component validation for Thinker and turn detection. The 30.2 GiB and 64K full-stack observation is from the R9700. There is no independent full-stack 5090 result here and this recipe does not establish fit on a 24 GB RX 7900 XTX or split across smaller cards.

## What landed

A source-derived, MIT-attributed Parley fork with a local-only voice client and bridge. The published tree excludes the upstream launcher, permissive model loader, model-callable host code, MCP and arbitrary proxy endpoints, and ships neither models nor a copied voice. It requires a separately vetted backend; it does not start or install one. The local app passed three fixture tests and a browser test with synthetic 24 kHz audio, not model inference. No AMD or NVIDIA run was carried out for the fork.

Next gate: audit the model-supplied code and tensor loading, pin dependencies and isolate the backend. After that, measure real peaks and headroom at 32K and 64K on the 5090 before calling this ready to use.
