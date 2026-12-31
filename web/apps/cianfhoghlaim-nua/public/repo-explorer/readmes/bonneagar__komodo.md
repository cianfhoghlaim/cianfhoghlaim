# `bonneagar/komodo/` — Komodo Core `v2.4.0` Declarative GitOps

> **60-second pull-based GitOps definitions (`stacks/`, `procedures/`, `resource-syncs/`, `servers/`) driving `arm1-oci` and `bunchloch` from `git.cianfhoghlaim.ie`.**

Back to Bonneagar overview: [`../README.md`](../README.md).

---

## 1. Two-Host PKI Topology (`arm1-oci` Core + Dual Periphery)

```mermaid
flowchart LR
    FG["Forgejo v11 Central Git\ngit.cianfhoghlaim.ie"] -->|"60s ResourceSync Pull"| KC["Komodo Core v2.4.0\narm1-oci (:9120 + FerretDB v2)"]
    PID["Pocket ID v3.0.0\nPKCE S256 Passkey OIDC"] -->|"Zero-Password Admin SSO"| KC
    KC -->|"Local Ed25519 PKI (:8120)"| P1["Komodo Periphery (arm1-oci)\nLakehouse · Edge · Convex · Jupyter"]
    P2["Komodo Periphery (bunchloch)\nMacBook M4 Max Outbound PKI"] -->|"PeripheryToCore over Newt WireGuard\n(Zero Open Laptop Ports)"| KC
```

1. **Single Authoritative Core (`arm1-oci`):** Runs `komodo-core:2.4.0` + `ferretdb:2` + `postgres:17` attached to `newt_default` (`https://komodo.cianfhoghlaim.ie`), authenticated via **Pocket ID `v3.0.0`** OIDC (`allowed_groups: [admin]`).
2. **Outbound MacBook Periphery (`bunchloch`):** `komodo-periphery-bunchloch` dials outbound to `arm1-oci` over Pangolin/Newt WireGuard using mutual **Ed25519** PKI keys hydrated via **Multi-Provider `Locket v0.4.0`** (`0400` RAM `tmpfs`).
3. **Komodo `v2.4.0` TOML Invariant:** Always write stack environment blocks as multiline strings (`environment = """KEY=VAL\n"""`), never `[stack.config.environment]` TOML maps (enforced by `mise run devops:gitops:verify`).

---

## 2. Directory Layout & Verification

| Directory | Contents |
|:--|:--|
| `resource-syncs/` | Master sync manifests (`arm1-oci.toml`, `bunchloch.toml`) reconciled from Forgejo |
| `stacks/` | Per-host stack deployment TOMLs referencing `bonneagar/stacks/<name>/{compose.yaml,sidecar.yaml}` |
| `procedures/` | Multi-step automated maintenance & Pangolin blueprint reconciliation TOMLs |
| `servers/` | Declarative `arm1-oci` and `bunchloch` Periphery server bindings |

```bash
# Static TOML + GitOps parity gate & live Komodo ResourceSync health check
mise run devops:gitops:verify
mise run devops:doctor
```
