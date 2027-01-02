# Security, Secrets & Edge Handbook

> **Navigation:** [Docs Index (`docs/README.md`)](README.md) · [Root README (`../README.md`)](../README.md)
>
> Canonical guide for Pangolin EE `1.28.3` + Newt `1.22.2` + Pocket ID OIDC edge routing, the 9-phase Pangolin/Komodo convergence bootstrap, the Infisical + Locket (`locket-shim:infisical-0.2.2` `tmpfs`) + `mise` secrets contract, post-IaC namespace secrets migration, Mailcow `imapsync` credentials setup, and the zero-`502` / site-`404` 4-gate troubleshooting runbook.
>
> **Zero-Secret Invariant:** No real API keys, client secrets, project tokens, or App Passwords may ever appear in Git or documentation. All live values live exclusively in Infisical (`dev-baile`).

## Table of Contents

- [§1 — Multi-Layer Edge, Identity & Secrets Architecture](#1--multi-layer-edge-identity--secrets-architecture)
  - [1.1 Convergence Topology (`arm1-oci` + `bunchloch`)](#11-convergence-topology-arm1-oci--bunchloch)
  - [1.2 Source-of-Truth Matrix](#12-source-of-truth-matrix)
- [§2 — Pangolin EE `1.28.3` + Pocket ID OIDC + Traefik ACME](#2--pangolin-ee-1283--pocket-id-oidc--traefik-acme)
  - [2.1 Pocket ID OIDC Client Contract & Scripts](#21-pocket-id-oidc-client-contract--scripts)
  - [2.2 Auto Provision Users Pattern](#22-auto-provision-users-pattern)
  - [2.3 Traefik Let's Encrypt HTTP-01 & Wildcard DNS-01 Renewal](#23-traefik-lets-encrypt-http-01--wildcard-dns-01-renewal)
  - [2.4 Known OIDC & Reverse-Proxy Traps](#24-known-oidc--reverse-proxy-traps)
- [§3 — 9-Phase Pangolin + Newt `1.22.2` + Komodo Bootstrap & Operations](#3--9-phase-pangolin--newt-1222--komodo-bootstrap--operations)
  - [3.1 Canonical Live `mise` Operations](#31-canonical-live-mise-operations)
  - [3.2 Pre-Flight & 9-Phase Convergence Runbook](#32-pre-flight--9-phase-convergence-runbook)
  - [3.3 Newt Gotchas, Idempotency & Disaster Recovery](#33-newt-gotchas-idempotency--disaster-recovery)
- [§4 — Infisical (`v0.167.8`) + Locket (`locket-shim:infisical-0.2.2`) + `mise` Secrets Contract](#4--infisical-v01678--locket-locket-shiminfisical-022--mise-secrets-contract)
  - [4.1 Three-Way Contract & `locket-shim:infisical-0.2.2` `tmpfs` Invariant](#41-three-way-contract--locket-shiminfisical-022-tmpfs-invariant)
  - [4.2 Infisical URI Templates](#42-infisical-uri-templates)
  - [4.3 Self-Hosted Infisical Deploy, Verify & Rollback Runbook](#43-self-hosted-infisical-deploy-verify--rollback-runbook)
- [§5 — Post-IaC Namespace Rename Secrets Sync (`oideachais` → `cianfhoghlaim`)](#5--post-iac-namespace-rename-secrets-sync-oideachais--cianfhoghlaim)
- [§6 — Email Inbox Pipeline Per-Account Credentials Setup (`imapsync`)](#6--email-inbox-pipeline-per-account-credentials-setup-imapsync)
- [§7 — Zero-`502` / Site-`404` & Soft-`404` 4-Gate Troubleshooting Runbook](#7--zero-502--site-404--soft-404-4-gate-troubleshooting-runbook)
  - [7.1 The 4-Gate `arm1-oci` Zero-`502`/`404` Deploy Invariant](#71-the-4-gate-arm1-oci-zero-502404-deploy-invariant)
  - [7.2 Automated Read-Only `verify:sites:404` Probing](#72-automated-read-only-verifysites404-probing)
  - [7.3 Chrome DevTools MCP 4-Step Triage Sequence](#73-chrome-devtools-mcp-4-step-triage-sequence)
  - [7.4 Pangolin Integration API & Cloudflare `splitHorizonDns` Alignment](#74-pangolin-integration-api--cloudflare-splithorizondns-alignment)
  - [7.5 Common `404` / `502` / `403` Root Causes](#75-common-404--502--403-root-causes)
- [§8 — Cross-References](#8--cross-references)

---

## §1 — Multi-Layer Edge, Identity & Secrets Architecture

Cianfhoghlaim separates public anonymous edge traffic, private operator/internal control planes, and air-gapped vault compute across four defensive layers:

1. **Public Read-Only Edge (Cloudflare WAF + Tunnel):** Zero open inbound HTTP/HTTPS ports on the public read-only stack (`PUBLIC_READONLY_MODE=true`); `/api/hitl/*` and vault endpoints fail closed with HTTP `403` (see [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](INFRASTRUCTURE-AND-DEPLOYMENT.md) §6).
2. **Identity-Aware Reverse Proxy & WireGuard Mesh (Pangolin EE `1.28.3` + Gerbil + Newt `1.22.2`):** Fronts all private and operator `*.cianfhoghlaim.ie` services on `arm1-oci` and tunnels securely over WireGuard (`10.0.1.x/24`) to `bunchloch` without exposing workstation ports.
3. **Layered Authentication (BetterAuth → Pocket ID → TinyAuth):**
   - **BetterAuth:** Customer- and learner-facing web authentication (OAuth, passkeys, magic links).
   - **Pocket ID:** Self-hosted OIDC provider backing SSO across Pangolin, Komodo, Infisical, LiteLLM, and internal dashboards.
   - **TinyAuth + CrowdSec + Middleware Manager:** Proxy-level access enforcement and L7 intrusion prevention behind Traefik.
4. **Zero-Plaintext Secrets Plane (Infisical `v0.167.8` + Locket `locket-shim:infisical-0.2.2` + `mise`):** Every secret originates in Infisical (`dev-baile`) and mounts at runtime into in-memory `tmpfs` (`/run/secrets/locket/secrets.env`) or gitignored `0600` `.env`.

### 1.1 Convergence Topology (`arm1-oci` + `bunchloch`)

```text
                                    ┌──────────────────────────┐
                                    │      Oracle Cloud        │
                                    │      arm1-oci (edge)     │
                                    │                          │
                  Public Internet   │  ┌────────────────────┐  │
                                    │  │ Pangolin EE 1.28.3 │  │  Pangolin + Gerbil
                                    │  │ :3001 (API)        │  │  + Traefik + Pocket ID
                                    │  │ :80/:443 (L7)      │  │  + TinyAuth + CrowdSec
                                    │  └────────┬───────────┘  │  + Komodo Periphery (:8120)
                                    │           │              │  + Infisical (v0.167.8)
                                    │  ┌────────▼───────────┐  │
                                    │  │ Gerbil (exit-node) │  │
                                    │  │ :51820/udp (WG)    │  │
                                    │  │ :3004 (hole punch) │  │
                                    │  └────────┬───────────┘  │
                                    └───────────┼──────────────┘
                                                │
                                                │  WireGuard tunnel (Newt 1.22.2)
                                                │  (10.0.1.x/24)
                                                │
                                    ┌───────────▼──────────────┐
                                    │    MacBook (bunchloch)   │
                                    │                          │
                                    │  ┌────────────────────┐  │
                                    │  │ Newt 1.22.2        │  │  Pangolin Site client
                                    │  │ wg0 -> 10.0.1.2/24 │  │  + Locket sidecar
                                    │  └────────────────────┘  │
                                    │  ┌────────────────────┐  │
                                    │  │ Komodo Core v2.4.0 │  │  GitOps Orchestration
                                    │  │ :9120 + Periphery  │  │  + FerretDB v2 + Locket
                                    │  └────────────────────┘  │
                                    │  ┌────────────────────┐  │
                                    │  │ Workload Stacks    │  │  LiteLLM / Dagster / OCR
                                    │  │ + Local Gemma 4    │  │  + Air-gapped stedding/
                                    │  └────────────────────┘  │
                                    └──────────────────────────┘
```

- **Pangolin Integrations API:** Bearer-authenticated REST surface (`/api/v1/...`, Swagger at `https://pangolin.cianfhoghlaim.ie/v1/docs`).
- **Komodo TypeScript SDK:** `komodo_client` (`read` / `write` / `execute` across stacks, servers, and procedures).

### 1.2 Source-of-Truth Matrix

| Concern | Source of Truth | Edit / Reconcile Mechanism |
|:--|:--|:--|
| OCI & Hetzner compute/network | Pulumi ([`../bonneagar/iac/pulumi/`](../bonneagar/iac/pulumi/)) | Self-hosted `mise run pulumi:preview` / `pulumi up` |
| Cloudflare DNS, WAF & Tunnels | Pulumi ([`../bonneagar/iac/pulumi/cloudflare/`](../bonneagar/iac/pulumi/cloudflare/)) | `mise run devops:cloudflare:audit` / `plan` |
| Secrets & machine identities | Infisical (`dev-baile`) + `.infisical.env` | Infisical UI or `bun run scripts/init-vault.ts` (`mise run secrets:init`) |
| Stack Compose & Locket sidecars | Git ([`../bonneagar/stacks/`](../bonneagar/stacks/)) | Git push → Komodo Core `v2.4.0` syncs |
| Pangolin sites & resources | `blueprint.yaml` / `pangolin.yaml` + Pangolin DB | `bash bonneagar/pangolin/apply-blueprint.sh` / `mise run devops:pangolin:reconcile-private` |

---

## §2 — Pangolin EE `1.28.3` + Pocket ID OIDC + Traefik ACME

Canonical reference for integrating Fossorial Pangolin EE (`1.28.3`) with Pocket ID OIDC, derived from Pangolin & Pocket ID upstream docs and `fosrl/pangolin#1437` / `fosrl/pangolin#1838`. See also [`../bonneagar/PANGOLIN-SETUP.md`](../bonneagar/PANGOLIN-SETUP.md).

### 2.1 Pocket ID OIDC Client Contract & Scripts

Every OIDC client provisioned in Pocket ID via [`../scripts/onboard-pocketid.sh`](../scripts/onboard-pocketid.sh), [`../scripts/wire-pocketid-pangolin-komodo.sh`](../scripts/wire-pocketid-pangolin-komodo.sh), or [`../scripts/wire-pocketid-resource-idp.sh`](../scripts/wire-pocketid-resource-idp.sh) MUST use these exact parameters:

| Setting | Canonical Value | Rationale |
|:--|:--|:--|
| **Client ID** | `<service>-cianfhoghlaim` (e.g. `litellm-cianfhoghlaim`) | Stable, machine-parseable naming |
| **Client Type** | `Confidential` | Service-to-service; PKCE S256 required |
| **`require_pkce`** | `true` | Blocks authorization-code interception (`fosrl/pangolin#1838`) |
| **`pkce_challenge_method`** | `S256` | Mandatory SHA-256 challenge for confidential clients |
| **`redirect_uri`** | `https://<service>.cianfhoghlaim.ie/api/auth/callback` | Exact per-service callback route |
| **`scopes`** | `openid profile email groups` | Minimal scope set for SSO + group-based RBAC |
| **Token Endpoint Auth** | `client_secret_basic` | Standard HTTP Basic auth for confidential clients |
| **Grant Types** | `authorization_code`, `refresh_token` | Never `implicit` or `password` |

On the **Pangolin Identity Provider** side:
- Provider type: `OAuth2/OIDC`
- **Auto Provision Users:** `enabled`
- Match against the default Pangolin organization.

### 2.2 Auto Provision Users Pattern

When a user authenticates through Pocket ID for the first time:
1. Pocket ID issues the OIDC `id_token` + `access_token`.
2. Pangolin validates the token exchange with PKCE `S256`.
3. **Auto Provision Users** automatically creates the remote user inside the default Pangolin organization with zero manual approval bottleneck.
4. Pangolin grants the default role (`Member` for standard services, `Admin` for control-plane UIs) on the bound resource.

Pre-creating users manually in Pangolin or gating SSO on manual approval breaks credential rotation and does not scale (`fosrl/pangolin#1437`).

### 2.3 Traefik Let's Encrypt HTTP-01 & Wildcard DNS-01 Renewal

In [`../bonneagar/pangolin/config/traefik/traefik_config.yml`](../bonneagar/pangolin/config/traefik/traefik_config.yml), `*.cianfhoghlaim.ie` hostnames default to the Let's Encrypt **HTTP-01** resolver (`letsencrypt`, NOT `letsencrypt-dns`):

```yaml
# bonneagar/pangolin/config/traefik/traefik_config.yml
tls:
  certificates:
    - certFile: /letsencrypt/cert.pem
      keyFile: /letsencrypt/key.pem
      stores:
        - default
  stores:
    default:
      defaultCertificate:
        certFile: /letsencrypt/cert.pem
        keyFile: /letsencrypt/key.pem
      defaultGeneratedCert:
        resolver: letsencrypt  # HTTP-01 challenge (DNS-01 requires CLOUDFLARE_DNS_API_TOKEN)
```

If an explicit wildcard certificate (`cianfhoghlaim.ie` + `*.cianfhoghlaim.ie`) needs re-issuance via Cloudflare DNS-01 (`goacme/lego`):

```bash
docker run --rm \
  -v /opt/pangolin/config/letsencrypt/lego:/root/.lego \
  -e CLOUDFLARE_DNS_API_TOKEN="$CLOUDFLARE_DNS_API_TOKEN" \
  goacme/lego:latest \
  --email ops@cianfhoghlaim.ie \
  --dns cloudflare \
  --accept-tos \
  --key-type ec256 \
  run \
  -d 'cianfhoghlaim.ie' \
  -d '*.cianfhoghlaim.ie'
```

### 2.4 Known OIDC & Reverse-Proxy Traps

| Trap | Canonical Fix |
|:--|:--|
| OIDC client configured without PKCE (`fosrl/pangolin#1838`) | Enforce `require_pkce: true` + `pkce_challenge_method: S256` |
| Manual user approval blocks SSO login (`fosrl/pangolin#1437`) | Enable **Auto Provision Users** on the Pangolin OIDC IdP |
| `certResolver: letsencrypt-dns` without DNS-01 token | Use `letsencrypt` (HTTP-01) unless `CLOUDFLARE_DNS_API_TOKEN` is injected via Locket |
| Bare `bpbradley/locket:infisical` (`< v0.18.0`) | Fails with `422` against Infisical `v0.161+`; use `ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.2` (§4.1) |
| `redirect_uri` mismatch | Match `https://<service>.cianfhoghlaim.ie/api/auth/callback` character-for-character |

---

## §3 — 9-Phase Pangolin + Newt `1.22.2` + Komodo Bootstrap & Operations

### 3.1 Canonical Live `mise` Operations

```bash
mise run devops:pangolin:reconcile-private
mise run devops:pangolin:verify-upstreams
mise run devops:pangolin:observability
mise run devops:newt:up
mise run devops:komodo:sync
mise run devops:komodo:sync:diff
```

### 3.2 Pre-Flight & 9-Phase Convergence Runbook

#### Pre-Flight Version & Token Gate

```bash
# 1. Verify SSH connectivity to arm1-oci
ssh -o ConnectTimeout=5 -o BatchMode=yes arm1-oci 'true'

# 2. Check Pangolin EE (1.28.3) and Newt (1.22.2) image/binary versions
ssh arm1-oci 'docker inspect --format="{{.Config.Image}}" pangolin'
docker exec newt-bunchloch newt --version 2>/dev/null || true

# 3. Verify PANGOLIN_API_KEY against Integrations API
[ -n "$PANGOLIN_API_KEY" ] && node -e "
  fetch('https://pangolin.cianfhoghlaim.ie/api/v1/org', {
    headers: { Authorization: 'Bearer ' + process.env.PANGOLIN_API_KEY }
  }).then(r => process.exit(r.status === 200 ? 0 : 1))
"
```

#### Ordered 9-Phase Bring-Up Sequence

Execute phases 1–9 in strict dependency order on a clean-slate environment:

| # | Phase | Target Host | Tooling / Canonical Path |
|:-:|:--|:--|:--|
| **1** | **Pulumi OCI + Cloudflare** | `bunchloch` | [`../bonneagar/iac/pulumi/oci/`](../bonneagar/iac/pulumi/oci/) & [`cloudflare/`](../bonneagar/iac/pulumi/cloudflare/) (`Zone:DNS:Edit`, `Zone:Zone:Read`, `Account:Account Settings:Read`) |
| **2** | **Infisical Vault Sync** | `bunchloch` | Export `INFISICAL_CLIENT_ID`, `INFISICAL_CLIENT_SECRET`, `INFISICAL_PROJECT_ID`, `INFISICAL_URL=https://infisical.cianfhoghlaim.ie` → `bun run scripts/init-vault.ts` |
| **3** | **Pangolin Edge Core** | `arm1-oci` | Sync [`../bonneagar/stacks/pangolin/`](../bonneagar/stacks/pangolin/) (Pangolin EE `1.28.3` + Gerbil + Traefik + Pocket ID + TinyAuth + Middleware Manager + CrowdSec) → `docker compose -f compose.yaml -f sidecar.yaml up -d` |
| **4** | **Komodo Core `v2.4.0`** | `bunchloch` / `arm1-oci` | Sync [`../bonneagar/stacks/komodo/`](../bonneagar/stacks/komodo/) (Core `:9120` + FerretDB v2 + Postgres + Locket) → `docker compose -f compose.yaml -f sidecar.yaml up -d` |
| **5** | **Komodo Periphery (`bunchloch`)** | `bunchloch` | `docker compose -f compose.yaml -f sidecar.yaml -f periphery.yaml up -d` → Register server `bunchloch` (outbound passkey auth) |
| **6** | **Komodo Periphery (`arm1-oci`)** | `arm1-oci` | `docker compose -f periphery.yaml -f sidecar.yaml up -d` → Register server `arm1-oci` |
| **7** | **Pangolin Newt (`1.22.2`)** | `bunchloch` & `arm1-oci` | Mint site credentials in Pangolin UI → store at `infisical://dev-baile/pangolin/newt-<site>/{id,secret}` → launch [`../bonneagar/stacks/newt/`](../bonneagar/stacks/newt/) & verify `docker exec newt ip link show` (`UP`) and `ping -c 1 10.0.1.2` |
| **8** | **Komodo Stacks via SDK** | `bunchloch` | `komodo_client` `UpsertServer` / `UpsertStack` / `DeployStack` (`mise run devops:komodo:sync`) |
| **9** | **Pangolin Private Resources** | `bunchloch` | Reconcile blueprints via `bash bonneagar/pangolin/apply-blueprint.sh` or `POST /api/v1/org/{orgId}/site/{siteId}/resource` (`mise run devops:pangolin:reconcile-private`) |

#### Programmatic Pangolin Resource Registration Pattern (Phase 9 Reference)

```typescript
const PANGOLIN_URL = "https://pangolin.cianfhoghlaim.ie";
const API_KEY = process.env.PANGOLIN_API_KEY!;

async function upsertResource(opts: {
  orgId: string;
  siteId: string;
  name: string;
  subdomain: string;
  domainId: string;
}) {
  const url = `${PANGOLIN_URL}/api/v1/org/${opts.orgId}/site/${opts.siteId}/resource`;
  const res = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${API_KEY}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      name: opts.name,
      subdomain: opts.subdomain,
      domain_id: opts.domainId,
      protocol: "http",
      http: true,
    }),
  });
  // POST /resource is not idempotent (returns 409 on duplicate); fall back to PATCH
  if (res.status === 409) {
    return { status: "exists_patch_if_needed" };
  }
  if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`);
  return await res.json();
}
```

### 3.3 Newt Gotchas, Idempotency & Disaster Recovery

- **OrbStack / Linux TUN & Capabilities:** `newt` requires `/dev/net/tun` plus `NET_ADMIN`, `NET_RAW`, and `SYS_MODULE` capabilities to bring up the WireGuard interface (`docker exec newt ls -la /dev/net/tun`; add `--privileged` if the container runtime strips TUN access).
- **Version Pinning:** Never leave `fosrl/newt:latest` unpinned; keep Newt (`1.22.2`) aligned with Pangolin EE (`1.28.3`).
- **Site-Local DNS Resolution:** A resource's `siteId` determines which `newt` resolves `container-name:port`. Services on `arm1-oci` must bind to `oci.arm1`'s `newt` (and attach to `newt_default`); services on `bunchloch` bind to `bunchloch`'s `newt`.
- **Manual UI Resource Conflict:** Manually created resources in the Pangolin UI cannot always be overwritten by blueprint sync — delete stale manual entries in the UI so the declarative blueprint owns the route.

| Failure Scenario | Recovery Procedure | Target RTO |
|:--|:--|:--|
| Newt WireGuard tunnel stalled | `docker compose restart newt` (or `mise run devops:newt:up`) | ~30 sec |
| Wildcard ACME cert expired | Re-run `goacme/lego` DNS-01 command (§2.3) | ~2 min |
| Komodo Core DB loss | Restore from `komodo-backups` volume | ~10 min |
| Pangolin Postgres corruption | Restore from scheduled `pg_dump` backup | ~15 min |
| Infisical KMS blind-index corruption | Restore `infisical-db` from backup or re-init KMS + `bun run scripts/init-vault.ts` | ~30 min |
| `arm1-oci` host unreachable | Rebuild via Pulumi (`bonneagar/iac/pulumi/oci/`) + re-apply Komodo & blueprints | ~1 hour |

---

## §4 — Multi-Provider Locket (`v0.4.0`) + Infisical (`v0.167.32` Primary) + OpenBao / Bitwarden SM / 1Password + `mise` Secrets Contract

> **Primary Vault + Full Multi-Provider Locket Architecture:** Self-hosted **Infisical** (`v0.167.32` on `arm1-oci`, `https://infisical.cianfhoghlaim.ie`) is the primary canonical vault across the monorepo, while our Locket deployment (`ghcr.io/cianfhoghlaim/locket-shim:multi-0.4.0` + upstream Rust `ghcr.io/bpbradley/locket >= v0.18.0`) natively integrates **all 5 upstream Locket secret providers**:
> 1. **Infisical (`infisical://`)** — Primary canonical self-hosted vault (`dev-baile`, Universal Auth Machine Identities).
> 2. **OpenBao / HashiCorp Vault (`openbao://` / `vault://`)** — Self-hosted MPL-2.0 sovereign secondary vault (`bonneagar/stacks/openbao/`), supporting KV v2 secret failover (`LOCKET_FAILOVER_PROVIDERS=infisical,openbao`), AppRole + Pocket ID OIDC auth, and Transit HSM-style signing.
> 3. **Bitwarden Secrets Manager (`bws://`)** — Machine-account secret federation via `BWS_ACCESS_TOKEN_FILE` (`bws` CLI / Bitwarden SM API).
> 4. **1Password Connect (`op://` via `OP_CONNECT_HOST`)** — Self-hosted 1Password Connect REST API (`1password/connect-api` + `connect-sync`) for shared org vaults.
> 5. **1Password Service Accounts (`op://` via `OP_SERVICE_ACCOUNT_TOKEN_FILE`)** — Headless 1Password Service Account resolution without Connect infrastructure.
>
> Full operator reference also lives in [`../bonneagar/SECRETS-MANAGEMENT.md`](../bonneagar/SECRETS-MANAGEMENT.md).

### 4.0 Mandatory 4-Layer Security Feature Matrix (Pangolin · Pocket ID · TinyAuth · BetterAuth)

Every stack and web surface MUST utilize these built-in security capabilities wherever applicable:

| Pillar | Version & Host | Mandatory Security Features Enabled |
|:--|:--|:--|
| **Pangolin EE** | `ee-1.29.1` (SQLite) + Gerbil `1.6.1` + Newt `1.23.0` + Badger | Private WireGuard resources by default; Path-Traversal-Hardened Resource Rules (`Block` `/metrics` & `/admin`, `Pass-to-Auth` SSO, narrow `Bypass` for `/health`); **Step-CA mTLS** client-cert enforcement (`X-Forwarded-Tls-Client-Cert-Info`) on privileged endpoints; Forwarded Identity Headers (`Remote-User`, `Remote-Email`, `Remote-Name`, `Remote-Role`); **AI Gateway** virtual keys + PII/secret regex & budget guardrails (`ai.cianfhoghlaim.ie`). |
| **Pocket ID** | `v3.0.0` (`https://auth.cianfhoghlaim.ie`, distroless `65532:65532`) | 100% phishing-resistant WebAuthn passkeys (Apple SEP Touch ID/Face ID + FIDO2 keys; zero passwords); **User Groups & Per-Client Group Restrictions** (`admin`, `researchers`, `educators`, `ops-quorum`); mandatory **PKCE (`S256`)** confidential clients; single-use rotated `client_credentials` (`auth-pocketid.ts`); audit-trail & unfamiliar-browser anomaly tracking. |
| **TinyAuth** | `v5.2.0` (`https://tinyauth.cianfhoghlaim.ie`, OIDC-Certified) | Traefik `forwardAuth` bouncer (`compose.tinyauth-guard.yaml`) for all non-OIDC UIs; explicit CIDR `TINYAUTH_SERVER_TRUSTEDPROXIES` (blocks `X-Forwarded-*` spoofing); per-app `OAUTH_GROUPS` / `OAUTH_WHITELIST`, `IP_ALLOW`/`IP_BYPASS`, `PATH_ALLOW`/`PATH_BLOCK`; `RESPONSE_HEADERS` identity injection + Locket-backed `RESPONSE_BASICAUTH` translation; optional emergency TOTP MFA. |
| **BetterAuth** | `^1.7.30` (`web/hono-api/src/auth.ts` + `@cianfhoghlaim/auth`) | Customer/student/Web3 auth: `passkey()`, `twoFactor()` TOTP, fail-closed `siwe()` (`viem`), `organization()` RBAC, `multiSession()`, `apiKey()`, production `rateLimit` brute-force protection, `requireEmailVerification`, HttpOnly `crossSubDomainCookies`, `genericOAuth` federation to Pocket ID & Apple, and dual-OIDC JWKS trust in self-hosted Convex (`convex/auth.config.ts`). |

### 4.1 Three-Way Contract & `locket-shim:infisical-0.2.2` `tmpfs` Invariant

1. **Infisical `dev-baile` Vault:** Encrypted source of truth for all credentials, OIDC client secrets, database passwords, and machine tokens.
2. **Committed Templates (`.infisical.env` & `bonneagar/stacks/*/secrets.env`):** Store `infisical://dev-baile/...` URIs only — never plaintext values.
3. **Runtime Hydration (`mise` + Locket `tmpfs`):**
   - **Host CLI / Dev:** `bun run secrets:env` and `bun run secrets:init` (`mise run secrets:init`) hydrate gitignored `.env` (`chmod 0600`).
   - **Docker Compose Containers:** Every secret-consuming stack runs the Locket sidecar (`sidecar.yaml`), resolving secrets into an in-memory `tmpfs` volume at `/run/secrets/locket/secrets.env` (no disk persistence, non-root readable modes).

#### Mandatory Locket Shim Version (`infisical-0.2.2`)

Infisical `v0.161+` requires camelCase REST field names (`projectId`, `secretPath`, `secretType`). Upstream `bpbradley/locket:infisical` `< v0.18.0` sends snake_case fields and fails with HTTP `422` on every secret fetch.

Every `compose.yaml` and `sidecar.yaml` under `bonneagar/stacks/` MUST use:

```yaml
image: ${LOCKET_IMAGE:-ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.2}
```

(backed by [`../bonneagar/locket-shim/cianfhoghlaim-locket-shim.py`](../bonneagar/locket-shim/cianfhoghlaim-locket-shim.py), which implements camelCase payloads and atomic watch-mode writes) or `bpbradley/locket:infisical >= v0.18.0`. Enforce this repo-wide with:

```bash
mise run lint:locket-version   # Runs scripts/lint_locket_version.py
```

### 4.2 Infisical URI Templates

| Locket Template Form | Resolution Target in `dev-baile` |
|:--|:--|
| `{{ infisical://dev-baile/pangolin/server_secret }}` | Secret `server_secret` under folder `/pangolin` in env `dev-baile` |
| `{{ infisical://dev-baile/pangolin/postgres_password }}` | Secret `postgres_password` under folder `/pangolin` in env `dev-baile` |
| `{{ infisical:///server_secret?path=/pangolin }}` | Alternate query-path syntax using `--infisical-default-project-id` & `--infisical-default-environment` |
| `{{ infisical://dev-baile/pangolin/newt-arm1-oci/id }}` | Nested per-host Newt site credential |

*(Note: `mise run stack-doctor:strict` forbids mixing bare `infisical://...` and Jinja `{{ infisical://... }}` grammar inside the same `secrets.env` file — see [`OBSERVABILITY.md`](OBSERVABILITY.md) §7.)*

### 4.3 Self-Hosted Infisical Deploy, Verify & Rollback Runbook

For local workstation fallback bring-up, run `mise run devops:infisical:bootstrap-local`. For `arm1-oci` control-plane deployment (`bonneagar/stacks/infisical/`):

```bash
# Pre-flight
command -v infisical && ssh -o ConnectTimeout=5 -o BatchMode=yes arm1-oci 'true'
infisical environments list --project-id "$INFISICAL_PROJECT_ID" | grep -q dev-baile

# 1. Sync GOLD_STANDARD files from bonneagar/stacks/infisical/ to arm1-oci
ssh arm1-oci 'mkdir -p /etc/komodo/storage/infisical'
rsync -avz --delete \
  bonneagar/stacks/infisical/{compose.yaml,sidecar.yaml,secrets.env,blueprint.yaml,.env.example,README.md} \
  arm1-oci:/etc/komodo/storage/infisical/

# 2. Seed bootstrap /infisical secrets (DB URL, Redis URL, encryption key, OIDC client, signup lockdown)
for secret in INFISICAL_CLIENT_ID INFISICAL_CLIENT_SECRET \
              INFISICAL_DB_URL INFISICAL_REDIS_URL \
              INFISICAL_OIDC_CLIENT_ID INFISICAL_OIDC_CLIENT_SECRET \
              INFISICAL_ENCRYPTION_KEY INFISICAL_INVITE_ONLY_SIGNUP \
              INFISICAL_DISABLE_SIGNUP; do
  infisical secrets set "$secret" "$(grep "^$secret=" .env | cut -d= -f2-)" \
    --project-id "$INFISICAL_PROJECT_ID" --env dev-baile --path /infisical
done

# 3. Deploy via Komodo Core (or docker compose -f compose.yaml -f sidecar.yaml up -d) and verify:
ssh arm1-oci 'docker ps --format "{{.Names}}\t{{.Status}}" | grep infisical'
ssh arm1-oci 'curl -fsS http://localhost:8080/api/v1/status | jq .'
ssh arm1-oci 'docker exec infisical-locket /locket healthcheck'
```

To roll back: stop the `infisical` stack via Komodo (`stopStack({ stack: 'infisical', server: 'arm1-oci' })`) or `docker compose down --remove-orphans`.

---

## §5 — Post-IaC Namespace Rename Secrets Sync (`oideachais` → `cianfhoghlaim`)

During the Bonneagar IaC namespace alignment (`oideachais` → `cianfhoghlaim`), two vault secret paths in `dev-baile` were renamed:

| Legacy Vault Path (pre-A2) | Canonical Vault Path (post-A2) |
|:--|:--|
| `dev-baile/oideachais-llm/api_key` | `dev-baile/cianfhoghlaim-llm/api_key` |
| `dev-baile/oideachais-llm/provider` | `dev-baile/cianfhoghlaim-llm/provider` |

In `.infisical.env`, these map to:

```bash
# CIANFHGHLLAIM-SPECIFIC SECRETS (migrated from legacy oideachais vertical secrets.env)
CIANFHGHLLAIM_LLM_API_KEY=infisical://dev-baile/cianfhoghlaim-llm/api_key
CIANFHGHLLAIM_LLM_PROVIDER=infisical://dev-baile/cianfhoghlaim-llm/provider
```

> **Spelling convention:** The environment variable prefix retains the historical double-`L` `CIANFHGHLLAIM_`, whereas the Infisical vault folder uses standard single-`L` `cianfhoghlaim-llm`.

### Vault Sync & Verification Procedure

1. **Automated Sync (Preferred):**
   ```bash
   grep -E '^INFISICAL_(CLIENT_ID|CLIENT_SECRET|PROJECT_ID|URL)=' .env
   curl -sf "${INFISICAL_URL:-http://localhost:8081}/api/status" | jq .
   bun run scripts/init-vault.ts   # alias: mise run secrets:init
   ```
2. **Manual Fallback:** In `https://infisical.cianfhoghlaim.ie` → project `dev-baile` → create folder `cianfhoghlaim-llm` with shared secrets `api_key` (rotated upstream LLM key) and `provider`, then delete any stale `oideachais-llm` folder.
3. **Acceptance Verification (all 3 must pass):**
   ```bash
   # 1. Confirm cianfhoghlaim-llm exists and oideachais-llm is absent
   infisical folders list --projectId "$INFISICAL_PROJECT_ID" --env dev-baile \
     | grep -E "cianfhoghlaim-llm|oideachais-llm"

   # 2. Confirm secret resolves without 404
   infisical secrets get api_key --projectId "$INFISICAL_PROJECT_ID" \
     --env dev-baile --path /cianfhoghlaim-llm >/dev/null

   # 3. Confirm stack compose validates cleanly without INFISICAL_RESOLUTION_FAILED
   docker compose -f bonneagar/stacks/cianfhoghlaim/compose.yaml config --quiet
   ```

---

## §6 — Email Inbox Pipeline Per-Account Credentials Setup (`imapsync`)

Manual one-time credential setup (~30 minutes) for the email-inbox ingestion pipeline polling 4 external IMAP accounts via Mailcow `dovecot_imapsync_runner` ([`../bonneagar/stacks/mailcow-dockerized/`](../bonneagar/stacks/mailcow-dockerized/)).

### 6.1 Target IMAP Accounts

| Account Label | Provider | IMAP Server | Infisical Vault Keys (`dev-baile`) |
|:--|:--|:--|:--|
| `dkit_ie` | Microsoft 365 (Outlook) | `imap.outlook.com:993` | `imapsync/dkit_ie/{user,app_password}` |
| `gmail_personal` | Gmail (Google) | `imap.gmail.com:993` | `imapsync/gmail_personal/{user,app_password}` |
| `gmail_academic` | Gmail (Google) | `imap.gmail.com:993` | `imapsync/gmail_academic/{user,app_password}` |
| `hotmail_legacy` | Hotmail (Microsoft) | `outlook.office365.com:993` | `imapsync/hotmail_legacy/{user,app_password}` |

### 6.2 Provider App Password Provisioning

1. **Microsoft 365 (`dkit_ie` & `hotmail_legacy`):**
   - Requires 2FA enabled and no IT Conditional Access block on App Passwords.
   - Visit `https://account.microsoft.com/security` → **Advanced security options** → **App passwords** → **Create a new app password** (`Mailcow Cianfhoghlaim`).
   - Store the 16-character password in `imapsync/<account>/app_password` and the email address in `imapsync/<account>/user` inside Infisical `dev-baile`.
2. **Google (`gmail_personal` & `gmail_academic`):**
   - Requires 2-Step Verification (and not enrolled in Workspace Advanced Protection).
   - Visit `https://myaccount.google.com/apppasswords` → App `Mail`, Device `Mailcow Cianfhoghlaim` → **Generate**.
   - Strip spaces from the 16-character password and store in `imapsync/<account>/app_password` alongside `imapsync/<account>/user` in Infisical `dev-baile`.
3. **Conditional Access OAuth 2.0 Fallback:** If an institutional HEA/Azure AD account (`dkit_ie`) blocks App Passwords, sync IMAP → local Maildir on `bunchloch` via `offlineimap3` or `isync (mbsync)` with OAuth 2.0 and point the `mailcow-export` companion container at the local Maildir.

### 6.3 Sync, Mailcow Poll Verification & Privacy Rules

```bash
# 1. Hydrate all 8 imapsync references into local gitignored .env
bun run secrets:init

# 2. Verify synced mailboxes on bunchloch
cd bonneagar/stacks/mailcow-dockerized
docker compose exec dovecot-mailcow bash -c "doveadm mailbox list -A"
# Expected: inbox-dkit_ie, inbox-gmail_personal, inbox-gmail_academic, inbox-hotmail_legacy
```

- **Downstream Export Cadence:** `dovecot_imapsync_runner` writes to `inbox-<account>@cianfhoghlaim.ie`; `mailcow-export` reads `/var/vmail/cianfhoghlaim.ie/inbox-<account>/` every 6 hours and emits `/srv/mailcow-exports/mailbox-<account>-<date>.mbox`.
- **Security & GPG Field Encryption:**
  - App Passwords grant read-only IMAP polling and are never committed to Git.
  - Zero raw email content enters the repository; `/srv/mailcow-exports/` and `ducklake_cianfhoghlaim.inbox_*` are strictly Pangolin-private and Pocket ID-gated.
  - `gpg_encrypt_paths` encrypts messages matching `legal/`, `medical/`, `hsc/`, or `nhs/` prefixes **before** yielding rows to DuckLake.

---

## §7 — Zero-`502` / Site-`404` & Soft-`404` 4-Gate Troubleshooting Runbook

Operational diagnostic guide for eliminating `502 Bad Gateway`, hard `404`/`5xx`/TLS errors, and SPA soft-`404`s (HTTP `200` `index.html` fallback masking broken routes or `/api/*`) across all public and Pangolin-routed `*.cianfhoghlaim.ie` endpoints.

### 7.1 The 4-Gate `arm1-oci` Zero-`502`/`404` Deploy Invariant

Because `newt` on `arm1-oci` runs on `newt_default` without a Docker socket mount, container labels alone do not register routes. Every `arm1-oci` deployment MUST satisfy all 4 gates:

1. **Gate 1 — Preflight & Stack Validation:** `bun run preflight:arm-oci` + `mise run devops:validate-stacks`.
2. **Gate 2 — `newt_default` Network & Container Health:** Attach target services to `newt_default` via `compose.oci.yaml` (never isolated bridge + `127.0.0.1`-only) and confirm `running`/`healthy` with `RestartCount == 0`.
3. **Gate 3 — Flat-Variable Blueprint Reconcile:** Apply `bash bonneagar/pangolin/apply-blueprint.sh` using flat `${PANGOLIN_OCI_SITE_NICE_ID:-...}` / `${PANGOLIN_SITE_NICE_ID:-...}` defaults (`preflight-blueprint.py` and `stack-doctor.sh` reject nested `${A:-${B}}`) and run `mise run devops:pangolin:reconcile-private`.
4. **Gate 4 — Upstream & Live HTTPS Probe:** Verify container reachability from inside `newt` (`mise run devops:pangolin:verify-upstreams -- --core-only`) and probe external HTTPS URLs (`mise run verify:sites:404 -- --fail-on-404`).

### 7.2 Automated Read-Only `verify:sites:404` Probing

[`../scripts/verify/check_site_404s.py`](../scripts/verify/check_site_404s.py) is Python 3.13 stdlib-first and strictly read-only. Daily CI runs via [`../.github/workflows/verify-site-404s.yml`](../.github/workflows/verify-site-404s.yml) and uploads `site-404-report.json`.

```bash
# Default HTTP probe (demo.*, api.*, docs.*, notebooks.*)
mise run verify:sites:404

# Write structured JSON diagnostic report
mise run verify:sites:404 -- --json /tmp/site-404-report.json

# Optional Playwright/Chromium browser check (falls back to HTTP if absent)
mise run verify:sites:404 -- --browser

# Include read-only Pangolin Integration API resource discovery
# (requires PANGOLIN_INTEGRATION_API_URL, PANGOLIN_API_KEY, PANGOLIN_ORG_ID)
mise run verify:sites:404 -- --pangolin-api

# Fail CI / shell with non-zero exit when any hard or soft 404 is found
mise run verify:sites:404 -- --fail-on-404

# Target custom URLs with explicit timeout (seconds)
mise run verify:sites:404 -- --urls https://demo.cianfhoghlaim.ie/ https://notebooks.cianfhoghlaim.ie/ --timeout 10
```

### 7.3 Chrome DevTools MCP 4-Step Triage Sequence

When `check_site_404s.py` flags a failing route or soft-404, inspect it live with the **Chrome DevTools MCP** server in this exact order:

1. **`navigate_page`** — Load the target URL and inspect final status / SSO redirects.
2. **`list_network_requests`** — Filter for `status >= 400`, failed subresources (`.js`, `.wasm`, `.json`, `.pdf`), CORS blocks, or `/api/*` returning `text/html` instead of `application/json`.
3. **`list_console_messages`** — Look for router fallback warnings, hydration crashes, CSP blocks, or `SyntaxError: Unexpected token '<'` (SPA HTML returned on a missing JS/API path).
4. **`take_snapshot`** — Inspect the accessibility tree to distinguish a genuine rendered view from a soft-404 `"page not found"` component or empty shell.

### 7.4 Pangolin Integration API & Multi-Zone Cloudflare Zero-DNS-Leak Perimeter

1. **Pangolin Resource Check (`--pangolin-api`):** Confirm the resource is enabled, bound to the expected `full-domain`, pointing to the exact container hostname and port (`docker ps`), and configured with the intended auth posture (`tinyauth` / Pocket ID vs public).
2. **Multi-Zone Cloudflare Free-Plan Hardening ([`../bonneagar/iac/pulumi/cloudflare/`](../bonneagar/iac/pulumi/cloudflare/)):**
   - **100% Orange-Clouded DNS & Zero `wg.*` DNS Leak:** Every HTTP/HTTPS record across `cianfhoghlaim.ie`, `cianlyons.co.uk`, `ciandeacy.co.uk`, `crypteolas.ie`, and `carlcashman.org.uk` is orange-clouded (`proxied: true`) with DNSSEC and tags. `wg.cianfhoghlaim.ie` is intentionally absent from public DNS: `gerbil.base_endpoint` advertises the raw `arm1-oci` IP exclusively over authenticated control-plane sessions, while Traefik issues a single `*.cianfhoghlaim.ie` DNS-01 wildcard certificate (`letsencrypt-wildcard`) so private `siteResources` names never appear in Certificate Transparency logs.
   - **Cloudflare-Only Origin Ingress (`ufw` + `DOCKER-USER` `ipset` + Authenticated Origin Pulls):** [`../bonneagar/scripts/sync-cloudflare-origin-ips.sh`](../bonneagar/scripts/sync-cloudflare-origin-ips.sh) populates atomic `cf_ipv4`/`cf_ipv6` kernel `ipset`s enforced inside both `ufw` and `DOCKER-USER` (refreshed weekly via `cloudflare-ip-refresh.timer`), dropping all non-Cloudflare TCP `80`/`443` packets before Docker DNAT, paired with `AuthenticatedOriginPullsSettings` and Traefik `origin-pull.cloudflare.net` client-cert verification.
   - **5-Slot WAF + 1/1 Rate Limit + Bot Fight Mode + Cache Rules + Zero Trust Access:** Out-of-region browser navigation receives a `managed_challenge` (`demo.*` and vertical subdomains remain globally readable; OIDC/API/Newt machine endpoints are exempted), all 56 Pangolin private `siteResources` are hard-blocked at Cloudflare Edge (Slot 2), Bot Fight Mode (`BotManagement`) is active, and `demo.carlcashman.org.uk` is gated by Cloudflare Zero Trust Access + Pocket ID OIDC (`<= 50` free seats).
   - **Audit & Break-Glass Under Attack Mode CLI:**
     ```bash
     cd bonneagar && bun run iac/cli.ts sync:cloudflare
     mise run devops:cloudflare:under-attack -- --zone=all --status
     bash bonneagar/pangolin/pangolin-doctor.sh 14
     ```
3. **Origin Loopback Probe:** On `arm1-oci`, verify the upstream listener directly (e.g. `curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:2718/` for `oci-marimo-public`).

### 7.5 Common `404` / `502` / `403` Root Causes

| Symptom | Likely Root Cause | Canonical Check / Fix |
|:--|:--|:--|
| TLS error (`curl` exit `60`) or `404` on `notebooks.cianfhoghlaim.ie` | `oci-marimo-public` is healthy on `127.0.0.1:2718`, but `cloudflared` ingress or Pangolin route is unapplied | [`../bonneagar/iac/pulumi/cloudflare/index.ts`](../bonneagar/iac/pulumi/cloudflare/index.ts), [`../bonneagar/stacks/public-oci/pangolin.marimo-public.yaml`](../bonneagar/stacks/public-oci/pangolin.marimo-public.yaml) |
| Pangolin `502 Bad Gateway` / unhealthy upstream | Legacy `:3000` or `:3080` port drift instead of `cianfhoghlaim-nua`'s canonical `:3087` (or container missing `newt_default`) | [`../bonneagar/stacks/cianfhoghlaim/compose.yaml`](../bonneagar/stacks/cianfhoghlaim/compose.yaml), `pangolin.yaml`, `blueprint.yaml` |
| Missing assets / `404` under `public/notebooks/` | Large Marimo WASM export bundle (~378 MB) path mismatch or excluded from static asset upload | Compare exported paths against Worker/CDN manifest and [`.github/workflows/marimo-wasm-publish.yaml`](../.github/workflows/marimo-wasm-publish.yaml) |
| `/api/*` returns HTTP `200` with `index.html` (soft-404) | Cloudflare Workers `not_found_handling = "single-page-application"` intercepting `/api/*` before the Worker | Keep `run_worker_first = ["/api/*", "/edge-docs/*"]` in [`../web/apps/cianfhoghlaim-nua/wrangler.toml`](../web/apps/cianfhoghlaim-nua/wrangler.toml) + explicit JSON `404` in `worker/edge-worker.ts` |
| HTTP `403` on `/api/hitl/*`, `/api/ipad-exams/*`, or vault endpoints | **Intentional** Zone-B / `PUBLIC_READONLY_MODE=true` public edge shield (not a bug) | Access private mutation routes over Pangolin VPN (`https://nua.cianfhoghlaim.ie`) or local `mise run web:dev` (`:3087` / `:4010`) |

---

## §8 — Cross-References

- Master indices: [`docs/README.md`](README.md) · [`Root README`](../README.md)
- Infrastructure topology, Komodo, Pulumi & `$0/month` public edge: [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](INFRASTRUCTURE-AND-DEPLOYMENT.md)
- Observability, OTel fan-out & 62-variable env contract: [`OBSERVABILITY.md`](OBSERVABILITY.md)
- Lakehouse, DuckLake & BIEP curriculum pipelines: [`DATA-LAKEHOUSE-AND-PIPELINES.md`](DATA-LAKEHOUSE-AND-PIPELINES.md) · [`CURRICULUM-AND-BIEP.md`](CURRICULUM-AND-BIEP.md)
- Onboarding & monorepo ports/layout: [`ONBOARDING-AND-CHEATSHEET.md`](ONBOARDING-AND-CHEATSHEET.md) · [`MONOREPO-AND-SRUTH.md`](MONOREPO-AND-SRUTH.md)
- Historical convergence snapshots & audits: [`HISTORY-AND-AUDITS.md`](HISTORY-AND-AUDITS.md)
- Per-stack catalog & Locket lint script: [`stacks/README.md`](stacks/README.md) · [`../scripts/lint_locket_version.py`](../scripts/lint_locket_version.py)
