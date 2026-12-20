# Komodo Infrastructure

GitOps-managed infrastructure using Komodo for container orchestration.

## Architecture

This environment implements a decoupled 24/7 control-plane architecture using **Komodo v2.4+** and **Pangolin 1.22+**:

1. **Oracle Cloud Free Tier (`arm1-oci` — 24/7 Control & Data Plane):** Runs the single authoritative **Komodo Core v2.4+** (`komodo-core`, `komodo-ferretdb` v2, and `komodo-postgres` 17 on `:9120`, attached to `newt_default`) alongside a local **Komodo Periphery v2** agent (`:8120`).
2. **MacBook M4 Max (`bunchloch` — Apple Silicon Compute & Zone-B Vault Host):** Runs a standalone outbound **Komodo Periphery v2** agent (`komodo-periphery-bunchloch` via `bonneagar/stacks/komodo/compose.bunchloch-periphery.yaml`) that authenticates to `arm1-oci` Core using Ed25519 + post-quantum (`ML-DSA-65`) mutual PKI (`PeripheryToCore` mode, zero inbound laptop ports). The retired duplicate local `komodo-core`/`ferretdb`/`postgres` containers on MacBook are no longer used.
3. **Pangolin Tunnels:** Both `arm1-oci` and `bunchloch` run **Newt** (Pangolin client) over WireGuard so administrative surfaces (`https://komodo.cianfhoghlaim.ie`) and private resources route securely through Pangolin + Pocket-ID OIDC + TinyAuth.

## Secrets Management

Secrets are managed via **Infisical** and injected using **Locket** (`ghcr.io/bpbradley/locket:infisical`). 
Locket acts as a sidecar that mounts ephemeral memory (`tmpfs`) to provide runtime secrets strictly to the Docker containers without writing to disk. Development scripts wrap `docker compose` with `locket exec` for CLI injection.

*No legacy passkeys or Infisical API tokens are stored in the git repository or host variables.*

## Requirements

- Komodo Core v2.4+ (`arm1-oci`)
- Periphery v2 pinned docker tags (`ghcr.io/moghtech/komodo-periphery:2`) with Ed25519 PKI keypairs / Onboarding Keys
- Infisical Secret Manager (`arm1-oci`) with Universal Auth Client Secret + Locket (`ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.2`)
- Pangolin 1.22+ (HTTPS Private Resources)

## Directory Consolidation

*   `stacks/`: All stack definitions in canonical TOML format (17 files, ~20 stack entries)
*   `procedures/`: All procedure TOML files (56 files)
*   `servers/`: Server definitions (2 hosts: arm1-oci + bunchloch)
*   `sites/`: Per-host bootstrap (OCI + MacBook)

**Note (2026-06-24):** The 5 legacy `.ts` scripts in
`infrastructure/legacy/` (`ansible.ts`, `cloudflare-dns.ts`,
`pangolin-setup.ts`, `servers.ts`, `taisce-deploy.ts`) have
been **deleted** in round 7 of the multi-quadrant refactor
plan. They were already replaced by `infrastructure/iac/komodo/*.ts`
+ the 56 procedures in `infrastructure/komodo/procedures/`. See
`openspec/changes/archive/2026-06-24-infrastructure-stack-doctor-v1/`.
*   `resource-syncs/`: GitOps resource sync from Forgejo to Komodo Core
*   `../ansible/`: Main infrastructure provisioning automation

## Deploy the 6 Team-Workflow Stacks

```bash
# 1. Ensure Infisical is up at infisical.cianfhoghlaim.ie
cd infrastructure/infisical
docker compose -f docker-compose.yaml -f sidecar.yaml up -d

# 2. Verify PlanetScale "bunchloch" DB is reachable
PGPASSWORD="$PLANETSCALE_PASSWORD" psql -h eu-west-3.pg.psdb.cloud -p 5432 \
  -U "$PLANETSCALE_USERNAME" -d bunchloch -c "SELECT schema_name FROM information_schema.schemata;"

# 3. Run schema bootstrap (idempotent)
bash scripts/setup-planetscale.sh

# 4. Deploy via Komodo (in dependency order)
komodo-cli deploy vikunja --server arm1-oci
komodo-cli deploy cal-diy --server arm1-oci
komodo-cli deploy n8n --server arm1-oci
komodo-cli deploy paperless-ngx --server arm1-oci
komodo-cli deploy glance --server arm1-oci
komodo-cli deploy changedetection --server arm1-oci
komodo-cli deploy bytebase --server arm1-oci

# 5. Seed n8n workflows + Vikunja projects
docker run --rm --network host ghcr.io/cianfhoghlaim/vikunja-seed:latest
docker run --rm --network host ghcr.io/cianfhoghlaim/n8n-init:latest

# 6. Verify
curl https://vikunja.cianfhoghlaim.ie/api/v1/info
curl https://n8n.cianfhoghlaim.ie/healthz
curl https://calcom.cianfhoghlaim.ie/api/v2/ping
curl https://glance.cianfhoghlaim.ie/
```

### CI/CD (GitHub Actions)
On push to main, Dagger CI/CD runs `test-all` → `build-images` → pushes to `ghcr.io/cianfhoghlaim`.
On manual approval, deploys to production via `dagger call deploy --approved=true`.

### CI/CD (Forgejo Actions)
Mirrored at `.forgejo/workflows/`. GitHub Actions added per Phase F to give dual-runtime coverage.
