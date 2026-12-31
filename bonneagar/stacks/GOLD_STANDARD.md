# Bonneagar Stacks — Deployment Gold Standard (Dec 2026)

Every stack under `bonneagar/stacks/<stack_name>/` follows the **6-file GOLD_STANDARD contract** (plus a companion `README.md` verified by `scripts/stack-doctor.sh`):

1. `compose.yaml` — Base application services
2. `sidecar.yaml` — Multi-provider Locket (`v0.4.0`) secret-injection sidecar + service overrides
3. `secrets.env` — Provider URI template (`infisical://dev-baile/<stack>/<key>` primary, plus `openbao://`, `vault://`, `bws://`, `op://`)
4. `pangolin.yaml` — Pangolin routing, security rules & 4-layer auth labels (private by default)
5. `blueprint.yaml` — Declarative Pangolin private/public resource blueprint
6. `.env.example` — Non-secret local dev defaults (never commit `.env` or `.env.local`)

---

## 0. Mandatory 4-Layer Auth & Security Feature Placement

Every stack in `bonneagar/stacks/<stack_name>/` MUST explicitly adopt the strongest applicable auth tier (never rely on local static passwords when OIDC, ForwardAuth, or mTLS is available):

| Tier | Surface Class | Required Security Mechanism |
|:--|:--|:--|
| **Tier A (`pocketid-oidc`)** | Apps with native OIDC (Pangolin, Komodo, Infisical, Forgejo, Convex, Jupyter, Langfuse, Paperless, OpenBao) | Register confidential client in `bonneagar/pangolin/pocketid-clients.yaml` with `pkce_enabled: true` (`S256`), group restriction (`allowed_groups`), and local password auth disabled. |
| **Tier B (`tinyauth-forwardauth`)** | Web UIs without native OIDC (Dozzle, Otterscan, Beszel, ChangeDetection, Stirling-PDF, IT-Tools) | Attach `bonneagar/stacks/_shared/compose.tinyauth-guard.yaml` (`tinyauth-browser` ForwardAuth → Pocket ID passkeys) + per-app `tinyauth.apps.<stack>.oauth.groups`, IP/path ACLs, and `Remote-User`/`Remote-Email`/`Remote-Groups` header or Locket-backed `response.basicauth` injection. |
| **Tier C (`betterauth-app`)** | Customer, student, educator & Web3 product surfaces (`cianfhoghlaim-nua`, `hono-api`, `tuatha`) | `BetterAuth ^1.7.30` (`passkey`, `twoFactor`, `siwe`, `organization`, `apiKey`, `rateLimit`, Pocket ID + Apple federation, Convex dual-OIDC JWKS). |
| **Tier D (`mtls-internal`)** | Daemon-to-daemon & control-plane RPC (`127.0.0.1` Lakehouse, Trivy, Step-CA, Sovereign EVM RPC, Periphery) | Bind `127.0.0.1` only (`ufw` + `DOCKER-USER` WAN shield), traverse `newt_default` WireGuard or Pangolin Step-CA mTLS (`X-Forwarded-Tls-Client-Cert-Info`). |

---

## 1. `compose.yaml`

Base compose file containing the application services.

**Rules:**
- MUST NOT contain Locket service definitions or Infisical references natively
- MUST NOT contain host-parsed `env_file: /run/secrets/locket/secrets.env` (Docker Compose evaluates `env_file:` on the host *before* containers start, failing with `stat /run/secrets/locket/secrets.env: no such file or directory`). Runtime secrets live inside the shared `stack-secrets` tmpfs mounted at `/run/secrets/locket:ro`.
- MUST NOT require an untracked `.env.dev` or `.env` file (`env_file` entries, if any, MUST set `required: false`)
- Use `${VAR:-default}` for non-secret env vars with sensible defaults
- Use `depends_on: locket: condition: service_healthy` only in `sidecar.yaml`, NOT here
- Never use `:latest` image tags in production stacks; pin semantic tags or `@sha256:` digests

**Local dev workflow:**
```bash
cp .env.example .env.local
# Edit .env.local with dev values
docker compose --env-file .env.local up -d
```

**Production workflow (via Komodo or CLI):**
```bash
docker compose -f compose.yaml -f sidecar.yaml up -d
```

---

## 2. `sidecar.yaml`

The Locket sidecar definition and consumer service overrides. Uses the canonical Infisical shim image (`${LOCKET_IMAGE:-ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.2}`), single-dollar `${INFISICAL_*}` Compose interpolation, read-only zero-churn healthcheck, and `mode=755` tmpfs permissions so non-`65532` containers can read `/run/secrets/locket/secrets.env`.

