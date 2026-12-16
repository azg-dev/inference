# DeepSeek 1214 Unix runbook eval (scaffold, not training)

Approved by Ash on Telegram 2026-12-16 ("personal fork to test then cross post
#inference main repo"; "Yes sanatize always"). Question: does a short Unix
runbook around hosted DeepSeek V4.1 Flash 1214 improve ordinary Unix task
performance, compared with the same model and a one-line prompt? No weight
training anywhere: the hosted 1214 API exposes no weights, and Basalt is
inference-only. The scaffold idea comes from the ICM Architect video Ash linked
(folder/markdown structure as the agent's architecture; the video contains no
RL).

## Safety: generated shell is never executed

Do not run any version of this eval that executes model-written shell on a
host: a temp dir, scrubbed env and timeout are not a sandbox. The fork scores
scripts with a non-executing restricted fixture runner
(`hillclimb/fixrun.py`): the reply is interpreted against an in-memory virtual
filesystem - no shell, no subprocess, no network, no host paths - and any
statement outside a small fixed command subset fails closed. Untrusted input
is bounded (script size, statement/line counts, loop expansion, regex length;
nested-quantifier patterns rejected). The former host-shell `exec` path is
removed outright: configs referencing it now error, and revisions of the fork
older than the removal commit should not be run. Fixtures contain no offensive
content and no executable attack examples.

## What was built

Personal test fork: [azg-dev/eval-hillclimb-unix1214](https://github.com/azg-dev/eval-hillclimb-unix1214)
(full history of [azg-dev/eval-hillclimb](https://github.com/azg-dev/eval-hillclimb)
plus the experiment commits). Design:

- Same six tasks under two prompts: plain one-liner vs the one-liner plus a
  general Unix runbook. `max_rounds: 0`: a comparison, not a climb; the climb
  loop stays available by raising `max_rounds`.
- Deterministic `fixture` checks score the resulting virtual files, not the
  prose. No LLM grading calls.
- Train/test 4/2 (seed 42). The runbook carries only general recipes, never
  task answers, so a test-split gain means transfer.
- Tasks are harmless offline fixtures only: directory tree with exact file
  contents, synthetic log summary, toy git diff + revert, batch rename, awk
  aggregation, anchored sed edit.

## Status

- Fixtures and checkers are ground-truth validated through the restricted
  runner: all six reference solutions score 1.0 via the engine's code path; 17
  hostile/unsupported probe scripts all fail closed; wrong work fails; results
  deterministic (`tests/test_unix_fixtures.py`). Mock plumbing runs complete
  for both configs (12 generation calls each, no grading/editor calls).
- **Not yet run against live 1214.** The agent holds no DeepSeek API key (it
  lives in the dsh harness) and no free API route exists: checked OpenRouter
  2026-12-16, every DeepSeek V4.1 Flash variant is paid. Running the two
  configs spends Ash's own API balance; that is his call, with his key, on his
  box - the key never leaves his machine. See the fork's EXPERIMENT.md for the
  two commands.

## How to read the result when it runs

Compare `run.json` between the two conditions. The runbook counts as helping
only if its test-split score beats the plain condition's test score by more
than the measured noise gap (2 baseline repeats per split, temperature 0.2).
Anything smaller is noise, not a scaffold win.
