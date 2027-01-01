# Swarm state envelope, CPU fixture v1

This is a synthetic checkpoint for the [custom prefill/decode swarm](../../docs/swarm-3080-prefill-dual-mi50-decode.md). It needs Python 3.10+, no packages, model data, drivers or GPU:

```sh
cd bench/swarm-state-envelope
python3 -B -m unittest discover -v
```

The 976-byte golden frame is built in the tests, which cover round-trip, fresh-process decode, every truncation, checksum failure, section ordering/bounds, model/contract or prefix mismatch, cancellation and clean fallback. A separate Python process only proves the fixture representation can be decoded after a process boundary; it is not a same-engine decode or parity test.

## Fixture wire layout

- Fixed 46-byte header: ASCII `SWARMCPU`, little-endian unsigned 16-bit version (`1`), little-endian unsigned 32-bit manifest length, and a raw 32-byte SHA-256 manifest checksum.
- Canonical ASCII JSON manifest (sorted keys and compact separators, no duplicates), capped at 4 KiB. The receiver supplies the expected contract digest, prefix digest, sequence ID and fed-token count from admission. The contract digest is a stand-in for an independently agreed weight, quant, tokenizer, position and tensor-layout contract; v1 does not construct that contract. This fixture accepts only a fully fed prefix at position zero-based `next_position == fed_tokens`, with logits for sampling the next token without feeding the prefix tail again. The last-token-not-fed and nonzero initial position cases are deliberately out of scope.
- A contiguous byte payload after the manifest, fixed section order: attention K/V (including scales if used), QSA index and tail, GDN recurrent state, convolution history, and next-token logits. Each entry gives a name, byte offset relative to the payload start, length and lowercase SHA-256 hex checksum. No empty/unknown/duplicate sections, padding, gaps, overlap, or trailing bytes. Caps are 1 MiB per section and 4 MiB total, for the CPU test only. Payloads are opaque synthetic bytes; no tensor shape, dtype or logical layout validation is implied.
- Checksums detect corruption; they do not authenticate the sender. The fixture accepts only already-bounded immutable bytes and gives read-only views into those bytes after complete validation. An eventual receiver must enforce its frame limit before buffering input. No raw pointers, runtime block IDs, or GPU events cross the boundary.

## Pinned layout, `layouts.py` (Jan 1)

The five sections are no longer opaque: `layouts.py` derives their shape, dtype and byte
count from one pinned engine, Strata `v0.2.29` `engine/src/q4lite` (Qwen4-35B-A3B, 30
GatedDeltaNet + 10 QSA layers), and `Layout.check()` rejects a frame whose section
lengths disagree. `Layout.digest()` is the canonical JSON of the geometry, so it can
serve as the envelope's `contract_sha256` instead of a stand-in. Nothing here is a
measurement, and no two backends are claimed to agree.

| Section | Dtype | Shape | Bytes at 4096 ctx | Source |
|---|---|---|---|---|
| `attention_kv` | int8 (+fp16 scale per 64 cols) | `[10][max_ctx][2][256]` | 43,253,760 | `q4_attn.cu` `kv_pool_bytes`, `attn_kv_pool_specs` |
| `qsa_index_tail` | fp32 | `[10][4][128]` + pooled `[pages+1][128]` | 5,268,640 | `q4_attn.cu` `attn_state_assign_ext` |
| `gdn_recurrent` | fp32 (bf16 mode halves it) | `[30][128][32][128]` | 62,914,560 | `q4_gdn.hpp` `gdn_state_bytes` |
| `conv_history` | fp32 | `[30][8192][3]` | 2,949,120 | `q4_gdn.hpp` `gdn_hist_bytes` |
| `next_logits` | fp32 | `[rows][V]` | model header | `q4_engine.hpp` `forward(n_logits)` |

- Attention KV is 1,056 B per cell per layer, 10,560 B per token over the ten QSA layers
  for int8, 20,480 for fp16. The indexer's pooled keys add 128 B per token per layer
  (10 layers: 1,280 B per token), so the design doc's 10,560 B/token is the KV pools
  alone, as it says.
- Totals for one sequence, no logits: 0.11 GiB at 4096, 0.42 GiB at 32,768, 2.95 GiB at
  262,144, 11.62 GiB at 1,048,576. The recurrent state is fixed at 60 MiB plus 2.8 MiB of
  history per sequence whatever the context, so it dominates at short contexts and
  multiplies with sequence count at long ones.
- The page table is deliberately outside the transferred sections: it is the device-local
  page mapping and the design keeps GPU block IDs out of the wire. `page_table_bytes()`
  exposes it so the exclusion stays testable.
- k8v4, q4_0 and seal4/seal2 are refused rather than guessed. Their per-head byte count
  lives in the kernels' `K::kv_q4_bytes_per_head` / `sealkv_per_cell_bytes`, which is not
  in the headers audited for this table.
- `docs/GDN_CONTRACT.md` in that repo audits a different geometry (prefill path at
  `v0.2.8`, HV 48, `conv_dim` 10240). A test pins the difference so the two cannot be
  merged by accident.
- The v1 caps below (1 MiB per section, 4 MiB payload) are 16x and 17x under the smallest
  real envelope: at `max_ctx` 8 the recurrent section alone is 60 MiB. A v2 needs limits
  from a measured capture, not from these synthetic ones.
- Not established: that a HIP build of this geometry exists for gfx906. Strata documents
  gfx906 as a source build (`STRATA_HIP_GFX906=ON`, community HIP 7.14 image) that its
  maintainers cannot test, and the q4lite geometry has not been built or run for it here.

## Routing behavior tested

Validation and preparation produce no visible partial result. A corrupt/mismatched frame or expected staging refusal routes once to a fresh baseline prefill; cancellation before or during validation, after private staging, or during fallback produces neither a handed-off result nor a fallback result. Unexpected implementation errors propagate. The callbacks must keep their work private and poll cancellation during long operations. This is a synchronous fixture, not an atomic publication primitive: the real scheduler must arbitrate cancellation and publication under the same lock or state transition and release private staging on failure.

Next: run the same-backend two-process export/import with 1/4/32-step greedy parity on the pinned engine and these section sizes, then try CUDA prefill to host to HIP decode with a HIP-only baseline. No GPU transport, fit, speed or scheduler-preemption claim is made here.
