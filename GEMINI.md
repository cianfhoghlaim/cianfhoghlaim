# Cianfhoghlaim Monorepo — Architectural Invariants & Security Laws (`GEMINI.md`)

> Operational commands, skill triggers, and the 9-server MCP router live in [`AGENTS.md`](AGENTS.md). Keep both files lean (`< 24 KB` per file) for zero-truncation loading.

## 1. Repository & `sruth/*` Isolation Architecture

`cianfhoghlaim` unifies the BIEP v3 education data platform (`dlt_sources/`, `schemas_src/`, `cocoindex_flows/`, `orchestration/`, `meaisinfhoghlaim/`, `agents/`, `notebooks/`), shared Python substrate (`packages/*`), TanStack Start 1.0 + Hono/oRPC + CopilotKit/AG-UI web workspaces (`web/`), self-hosted GitOps infrastructure (`bonneagar/`), and six bounded verticals under `sruth/`:

- `sruth/cianchosaint/` — OSINT, cyber defence, HMGCC/CyberChef, public vs internal clearance surfaces, BIPP v2 accountability.
- `sruth/ciancheiltis/` — 7 Celtic & insular vernaculars (`ga`, `gd`, `cy`, `gv`, `kw`, `br`, `sco`), TG4 Foghlaim, CLARIN, Gaois/Crúbadán NLP.
- `sruth/ciandlithe/` — British Isles Law Intelligence Graph (BLIG v1), civil/housing/disability rights, `leabharlann` law/medical ingestion, RAGAS legal evals.
- `sruth/crypteolas/` — Cryptographic engineering, post-quantum / zero-knowledge primitives, and sovereign security verification.
- `sruth/tuatha/` — Formative Assessment MMO (2.5D PixiJS + 3D Babylon.js + SpacetimeDB/`wgpu` Rust), FIBO assets, description-only `ANAM` media-intel.
- `sruth/gemini_hackathon/` — Public Gradio studios, HuggingFace Spaces, Pedagogy Overlay & Equivalency Graph showcases.

