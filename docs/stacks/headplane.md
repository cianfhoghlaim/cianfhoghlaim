# headplane

## Purpose for the Cianfhoghlaim project

Headplane is a web-based management interface for Headscale, the self-hosted Tailscale coordination server. It provides a graphical dashboard for managing nodes, users, ACL rules, and pre-auth keys — replacing the CLI-only workflow of Headscale with a browser UI.

## Why it stays in komodo/pangolin/infisical GitOps

Runs on bunchloch as part of the personal/utility fleet. Reproducible via the IaC bootstrap; no cianfhoghlaim project dependencies.

## Cross-references

- **Ops**: `bonneagar/stacks/headplane/` (the 6-file GOLD_STANDARD)
- **Code**: `cianfhoghlaim/<code-path>` (if any — see the linked Dagster assets / Pydantic v2 schemas (`schemas_src/`) / DLT sources)
- **IaC**: registered in `bonneagar/iac/komodo/deploy-stacks.ts` with tags `host:bunchloch` + `tier:personal-utility`
- - **Pangolin**: `https://hp.cianfhoghlaim.ie` (if exposed)

## Tags

- `host:bunchloch`
- `tier:personal-utility`
- `project:cianfhoghlaim` (if cianfhoghlaim-relevant)
