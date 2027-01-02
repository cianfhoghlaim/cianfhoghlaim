# `bonneagar/` — Sovereign Zero-Trust Infrastructure, 4-Layer Auth & Multi-Provider Locket GitOps

> **Authoritative Infrastructure-as-Code (`TypeScript` + `Pulumi`), `113+` 6-File `GOLD_STANDARD` Docker Compose Stacks, `Komodo v2.4.0` GitOps, `Pangolin EE 1.29.1` WireGuard Edge, `Pocket ID v3.0.0` + `TinyAuth v5.2.0` Zero-Password SSO, and Multi-Provider `Locket v0.4.0` (`0400` RAM `tmpfs`) Secrets Plane.**

![Bonneagar 4-Layer Auth and Multi-Provider Locket v0.4.0 Architecture](../docs/assets/architecture/bonneagar-4layer-auth-and-locket-v04.svg)

**Sub-Indexes:** [`docs/END_TO_END_IAC_REPRODUCIBILITY_WALKTHROUGH.md`](docs/END_TO_END_IAC_REPRODUCIBILITY_WALKTHROUGH.md) · [`topology.yaml`](topology.yaml) · [`stacks.lock.json`](stacks.lock.json) · [`stacks/README.md`](stacks/README.md) · [`stacks/GOLD_STANDARD.md`](stacks/GOLD_STANDARD.md) · [`stacks/INDEX.md`](stacks/INDEX.md) · [`iac/README.md`](iac/README.md) · [`komodo/README.md`](komodo/README.md) · [`../docs/SECURITY-SECRETS-AND-EDGE.md`](../docs/SECURITY-SECRETS-AND-EDGE.md)

---

## 1. Why Bonneagar's Software Stack & Pipeline Combination Works (4 Axes)

| Axis | Key Third-Party Packages Combined | Compounding Architectural Benefit |
|:--|:--|:--|
| **1. Infra & Zero-Trust Edge** | **`Pangolin EE 1.29.1` (SQLite)** + **`Gerbil 1.6.1`** + **`Newt 1.23.0`** + **`Traefik v3.7.16`** + **`Badger v1.7.0`** + **`Smallstep Step-CA 0.28.3`** + **`CrowdSec`** + **`Trivy Server`** | `arm1-oci` exposes only `22/80/443 TCP` and `21820/51820 UDP` (`ufw` + `DOCKER-USER` WAN shield), while `bunchloch` (`MacBook M4 Max`) opens **zero inbound ports** via outbound `Newt` WireGuard. **Step-CA** issues 24h X.509 mTLS & SSH certs; **CrowdSec** & **Trivy** enforce L7 intrusion bans and pre-deploy SBOM checks. |
| **2. Identity & 5-Vault Secrets** | **`BetterAuth ^1.7.30`** + **`Pocket ID v3.0.0`** + **`TinyAuth v5.2.0`** + **Multi-Provider `Locket v0.4.0`** (`bpbradley/locket` compatible) + **`Infisical v0.167.32`** + **`OpenBao 2.4.1`** + **`Bitwarden SM`** + **`1Password Connect / SA`** | Four non-collapsible auth tiers eliminate static passwords across 113+ stacks. `Locket v0.4.0` resolves `infisical://` (primary), `openbao://`/`vault://`, `bws://`, and `op://` with ordered failover (`LOCKET_FAILOVER_PROVIDERS=infisical,openbao`) into SHA-256-diffed `0400` RAM `tmpfs` (`/run/secrets/locket`) — zero secrets ever touch disk or Git. |
| **3. Data Engineering & Lakehouse** | **`Postgres 16` (`pgvector`)** + **`Garage S3 v2.3`** + **`Lakekeeper` (Apache Iceberg REST)** + **`DuckLake 1.5.5`** + **`LanceDB`** + **`FalkorDB` / `Memgraph`** + **`dlt 1.33+`** (`infra_catalog.py`) + **`rclone`** (`XSalsa20+Poly1305`) | Runs a ClickHouse-free, ARM64-native 24/7 Unified Lakehouse on `arm1-oci` (`< 6 GiB` steady RAM), self-audits its own stack inventory into DuckLake (`infra.infra_stacks`), and streams nightly `03:15 UTC` encrypted 3-2-1 backups (Postgres + Garage + Forgejo DB + Git bundles) to `20 TB` Google Drive (`rclone cryptcheck`). |
| **4. Web & Agentic Dev Stack** | **`Forgejo v11`** + **`Komodo Core/Periphery v2.4.0`** + **`Pulumi` (4-Tier Self-Hosted)** + **`Paseo` (`:6767` `agy acp`)** + **`ADK Web` (`:8020`)** + **`JupyterLab` (`:8889`)** + **Self-Hosted `Convex` (`:3210`)** | `Forgejo` (`git.cianfhoghlaim.ie`) acts as writable central Git with GitHub push-mirrors and `/srv/git/*.git` worktree caches for `Paseo` agent fleets; `Komodo` reconciles declarative TOMLs every 60s over Ed25519 PKI; `Pulumi` stores state across local → Garage S3 → encrypted Drive → PlanetScale without Pulumi Cloud. |

