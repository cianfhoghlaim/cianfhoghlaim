# `bonneagar/iac/` — Unified TypeScript Control-Plane CLI & Self-Hosted Pulumi IaC

> **Declarative TypeScript orchestration uniting `Pangolin EE 1.29.1`, `Pocket ID v3.0.0`, `TinyAuth v5.2.0`, `Komodo Core v2.4.0`, `Infisical v0.167.32` / `Locket v0.4.0`, and 4-Tier Self-Hosted `Pulumi` (`OCI` + `Cloudflare` + `Hetzner`).**

Back to Bonneagar overview: [`../README.md`](../README.md).

---

## 1. Core Modules & Clients

| Path | Responsibility |
|:--|:--|
| `cli.ts` & `commands/control-plane-doctor.ts` | Unified `mise run devops:doctor` auditing 6 planes: Pangolin API/sites, Infisical Universal Auth, Komodo Core `v2.4.0` + ResourceSyncs, local Locket sidecars, Cloudflare DNS/WAF, and Gemini/ADK readiness |
| `commands/gitops-verify.ts` | Static & live GitOps verifier enforcing Komodo `v2.4.0` multiline `environment = """..."""` TOML syntax, pinned tags, and secret-reference parity |
| `auth-pocketid.ts` & `auth-pocketid-admin.ts` | Pocket ID `v3.0.0` (`/api/admin/clients`, `clients` & `kv` SQLite schema, `X-API-Key` auth) single-use `client_credentials` minting and Pangolin session exchange |
| `clients/{komodo,pangolin,infisical}-client.ts` | Typed REST clients over `fetch()` and `@infisical/sdk` (`Pangolin` `/v1` Integrations API, `Komodo` RPC, `Infisical` `/api/v3` & `/api/v4`) |
| `sources/discover-{stacks,resources,secrets}.ts` | Filesystem walkers discovering `113+` `compose.yaml` stacks, `pangolin.yaml` blueprints, and `788+` Locket secret references |
| `pulumi/` | Cloud host, network, security-list, and Cloudflare DNS/WAF stacks backed strictly by **4-tier self-hosted Pulumi state** (Tier 1 `file://` → Tier 2 Garage `s3://pulumi-state` → Tier 3 encrypted GDrive → Tier 4 PlanetScale catalog; zero Pulumi Cloud) |

---

## 2. Common CLI Workflows

```bash
# Run from repo root via mise (recommended)
mise run devops:doctor                 # 6-plane live control-plane health check
mise run devops:gitops:verify          # Lint Komodo TOMLs, blueprints & Locket contracts
mise run pulumi:state:status           # Verify 4-tier self-hosted Pulumi state backends

# Or invoke the TypeScript IaC CLI directly inside bonneagar/
cd bonneagar && bun install
bun run iac:health
bun run iac:plan --dry-run
bun run iac/cli.ts wire-pocketid-as-oidc --domain=cianfhoghlaim.ie
```
