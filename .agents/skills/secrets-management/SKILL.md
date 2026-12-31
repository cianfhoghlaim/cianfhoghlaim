---
name: secrets-management
description: "Secrets management for the Cianfhoghlaim platform — Multi-Provider Locket v0.4.0 + Infisical v0.167.32 (primary) + OpenBao/Vault + Bitwarden Secrets Manager + 1Password Connect & Service Accounts + mise contract. Add/rotate secrets, Locket v0.4.0 0400 RAM tmpfs sidecar & exec patterns, ordered failover (`LOCKET_FAILOVER_PROVIDERS=infisical,openbao`), and zero-plaintext agent CLI (`infisical_agent_cli.py`). Use when adding/rotating secrets, wiring any of the 5 Locket providers, or debugging stack secret hydration."
---

# Secrets Management — Infisical + Locket + mise

## When to use this skill

Use when you need to:

- "Add a new secret (API key, DB password, etc.)"
- "Rotate a secret across all environments"
- "Debug why secrets are missing in a stack"
- "Wire a Locket sidecar for a new stack"
- "Set up a new Infisical project / environment"
- "Migrate from .env to Infisical"

## Overview

The Cianfhoghlaim secrets stack has **3 layers**:

```
┌─────────────────────────────────────────────────────────────┐
│  Layer 1: Source of truth (Infisical vault)                │
│  → dev-baile environment, /oideachais, /tuatha, /meaisi,   │
│    /croilar projects                                          │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│  Layer 2: Template (committed to git)                        │
│  → .infisical.env (URI refs only, e.g.                        │
│    infisical://dev-baile/cianfhoghlaim/OPENAI_API_KEY)          │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│  Layer 3: Runtime (gitignored)                                │
│  → .env (hydrated by mise hook or Locket sidecar)             │
└─────────────────────────────────────────────────────────────┘
```

**Never hand-edit `.env`.** The contract is enforced via
tooling (mise hook + Locket), not discipline.

## The three-way contract

| Layer | Path | Committed? | Editable? |
|:--|:--|:--|:--|
| **Source** | Infisical vault (`dev-baile`) | n/a (remote) | only via Infisical UI / CLI |
| **Template** | `.infisical.env` | YES | YES (URI refs only) |
| **Runtime** | `.env` | NO (gitignored) | NO (auto-hydrated) |

If you need to change a secret:
1. Update the Infisical vault (UI or CLI)
2. Re-run `mise run secrets:init` (or Locket picks it up)
3. Done — `.env` is regenerated, `.infisical.env` is unchanged

If you need to add a NEW secret:
1. Add to Infisical vault
2. Add the URI ref to `.infisical.env`
3. Run `mise run secrets:init` (or restart Locket)

## Two hydration paths

### Path 1: mise hook (developer machines)

```toml
# mise.toml
[hooks]
post-install = "mise run secrets:init"
```

The `mise run secrets:init` task runs `bun run scripts/init-vault.ts`,
which calls `infisical export` to hydrate `.env`.

### Path 2: Locket sidecar (production containers)

```yaml
# bonneagar/stacks/<surface>/sidecar.yaml
services:
  locket:
    image: ghcr.io/cianfhoghlaim/locket:latest
    command: locket --mode=watch
    volumes:
      - secrets:/run/secrets/locket
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9999/health"]

  app:
    depends_on:
      locket: { condition: service_healthy }
    volumes:
      - secrets:/run/secrets/locket
volumes:
  secrets:
    driver: local
    driver_opts:
      type: tmpfs
      device_mode: "0700"
```

The Locket sidecar injects secrets via the tmpfs volume at
`/run/secrets/locket`. The app reads them at boot.

## Locket modes

| Mode | Use case | Persistence |
|:--|:--|:--|
| `exec` | Dev (one-shot) | No |
| `sidecar` | Production (default) | Yes (tmpfs) |
| `watch` | Production (continuous) | Yes (tmpfs, auto-rehydrate on vault change) |
| `park` | Dev (paused) | No |
| `one-shot` | CI (one-time) | No |

## Standard sidecar.yaml template

