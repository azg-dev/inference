# Omega Factory Turbo v4.0 on Basalt

Status: experiment only. Keep stock UD-IQ1_M as the live pack. The [Omega Factory release](https://huggingface.co/Omega-Factory/DeepSeek-V4.1-Flash-1017-Turbo-GGUF) is pinned at `010e24d210312294e598c093677b962faacec9eb`. Its 73–75 tok/s numbers are the publisher's eight-H200 llama.cpp results, not a Basalt or home-rig comparison.

The 332.35 GB Q2_K and 357.50 GB Q4_K_M files both retain 216.58 GB of routed MXFP4 experts (288 per layer, top-6). The Q2 pack mainly saves Engram bytes; it does not lighten that expert bank. Basalt v0.7.3 (`fc721dec25adfb0ea7fb1dcbc2bd05c6508599af`) accepts both at metadata level. The older `deepseek41-pruned-experts` converter refuses Q4_K_M's Q5_K Engram. No actual conversion or engine run yet.

The [Basalt fork](https://github.com/azjhf-dev/basalt) is the destination for `experiment/omega-turbo-v4`, a separate branch with a pinned README, digest manifests, local conversion runner and first-logit comparison tool. Branch link will be added only after publication and verification. Start with Q2_K on a separate scratch filesystem, plan about 800 GiB free for inputs and outputs, verify all shards, run short undrafted parity against exact original GGUF, then test DSpark and per-token disk reads. The helper records no performance by itself. Do not download both variants or reuse production paths.