---

## 2. End-to-End Zero-Password Request & Multi-Provider Secret Hydration Sequence

```mermaid
sequenceDiagram
    autonumber
    actor Op as Operator (Apple SEP Passkey)
    participant PID as Pocket ID v3.0.0 (auth.cianfhoghlaim.ie)
    participant Edge as Pangolin EE 1.29.1 + TinyAuth v5.2.0
    participant Newt as Newt 1.23.0 WireGuard (newt_default)
    participant App as Workload Container (127.0.0.1)
    participant Lck as Locket v0.4.0 Sidecar (65532:65532)
    participant Vlt as Infisical v0.167.32 -> OpenBao 2.4.1

    Lck->>Vlt: Universal Auth / AppRole / OIDC JWT fetch (infisical:// -> openbao:// failover)
    Vlt-->>Lck: Encrypted TLS payload (zero CLI argv / zero disk)
    Lck->>App: Atomic SHA-256-diffed 0400 write to RAM tmpfs (/run/secrets/locket)
    Op->>Edge: HTTPS request to private/guarded *.cianfhoghlaim.ie
    Edge->>PID: OIDC PKCE S256 redirect + allowed_groups check
    Op->>PID: Hardware WebAuthn Touch ID / Face ID assertion
    PID-->>Edge: Signed JWT (groups: admin / ops-quorum / researchers)
    Edge->>Newt: Verified Remote-User, Remote-Email, Remote-Groups headers
    Newt->>App: Internal WireGuard / Docker DNS upstream proxy
```

---

## 3. Mandatory 4-Gate `arm1-oci` Deployment & Operational Commands

Every deployment to `arm1-oci` (`oci.arm1`) MUST pass all 4 zero-`502`/zero-`404` gates (`GEMINI.md` §4):

```bash
# Gate 1 — Preflight & 6-file GOLD_STANDARD validation (0 CRITICAL required)
bun run preflight:arm-oci
mise run devops:validate-stacks
uv run python scripts/lint_locket_version.py

# Gate 2 —Unified 6-plane control-plane & multi-provider Locket audit
mise run devops:doctor
uv run python scripts/secrets/infisical_agent_cli.py providers

# Gate 3 — Reconcile Pangolin blueprints locally (keeps PANGOLIN_API_KEY off arm1-oci)
bash bonneagar/pangolin/apply-blueprint.sh
bash bonneagar/pangolin/pangolin-doctor.sh

# Gate 4 — Verify live HTTPS upstreams & Komodo TOML GitOps parity
mise run devops:pangolin:verify-upstreams -- --core-only
mise run devops:gitops:verify
```

> [!IMPORTANT]
> **Two Load-Bearing `arm1-oci` Invariants:**
> 1. **Stay on `fosrl/pangolin:ee-<ver>` (SQLite family):** Live state lives in `/opt/pangolin/config/db/db.sqlite`. Never switch to `ee-postgresql-<ver>` incidentally, and always back up `db.sqlite` before one-way version upgrades.
> 2. **Attach `arm1-oci` routed containers to `newt_default`:** `newt` on `arm1-oci` mounts zero Docker sockets (`Mounts=[]`), so services fronted by Pangolin (`paseo`, `forgejo`, `infisical-backend`, `convex-backend`, `jupyter-server`, `openbao`) attach to `newt_default` via `compose.oci.yaml`.