```yaml
# 6-file GOLD_STANDARD stack with Locket
services:
  locket:
    image: ghcr.io/cianfhoghlaim/locket:latest
    command: locket --mode=watch --project=oideachais
    environment:
      INFISICAL_TOKEN: ${INFISICAL_TOKEN}
    volumes:
      - secrets:/run/secrets/locket
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9999/health"]
      interval: 10s
      timeout: 5s
      retries: 3

  app:
    image: your-app:latest
    depends_on:
      locket: { condition: service_healthy }
    volumes:
      - secrets:/run/secrets/locket
    environment:
      ENV_FILE: /run/secrets/locket/secrets.env
```

## Multi-Provider Locket Reference (`v0.4.0` — All 5 Providers Supported)

**Self-hosted Infisical (`v0.167.32` at `https://infisical.cianfhoghlaim.ie`, `dev-baile`) is our canonical primary authority**, while both our `cianfhoghlaim-locket-shim` (`v0.4.0` at `bonneagar/locket-shim/cianfhoghlaim-locket-shim.py` + `bonneagar/stacks/locket/app.py`) and upstream Rust `ghcr.io/bpbradley/locket >= v0.18.0` natively integrate **all 5 Locket secret providers** via URI scheme routing and ordered failover (`LOCKET_FAILOVER_PROVIDERS=infisical,openbao`):

| Provider | URI Scheme (`secrets.env` bare or `{{ ... }}`) | Status & Role | Secret File Mount (`/run/secrets/...`) & Config |
|:--|:--|:--|:--|
| **1. Infisical** (Primary) | `infisical://dev-baile/<folder>/<key>` | ✅ Primary vault across all stacks | `infisical_secret` + `INFISICAL_CLIENT_ID`, `INFISICAL_DEFAULT_PROJECT_ID` |
| **2. OpenBao / HashiCorp Vault** | `openbao://secret/<folder>#<key>` or `vault://secret/<folder>#<key>` | ✅ Self-hosted secondary KMS, Transit signer & failover (`bonneagar/stacks/openbao/`) | `openbao_token` OR AppRole (`OPENBAO_ROLE_ID` + `openbao_secret_id`) OR Pocket ID JWT (`OPENBAO_JWT_ROLE` + `openbao_jwt`) + `OPENBAO_ADDR` |
| **3. Bitwarden Secrets Manager** | `bws://<project_or_uuid>/<key>` (or `bw://...`) | ✅ Partner org & machine-account federation | `bws_access_token` (`BWS_ACCESS_TOKEN_FILE`, `bws` CLI or `BWS_API_URL` bridge) |
| **4. 1Password Connect** | `op://<vault>/<item>/<field>` | ✅ Self-hosted Connect REST server (`1password/connect-api`) | `op_connect_token` + `OP_CONNECT_HOST` (pure-HTTP `/v1/vaults` resolution) |
| **5. 1Password Service Accounts** | `op://<vault>/<item>/<field>` | ✅ Headless CI / edge bootstrap without Connect server | `op_service_account_token` (`OP_SERVICE_ACCOUNT_TOKEN_FILE`, `op read` in scrubbed env) |

### Ordered Failover & Zero-Plaintext Provider Diagnostics

- **Ordered Failover (`LOCKET_FAILOVER_PROVIDERS=infisical,openbao`)**: When enabled on crown-jewel stacks, if Infisical is temporarily unreachable during maintenance, Locket automatically translates `infisical://dev-baile/<folder>/<key>` to `openbao://secret/<folder>#<key>` against self-hosted OpenBao before ever consulting `LOCKET_FALLBACK_FILE`.
- **In-Memory `exec` Orchestrator Mode**: `locket --mode=exec -- my-binary --flag` resolves multi-provider templates straight into child process memory without writing files.
- **Zero-Plaintext Diagnostics**:
  ```bash
  uv run python scripts/secrets/infisical_agent_cli.py providers
  docker exec <stack>-locket /locket providers
  docker exec <stack>-locket /locket verify
  ```

## Security model

| Layer | Protection | Trade-off |
|:--|:--|:--|
| Source (Infisical) | Encrypted at rest, RBAC, audit log | Cloud dependency |
| Template (`.infisical.env`) | URI refs only (no secrets) | None — must be in git |
| Runtime (`.env`) | tmpfs (no disk), file mode 0700 | Single-host only |
| Locket sidecar | tmpfs, no-root, exec-only | Sidecar overhead |

**Threat model**: a compromised dev machine can read all
secrets (Infisical client holds them). A compromised
container can read its own secrets (tmpfs mounted in), but
not other containers' secrets. A compromised CI runner can
read all secrets (no Infisical RBAC by default).

