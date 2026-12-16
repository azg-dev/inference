# DeepSeek 1214 Unix runbook eval (scaffold, not training)

Approved by Ash on Telegram 2026-12-16 ("personal fork to test then cross post
#inference main repo"). Question: does a short Unix runbook around hosted
DeepSeek V4.1 Flash 1214 improve ordinary Unix task performance, compared with
the same model and a one-line prompt? No weight training anywhere: the hosted
1214 API exposes no weights, and Basalt is inference-only. The scaffold idea
comes from the ICM Architect video Ash linked (folder/markdown structure as the
agent's architecture; the video contains no RL).

## What was built

Personal test fork: [azg-dev/eval-hillclimb-unix1214](https://github.com/azg-dev/eval-hillclimb-unix1214)
(full history of [azg-dev/eval-hillclimb](https://github.com/azg-dev/eval-hillclimb)
plus the experiment commit). Design:

- Same six tasks under two prompts: plain one-liner vs the one-liner plus a
  general Unix runbook. `max_rounds: 0`: a comparison, not a climb; the climb
  loop stays available by raising `max_rounds`.
- New deterministic `exec` check type: the reply's bash script runs in a
  disposable fixture (mktemp sandbox, scrubbed env, 30 s timeout), and the
  check passes iff the task's `verify.sh` exits 0. Scores the resulting files,
  not the prose. No LLM grading calls.
- Train/test 4/2 (seed 42). The runbook carries only general recipes, never
  task answers, so a test-split gain means transfer.
- Tasks are harmless offline fixtures only: directory tree with exact file
  contents, synthetic log summary, toy git diff + revert, batch rename, awk
  aggregation, anchored sed edit. No remote administration, no
  intrusion/exploit/evasion content, no network use.

## Status

- Fixtures and checkers are ground-truth validated: all six reference solutions
  score 1.0 through the same code path the engine uses, and wrong work,
  timeouts and broken setup all fail cleanly (`tests/test_unix_exec.py`).
- Mock plumbing runs complete for both configs (12 generation calls each, no
  grading/editor calls).
- **Not yet run against live 1214.** The agent holds no DeepSeek API key (it
  lives in the dsh harness), and the OpenRouter route
  (`deepseek/deepseek-v4.1-flash-1214`) is paid. One command per condition once
  a key is pointed at it; see the fork's EXPERIMENT.md.

## How to read the result when it runs

Compare `run.json` between the two conditions. The runbook counts as helping
only if its test-split score beats the plain condition's test score by more
than the measured noise gap (2 baseline repeats per split, temperature 0.2).
Anything smaller is noise, not a scaffold win.