```yaml
# =============================================================================
# <stack_name> — Locket Infisical-injection sidecar (v0.2.2 / v0.18.0-rc.1)
# =============================================================================
services:
  locket:
    image: ${LOCKET_IMAGE:-ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.2}
    container_name: ${COMPOSE_PROJECT_NAME:-<stack_name>}-locket
    restart: unless-stopped
    user: "65532:65532"
    security_opt:
      - no-new-privileges:true
    cap_drop:
      - ALL
    read_only: true
    secrets:
      - infisical_secret
    environment:
      LOCKET_FALLBACK_FILE: /run/secrets/locket/env-fallback.env
      INFISICAL_URL: ${INFISICAL_URL:-http://host.docker.internal:8081}
      INFISICAL_CLIENT_ID: ${INFISICAL_CLIENT_ID:-}
      INFISICAL_DEFAULT_PROJECT_ID: ${INFISICAL_PROJECT_ID:-00000000-0000-0000-0000-000000000000}
      INFISICAL_DEFAULT_ENVIRONMENT: ${INFISICAL_ENV:-dev}
      INFISICAL_DEFAULT_PATH: /<stack_name>
      LOCKET_MODE: ${LOCKET_MODE:-watch}
      LOCKET_ALLOW_OFFLINE: ${LOCKET_ALLOW_OFFLINE:-true}
    command:
      - "--mode=${LOCKET_MODE:-watch}"
    volumes:
      - ./secrets.env:/templates/secrets.env:ro
      - ${INFISICAL_FALLBACK_FILE:-/dev/null}:/run/secrets/locket/env-fallback.env:ro
      - stack-secrets:/run/secrets/locket
    extra_hosts:
      - "host.docker.internal:host-gateway"
    healthcheck:
      test: ["CMD-SHELL", "test -s /run/secrets/locket/secrets.env"]
      interval: 10s
      timeout: 5s
      retries: 5
      start_period: 5s
    networks:
      - stack

  # Override each service that consumes secrets (never use main-service placeholder
  # and never use host-parsed `env_file: /run/secrets/locket/secrets.env`)
  <app_service>:
    depends_on:
      locket:
        condition: service_healthy
    volumes:
      - stack-secrets:/run/secrets/locket:ro

secrets:
  infisical_secret:
    file: ${INFISICAL_SECRET_FILE:-${LOCKET_SECRET_FILE:-~/.locket/infisical_secret}}

volumes:
  stack-secrets:
    driver: local
    driver_opts:
      type: tmpfs
      device: tmpfs
      o: rw,noexec,nosuid,size=1m,uid=65532,gid=65532,mode=755
```

**Critical rules:**
- **Single-dollar `${INFISICAL_*}` only**: Never write `$${INFISICAL_*}` double-dollar escapes; Docker Compose passes literal `${...}` strings into the container when escaped.
- **No host-parsed `env_file: /run/secrets/locket/secrets.env`**: Mount `stack-secrets:/run/secrets/locket:ro` (or `/run/secrets/locket:rw,noexec,nosuid,size=1m,mode=755` for inline tmpfs) and source `/run/secrets/locket/secrets.env` inside the container entrypoint if the app does not read it directly.
- **No hardcoded `/Users/<user>` or personal UUIDs**: Always use `${LOCKET_SECRET_FILE:-~/.locket/infisical_secret}` and `${INFISICAL_PROJECT_ID:-00000000-0000-0000-0000-000000000000}`.
- **Read-only healthcheck**: Never run `--mode one-shot` in a healthcheck (atomic temp-file writes every 10s leak dentry/inode slab). Always probe with `test -s /run/secrets/locket/secrets.env`.

---

## 3. `secrets.env` (Multi-Provider Locket `v0.4.0` URI Contract)

Locket template file using URI references. Do NOT mix bare `provider://...` and Jinja `{{ provider://... }}` forms in the same file (`scripts/stack-doctor.sh --check-grammar` flags mixed grammar).

**Infisical (`dev-baile`) is our primary canonical vault**, while Locket (`ghcr.io/cianfhoghlaim/locket-shim:multi-0.4.0` and upstream Rust `ghcr.io/bpbradley/locket >= v0.18.0`) natively supports **all 5 Locket providers** via per-URI scheme routing and `LOCKET_FAILOVER_PROVIDERS` (e.g. `infisical,openbao`):

