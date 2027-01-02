# End-to-End Bonneagar IaC Reproducibility, 12-Layer Security & Valid Eval Walkthrough

> **Canonical Cold-Boot & Warm-Convergence Runbook (`bonneagar/topology.yaml` + `bonneagar/stacks.lock.json` + `bun run iac/cli.ts reproduce`)**
> Reproduces the complete 2-host zero-trust Bonneagar platform — **`arm1-oci`** (`24/7` Oracle Cloud ARM64 control plane & lakehouse) + **`bunchloch`** (Apple Silicon `M4 Max` Metal GPU foundry & air-gapped `stedding/` Zone-B vaults) — from bare OS to `100%` 7-Wave Reproducibility Scorecard with **zero plaintext secrets on disk, in Git, or in LLM transcripts**.

---

## 7-Wave Deterministic IaC DAG (`bonneagar/topology.yaml`)

```mermaid
flowchart LR
  W0["Wave 0: Host OS, Swap/Zram, Journald 512M, Docker 1,024 /24 Pools, gVisor runsc & Cloudflare ipset"]
  W1["Wave 1: Infisical v0.167 + OpenBao Failover + 12 Scoped 0440 Locket v0.4.0 IDs + .env Rehydration"]
  W2["Wave 2: Step-CA mTLS + Technitium Split-DNS + Pocket ID v3 (PKCE=S256) + Pangolin EE 1.29.1 + Cloudflare WAF"]
  W3["Wave 3: 9-Stack AI Defense (Socket-Proxy, Egress-Guard, Trivy, CrowdSec, Anubis, Iocaine, Tetragon, Beelzebub, LLM-Guard)"]
  W4["Wave 4: Forgejo v11 + Komodo v2.4 + 408-Image OCI Digest Lockfile + Age-Encrypted Ephemeral Restore Proof"]
  W5["Wave 5: 5-Pillar Observability (Logfire OTel Airgap Filter, MLflow 3.18 6 Exps, Dozzle v11.6, Beszel 0.21)"]
  W6["Wave 6: Unified Lakehouse + Dagster + LiteLLM + ADK-Web/Paseo + 5-Track Valid Eval Suite + Session MCP"]

  W0 --> W1 --> W2 --> W3 --> W4 --> W5 --> W6
```

---

## Step 1 — Workstation Bootstrap (`bunchloch`)

Install the deterministic toolchain (`mise` + `uv` Python 3.13 + `bun`), validate workspace air-gap rules (`leabharlann/` read-only, `stedding/` zero-egress), and verify SSH batch reachability to `oci.arm1`:

```bash
git clone https://github.com/cianfhoghlaim/cianfhoghlaim.git && cd cianfhoghlaim
mise install && mise run core:dev:bootstrap
python3 scripts/_antigravity_validate.py
ssh -o BatchMode=yes oci.arm1 'uname -a && df -h /'
```

---

## Step 2 — Wave 0: Host Kernel, Disk Headroom, Docker Subnet Pools, `gVisor runsc` & Cloudflare `ipset`

Harden the Linux ARM64 host (`sshd`, `sysctl` `kernel.kptr_restrict=2`, `fail2ban`, `auditd`, 4 GiB swap + `zram`, `ufw` + `DOCKER-USER` Cloudflare `cf_ipv4`/`cf_ipv6` `ipset` origin shield), install Google's GPG-signed **`gVisor runsc`** userspace kernel sandbox, cap `journald` at `512M`, and configure `1,024` `/24` Docker bridge address pools (`172.20.0.0/14`):

```bash
bash bonneagar/scripts/harden-arm1-oci-vps.sh --host oci.arm1 --skip-docker-upgrade
bash bonneagar/scripts/install-gvisor-runsc.sh --host oci.arm1
bash bonneagar/scripts/reclaim-oci-disk.sh --host oci.arm1
```

---

## Step 3 — Wave 1: Zero-Plaintext Vault, 12 Scoped Locket `v0.4.0` Identities & `.env` Contract

