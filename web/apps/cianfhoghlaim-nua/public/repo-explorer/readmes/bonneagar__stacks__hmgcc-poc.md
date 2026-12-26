# HMGCC Co-Creation PoC Workbench (`bonneagar/stacks/hmgcc-poc/`)

Containerised deployment stack for the **HMGCC Co-Creation Condensed PoC Workbench** (`notebooks/hmgcc_cocreation_poc_workbench.py` + `sruth/cianchosaint/meaisinfhoghlaim/hmgcc_poc/`), packaging:

1. **`hmgcc-poc-workbench` (`:2718`)** — Physics-Guided Beer-Lambert X-Ray Synthesis, Macro-Topological X-Ray Anomaly Verifier, UKIC `ic-ui-kit` analyst workbench, and AG-UI Server-Sent Events (SSE) Human-in-the-Loop (HITL) verification surface.
2. **`hmgcc-gemma-unsloth` (`:8888`)** — Local Tier-3 quantized Gemma 4 inference upstream (`unsloth/gemma-4-26B-A4B-it-GGUF:UD-Q4_K_XL` and `unsloth/gemma-4-E4B-it-GGUF:UD-Q4_K_XL`) mounted read-only from pre-staged GGUF weights with `HF_HUB_OFFLINE=1`.
3. **`hmgcc-telemetry-sink` (`:8090`)** — Sovereign HMGCC OSS compliance spooler persisting **Bailo v2** Model/Data Cards, **Gaffer** PCB hardware topology `Entity`/`Edge` graphs, and **Stroom** `OFFICIAL` `event-logging` JSONL audit records.

---

## Two-Mode Sovereign Deployment Architecture

### Mode A — Sovereign Pangolin EE + Komodo v2 Private Enclave

Designed for internal team R&D across `bunchloch` (Apple Silicon M4 Max) and `arm1-oci` without opening a single inbound firewall port:

- **Komodo v2.1+ Outbound PKI Periphery**: Stateless edge Periphery agents initiate outbound-only PKI-authenticated WebSocket connections (with automatic key rotation and Debian Bookworm OpenSSL v3 baseline) to Komodo Core, deploying `compose.yaml` + `sidecar.yaml` via declarative GitOps.
- **Pangolin EE WireGuard ZTNA (`blueprint.yaml` + `compose.oci.yaml`)**: Site connectors establish outbound WireGuard tunnels (`newt_default` on `arm1-oci`), gating `https://hmgcc-poc.cianchosaint.ie` behind Pocket ID OIDC SSO, Multi-Role RBAC (`Member`), and SIEM TCP/UDP session logging.
- **Locket `tmpfs` Secret Injection (`sidecar.yaml` + `secrets.env`)**: Non-root (`65532:65532`), read-only Locket shim hydrates `infisical://dev-baile/hmgcc-poc/*` secrets into an in-memory `noexec,nosuid` `tmpfs` mount (`/run/secrets/locket:ro`).
- **Live Bailo & Gaffer Federation**: Can forward verified artefacts over private enclave DNS to `bonneagar/stacks/bailo/` (`:8080`) and `bonneagar/stacks/gaffer/` (`:8082` / `:8080`).

```bash
# Local / bunchloch sovereign enclave
docker compose -f compose.yaml -f sidecar.yaml -f pangolin.yaml --env-file .env.local up -d

# arm1-oci sovereign enclave (attached to newt_default)
docker compose -f compose.yaml -f compose.oci.yaml -f sidecar.yaml --env-file .env.local up -d
```

### Mode B — 100% Air-Gapped Offline Wired HMGCC / Cranfield Evaluation Box (`compose.airgap.yaml`)

Designed for the **Jan 14 Stage 1 Pitch live demo** (*Counterfeit phone finder*) and the **12-Week TRL 4 -> TRL 6 On-Premises Deliverable** on an Ubuntu Linux, Windows 11 WSL2, or vSphere workstation (4–8 GB VRAM budget, zero macOS/cloud runtime dependency) with Wi-Fi and Bluetooth disabled per NCSC / HMGCC *Device Security Guidance Configuration Packs*:

- **Kernel-Enforced Zero-Egress Bridge (`internal: true`)**: `compose.airgap.yaml` reconfigures `hmgcc-enclave` with `internal: true`, stripping all external gateway and NAT routing from the Docker bridge while exposing only wired workstation loopback `127.0.0.1:2728 -> 2718` (`!reset []` removes host port bindings on `hmgcc-gemma-unsloth` and `hmgcc-telemetry-sink`).
- **4–8 GB VRAM Quantized Open-Weights Profile**: Defaults `hmgcc-gemma-unsloth` (`:8888/v1` OpenAI-compatible internal endpoint) to `unsloth/gemma-4-E4B-it-GGUF:UD-Q4_K_XL` (`limits.memory: 8G`) for single-laptop offline multimodal explanation across HIF, JPEG, TIFF, and BMP X-ray freight scans.
- **Fail-Closed `RESTRICTED` Clearance Guard**: Enforces `CLEARANCE_SCOPE=RESTRICTED`, `HMGCC_AIRGAP_MODE=strict_airgap`, `HMGCC_ZERO_CLOUD_EGRESS=true`, and `OTEL_SDK_DISABLED=true`. Any accidental cloud endpoint string fails closed before socket creation, and if `:8888` GPU inference is absent, the verifier falls back deterministically to pure NumPy/SciPy macro-topological verification.
- **Offline Handover Bundle Spooling**: Spools Bailo v2 Model/Data Cards, Gaffer hardware topology Elements JSON, and Stroom `OFFICIAL` HITL audit JSONL directly to local encrypted disk (`hmgcc-telemetry-spool` / `hmgcc-poc-artifacts`) with all upstream URLs cleared (`""`).

```bash
# 100% offline wired deployment (pre-loaded OCI image tarballs + local GGUF weights)
docker compose -f compose.yaml -f compose.airgap.yaml --env-file .env.example up -d
```

---

## Files

| File | Role |
|:--|:--|
| `compose.yaml` | Base 3-service hardened stack (`hmgcc-poc-workbench`, `hmgcc-gemma-unsloth`, `hmgcc-telemetry-sink`) |
| `compose.airgap.yaml` | Mode B `internal: true` zero-egress offline wired HMGCC / Cranfield evaluation overlay |
| `compose.oci.yaml` | Mode A `arm1-oci` overlay attaching `hmgcc-poc-workbench` to `newt_default` |
| `sidecar.yaml` | Non-root (`65532:65532`) read-only Locket `tmpfs` Infisical secret sidecar |
| `secrets.env` | Canonical `infisical://dev-baile/hmgcc-poc/*` secret references |
| `pangolin.yaml` | 6-label Pangolin private-resource discovery overlay |
| `blueprint.yaml` | Flat dual-site Pangolin EE blueprint (`${PANGOLIN_OCI_SITE_NICE_ID}` + `${PANGOLIN_SITE_NICE_ID}`) |
| `.env.example` | Non-secret local & air-gap defaults |