| Provider | Bare URI Scheme (`secrets.env`) | Jinja Form (upstream `bpbradley/locket` configs) | Auth Secret Mount (`/run/secrets/...`) |
|:--|:--|:--|:--|
| **1. Infisical (Primary)** | `infisical://dev-baile/<stack>/<key>` | `{{ infisical://dev-baile/<stack>/<key> }}` | `infisical_secret` (+ `INFISICAL_CLIENT_ID`) |
| **2. OpenBao / Vault (Sovereign KMS/DR)** | `openbao://secret/<stack>#<key>` or `vault://secret/<stack>#<key>` | `{{ openbao://secret/<stack>#<key> }}` | `openbao_token` or `openbao_secret_id` (+ `OPENBAO_ADDR`, `OPENBAO_ROLE_ID`) |
| **3. Bitwarden Secrets Manager** | `bws://<project_or_uuid>/<key>` | `{{ bws://<project_or_uuid>/<key> }}` | `bws_access_token` (`BWS_ACCESS_TOKEN_FILE`) |
| **4. 1Password Connect** | `op://<vault>/<item>/<field>` | `{{ op://<vault>/<item>/<field> }}` | `op_connect_token` (+ `OP_CONNECT_HOST`) |
| **5. 1Password Service Accounts** | `op://<vault>/<item>/<field>` | `{{ op://<vault>/<item>/<field> }}` | `op_service_account_token` (`OP_SERVICE_ACCOUNT_TOKEN_FILE`) |

Preferred canonical bare form:

```env
# =============================================================================
# <STACK_NAME> - Locket Secrets Template
# =============================================================================
# Primary resolution via Infisical (`dev-baile`), with optional scheme-routed
# or `LOCKET_FAILOVER_PROVIDERS=infisical,openbao` resolution.

DATABASE_URL=infisical://dev-baile/<stack_name>/database_url
POSTGRES_PASSWORD=infisical://dev-baile/<stack_name>/postgres_password
API_KEY=infisical://dev-baile/<stack_name>/api_key
# Optional sovereign KMS / partner vault examples:
# TRANSIT_SIGNING_KEY=openbao://secret/<stack_name>#transit_signing_key
# PARTNER_WEBHOOK_SECRET=bws://partner-project/webhook_secret
# EXTERNAL_OP_KEY=op://SharedInfra/<stack_name>/api_key
```

---

## 4. `pangolin.yaml`

Pangolin labels for service discovery. **Private resources are the default** — zero-trust access via Pangolin client (WireGuard tunnel).

```yaml
services:
  <app_service>:
    labels:
      - "pangolin.private-resources.<stack_name>.name=<Stack Name>"
      - "pangolin.private-resources.<stack_name>.mode=http"
      - "pangolin.private-resources.<stack_name>.full-domain=<stack>.cianfhoghlaim.ie"
      - "pangolin.private-resources.<stack_name>.destination-port=<Internal Port>"
      - "pangolin.private-resources.<stack_name>.protocol=http"
      - "pangolin.private-resources.<stack_name>.roles[0]=Member"
```

Only mark services `public-resources` when internet exposure is strictly required (e.g. `git.cianfhoghlaim.ie`, `auth.cianfhoghlaim.ie`, `pangolin.cianfhoghlaim.ie`).

---

## 5. `blueprint.yaml`

Declarative Pangolin routing blueprint. Parameterize personal site `niceId` and email addresses using `${PANGOLIN_SITE_NICE_ID:-your-site-nice-id}` and `${ADMIN_EMAIL:-admin@example.com}`.

```yaml
private-resources:
  <stack_name>:
    name: "<Stack Name>"
    mode: http
    scheme: http
    ssl: true
    destination: host.docker.internal
    destination-port: <Internal Port>
    full-domain: "<stack>.cianfhoghlaim.ie"
    enabled: true
    users:
      - "${ADMIN_EMAIL:-admin@example.com}"
    roles: []
    machines: []
    sites:
      - ${PANGOLIN_SITE_NICE_ID:-your-site-nice-id}
```

---

## 6. `.env.example`

Non-secret local development defaults so `docker compose -f compose.yaml --env-file .env.example config --quiet` succeeds cleanly on a fresh clone.

- Never commit `.env`, `.env.local`, `.env.dev`, or `infisical_secret` tokens
- Use `${STEDDING_DIR:-../../../stedding}` / `${CIANFHOGHLAIM_ROOT:-../../..}` rather than hardcoded `/Users/...` home paths

---

## Verification Gates

Run before committing any stack change:

```bash
bash scripts/stack-doctor.sh --check-grammar
uv run python scripts/lint_locket_version.py
python3 bonneagar/scripts/remediate-sidecars.py --check
```
