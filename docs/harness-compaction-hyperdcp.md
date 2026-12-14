# Compaction review experiments: dsh and OpenCode V2

HyperDCP shows which old messages were replaced by a summary, lets the user inspect the original messages, and separates manual edits from automatic pruning. See [the third-party project](https://github.com/yuriha-chan/OpenCode-HyperDCP) and [OpenCode's native compaction docs](https://opencode.ai/docs/compaction/). The project is AGPL-3.0-or-later; these experiments use the idea without copying its code.

- **DeepSeek Harness:** a local read-only inspector prototype for synthetic sequenced events. Shows a compaction summary alongside references to the original events and keeps estimated removed tokens distinct from summarizer usage. No web integration, editing, or pruning.
- **OpenCode V2:** a fixture-based baseline/manual comparison scorer. Counts summary overhead, separates fresh and cache-read usage and checks manual rubric results for retained and recalled constraints. No plugin installed and no harness run.

Both prototypes passed their own synthetic Node tests. No live context, cache, cost, or quality result is claimed. Follow-up: verify a pinned package in isolation before any runtime trial; never reuse private session history, credentials, or a production workspace.
