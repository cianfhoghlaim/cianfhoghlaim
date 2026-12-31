# `bonneagar/stacks/` — 113+ Zero-Trust `GOLD_STANDARD` Docker Compose Stacks

> **Flat catalogue of self-hosted infrastructure, lakehouse, AI/OCR, security, and document stacks audited by `scripts/stack-doctor.sh` (`0 CRITICAL`).**

Back to Bonneagar overview: [`../README.md`](../README.md) · Contract specification: [`GOLD_STANDARD.md`](GOLD_STANDARD.md) · Generated matrix: [`INDEX.md`](INDEX.md).

---

## 1. The 6-File `GOLD_STANDARD` + `README.md` Contract

Every active stack under `bonneagar/stacks/<stack_name>/` (excluding `_shared/` and `_archived/`) conforms to one auditable layout:

```text
bonneagar/stacks/<stack_name>/
├── compose.yaml       # Pinned image tags, healthchecks, non-root / cap_drop, 127.0.0.1 host ports
├── sidecar.yaml       # Multi-Provider Locket v0.4.0 sidecar -> 0400 RAM tmpfs (/run/secrets/locket)
├── secrets.env        # URI refs only (infisical:// primary + openbao://, vault://, bws://, op://)
├── pangolin.yaml      # Private WireGuard labels or Tier-A/B Pocket ID + TinyAuth ForwardAuth labels
├── blueprint.yaml     # Declarative Pangolin resource definition (flat ${VAR:-default} placeholders)
├── .env.example       # Non-secret defaults passing `docker compose config --quiet` on fresh clones
└── README.md          # Purpose, port bindings, auth tier, and secret contract
```

Shared reusable overlays live in [`_shared/compose.tinyauth-guard.yaml`](_shared/compose.tinyauth-guard.yaml) (attaches TinyAuth `v5.2.0` ForwardAuth + Pocket ID `v3.0.0` group ACLs, `/health` allow regex, `/metrics` block regex, and `Remote-*` identity headers).

---

## 2. Capability Directory ("I Need A…")

| Capability | Canonical Stack Path(s) | Key Third-Party Packages & Notes |
|:--|:--|:--|
| **Edge Proxy, WireGuard & SSO** | `pangolin/`, `newt/`, `pocket-id/` | `fosrl/pangolin:ee-1.29.1` (SQLite), `gerbil:1.6.1`, `newt:1.23.0`, `traefik:v3.7.16`, `pocket-id:v3.0.0`, `tinyauth:v5.2.0` |
| **Multi-Provider Secrets & KMS** | `infisical/`, `openbao/`, `locket/`, `step-ca/` | `infisical:v0.167.32` (primary), `openbao:2.4.1` (`IPC_LOCK` KMS & failover), `locket-shim:multi-0.4.0`, `smallstep/step-ca:0.28.3` |
| **Perimeter Defence & SBOM** | `crowdsec/`, `trivy-server/`, `socket-proxy/`, `agent-egress-guard/`, `technitium/` | CrowdSec LAPI/bouncer, Aqua Trivy CycloneDX/CVE server (`:4954`), read-only Docker socket proxy, DNS sinkhole |
| **GitOps & Agent Orchestration** | `forgejo/`, `forgejo-runner/`, `komodo/`, `paseo/`, `adk-web/` | `forgejo` v11 central forge, `moghtech/komodo:2.4.0`, `paseo` (`:6767` `agy acp`), Google `adk-web` (`:8020`) |
| **Unified Lakehouse & Realtime** | `lakehouse/`, `convex/`, `risingwave/`, `dagster/`, `qdrant/` | `Garage v2.3`, `Postgres 16 pgvector`, `Lakekeeper` Iceberg REST, `LanceDB`, `FalkorDB`, `Memgraph`, `Cognee`, `Graphiti`, `convex-backend` |
| **Notebooks & Observability** | `jupyter/`, `marimo/`, `langfuse/`, `mlflow/`, `logfire/`, `dozzle/`, `beszel/` | Self-hosted `JupyterLab` (`:8889` behind TinyAuth), `Marimo`, `Langfuse v4`, `MLflow 3.18`, `Pydantic Logfire` |
| **Local LLM, OCR/VLM & Voice** | `litellm/`, `mlx-omni/`, `llama-swap/`, `docling-serve/`, `paddleocr/`, `dots-ocr/`, `olmocr/`, `ocr-router/`, `pipecat/`, `crawl4ai/` | Bridges Apple Silicon `:8888` Unsloth Gemma 4, 4-path OCR ensemble backends, dialect TTS, and `Crawl4AI 0.9.6` |
| **iPad, Courts & Personal Docs** | `webdav-ipad/`, `paperless-ngx/`, `stirling-pdf/`, `docuseal/`, `ios-backup/`, `codex/`, `komga/`, `mylar3/` | `copyparty` WebDAV for GoodNotes/Files.app, bilingual `eng+gle` OCR, zero-egress `docuseal` court forms, `MobileSync` decryption |

---

## 3. Validation & Operations

```bash
# Start any stack locally with Locket v0.4.0 RAM tmpfs injection
cd bonneagar/stacks/<stack_name>
docker compose -f compose.yaml -f sidecar.yaml up -d

# Audit all 113+ stacks for 6-file GOLD_STANDARD, multi-provider URI grammar & perimeter security
cd /Users/cianmacandeisigh/dev/cianfhoghlaim
bash scripts/stack-doctor.sh --check-grammar --check-security
uv run python scripts/lint_locket_version.py
```
