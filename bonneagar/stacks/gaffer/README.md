# Gaffer

Large-scale entity and relation graph database (GCHQ Gaffer), managed via GitOps (`compose.yaml` + Locket `sidecar.yaml` + Pangolin `pangolin.yaml`).

## Deployment
- **Secrets**: Resolved via Locket from Infisical (`secrets.env`).
- **Ingress**: Exposed via Pangolin (`pangolin.yaml`).
