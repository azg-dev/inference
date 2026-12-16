# Nonhuman v1.2 agent-first coding skill - vetting note (2026-12-16)

Tagged `#infer` from an r/DeepSeek thread
([source](https://www.reddit.com/r/DeepSeek/s/u5GMWGkYdu)): the author's benchmark claims
**nonhuman v1.2** cuts DeepSeek V4.1 Flash-1214 API cost ~30% on 16 held-out SWE-Bench Pro
hard Python tasks while solving 13/16 vs 12/16 unsolved-skilled.

## What it is

A ~620-token system-prompt skill ([nagisanzenin/nonhuman](https://github.com/nagisanzenin/nonhuman),
MIT, v1.2.0, 223 stars at check) for coding agents: batch independent tool calls, read only
needed line ranges, smallest correct diff, quiet tool output, 3-line replies, and an explicit
"never cut security guards" section. Ships as prompt files for Claude Code, Gemini, Codex,
Cursor, Windsurf, Cline, Copilot, Kiro and Antigravity.

## Vetting result: PASS (safety), claims internally consistent, not replicated

- **Static audit clean.** All prompt files identical apart from harness frontmatter; no
  injection, exfiltration, or hidden URLs. Scripts are standard-library only; the only
  subprocess is headless Chrome rendering the repo's own chart HTML. The paid bench harness
  keeps the DeepSeek key local and talks only to api.deepseek.com from no-network Docker
  containers. Published skill sha256 matches.
- **Independent recomputation reproduces the headline numbers exactly.** Rerunning the repo's
  `scripts/verify.py` on its published CSV/JSONL: DeepSeek 1214 cost 0.696x (95% CI
  0.572-0.812), 24.7 vs 32.6 calls/run, 13/16 vs 12/16 resolved; Opus 5.5 0.816x; Gemini Neon
  0.766x. Pre-registered criteria pass, gold controls 16/16. Data is internally consistent.
- **Not independently replicated.** Author-reported, n=1 per task per arm. No live run here
  (paid API, no spend authorized). Against the repo's own earlier clean baseline (14/16,
  $1.22) the saving is ~19% with one fewer solve; pooled, ~25% cheaper at the same average
  13/16. Savings plausible on long tool-heavy jobs; no quality lift shown; nothing measured
  on Command Code or small fixture tasks.
- **Behavioral flags:** "human readability optional", no comments unless required, at most
  one compact test per task, "verify once". Token-frugal but a poor default for
  human-maintained repos; keep an external review step for security-relevant work.

## Adoption status

Trial-only as an opt-in prompt in sandboxed/generation-only harness runs. Mirror with the
full audit: [azg-dev/nonhuman](https://github.com/azg-dev/nonhuman) (VETTING.md), pinned to
upstream `e537ec2`. If we ever A/B it on the Unix fixtures, it goes through the safe
in-memory grader in
[azg-dev/eval-hillclimb-unix1214](https://github.com/azg-dev/eval-hillclimb-unix1214)
([eval notes](deepseek-1214-unix-runbook-eval.md)) - generated shell is never executed.
