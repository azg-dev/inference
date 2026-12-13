# Basalt control experiment: Gufo Control

The [Strix Halo post](https://www.reddit.com/r/StrixHalo/s/3gubNN52wz) shows Gufo Control, a local Linux dashboard for its own serving stack. The useful Basalt equivalent is a clear view of which models are loaded and a safe way to switch, not a new inference engine, a speed patch or a second scheduler.

- Upstream: [accemlcc/gufo-control](https://github.com/accemlcc/gufo-control), MIT, pinned to `db74883914a28988721f9e586019c58dfcb2601b`. Source experiment `experiment/basalt-control` is staged locally. Link the fork only after it is published and verified.
- Basalt contract: [v0.7.3](https://github.com/jesdga95/basalt/releases/tag/v0.7.3), `fc721dec25adfb0ea7fb1dcbc2bd05c6508599af`, with [built-in model routing](https://github.com/jesdga95/basalt/blob/v0.7.3/docs/configuration/models.md). Keep Basalt responsible for placement, queueing and residency.
- First slice: a separate read-only status CLI, loopback and GET only, with no server exposure, shell/systemd, model installation, updates, extensions, assistant tools or real credentials. Five mock-server tests passed; the code has not contacted or managed a live Basalt server. The original Gufo stack is unchanged and should not be started to use the adapter.
- Next slice: safely display that status in a local view. If adding lifecycle controls, review explicit aliases, idle/busy state and confirmation, then verify observed model state after a call. Never stop an unrelated service to make room or assume a second model fits. Do not weaken Basalt's own auth or bind settings.
