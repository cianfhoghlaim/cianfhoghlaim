# Bailo (`bonneagar/stacks/bailo/`)

Sovereign ML model registry, Model Card v2, and Data Card v2 governance stack based on [GCHQ Bailo](https://github.com/gchq/Bailo) (`Apache-2.0`), deployed via Komodo v2 PKI Outbound Periphery GitOps, Locket `tmpfs` secret hydration, and Pangolin EE WireGuard private-resource routing.

## Purpose in HMGCC Co-Creation & Cianchosaint

- **Model & Dataset Compliance Cards (`/api/v2/*`)**: Tracks every synthetic X-ray anomaly detector, Beer-Lambert ECAD dataset cohort, licence attestation (`deliverable_to_hmgcc=true` vs benchmark-only academic exclusions), and UKRI/STFC TRL gate (`TRL 4 -> TRL 6`).
- **Centralised Garage S3 Artefact Store**: Defaults to `lakehouse-garage:3900` (`s3://bailo-artefacts`); retains an opt-in `--profile legacy-minio` standalone object store for isolated single-stack sandboxes.
- **Zero-Inbound-Port Posture**: Binds `127.0.0.1:8080` on the host and attaches to `newt_default` on `arm1-oci` (`compose.oci.yaml`) so Pangolin EE exposes `https://bailo.cianchosaint.ie` exclusively to authenticated `Member` sessions.

## Files (6-File `GOLD_STANDARD` + `compose.oci.yaml`)

| File | Role |
|:--|:--|
| `compose.yaml` | Hardened non-root Bailo UI/API (`:8080`), MongoDB `7.0.14`, Redis `7.2.6-alpine`, and profiled MinIO |
| `compose.oci.yaml` | `arm1-oci` overlay attaching `bailo` to `newt_default` and `lakehouse_lakehouse` |
| `sidecar.yaml` | Non-root (`65532:65532`) read-only Locket sidecar hydrating secrets into `tmpfs` (`/run/secrets/locket`) |
| `secrets.env` | Canonical `infisical://dev-baile/bailo/*` secret references |
| `pangolin.yaml` | 6-label Pangolin private-resource discovery overlay |
| `blueprint.yaml` | Flat dual-site Pangolin EE blueprint (`${PANGOLIN_OCI_SITE_NICE_ID}` + `${PANGOLIN_SITE_NICE_ID}`) |
| `.env.example` | Non-secret local development defaults |