## Common failure modes

| Symptom | Cause | Fix |
|:--|:--|:--|
| `KeyError: 'OPENAI_API_KEY'` | Locket not running | `mise run stack:up <name>` (auto-starts locket) |
| `.env` is empty | Infisical token expired | `mise run secrets:init` (re-auths) |
| `infisical: command not found` | mise toolchain not installed | `mise install` |
| Locket unhealthy in CI | Missing `INFISICAL_TOKEN` secret | Add to GitHub Actions secrets |
| `permission denied` on tmpfs | File mode not 0700 | Fix in sidecar.yaml |

## Adding a new secret (5-step workflow)

```bash
# 1. Add the secret to Infisical
infisical secrets set OPENAI_API_KEY=sk-...

# 2. Add the URI ref to .infisical.env
echo 'OPENAI_API_KEY=infisical://dev-baile/cianfhoghlaim/OPENAI_API_KEY' \
  >> .infisical.env

# 3. Re-hydrate locally
mise run secrets:init

# 4. Verify
grep OPENAI_API_KEY .env
# → OPENAI_API_KEY=sk-...

# 5. (Production) Restart Locket
docker compose -f bonneagar/stacks/<surface>/compose.yaml restart locket
```

## Rotating a secret

```bash
# 1. Rotate in Infisical (old + new overlap for 24h)
infisical secrets set --rotate OPENAI_API_KEY=sk-new-...

# 2. Wait for Locket to re-hydrate (auto, within 60s)

# 3. Verify the new value is loaded
docker compose exec locket locket dump | grep OPENAI_API_KEY

# 4. Remove the old value
infisical secrets delete OPENAI_API_KEY_OLD
```

## Cross-references

- `.agents/skills/infrastructure-stacks/SKILL.md` — the 6-file
  GOLD_STANDARD stack pattern (includes `secrets.env` + `sidecar.yaml`)
- `.agents/skills/dagger-pipelines/SKILL.md` — Dagger call for CI parity
- `.agents/skills/komodo/SKILL.md` — Komodo deploys the
  Locket sidecar
- `.agents/skills/pulumi/SKILL.md` — Pulumi provisions the
  Infisical organisation
- Root `AGENTS.md` — the bun + uv + turbo monorepo layout

## Verified 2026-12-30 (Infisical v0.167.32 + Locket v0.3.0 + Zero-Plaintext Agent CLI)

- **Server / Shim pins:** `bonneagar/stacks/infisical/compose.yaml` pins **`infisical/infisical:v0.167.32`** (`TELEMETRY_ENABLED=false`, authenticated Redis, `127.0.0.1:8081:8080` behind Pangolin `https://infisical.cianfhoghlaim.ie`). Locket sidecars run **`ghcr.io/cianfhoghlaim/locket-shim:infisical-0.3.0`** rendering `0400` files into RAM `tmpfs` with SHA-256 diffed 300s vault polling and automatic `401` Universal Auth secret reload.
- **Zero-Plaintext Agent CLI (`scripts/secrets/infisical_agent_cli.py`):**
  - `mise run secrets:check -- --path=/pangolin` (verifies key presence/version without printing values)
  - `mise run secrets:mint -- --path=/forgejo --key=WEBHOOK_SECRET --bytes=32` (mints/rotates random secrets server-side with zero stdout/transcript exposure)
  - `mise run secrets:audit-refs` (verifies all 750+ `infisical://` URIs across `.infisical.env` and `bonneagar/stacks/*/secrets.env`)
- **MCP Integration (`@infisical/mcp`):** Configured in `.gemini/mcp_config.template.json` via `scripts/mcp/mcp_env_launcher.sh` pointing at `https://infisical.cianfhoghlaim.ie`. Protected control-plane folders (`/pangolin`, `/infisical`, `/pocket-id`, `/komodo`, `/ciandlithe`) are guarded by `PreToolUse` `antigravity_guard.py` against raw `get-secret`/`delete-secret` calls.

## Resources

