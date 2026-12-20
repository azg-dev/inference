# One-shot C++ coding and 3D scene visual-QA eval

Two small, local-first tracks: an original coding battery inspired by the [Reddit comparison](https://www.reddit.com/r/LocalLLM/comments/1ypkeev/muse_glimmer_15_and_nemochonk_nano_vs_other_local/), and a dusk sculpture courtyard rendered in standalone C++17. Neither reproduces the Reddit author's private tests or scores. These fixtures are original and synthetic. No third-party scene, prompt text, or real project assets are included. See [scene research and provenance](scene-sources.md) for the date-bounded Reddit sweep and nearby C++ demos.

## 1. One-shot coding

- Nine tasks: six basic and three harder. `plan` outputs 48 initial attempts per setting (6×3 + 3×10) with recorded seeds. Prompts go to the model; the local grader gets 145 deterministic and edge-case inputs across the nine tasks. These tests are public in the repo, **withheld from the tested model** by keeping them out of its prompt, runtime context and workspace. They are not a secret held-out benchmark. Record any contamination concern.
- Use one local OpenAI-compatible model on a dedicated loopback port. No system prompt, tools, or extra turns. Use the same output budget/sampling and record the effective model thinking mode, quant, pack, engine, GPU and drafting. Suggested separate cohorts: Glimmer low and high, Nano low, optional QFN control. Don't assume matching effort labels across families. These are recommendations for future runs, not measured settings. Use the existing [three-stack fit kit](../glimmer-qfn-nano-three-stack/README.md) for cold 262K numbers, not this short-input eval. This harness doesn't clear a held engine such as Pyroclast for execution.
- Keep every first attempt in the denominator. Optionally repeat once if truncated/no code, in a separately labeled `retry` receipt; never replace the first result. Inspect pass counts and per-task case fractions first, then wall time and tokens. `summarize` reports a task macro-average and success-only median, and flags incomplete cohorts. It refuses to mix retry/scene receipts into the initial coding score. The evaluator records TTFT separately from full response wall time. Missing server usage fields are unknown, not zero. Grade runtime is separate from model time.

Run from this directory with Python 3.10+, and a known authorized **isolated lab** model already listening. Collect the exact case/seed pairs from `plan`; start with one attempt to check the interface. Set `LAB_PORT`, `LAB_MODEL` and the lab-specific `LAB_KEY_FILE` path first, dropping `--key-file` only for an approved keyless local lab. Ensure the stack label uniquely identifies fixed settings across an entire cohort.

```sh
python3 -B eval.py plan > plan.json
python3 -B eval.py prompt brackets
python3 -B eval.py capture brackets --port "$LAB_PORT" --model "$LAB_MODEL" \
  --label glimmer-high --effort high --seed 7001 --key-file "$LAB_KEY_FILE" --out brackets-1.json
python3 -B eval.py grade brackets --receipt brackets-1.json --image "$LAB_GCC_IMAGE" --out brackets-1-grade.json
python3 -B eval.py summarize ./*-grade.json
```

No model or provider is invoked by `plan`, `prompt`, `grade`, or `summarize`. `capture` verifies the one-model endpoint on `127.0.0.1` and sends only the named synthetic task; omit `--effort` if unsupported and record actual server behavior. Incomplete streams and truncated answers are retained separately. An engine that doesn't expose the expected SSE format is an interface limitation, not a model-correctness result. For a locally obtained answer, use `grade --source your-file.cpp` and keep its method/timing separate when comparing.

### Containment before grading generated code

Grade only inside Docker on a disposable non-production Linux VM or other dedicated disposable lab. `LAB_GCC_IMAGE` must be an already reviewed, locally present compiler image named by `@sha256:…` with `/bin/sh`, standard CLI tools and `g++`; record the exact image digest and compiler version. The runner never pulls it. It starts a fresh container for each test case so build/grade overhead can be substantial; keep it separate from response time. It binds only its scratch input read-only, sets one CPU, bounded memory, process and output limits, uses an unprivileged UID, a read-only root and bounded `/tmp`, drops capabilities, disables networking and cleans up its own timed-out container. Nothing gets the Docker socket, the home directory, network, or credentials. A container is not a guarantee against hostile code; don't run arbitrary or suspicious submissions on a real work machine. Use original benign fixtures only. The reference sources are ours and can be compiled directly for an offline sanity check; **never** compile or run model output directly on the host.

## 2. Scene: first pass, visual review, separate revision

The original brief fixes the camera/image size, palette, visible silhouettes, light direction, and no external assets. The program emits one 320×180 P6 PPM frame implementing a small 3D-style shading exercise, not a production engine or film. Five automated pixel checks cover framing/background, each colored shape, and light direction. They do not judge beauty or prove the implementation is geometrically exact.

```sh
python3 -B eval.py capture scene --port "$LAB_PORT" --model "$LAB_MODEL" \
  --label nano-low --effort low --seed 7001 --key-file "$LAB_KEY_FILE" --out scene-first.json
python3 -B eval.py grade scene --receipt scene-first.json --image "$LAB_GCC_IMAGE" \
  --out scene-first-grade.json --image-out scene-first.ppm
python3 -B eval.py source scene-first.json > first.cpp
```

Keep the first image, code, fit, timings and rubric immutable. Use a local visual reviewer, or optionally and manually show an **original synthetic render only** to a vision model you already have permission to use (such as Gemini). The repo does not integrate an external model, upload anything, or authorize spending. The reviewer should give short, observable findings by region, not source code or private information: for instance, check whether light is coherent, shadows anchor the objects, foreground and skyline separate, and silhouettes align with the brief. Save the exact model/effort (as shown by the service), visible inputs and review wait separately. Don't give the grader's pixel assertions to the coding model.

```sh
python3 -B eval.py capture scene --stage qa-revision --port "$LAB_PORT" --model "$LAB_MODEL" \
  --label nano-low --effort low --seed 7001 --prior first.cpp --visual-feedback observations.txt \
  --key-file "$LAB_KEY_FILE" --out scene-revised.json
python3 -B eval.py grade scene --receipt scene-revised.json --image "$LAB_GCC_IMAGE" \
  --out scene-revised-grade.json --image-out scene-revised.ppm
python3 -B eval.py qa-delta first-rating.json revised-rating.json
```

Use [the rating form](visual-rating.example.json), name neither the model nor the stage when grading if possible, and use the PPM artifact hashes from `grade`. Score framing, shape depth, light/shadow and separation independently: 0 absent/wrong, 1 partly met, 2 clear and coherent. Record local first pass, reviewer wait, revision, and render/validation times separately, then publish the pixel pass count and blind visual scores before/after. The reviewer who supplies feedback should not be the only final scorer. If you want to estimate the effect of visual feedback rather than just improvement after another attempt, repeat from the **same first code** with `--stage self-revision --prior first.cpp` and no feedback at the same revision budget; blind-grade both. Report the no-feedback control and failed starts. `qa-delta` summarizes the ratings; it doesn't judge an image or make a causal claim.

## Optional: preview frames and an editable camera path

The [Dec 18 Rome post's full brief](https://www.reddit.com/r/aigamedev/comments/1ynhp6n/i_gave_gpt63_astra_one_day_to_build_ancient_rome/) prompted two additions without making the base test a film project. First, save and actually view the 320×180 early still before asking for any revision. Second, the separate `scene-camera` task renders the same courtyard at independently editable orthographic offsets. Freeze the source, then select new offsets in [camera-path.example.csv](camera-path.example.csv) (2–12 distinct values, −16 through +16). The grader renders every row separately, verifies the corresponding shifted silhouettes and lighting, and requires distinct frames. This tests a small editable camera handoff, not continuous motion, occlusion, or cinematic quality. Inspect the early previews before any longer render. Keep the still and path scores separate.

```sh
python3 -B eval.py capture scene-camera --port "$LAB_PORT" --model "$LAB_MODEL" \
  --label nano-low --effort low --seed 7001 --key-file "$LAB_KEY_FILE" --out camera-first.json
python3 -B eval.py grade scene-camera --receipt camera-first.json --image "$LAB_GCC_IMAGE" \
  --out camera-grade.json --camera-path camera-path.example.csv --camera-out preview-frames
```

## Verified offline

From repo root: `python3 -B -m unittest discover -s bench/cpp-one-shot-scene-eval -v`. Handwritten references in `reference/` are for authors' offline checks only; never expose them to the model. They compiled and independently matched all 145 coding cases; the reference still passed 5/5 pixel checks and was inspected. The three sample camera offsets each passed 5/5, produced distinct images, and the shifted preview was inspected. No model, Gemini, GPU, Docker-container execution, paid run or user device was used in preparing this branch. The Docker contract is covered by offline command/receipt tests; verify it on your dedicated disposable grader before running generated code.
