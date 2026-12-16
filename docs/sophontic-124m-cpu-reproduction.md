# Sophontic Geometric Reasoner 124M: limited CPU reproduction

**Status:** partial, CPU-only reproduction. This is useful evidence about a small synthetic reasoning model, but it is not an Android or mobile-device test.

## Finding

The released `SophonticAI/Geometric-Reasoner-124M` v1.0.0 checkpoint reproduced the tested MiniBench subset and fresh examples from the same task families. That result is narrow. On 14 hand-written probes from different task families, it answered 9 correctly. This does not establish general reasoning ability or an advantage over larger models.

## What was checked

- Audited the v1.0.0 `sophontic-reasoner-phase4b-step1000.safetensors` checkpoint against the upstream manifest. SHA-256: `07ec2e4489b3bfdfaf5aa19e5b39221908ae73eae186ea2b7148fb35c78ce843`.
- Ran the repository's zero-dependency `verify.py`: PASS. The archived curriculum, 15,000 pair results, and 30,000 answer events were internally consistent and their digests matched. This checks the archive's integrity, not the truth of every model claim.
- Ran a local CPU-only reproduction of selected published MiniBench items:

| Test | Result | Coverage |
|---|---:|---|
| Published items | 95/95 strict counterfactual flips; 190/190 answers correct and byte-identical to archived outputs | L1: 81 pairs; L2: 12; L3: 1; L4: 1. L5–L10 not rerun. |
| Fresh same-family held-out items | 36/36 strict flips; 72/72 answers correct | Six task families (C1, C2, C4, D1, D2, D3), L3, seed 12345; no prompt overlap with the published 3,000-item set. The generator's oracle rejected five invalid items. |
| Different task-family probes | 9/14 correct | Small, hand-written checks covering real-word syllogisms, negation, kinship, arithmetic, and temporal relations. |

The held-out result supports generalization to new examples from the same synthetic task families. It does not show transfer to general reasoning tasks. The failures included negation, temporal transitivity, kinship, arithmetic, and longer real-word chains.

## On-device inference relevance

The release identifies a 124M-parameter GPT-2-family model. Its checkpoint is 652,181,176 bytes, about 622 MiB of weights. That makes it a reasonable candidate for a device-specific runtime experiment, not proof that it fits or runs well on a phone. The reproduction used CPU only on a 1-vCPU environment. No Android, iOS, GPU, NPU, latency, peak-memory, battery, or device-compatibility test was run. The weight file is not the full runtime footprint.

## Limits and unverified comparisons

- This is a partial reproduction, concentrated at L1–L2; most of L3–L10 was not rerun.
- The local environment differed from the repository's pinned setup: PyTorch 2.14.1+cpu rather than 2.12.0, and Python 3.10 rather than 3.12.
- Vanilla GPT-2, CoT, and COCONUT baselines were not rerun locally. Their archived outputs were checked for internal consistency only.
- The ten frontier API comparisons, including the reported Astra-6 result, remain unverified self-reports.
- The repository's headline 3,000-pair score should not be described as independently reproduced here. The reproduction covers the subset and held-out examples above.
- The held-out generator invocation used a local import workaround for the external QSD package. That test does not yet have a clean, standalone command sequence in this note.

## Reproduction pointers

From the upstream repository root, the release archive can be checked and the checkpoint downloaded with the documented tools:

```sh
git clone https://github.com/SophonticAI/Geometric-Reasoner-124M
cd Geometric-Reasoner-124M
python3 demo/evaluation/verify.py
python3 demo/models/download.py sophontic
```

The release manifest specifies the checkpoint hash and runtime. A fresh run should first verify the file against that manifest. Re-running the selected subset and held-out sweep requires reproducing the test selection and environment; the limited results above do not provide a turnkey full benchmark.

## Sources

- [v1.0.0 release](https://github.com/SophonticAI/Geometric-Reasoner-124M/releases/tag/v1.0.0)
- [Checkpoint manifest](https://github.com/SophonticAI/Geometric-Reasoner-124M/blob/main/demo/models/manifest.json)
- [MiniBench documentation](https://github.com/SophonticAI/Geometric-Reasoner-124M/blob/main/docs/minibench.md)
