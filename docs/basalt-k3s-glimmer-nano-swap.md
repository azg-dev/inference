# Glimmer and Nano on one RTX 5090 (k3s)

[Basalt fork: k3s manifest, runbook and smoke client](https://github.com/azg-dev/basalt/blob/experiment/k3s-glimmer-nano-swap/experiments/k3s-glimmer-nano-swap/README.md), branch `experiment/k3s-glimmer-nano-swap`, kit commit `4af75b26457ee773807b95066812350a04cc0a15`, based on upstream Basalt v0.10.0 (`a4cfc94f798402d9895a55a68fdd3fafcc6ec429`).

- One Deployment, one allocation, one model resident at a time. The two aliases load stock Muse Glimmer 1.5 30B NVFP4 and Mistral 5 Nano Preview MXFP4 in sequence. First pass: 16K context cap, INT8 KV, one request at a time, text only, no speculative draft.
- The example starts at zero replicas. No plugin edits, time-slicing requirement, second pod or exposed Service. Separate namespace, read-only packs, loopback access and a lab-only key. Verify physical GPU availability and guest RAM before scaling up. This does not reproduce two-device tensor parallelism or give VRAM isolation.
- The smoke checks Glimmer → Nano → Glimmer and records reply time including cold load/swap. For an actual task trial, hand off text or a diff, not KV. Compare each model alone and the pair; log accepted answers and full time to a verified result including waits and swaps, with failures separate.
- Offline: template invariants, Basalt's tagged Python config parser and three synthetic client tests passed. No image build, real model load, GPU timing, Kubernetes admission or k3s runtime verified. The [v0.6.2 QFN vs v0.9.0 Nano A/B](basalt-qfn-nano-switch-ab.md) is separate and unchanged.
