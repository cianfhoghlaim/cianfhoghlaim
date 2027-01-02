# LLM-Guard — Self-Hosted Prompt-Injection & Secret/Zone-B DLP Firewall

6-file `GOLD_STANDARD` Bonneagar security stack (`laiyer/llm-guard-api:v1.1.1` bound to `127.0.0.1:8190`, `user: 65532:65532`, `read_only: true`, `cap_drop: [ALL]`, folder-scoped `tier-security` Locket `v0.4.0` sidecar) paired with the `<1 ms` deterministic Stage-1 guardrail in [`observability/llm_dlp_guard.py`](../../../observability/llm_dlp_guard.py).