**Hard Isolation & Framework Law**:
1. Code inside `sruth/<flow_A>/` **MUST NOT** import directly from `sruth/<flow_B>/` (shared contracts live in root `schemas_src/`, `packages/*`, or `web/packages/*`).
2. **Zero external DSL schema compilers and zero `pydantic-ai` harnesses** — use **Google ADK (`google-adk>=2.16`) + `google-genai`** for agents, **pure Pydantic v2 (`schemas_src/`) + `google-genai` `response_json_schema` + HF `transformers` / `Transformers.js 4.4`** for `@structured_extractor` extraction, and **Pydantic Logfire** (`logfire_config.py`, Zone-B fail-closed air-gap) for tracing.
3. **Never mutate `/Users/cianmacandeisigh/dev/leabharlann/`** (read-only corpus) and **never commit or egress `./stedding/`** (air-gapped vaults `dlithe_vault/`, `chosaint_vault/`, `identity/`).
4. Never reintroduce retired `opencode.json`, `.opencode/`, `CLAUDE.md`, `openchamber`, `openclaw`, `hermes`, DashScope, or `minimax*`/`deepseek*`/`kimi*`/`glm*` defaults.
5. **Academic & Formal Schematic Grounding Law**: When creating architecture diagrams, data models, or mathematical/cryptographic/statistical/graph pipelines, agents MUST consult the canonical `CT537`/`CT511`/`CT861` schematic & SDLC taxonomy (`docs/ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md`, `docs/assets/schematics/`) and UoG Mathematics/CS abstraction bridges (`schemas_src/academic_foundations/`, `design-system` MCP #9 `list_se_schematics_and_org_models` / `search_academic_foundations`, and Turn-0 `antigravity_context_inject.py` FTS5 recall).

## 2. Canonical 3-Tier Model Routing Chain

All `@structured_extractor` callables and `MODEL_REGISTRY` agents resolve through:
1. **Tier 1 (Google AI Ultra / Gemini API)**: `strong` = **Gemini 4 Carbon** (`gemini-4-carbon-aistudio`), `default`/`multimodal` = **Gemini 4 Neon** (`gemini-4-neon-aistudio`), `fast` = **Gemini 4 Hydrogen** (`gemini-4-hydrogen-aistudio`).
2. **Tier 2 (Enterprise Cloud Fallback)**: **Vertex AI Gemini** (`GOOGLE_CLOUD_PROJECT` + ADC) or Pangolin AI Gateway (`https://ai.cianfhoghlaim.ie/v1`).
3. **Tier 3 (Zero-Egress Air-Gap Primary & Local Fallback)**: **Unsloth Studio Local Gemma 4** (`http://localhost:8888/v1`: `unsloth/gemma-4-26B-A4B-it-GGUF` & `E4B`).

## 3. Mandatory 4-Layer Auth & Multi-Provider Locket (`v0.4.0`) Security Law

### 3A. Set-in-Stone 4-Layer Defense-in-Depth Identity & Edge Posture
Where possible, **every** web app, API, AI gateway, and `bonneagar/stacks/*` service MUST leverage the full security feature set of our 4 non-collapsible auth layers (never use local static passwords when OIDC, passkeys, ForwardAuth, or mTLS apply):
1. **Layer 1 — Customer, Learner & Web3 Auth (`BetterAuth ^1.7.30`, `web/hono-api/src/auth.ts` + `@cianfhoghlaim/auth`)**:
   - Enforce WebAuthn `passkey()` (Apple Touch ID/Face ID/FIDO2), TOTP `twoFactor()`, ERC-4361 `siwe()` (`viem` fail-closed signature check), `organization()` RBAC, `multiSession()`, `apiKey()` scoped tokens, production `rateLimit` brute-force throttling, `requireEmailVerification: true` in prod, HttpOnly `crossSubDomainCookies`, and `genericOAuth` federation to Pocket ID (`auth.cianfhoghlaim.ie`) & Apple Sign-In, publishing JWKS trusted by self-hosted Convex (`convex/auth.config.ts`).
2. **Layer 2 — Zero-Password Operator & Researcher OIDC (`Pocket ID v3.0.0`, `https://auth.cianfhoghlaim.ie`)**:
   - 100% hardware/platform WebAuthn passkeys (`eolas@cianfhoghlaim.ie`; zero passwords). Enforce **User Groups & Per-Client Group Restrictions** (`admin`, `researchers`, `educators`, `ops-quorum`), mandatory **PKCE (`S256`)**, confidential clients (`bonneagar/pangolin/pocketid-clients.yaml`), fresh single-use `client_credentials` secret rotation (`auth-pocketid.ts`), and audit-log/new-device monitoring.
3. **Layer 3 — Per-App Zero-Trust ForwardAuth & Edge Proxy (`Pangolin EE 1.29.1` + `Badger` + `TinyAuth v5.2.0`)**:
   - **Pangolin EE (`1.29.1` SQLite + Gerbil `1.6.1` + Newt `1.23.0`)**: Private WireGuard resources by default; public/semi-public surfaces use Pangolin Resource Access Rules (`Block` admin/metrics paths, `Pass-to-Auth` SSO, tight `Bypass` only for health/webhooks), **Step-CA mTLS** client-cert handshake verification (`X-Forwarded-Tls-Client-Cert-Info`) for high-security APIs, forwarded identity headers (`Remote-User`, `Remote-Email`, `Remote-Name`, `Remote-Role`), and **Pangolin AI Gateway** virtual keys + PII/secret regex & token-budget guardrails (`ai.cianfhoghlaim.ie`).
   - **TinyAuth (`v5.2.0`, `https://tinyauth.cianfhoghlaim.ie`)**: Mandatory Traefik `forwardAuth` guard (`compose.tinyauth-guard.yaml`) for every non-OIDC-native stack UI. Enforce explicit `SERVER_TRUSTEDPROXIES` Docker/WireGuard CIDRs (anti-header-spoofing), per-app `OAUTH_GROUPS` / `OAUTH_WHITELIST`, `IP_ALLOW`/`IP_BYPASS`, `PATH_ALLOW`/`PATH_BLOCK` regexes, `RESPONSE_HEADERS` identity propagation, Locket-injected `RESPONSE_BASICAUTH` upstream translation, and optional TOTP break-glass MFA.
4. **Layer 4 — Zero-Plaintext Multi-Provider Secret Hydration (`Locket v0.4.0` + `Infisical v0.167.32` Primary + Secondary Providers)**:
   - **Primary Canonical Vault**: Self-hosted **Infisical** (`https://infisical.cianfhoghlaim.ie`, `dev-baile` environment).
   - **First-Class Multi-Provider Locket Support**: Both upstream Rust `ghcr.io/bpbradley/locket` (`>= v0.18.0`) and `ghcr.io/cianfhoghlaim/locket-shim:multi-0.4.0` (`bonneagar/locket-shim/cianfhoghlaim-locket-shim.py` + `bonneagar/stacks/locket/app.py`) natively support **all 5 Locket secret providers** via URI scheme routing and `LOCKET_FAILOVER_PROVIDERS` ordered failover:
     1. **Infisical** (`infisical://dev-baile/<folder>/<key>` — primary canonical self-hosted authority)
     2. **OpenBao / HashiCorp Vault** (`openbao://<mount>/<path>#<field>` or `vault://<mount>/<path>#<field>` — self-hosted MPL-2.0 secondary KMS/KV v2/Transit quorum provider at `bonneagar/stacks/openbao/`)
     3. **Bitwarden Secrets Manager** (`bws://<project_or_id>/<key>` — machine-account secret federation)
     4. **1Password Connect** (`op://<vault>/<item>/<field>` via self-hosted `OP_CONNECT_HOST` + `OP_CONNECT_TOKEN`)
     5. **1Password Service Accounts** (`op://<vault>/<item>/<field>` via `OP_SERVICE_ACCOUNT_TOKEN`)
   - **Zero Tracked Runtime Secrets & `0400` RAM `tmpfs`**: Never commit or hand-edit `.env`, `.env.dev`, `.env.local*`, `infisical_secret`, or `rclone.conf`. Declare provider URIs only in `.infisical.env` and `bonneagar/stacks/*/secrets.env`. Never dump crown-jewel values (`/pangolin`, `/infisical`, `/pocket-id`, `/komodo`, `/openbao`, `/ciandlithe`) into chat transcripts; use `mise run secrets:{check,mint,audit-refs}` and `0400` RAM `tmpfs` (`/run/secrets/locket`, `LOCKET_ALLOW_OFFLINE=false` in production).

## 4. Forgejo-First GitOps, 3-2-1 Backups, Pangolin 4-Gate Deploy & Pulumi State

- **Centralised Forgejo + GitHub Push-Mirrors**: `https://git.cianfhoghlaim.ie` (`arm1-oci`) is the writable central forge for `cianfhoghlaim`, `carl_cashman_selfhosted`, and `hmgcc` (with `sync_on_commit=true` push-mirrors to GitHub and shared `/srv/git/*.git` bare caches for multi-user/Paseo Git worktrees); `leabharlann` is a read-only pull mirror.
- **Lean Encrypted 3-2-1 Google Drive Backups**: `cianfhoghlaim-oci-backup.timer` (`03:15 UTC` on `arm1-oci`) dumps the 4 Postgres clusters, Garage S3, `forgejo-gitea.db.gz`, and standalone `git-bundles/*.bundle` (1-day local ring) and streams `XSalsa20+Poly1305` ciphertext via ephemeral `/dev/shm` `rclone.conf` to `oci-backup-crypt:` (`rclone cryptcheck`).
- **`arm1-oci` Security & 4-Gate Pangolin EE (`1.29.1` SQLite / Newt `1.23.0`) Invariant**:
  - Host firewall (`ufw` + `DOCKER-USER` WAN shield) exposes **only** `22/tcp`, `80/tcp`, `443/tcp`, `21820/udp`, `51820/udp`; all service ports bind `127.0.0.1` and traverse `newt_default`.
  - Every `arm1-oci` deploy MUST pass all 4 gates: **(1)** `bun run preflight:arm-oci` + `mise run devops:validate-stacks`, **(2)** attach to `newt_default` (`compose.oci.yaml`) with `running`/`healthy` and `RestartCount == 0`, **(3)** reconcile `bonneagar/pangolin/apply-blueprint.sh` locally (flat `${PANGOLIN_OCI_SITE_NICE_ID:-...}` / `${PANGOLIN_SITE_NICE_ID:-...}` defaults; never switch Pangolin from `ee-<ver>` SQLite to `ee-postgresql-<ver>`), and **(4)** verify `https://<domain>` returns neither `404` nor `502`.
- **Self-Hosted Pulumi State**: Never use Pulumi Cloud (`PULUMI_ACCESS_TOKEN`). Use Tier-1 local `file://` → Tier-2 Garage S3 `s3://pulumi-state` → Tier-3 encrypted GDrive DR → Tier-4 PlanetScale `pulumi_state_catalog` (`PULUMI_CONFIG_PASSPHRASE` via Infisical).
- **Governance Gates**: Validate OpenSpec changes with `openspec validate <id> --strict`; run `mise run core:verify` (`core:index:health`, `data:verify`, `web:verify:bombadil`, `devops:verify:local`) before completion.
