# Gaffer (`bonneagar/stacks/gaffer/`)

Sovereign entity-relationship and hardware-topology graph stack based on [GCHQ Gaffer](https://github.com/gchq/Gaffer) (`Apache-2.0`), managed via Komodo v2 PKI Outbound Periphery GitOps, Locket `tmpfs` secret hydration, and Pangolin EE WireGuard private-resource routing.

## Purpose in HMGCC Co-Creation & Cianchosaint

- **Hardware Forensics & Supply-Chain Topology (`/rest/v2/*`)**: Ingests Gaffer `Entity` and `Edge` JSON elements (`uk.gov.gchq.gaffer.data.element.Entity` / `Edge`) representing golden ECAD PCB adjacency graphs, component BOM provenance, and anomalous covert implant edges detected by the Macro-Topological X-Ray Verification Engine.
- **Collision-Free Local & Enclave Binding**: Maps host loopback `127.0.0.1:8082 -> 8080` so Gaffer coexists cleanly alongside Bailo (`:8080`) and Infisical (`:8081`) on developer workstations, while exposing container port `8080` directly to `newt_default` on `arm1-oci` (`compose.oci.yaml`).

## Files (6-File `GOLD_STANDARD` + `compose.oci.yaml`)

| File | Role |
|:--|:--|
| `compose.yaml` | Hardened non-root Gaffer REST v2 service (`ghcr.io/gchq/gaffer-rest:2.3.2`) with Map Store persistence |
| `compose.oci.yaml` | `arm1-oci` overlay attaching `gaffer` to `newt_default` with ARM64 JVM memory limits |
| `sidecar.yaml` | Non-root (`65532:65532`) read-only Locket sidecar hydrating secrets into `tmpfs` (`/run/secrets/locket`) |
| `secrets.env` | Canonical `infisical://dev-baile/gaffer/*` secret references |
| `pangolin.yaml` | 6-label Pangolin private-resource discovery overlay |
| `blueprint.yaml` | Flat dual-site Pangolin EE blueprint (`${PANGOLIN_OCI_SITE_NICE_ID}` + `${PANGOLIN_SITE_NICE_ID}`) |
| `.env.example` | Non-secret local development defaults |