- Infisical docs index: <https://infisical.com/docs/llms.txt> (machine-readable, 950+ endpoints, single `## Docs` section)
- Infisical canonical doc URL pattern: `https://infisical.com/docs/api-reference/endpoints/{provider}/{op}.md` (verified 2026-06-29)
  - Universal Auth login: <https://infisical.com/docs/api-reference/endpoints/universal-auth/login.md> (now requires `organizationSlug`)
  - Universal Auth attach: <https://infisical.com/docs/api-reference/endpoints/universal-auth/attach.md> (lockout + TTL + IP defaults)
  - Kubernetes auth login: <https://infisical.com/docs/api-reference/endpoints/kubernetes-auth/login.md>
  - K8s dynamic-secret lease: <https://infisical.com/docs/api-reference/endpoints/dynamic-secrets/kubernetes/create-lease.md>
- Infisical releases: <https://github.com/Infisical/infisical/releases> (latest `v0.161.9` 2026-06-26)
- Locket: <https://github.com/cianfhoghlaim/locket> (Cianfhoghlaim)
- mise: <https://mise.jdx.dev/>

---

## Paseo, ADK Web + Apple Photos secret contracts

### Paseo & Antigravity secret contract (`bonneagar/stacks/paseo/`)

The `paseo` stack (`https://paseo.cianfhoghlaim.ie`, `:6767`, driving `/usr/local/bin/agy` via `agy acp`) and `adk-web` stack (`https://adk.cianfhoghlaim.ie`, `:8020`) hydrate secrets via Locket from Infisical (`dev-baile` vault):
- `PASEO_PASSWORD` -> `infisical://dev-baile/paseo/password` — Paseo UI & daemon auth password
- `GEMINI_API_KEY` -> `infisical://dev-baile/gemini/api_key` — Gemini 4 API key (Carbon / Neon / Flash)
- `LITELLM_API_KEY` -> `infisical://dev-baile/litellm/master_key` — Unified LiteLLM gateway key for Gemini 4 / Vertex AI / Unsloth Studio Gemma 4
- `LANGFUSE_PUBLIC_KEY` + `LANGFUSE_SECRET_KEY` — OTLP trace ingestion keys

### Apple Photos secret contract

The `apple_photos` dlt source uses 1 Infisical reference:
- `paperless_consumer_token` — for POSTing document scans to paperless-ngx

GPS coordinates are NOT a secret; they're gated by the
`LEABHARLANN_PHOTOS_INCLUDE_GPS` env var (default `false`).

### Unified Gemini 4 / Gemma 4 LLM routing

Both `paseo` (`agy acp`) and `adk-web` resolve LLM calls through `cianfhoghlaim.model_registry` and LiteLLM (`http://litellm:4000/v1`), cascading from Gemini 4 (AI Studio & Vertex AI) to local Unsloth Studio Gemma 4 (`26B-A4B` MoE & `E4B` multimodal).

## British-Isles Education pipeline (post-v4 secret contract)

The BIEP (`openspec/changes/lc6-biep/`) consumes 12 secrets
under the canonical `infisical://dev-baile/cianfhoghlaim/<key>`
prefix (no `cianfhoghlaim/` segment — the v4 consolidation moved the
project path to `cianfhoghlaim/`):

| Secret | Purpose |
|:--|:--|
| `MOTHERDUCK_TOKEN` | Business-tier PAT for the `md:cianfhoghlaim` DB |
| `Pydantic v2 + HF Transformers_LLM_API_KEY` | Pydantic v2 + HF Transformers client for `ExtractCurriculumSyllabus` + 4 sibling functions |
| `BGE_M3_MODEL_PATH` | Optional override; defaults to `BAAI/bge-m3` HF cache |
| `LANCEDB_GARAGE_KEY_ID` | S3 access for the 24+1 LanceDB companion tables |
| `LANCEDB_GARAGE_SECRET` | S3 secret for the same |
| `LANCEDB_GARAGE_ENDPOINT` | `https://garage.cianfhoghlaim.ie` |
| `NCCA_SCRAPER_TOKEN` | Optional — DLT source for NCCA PDFs (cached via `stedding/ingest_queue/`) |
| `SEC_PAST_PAPER_TOKEN` | Optional — DLT source for SEC past papers |
| `GOV_IE_SCRAPER_TOKEN` | Optional — DLT source for `gov.ie` circulars |
| `FIRECRAWL_API_KEY` | Fallback scraper for the Pydantic v2 + HF Transformers extraction pipeline |
| `LANGFUSE_PUBLIC_KEY` + `LANGFUSE_SECRET_KEY` | BIEP trace routing via `schemas_src.tracing` |
| `LITELLM_MASTER_KEY` | The unified LLM gateway (proxies Pydantic v2 + HF Transformers + Langfuse) |

