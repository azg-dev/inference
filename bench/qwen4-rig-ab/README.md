# Qwen4 rig A/B: dual MI50 vs RTX 5090

2026-12-18. This is a runnable test kit, not a GPU result. Compare **dual 16 GiB MI50 (`gfx906`, HIP layer split) vs one 32 GiB RTX 5090 (`sm_120`, CUDA)** on identical Qwen4 weights and prompts. Same Strata source and patch, IQ3_XXS trunk, Q8_0 PLE, INT8 KV, greedy text-only requests and drafts off. Different backend, host and GPU count remain: this is an end-to-end rig comparison, not a GPU-only ratio. Basalt stable 0.6.2 is out of scope and stays untouched. No VBIOS flash, power-limit change, system service, public bind, driver replacement or new hardware required by the kit. If a rig cannot run the matched setup without a permanent change, report that cell blocked.

## 1. Prepare pinned source, isolated builds and one shared model

Use clean directories and a reviewed local SDK. The community patch was reviewed as source and `git apply --check` passed at the official [Strata v0.2.29](https://github.com/Niko1221/Strata/releases/tag/v0.2.29) tag's peeled commit. That does **not** establish either GPU build or every workload. The community guide names a different base in prose; this kit intentionally uses the exact checked hash below. Read what the patch changes and inspect upstream dependencies before building; use least-privilege local build tooling, no community installer, service recipe, downloaded binary, or secret-containing environment. Keep a record of SDK/compiler/driver versions and verify each build's log and selected GPU. Example assumes Bash/Linux; a different OS is not covered by the commands below.

```sh
git clone --branch v0.2.29 --depth 1 https://github.com/Niko1221/Strata.git trial-strata
git clone https://github.com/omgraae/strata-gfx906-qwen4.git trial-patch
git -C trial-patch checkout --detach 294b13cb15629a01814eb7c1a39b7e52d4ca8cf9
test "$(git -C trial-strata rev-parse HEAD)" = 3f72fa282604d2405e00a73c928c5076bc0c0df0 || exit 1
patch="$PWD/trial-patch/patches/strata-gfx906-q4lite.patch"
printf '%s  %s\n' 144fe4fa18dbb5e2b9182bb8b765f8ad4a48692eeb532076c930bc30e3aff51a "$patch" | sha256sum -c || exit 1
git -C trial-strata apply --check "$patch" && git -C trial-strata apply "$patch" || exit 1
STRATA="$PWD/trial-strata"
```

Build one target per rig. Apply the same patch on both so there is no source-pin drift; CUDA compilation with it is a qualification gate, not a claimed pass. On HIP, `ROCM` is the verified *already-installed* compatible toolchain directory, commonly `/opt/rocm`; the [community build guide](https://github.com/omgraae/strata-gfx906-qwen4/blob/294b13cb15629a01814eb7c1a39b7e52d4ca8cf9/BUILD_GUIDE.md) records a particular TheRock build, not a required system upgrade. On CUDA the local compiler must support `sm_120`.

```sh
# MI50 host only, with ROCM pointing at the verified compatible SDK:
cmake -S "$STRATA/engine" -B "$STRATA/build-mi50" -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSTRATA_GEOMETRY=q4_lite -DSTRATA_HIP_GFX906=ON -DCMAKE_HIP_ARCHITECTURES=gfx906 \
  -DSTRATA_NATIVE_EXPERTS=ON -DSTRATA_BUILD_TESTS=OFF -DSTRATA_BUILD_INKLING=OFF -DSTRATA_BUILD_INKLING2=OFF \
  -DCMAKE_PREFIX_PATH="$ROCM" -DCMAKE_C_COMPILER="$ROCM/llvm/bin/clang" \
  -DCMAKE_CXX_COMPILER="$ROCM/llvm/bin/clang++" -DCMAKE_HIP_COMPILER="$ROCM/llvm/bin/clang++"
cmake --build "$STRATA/build-mi50" --target strata

# RTX 5090 host only:
cmake -S "$STRATA/engine" -B "$STRATA/build-5090" -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSTRATA_GEOMETRY=q4_lite -DSTRATA_ENABLE_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=120 \
  -DSTRATA_NATIVE_EXPERTS=ON -DSTRATA_BUILD_TESTS=OFF -DSTRATA_BUILD_INKLING=OFF -DSTRATA_BUILD_INKLING2=OFF
cmake --build "$STRATA/build-5090" --target strata
```

Use the files from [ISTA-DASLab at revision `38e9fe264223145a2c0b52e77d569da0a1161e9f`](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF/tree/38e9fe264223145a2c0b52e77d569da0a1161e9f): `Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf` and `ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf`. Use normal authenticated access only if necessary; do not put keys here. The alternate PLE replaces the original companion shard for this specific recipe. About 37.3 GB **source bytes** before trunk and pack; preflight space for copies. Store these under `originals/` with those names and verify before parsing:

```text
6c9edd5ee7913f23bb57160408b0f9c7acf9d92354b84dcaba7bdbc0a0e5b033  Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf
537fac733dd303202d4d13e517fd27eb0726b4e6452a45ae6540fa5db067ba0e  ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf
```

Use a separate venv with reviewed dependencies from `trial-strata/terminal/requirements.txt` (not part of the test harness; the collector uses only Python 3.10+ standard library). Once installed, use that venv for the engine bridge and preparation. Set `KIT` to this directory's absolute path, `DATA` to a scratch path that has `originals/`, and `PY` to that venv's `python`. Run once; copy the same prepared directory, manifest, and Q8_0 PLE to the other rig (or keep the same local bytes if sharing a machine). Never rerun a conversion for just one arm.

```sh
(cd "$DATA/originals" && sha256sum -c <<'SUMS'
6c9edd5ee7913f23bb57160408b0f9c7acf9d92354b84dcaba7bdbc0a0e5b033  Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf
537fac733dd303202d4d13e517fd27eb0726b4e6452a45ae6540fa5db067ba0e  ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf
SUMS
) || exit 1
mkdir -p "$DATA/prepared"
"$PY" "$STRATA/terminal/tools/qwen4_split_gguf.py" \
  --gguf "$DATA/originals/Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf" --out "$DATA/prepared/trunk.gguf"
"$PY" "$STRATA/terminal/tools/iq_pack.py" --gguf "$DATA/prepared/trunk.gguf" --out "$DATA/prepared/pack" --compat-bf16
"$PY" "$STRATA/terminal/tools/make_profile.py" --no-base --n-layer 40 --n-expert 256 --out "$DATA/prepared/expert-profile.bin"
python3 "$KIT/rig_ab.py" prepare "$DATA/originals" "$DATA/prepared" "$DATA/artifact-manifest.json"
```

## 2. Run both arms, 1 then 4 then 8

Run alternately (A/B then B/A) in an available test window. Use GPU IDs confirmed from the runtime and PCI address (e.g. `rocminfo`/`rocm-smi`, `nvidia-smi`). Ensure 5060 Ti or any other cards are not visible to this engine; do not stop production or change its ports. Close distracting apps or record parallel load. Check port 18093 is free, do not kill an unknown listener. Each launch uses a fresh process. If sampling warm GPU/model state, use a separate short warmup request with a unique prefix and no production text, exactly once per arm; require zero scored prefix reuse. Do not warm/cache the prompts before timing. Use the same corpus file on both rigs. Defaults are a fixed, reproducible synthetic log, not a coding-agent readiness claim; served token counts are the actual lengths.

```sh
# Once per repeat (PAIR=1, 2, 3...). Copy the same file to both rigs:
python3 "$KIT/rig_ab.py" corpus "prompts-$PAIR.json" --pair "$PAIR" --lines 128
# Set RIG=mi50 and GPU_IDS, e.g. 0,1 if verified; RIG=5090 and its verified single index on the other rig.
# Set HOST_BIN to the absolute path of the selected fresh build's strata executable.
# Repeat at CLIENTS=1,4,8. Start with context cap 16384; this is not measured occupancy.
CFG="${RIG}-${CLIENTS}-16k.json"
python3 "$KIT/rig_ab.py" config "$DATA/prepared" "$DATA/artifact-manifest.json" \
  "$DATA/originals/ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf" "$HOST_BIN" "$CFG" \
  --rig "$RIG" --gpus "$GPU_IDS" --clients "$CLIENTS" --context 16384
# Keep this foreground in a separate shell. Leave access on loopback only:
PYTHONPATH="$STRATA/terminal" "$PY" -m serve.server --engine strata --config "$CFG" \
  --host 127.0.0.1 --port 18093 --no-api-key 2>&1 | tee "$RIG-$CLIENTS-$PAIR.startup.log"
# Once ready, in the trial shell:
curl --fail --silent http://127.0.0.1:18093/health
curl --fail --silent http://127.0.0.1:18093/v1/models
python3 "$KIT/rig_ab.py" trial "$CFG" "prompts-$PAIR.json" "$RIG-$CLIENTS-$PAIR" --output-tokens 256
# End only this trial's foreground server when complete. Compare aligned JSON files after moving them to a common directory:
python3 "$KIT/rig_ab.py" compare "mi50-$CLIENTS-$PAIR.json" "5090-$CLIENTS-$PAIR.json"
```

Reuse the config files for later fresh starts (the generator never overwrites). Do at least three paired repeats per cell, preferably 5+ for TTFT tails. Count the actual samples; p95 at 1/4/8 from one repeat is just the maximum. Separately try more prompt lines or 32K cap if both arms pass the short cells, keeping settings identical within each pair. A near-limit packet can be clipped: check actual prompt counts plus 256 output headroom. The pair checker excludes cache reuse, different counts, early finishes and incomplete cells. Check absolute prompt length, equal template and actual selected flags in both logs too. Different output hashes at the same length can be legitimate numerical differences, but read the implication before generalizing. If only one arm fits, record `blocked` and don't recast queueing as concurrent decode. Don't mix in an MTP or DFlash result; drafting may be tested in its own pair only once both show the same mode and slot behavior. If forced to use Basalt on CUDA, report a separate NVFP4 ecosystem result, not the controlled A/B.

## 3. Return results without overstating them

| Metric | Read it from |
|---|---|
| Aggregate output | `summary.aggregate_output_tok_s_including_prefill_and_queue`, sum of completed token counts / whole makespan; not the sum of per-stream rates. Don't use an incomplete batch. |
| Per-stream decode and responsiveness | Individual `engine_decode_tok_s` if implemented by the server, `whole_request_tok_s`, and first nonempty SSE chunk TTFT. Keep the two speed metrics separate. Record median and p95 across valid repeats with sample count. |
| Active concurrency and context | `*.metrics.jsonl` captures `/metrics` roughly once a second. Inspect per-slot prompt/generated/held tokens and engine info against startup logs; rows waiting, queued, or retained idle are not active. The largest observed simultaneous prompt + generated sum is an observed live-token lower bound, not proof all KV cells were in VRAM. For GPU-resident vs host-backed cells and split, check engine allocation and tier logs, expert residency, and actual per-card memory peak. If engine telemetry lacks that detail, mark it unknown. Don't treat `parallel × max-context` as measured residency. |
| Wall power | A synchronized AC watt meter at the tested host's outlet (same boundary; note idle watts, monitor/UPS included or not). Log timestamped `epoch_s,watts`, ideally at about 1 Hz, from before submit to after all streams complete. Then run `python3 rig_ab.py meter ARM-CLIENTS-PAIR.json meter.csv`. Records mean, sample peak and Wh over exactly the scored request interval. Missing meter or gaps >5 s: wall power unknown. `nvidia-smi`/`rocm-smi` board telemetry is separately useful, not wall power. |
| Fit or failure | Save stderr/stdout startup, allocation and residency logs, GPU IDs, SDK/build info, actual slots, load/faults and temperatures. Stop at OOM, unexpected fallback/capping, thermal instability or loaner-risk change. Fix only in a separately matched repeat, never silently on one arm. |

Share the result JSON, optional meter CSV/summary and a short **redacted** extract of startup/residency logs with the reviewer, not whole historical logs or local paths/keys. Avoid uploading raw `/metrics` captures: they can include conversation records. Nothing transmits automatically outside the device.

## Verification status

- Community Qwen4 source paths verified: [gfx906 IQ3_XXS reference](https://github.com/omgraae/strata-gfx906-qwen4), [tuned dual MI50 reference](https://github.com/LianHe-BI/dual-mi50-strata-x99), [Strata Qwen4 documentation at v0.2.29](https://github.com/Niko1221/Strata/blob/v0.2.29/docs/QWEN4_35B.md). Public benchmarks are cited for feasibility, not copied as measurements of either test rig.
- Patch apply check on the exact tag passed. Two offline tests passed: two mock four-client localhost trials with SSE, usage/TTFT/timing and mismatch/reused-cache rejection; wall-power integration and coverage rejection using synthetic CSV. No inferred results from fixtures. No hardware SDK build/pack conversion or launch, baseline telemetry, GPU run, temperature or power measurement here. The first action needed is one smoke cell on each host, then 1/4/8 with matching evidence.
