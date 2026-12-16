# Qwen4-35B-A3B three-way Basalt test plan

**Status:** Plan only. No conversions or GPU measurements have been performed here. The NVIDIA ModelOpt source arm remains blocked until its exact source-to-Basalt path is reproducibly verified. XniX reports a community repack, but that evaluation is not a direct evaluation of the untouched NVIDIA checkpoint.

## Purpose

Compare three Qwen4-35B-A3B quant variants while keeping Basalt, hardware, prompts, context, and sampling fixed. This is a new test plan, not a claim about which quant is better.

A recent r/LocalLLM comparison between the ISTA IQ3_S and Unsloth UD-IQ4_XS variants was retracted by its author. The author said temperature and vision-projector choices were uncontrolled, making the results too unreliable to use. This plan fixes temperature at 0 and matches the vision-projector precision for its image tests. The earlier scores are not evidence for this comparison.

## NVFP4 workflow recommendation

For a new Basalt NVFP4 pack, default to the official Qwen4 BF16 checkpoint through Basalt's calibrated converter. Basalt's Qwen4 pack guide builds NVFP4 experts from that BF16 checkpoint using expert statistics; its [calibrated NVFP4 guide](https://github.com/azg-dev/basalt/blob/2f0ccd71e7a369245b090948f326a45e0c1043fa/docs/precision/calibrated-nvfp4.md) explains the statistics-based rounding and error feedback. This produces a Basalt NVFP4 pack, not an import of NVIDIA's ModelOpt checkpoint.

One community-reported RTX 5090 evaluation by XniX compares the Basalt pack with two Basalt repacks of NVIDIA's ModelOpt NVFP4 checkpoint:

| Pack in XniX's report | Size (GB) | KLD ↓ |
|---|---:|---:|
| Basalt NVFP4 | 34.38 | 0.07131 |
| ModelOpt-derived Basalt, IQ4_NL Engram | 35.47 | 0.07478 |
| ModelOpt-derived Basalt, Q8_0 Engram | 45.71 | 0.07323 |

XniX reports preserving the NVIDIA checkpoint's routed expert NVFP4 codes and scales bit-exactly in those repacks, but the dense projections are Q8_0 and the Engram precision changes. The author explicitly says this is not a direct evaluation of the untouched NVIDIA checkpoint. The test used one model and was quality-only: RTX 5090, Basalt v0.8.0+ commit `325143ece`, 410 conversations, 201,448 scored assistant positions, 5,120-token context, INT8 KV, speculative decoding off, and 2,000 conversation-bootstrap resamples. It reports no speed measurements. The project's [published Qwen4 quality section](https://github.com/azg-dev/basalt/blob/2f0ccd71e7a369245b090948f326a45e0c1043fa/docs/precision/qwen4-35b-a3b.md) reports KLD 0.07141 for its pack with INT8 KV under its own setup. That is numerically close to XniX's 0.07131, but this is not a matched or reproduced comparison. The result is one community evaluation, not proof that the recipe wins for every model or workload.

Treat the NVIDIA ModelOpt repack route as a community-reported, per-model shortcut, not the default. Bench it against the Basalt-native BF16-to-NVFP4 pack before adopting it. The three-way comparison below still names the NVIDIA export because that was the original candidate; do not silently replace it with the Basalt-native pack. If that arm is tested, label both inputs and every repack operation clearly.

## Candidate inputs

| Leg | Publisher source | Revision checked 2026-12-16 | Input |
|---|---|---|---|
| ISTA | [ISTA DASLab GSQ-RCO GGUF](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF) | `6a7eea27f3085e7e74834fc20e4267ef8665f4db` | `Qwen4-35B-A3B-GSQ-RCO-IQ3_S`, IQ3_S GGUF plus its separate n-gram table. |
| Unsloth | [Unsloth GGUF, UD-IQ4_XS](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/UD-IQ4_XS) | `3260a77d6f04ad2a5b227b1915b6a1d148140fad` | `Qwen4-35B-A3B-UD-IQ4_XS`, two GGUF shards plus its n-gram/Engram input. |
| NVIDIA | [NVIDIA Qwen4-35B-NVFP4](https://huggingface.co/nvidia/Qwen4-35B-NVFP4) | `8e5a3e908c39c939720386f56dccabdcc4da79d1` | Exact NVIDIA Model Optimizer NVFP4 export. XniX reports a custom Basalt repack, but not a direct evaluation of this untouched export; this plan's exact source-to-pack path remains blocked pending verification. |

The model-card revisions above pin the sources observed during planning. Before a run, check that the selected model files, separate n-gram/Engram input, tokenizer/template, and projector still match those revisions. Record the file hashes in the run manifest.

## Conversion and readiness gates

1. Use the same Basalt build and converter revision for all eligible arms. The Qwen4 GGUF converter path exists, but the full candidate files still need conversion and `--verify` before any timed run. The Basalt source inspected for this plan is [`2f0ccd71e7a369245b090948f326a45e0c1043fa`](https://github.com/azg-dev/basalt/tree/2f0ccd71e7a369245b090948f326a45e0c1043fa).
2. For both GGUF arms, verify the packed source, record the retained expert and dense quant types, and log any PLE/n-gram or other tensor conversion. Use the same n-gram/Engram table artifact and precision for both if the converter accepts it; if it forces different tables, record that and treat the result as a pack comparison, not an isolated weight-quant comparison. Do not describe a result as a quant-only comparison if the packer changes additional tensors differently between arms.
3. For the two image arms, use BF16 mmproj precision for both. Prefer one identical projector file if the packer accepts it for both. The current cards expose BF16 projectors with different file hashes, so do not assume they are byte-identical. Record the actual projector file and SHA-256 per pack. If either arm cannot use BF16, defer the image comparison rather than mix precision.
4. The third arm is the NVIDIA ModelOpt export, not Basalt's native BF16-derived NVFP4 pack. XniX reports a community repack of the NVIDIA checkpoint, but it changes dense/Engram parts and is not an evaluation of the untouched export. Keep this arm blocked until its exact source-to-pack steps and artifact are verified. If tested, compare it against Basalt's native BF16-to-calibrated-NVFP4 pack and label it as a per-model shortcut, not a default workflow.

## Fixed test conditions

- Run on one recorded host and device configuration, using the same Basalt commit and GPU mode for every leg. If one arm cannot load, record it as blocked instead of changing hardware or settings for that arm.
- Begin with an 8K context as the short-context baseline, batch size 1, one request at a time, and a fixed maximum output length. Use the same prompt order, cache policy, KV format, and input tokenization path for each arm. Record the exact values before starting. Treat longer-context trials as a separate follow-up.
- Use `temperature=0` for all runs. Keep every other sampling field identical and record it. Disable MTP and all speculative drafting on every leg so the draft path does not vary by quant.
- Freeze the text prompts in a versioned manifest before running. Use the exact same prompts across all three legs: short factual answer, multi-constraint instruction, code generation with a fixed check, fixed-context retrieval, and constrained JSON. Do not edit prompts between legs.
- For image tests, use a versioned list of identical image bytes and exact prompts for the two GGUF legs only. Record each image hash and use matched BF16 mmproj precision. The NVIDIA arm has no image result while its conversion is blocked.
- Do one warm-up and at least three measured repeats per prompt. Report each run and the median/range, not only the fastest result. Keep text and image results separate.

## Record per run

| Field | Record |
|---|---|
| Provenance | Source model-card revision, model and n-gram/Engram file hashes, Basalt commit, converted pack hash, converter verification result, and any conversion or rounding. |
| Setup | Host/GPU model and count, GPU mode, driver/runtime, context, KV format, batch, cache policy, image/projector hashes if used, and all sampling fields. |
| Speed | Model load time, time to first token, prompt tokens/s, decode tokens/s, end-to-end time, input/output token counts, and repeat number. |
| Memory | Peak VRAM per GPU and peak host RAM for each run. |
| Quality | Exact-match or code-check result where there is a fixed answer; otherwise score with the same written rubric. Keep image accuracy separate from text scores. |

Do not combine the measures into a single winner score. Report quality, speed, and memory separately, with the test conditions beside each result.

## Run order

1. Pin inputs and freeze the prompt/image manifest. Convert the two GGUF arms and verify each pack against its source. If pack verification or quant retention fails, stop that arm and report the conversion issue.
2. Run the text suite on each valid Basalt pack with the fixed conditions above. Keep the NVIDIA ModelOpt arm blocked until its exact repack is reproduced and verified; a Basalt-native BF16-derived NVFP4 pack is a different arm and must be labeled separately.
3. Run the image suite on the two GGUF packs only, with matched BF16 mmproj precision. Do not compare image scores across different projector precision or different image bytes.
4. Fill in results only after the runs complete. No GPU result is claimed by this document.

## Sources

- [XniX's NVIDIA ModelOpt vs Basalt NVFP4 and MXFP8 evaluation](https://www.reddit.com/r/LocalLLaMA/comments/1yln9kz/qwen435ba3b_nvidia_modelopt_nvfp4_vs_basalt_nvfp4/)
- [Basalt Qwen4 pack conversion guide](https://github.com/azg-dev/basalt/blob/2f0ccd71e7a369245b090948f326a45e0c1043fa/docs/model-file/qwen4-35b-a3b.md)
- [Basalt Qwen4 precision results](https://github.com/azg-dev/basalt/blob/2f0ccd71e7a369245b090948f326a45e0c1043fa/docs/precision/qwen4-35b-a3b.md)
- [Basalt calibrated NVFP4 guide](https://github.com/azg-dev/basalt/blob/2f0ccd71e7a369245b090948f326a45e0c1043fa/docs/precision/calibrated-nvfp4.md)
- [Retracted r/LocalLLM comparison](https://www.reddit.com/r/LocalLLM/s/4tCZkTvXcS)
- [ISTA DASLab model card](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF)
- [Unsloth UD-IQ4_XS model files](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/UD-IQ4_XS)
- [NVIDIA NVFP4 model card](https://huggingface.co/nvidia/Qwen4-35B-NVFP4)
- [Basalt Qwen4 pack and conversion guide](https://github.com/azg-dev/basalt/blob/2f0ccd71e7a369245b090948f326a45e0c1043fa/docs/model-file/qwen4-35b-a3b.md)
- [Basalt Qwen4 GGUF conversion tests](https://github.com/azg-dev/basalt/blob/2f0ccd71e7a369245b090948f326a45e0c1043fa/tools/convert/test_convert_qwen4exp_gguf.py)
