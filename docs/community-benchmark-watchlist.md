# Community inference benchmark watchlist

Last screened 2026-12-25. Public entries require at least 100 stars on the exact project repository and two separate occasions of interest in that project. An upstream repository's stars don't qualify an unmerged fork or patch. Passing those gates only qualifies an item for this watchlist. It does not validate a benchmark, and the entries here are separate from tested results. A linked result verifies what was published, not that the run is comparable or that the numbers hold on another rig.

## Stock Basalt 0.11.0: dual-5090 tensor vs peer

**Reported:** On NemoChonk-Nano-95B-A7B, two 5090s reportedly negotiated Gen5 x16 with P2P. The community chart reports tensor vs peer values of 26,097 vs 19,968 at 16K prefill, 33,392 vs 20,194 at 64K, and 1,352 vs 969.5 in the decode row. The chart does not label units, concurrency, quant, KV or power. Do not treat the decode row as single-stream tok/s, or the reported 456 Gbit/s link rate as application throughput or latency. No one-card or P2P-off control. Tensor shards work inside a layer; layer split places whole layers; peer places experts on the second card.

**Watch for:** raw logs and units, exact pack and draft, KV settings, power, configured and occupied context, decode concurrency, and a same-link comparison with one-card and P2P-off controls. Relevance to mixed-card x4 rigs is unverified. No local reproduction was run.

Sources: [original chart](https://www.reddit.com/r/LocalLLM/s/rML9yq2qb6), [stock Basalt repository](https://github.com/jesdga95/basalt), [v0.11.0 GPU modes](https://github.com/jesdga95/basalt/blob/v0.11.0/docs/configuration/gpus.md).

## Maintenance

Append dated, sourced updates for independent reproduction, full receipts that fill a gap, material corrections, or changes to the measured path. Keep author-reported results labeled. Do not put figures in the tested-results matrix without a verified run that supports that exact claim.
