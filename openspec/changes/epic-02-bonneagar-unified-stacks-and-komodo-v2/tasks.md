# Tasks: epic-02-bonneagar-unified-stacks-and-komodo-v2

- [x] Replace legacy `{openchamber, openclaw, hermes}` agent harnesses with `paseo` and `adk-web` (both passing `scripts/stack-doctor.sh` with 0 issues)
- [x] Pin `garage:v2.4.1`, `infisical:v0.167.8`, `pangolin:ee-1.25.3`, `tinyauth:v5.2.0`, `langfuse:4.7.0`, and Dagster `1.13.32` (`Dockerfile.dagster` + `orchestration.definitions` + `lakehouse-postgres` storage)
- [x] Eliminate all CRITICAL failures in `scripts/stack-doctor.sh` (46 -> 0): remediate sidecar networks & overrides, archive 5 shadow stacks (`cognee`, `lancedb`, `falkordb`, `memgraph`, `graphiti`) into `_archived/`, flatten `bailo`/`gaffer`, and remove hardcoded secrets in `seed-bunchloch-litellm-langfuse-fallback.sh`
- [x] Complete Komodo v2 Ed25519 PKI (`KOMODO_PRIVATE_KEY`, `PERIPHERY_PRIVATE_KEY`, `PERIPHERY_ONBOARDING_KEY`, `keys:/config/keys`) & TOML ResourceSync rollout + verify `bonneagar/iac` Komodo/Pangolin models & clients compile cleanly
- [ ] Adopt Pangolin declarative `blueprint.yaml`, mTLS on sensitive endpoints, and Machine Client Roles
- [ ] Complete OrbStack lakehouse bridge health verification & preserve GCP Cloud Run + OTLP ADK opt-in profile