**Canonical URI form (post-v4):**

```bash
infisical://dev-baile/cianfhoghlaim/MOTHERDUCK_TOKEN
infisical://dev-baile/cianfhoghlaim/Pydantic v2 + HF Transformers_LLM_API_KEY
infisical://dev-baile/cianfhoghlaim/LANCEDB_GARAGE_KEY_ID
# etc.
```

The pre-v4 form (`infisical://dev-baile/cianfhoghlaim/...`)
**does not resolve** post-v4 — Infisical returns a 404 on the
old prefix because the project was renamed during the v4
consolidation (2026-06-28). If a stack's `.infisical.env` still
references the old prefix, run `bun run scripts/init-vault.ts`
after the rename to migrate the URI references.

**British-Isles Education pipeline use case:**

- **6 LC subjects × 2 languages** — Mathematics, Chemistry,
  Geography, Gaeilge, English, Computer Science, each with
  `en`/`ga` Pydantic v2 + HF Transformers extraction runs under the same
  `Pydantic v2 + HF Transformers_LLM_API_KEY`.
- **`gov.ie` circulars** — `GOV_IE_SCRAPER_TOKEN` powers the
  7th v1 CocoIndex App (`government_circulars`); the
  `FIRECRAWL_API_KEY` is the fallback when the gov.ie HTML
  changes break the Pydantic v2 + HF Transformers extraction.
- **Secret rotation cadence** — `MOTHERDUCK_TOKEN` rotates
  every 90 days; `Pydantic v2 + HF Transformers_LLM_API_KEY` rotates every 30 days;
  `LANCEDB_GARAGE_*` rotates on demand (no fixed cadence).
  All three are managed via the Locket sidecar in
  `bonneagar/stacks/<surface>/sidecar.yaml` (note: the
  `infrastructure/stacks/` prefix is the pre-v4 path).

Cross-references:
- Root `AGENTS.md` — the canonical
  `infisical://dev-baile/cianfhoghlaim/...` contract
- [`.agents/skills/dlt/SKILL.md`](../dlt/SKILL.md) — the DLT
  pipelines that consume `NCCA_SCRAPER_TOKEN` and
  `SEC_PAST_PAPER_TOKEN`
- [`.agents/skills/motherduck/SKILL.md`](../motherduck/SKILL.md) —
  the 4 Dives that consume `MOTHERDUCK_TOKEN`
- [`.agents/skills/lancedb/SKILL.md`](../lancedb/SKILL.md) —
  the 24+1 LanceDB tables that consume `LANCEDB_GARAGE_*`
- [`.agents/skills/structured-output/SKILL.md`](../structured-output/SKILL.md) — the 5
  BIEP extraction functions that consume `Pydantic v2 + HF Transformers_LLM_API_KEY`
- [`.agents/skills/change-detection/SKILL.md`](../change-detection/SKILL.md) —
  the sensors that use `GOV_IE_SCRAPER_TOKEN` + `FIRECRAWL_API_KEY`

## Post-archive update: 2026-08-21 (env-var fallback pattern)

ADDED 2026-08-21 by the `2026-08-21-pangolin-infisical-komodo-core-24-7-redeploy-v1`
openspec change. The pattern replaces the parallel local-Infisical-instance
fallback with a single-source-of-truth (OCI Infisical) + a local `.env`
mirror hydrated by the new `secrets_env_refresh` Dagster asset.

### The 4 layers (revised)

```
┌─────────────────────────────────────────────────────────────┐
│  Layer 1: Source of truth (OCI Infisical — single)           │
│  → dev-baile environment at                                  │
│    https://infisical.cianfhoghlaim.ie (or api.infisical...) │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│  Layer 2: Template (committed to git)                        │
│  → .infisical.env (URI refs only)                             │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│  Layer 3: Local mirror (the new pattern — ephemeral)          │
│  → .env (hydrated by `mise run secrets:env` + the new       │
│    Dagster asset `secrets_env_refresh` every 15 min)         │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│  Layer 4: Runtime (gitignored, mode=0700)                     │
│  → Locket sidecar's `--fallback-file=/run/secrets/locket/     │
│    env-fallback.env` env var (mounted from Layer 3)          │
└─────────────────────────────────────────────────────────────┘
```

