# Shifter on Radeon 680M and 780M

Status: source pins verified; no builds or hardware tests here. These are integrated-GPU Vulkan ports, not validations for a discrete 7900 XTX.

| Target | Project | Source branch and pin |
|---|---|---|
| Radeon 680M, RDNA2 | [milkboyinchina/shifter-680m](https://github.com/milkboyinchina/shifter-680m) | `dev`, `ee9cf2b6bda56050dd0957433169880f86c3b9fa` |
| Radeon 780M, RDNA3 | [busterwood/shifter-780m](https://github.com/busterwood/shifter-780m) | `master`, `27a9eda65c526dfab5222e14254ed4ebde21f56c` |

The pinned sources are available in the same GitHub fork network: [780M master](https://github.com/azg-dev/shifter-780m/tree/master), [680M shifter-680m](https://github.com/azg-dev/shifter-780m/tree/shifter-680m). GitHub returned the existing 780M fork when asked to fork the 680M child separately. The two branches preserve both exact source commits.

The 680M project is a fork of the 780M project, and its RDNA2 work is on `dev`, not its default `master`. The 780M repo accepted the initial non-WMMA fallback in [PR #11](https://github.com/busterwood/shifter-780m/pull/11); do not assume that includes the rest of the 680M tuning. Both checked source pins carry the same Apache-2.0 LICENSE and copyright notice. Check model and third-party component terms separately before redistributing anything beyond the source.

[680M author's test](https://www.reddit.com/r/LowEndLocalAI/comments/1yiybph/680m_igpu_users_good_news_every_one/) reports 365–495 tok/s prompt processing and 22.8–28.4 tok/s decode at 1K–64K on its 32 GB Ryzen 7 7735HS box. The comparison is author-reported and uses the same model family, not an established matched-format run. [780M issue #1](https://github.com/busterwood/shifter-780m/issues/1) reports a Qwen4 SHI4 startup OOM on one 32 GB 780M configuration; do not generalize fit from total system RAM. See the [680M guide](https://github.com/milkboyinchina/shifter-680m/blob/dev/docs/shifter-680m-user-guide.md) for model format and Vulkan prerequisites. Keep any local service loopback-only unless separately hardened and reviewed.
