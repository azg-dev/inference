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

## Routing behavior tested

Validation and preparation produce no visible partial result. A corrupt/mismatched frame or expected staging refusal routes once to a fresh baseline prefill; cancellation before or during validation, after private staging, or during fallback produces neither a handed-off result nor a fallback result. Unexpected implementation errors propagate. The callbacks must keep their work private and poll cancellation during long operations. This is a synchronous fixture, not an atomic publication primitive: the real scheduler must arbitrate cancellation and publication under the same lock or state transition and release private staging on failure.

Next: specify exact tensor layouts and per-section shape/size checks against one pinned engine, then verify 1/4/32-step greedy parity for an actual same-backend two-process export/import. Only after that try CUDA prefill to host to HIP decode with a HIP-only baseline. No GPU transport, fit, speed or scheduler-preemption claim is made here.