### Drift window

- **Before** (parallel local Infisical): unbounded — every secret
  added to OCI required manual mirror to local
- **After** (env-var fallback): ≤ 15 min — the `secrets_env_refresh`
  asset re-hydrates `.env` on a 15-min Komodo schedule

### The 3 NEW components

1. **`bons-locket-shim:infisical-0.2.1`** — the working Locket
   (camelCase Infisical v0.161+ API). 96 of 98 sidecars now use this
   image (was: 11 before the Locket migration). Source at
   `bonneagar/locket-shim/cianfhoghlaim-locket-shim.py`. Supports
   `--fallback-file=/run/secrets/locket/env-fallback.env` (reads from
   the env-var mirror when OCI is unreachable).
2. **`orchestration/defs/4_asset_generation/secrets/secrets_env_refresh.py`**
   — the new Dagster asset that re-hydrates `.env` from OCI Infisical
   every 15 min. Runs `infisical export --in-file .infisical.env
   --out-file .env` with atomic write-temp + rename.
3. **`bonneagar/komodo/schedules/secrets-env-refresh-15min.toml`** —
   the 15-min Komodo schedule that triggers the Dagster asset.

### Critical changes to `sidecar.yaml`

Every `sidecar.yaml` MUST declare both:

```yaml
environment:
  INFISICAL_URL: https://infisical.cianfhoghlaim.ie  # the OCI URL (not host.docker.internal)
  LOCKET_FALLBACK_FILE: /run/secrets/locket/env-fallback.env  # the env-var mirror
volumes:
  - ${INFISICAL_FALLBACK_FILE}:/run/secrets/locket/env-fallback.env:ro  # the operator sets this
```

The `INFISICAL_FALLBACK_FILE` shell env var points at the host's
`.env` (e.g. `~/.env` or `/Users/<you>/.env`). The `mise run secrets:env`
mise task hydrates `.env` from OCI Infisical on every `cd`.

### When the OCI Infisical is down

- **Locket sidecar** falls back to `LOCKET_FALLBACK_FILE` (the
  hydrated `.env` from the most recent 15-min window)
- **Logs** print `warn: OCI Infisical unreachable, using fallback file`
- **Once OCI recovers**, the sidecar resumes fetching from OCI within
  10s (Locket's `--mode=watch` poll interval)

### Migration checklist (per the openspec change)

- [ ] Remove the local Infisical containers (`infisical-backend`,
  `infisical-db`, `infisical-redis` on bunchloch) — they're the
  source of drift
- [ ] Add the `LOCKET_FALLBACK_FILE` env var to every `sidecar.yaml`
  (the Phase 6b Locket migration did this for 98 of 98 sidecars)
- [ ] Flip `INFISICAL_URL` from `http://host.docker.internal:8081`
  to `https://infisical.cianfhoghlaim.ie` (the Phase 6b did this for
  the 6 referencing stacks)
- [ ] Replace `image: ghcr.io/bpbradley/locket:infisical` with
  `image: ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.1` (the
  Phase 6 Locket migration did this for 96 of 98 sidecars; the 2
  exceptions are Newt-specific files: `pangolin/newt.sidecar.yaml` +
  `newt/docker-compose.yaml`)
- [ ] Add the Traefik route for `infisical.cianfhoghlaim.ie` on
  `arm1-oci` (the file provider route in
  `/opt/pangolin/config/traefik/dynamic_config.yml` + restart Traefik)
- [ ] Update the Cloudflare DNS for `infisical.cianfhoghlaim.ie` to
  point at the OCI public IP (`140.238.96.148` per the audit)
- [ ] Seed the OCI Infisical with the `pangolin/` + `pocketid/`
  + `tinyauth/` + `komodo/` + `forgejo/` + `garage/` + `middleware/`
  secret paths (or restore the hardcoded fallback template)

The `bons-locket-shim:infisical-0.2.1` is the working image until
upstream `bpbradley/locket v0.18.0` ships stable
(<https://github.com/bpbradley/locket/releases> — currently
`v0.18.0-rc.2` (2026-07-17) and `v0.18.0-rc.1` (2026-07-10) are
the only releases with the camelCase fix; no `v0.18.0` stable yet).