Provision dedicated `0440` (`root:65532`) folder-scoped Infisical Universal Auth Machine Identities (`/root/.locket/identities/<scope>/`, isolating Tier-0 crown jewels `/pangolin`, `/komodo`, `/pocket-id`, `/infisical`, `/anubis`, `/step-ca`, `/technitium`), rehydrate local `.env` (`0600`) over an automatic ephemeral SSH loopback tunnel, and run the zero-plaintext contract linter across `.infisical.env` and all `126` stack `secrets.env` files:

```bash
cd bonneagar && bun run iac/cli.ts secrets:scope-identities
cd .. && bun run scripts/init-vault.ts --rehydrate
mise run env:audit
```

---

## Step 4 — Wave 2: PKI (`step-ca`), Split-DNS (`technitium`), Pocket ID `PKCE=S256`, Pangolin EE `1.29.1` & Multi-Zone Cloudflare WAF

Converge `pocketid-clients.yaml` (`PKCE=S256` across all OIDC clients), compile Technitium internal split-horizon DNS records (`100.96.128.1:53`) and `step-ca` mTLS configs, apply the declarative Pangolin blueprint (`private-resources.blueprint.yaml`), and audit multi-zone Cloudflare Free-Tier WAF/Cache/Transform/DNSSEC parity:

```bash
cd bonneagar
bun run iac/cli.ts sync-pocketid-oidc
bun run iac/cli.ts sync:split-dns
bun run iac/cli.ts sync:pangolin-mtls
bash pangolin/apply-blueprint.sh pangolin/private-resources.blueprint.yaml
bun run iac/cli.ts sync:cloudflare --dry-run
bash pangolin/pangolin-doctor.sh
```

---

## Step 5 — Wave 3 & Wave 4: 12-Layer Security Fleet, OCI Digest Lockfile & Encrypted State Restore Proof

Enforce `0 CRITICAL, 0 WARNING` across all `126` Bonneagar stacks (`6`-file `GOLD_STANDARD`, `0` raw `/var/run/docker.sock` leaks, `127.0.0.1` loopback port lockdown), verify `408` service images against `bonneagar/stacks.lock.json` (`sha256` manifest digests + Cosign check), validate pre-deploy gates (`komodo:security-gate`), and execute an atomic online snapshot + networkless ephemeral restore verification drill (`PRAGMA integrity_check` on Pangolin/Pocket ID SQLite + `pg_restore --list` on Infisical Postgres):

```bash
cd bonneagar
bun run iac/cli.ts harden:fleet --verify
bun run iac/cli.ts lock:digests --verify
bun run iac/cli.ts komodo:security-gate --all --dry-run
bun run iac/cli.ts state:snapshot --verify-restore
cd .. && bash scripts/stack-doctor.sh --check-grammar --check-security
```

---

## Step 6 — Wave 5 & Wave 6: 5-Pillar Observability, Multi-Tier Valid Evals & Dev-Session MCP Loop

Verify live 5-pillar observability (`cianfhoghlaim-logfire-otel` `:4317/:4318` with Zone-B `stedding/` air-gap drop filter → self-hosted **MLflow 3.18** `/v1/traces` & 6 canonical experiments, **Dozzle `v11.6.3`** `:7070` trace-correlated JSON logs via `socket-proxy`, **Beszel `0.21.1`** `:8090` + `:45876` host/disk/container metrics, and **Google ADK `v2.16`** redaction + `llm-guard` prompt-injection/DLP callbacks), execute the **5-track valid evaluation suite**, and print the live coding-session brief:

```bash
mise run devops:observability:doctor -- --live
mise run eval:smoke
mise run dev:session-brief
```

---

## Step 7 — Full 7-Wave End-to-End Reproducibility Scorecard (`100%` Gate)

Run the single-command end-to-end verifier across all 7 waves (`arm1-oci` + `bunchloch`), emitting `stedding/dev_telemetry/reproducibility_scorecard.json`:

```bash
mise run devops:reproduce -- --live
```