---

## 4. Cross-Domain Infrastructure Services

| Capability | Canonical Stack(s) in `bonneagar/stacks/` | Auth Tier & Security Controls |
|:--|:--|:--|
| **Edge, OIDC & ForwardAuth** | `pangolin/` (`ee-1.29.1`, `gerbil:1.6.1`, `traefik:v3.7.16`, `pocket-id:v3.0.0`, `tinyauth:v5.2.0`, `pocketid-oauth-bridge`), `newt/` (`1.23.0`) | Tier A/B: WebAuthn passkeys, `PKCE S256`, `allowed_groups`, CIDR `trustedproxies` |
| **Multi-Provider Secrets & PKI** | `infisical/` (`v0.167.32`), `openbao/` (`2.4.1` `IPC_LOCK`), `locket/` (`v0.4.0`), `step-ca/` (`0.28.3`), `crowdsec/`, `trivy-server/`, `socket-proxy/` | Tier A/D: `0400` RAM `tmpfs`, Shamir seal, 24h X.509 mTLS, read-only Docker socket proxy |
| **GitOps & Agent Fleet** | `forgejo/` (`v11`), `komodo/` (`v2.4.0`), `paseo/` (`:6767` `agy acp`), `adk-web/` (`:8020`), `agent-egress-guard/` | Tier A: Pocket ID OIDC (`KOMODO_LOCAL_AUTH=false` ready), Ed25519 + PQ Periphery PKI |
| **Unified Lakehouse & Realtime** | `lakehouse/` (Postgres 16, Garage S3, Lakekeeper, LanceDB, FalkorDB, Memgraph, Cognee, Graphiti), `convex/` (`compose.oci.yaml`), `risingwave/` | Tier D/A: `127.0.0.1` host bindings + WireGuard tunnel (`mise run data:lakehouse:connect start`) |
| **Notebooks, OCR & iPad Docs** | `jupyter/` (`:8889`), `marimo/`, `docling-serve/`, `crawl4ai/` (`0.9.6`), `paperless-ngx/`, `stirling-pdf/`, `docuseal/`, `webdav-ipad/`, `ios-backup/` | Tier A/B: TinyAuth/Pocket ID passkeys; `docuseal` & `ios-backup` write strictly to Zone-B vaults |

---

## 5. Directory Map

| Directory | Role |
|:--|:--|
| [`stacks/`](stacks/README.md) | **113+** flat Docker Compose stack directories conforming to [`stacks/GOLD_STANDARD.md`](stacks/GOLD_STANDARD.md) (live matrix in [`stacks/INDEX.md`](stacks/INDEX.md)) |
| [`iac/`](iac/README.md) | TypeScript control-plane CLI (`cli.ts`), `KomodoClient` / `PangolinClient` / `InfisicalClient`, `auth-pocketid.ts` v3 admin API, and 4-tier Pulumi IaC |
| [`komodo/`](komodo/README.md) | Declarative Komodo `v2.4.0` TOML `stacks/`, `procedures/`, `resource-syncs/`, and `servers/` (`arm1-oci` + `bunchloch`) |
| [`pangolin/`](pangolin/) | `pocketid-clients.yaml`, `private-resources.blueprint.yaml`, Traefik `dynamic_config.yml`, `apply-blueprint.sh`, and 9-check `pangolin-doctor.sh` |
| [`locket-shim/`](locket-shim/) | Multi-Provider `Locket v0.4.0` (`cianfhoghlaim-locket-shim.py` + `Dockerfile`) supporting `infisical://`, `openbao://`/`vault://`, `bws://`, and `op://` |
| [`docs/`](docs/README.md) | Deep storage, DuckLake metadata offload, ROM/RAM federated ML, and Browser-MCP troubleshooting specs |
