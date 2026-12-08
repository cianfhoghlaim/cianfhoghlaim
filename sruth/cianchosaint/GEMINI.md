# `sruth/cianchosaint` — OSINT, Cyber Defence & BIPP v2 Flow

## Scope & Intent
- British Isles defence, policing, cyber-security (HMGCC / CyberChef), and intelligence-oversight open-source data platform (`dlt_sources/`, `cocoindex_flows/`, `orchestration/`), plus British Isles Political Intelligence & Accountability (BIPP v2).
- Enforces strict public vs internal clearance surfaces for Garda, PSNI, and Met intelligence analytics.
- Private case/clearance vaults reside in `../../stedding/chosaint_vault` (gitignored symlink).

## Boundaries & Contracts
- **No cross-`sruth` imports**: Do not import directly from `sruth/{ciancheiltis,ciandlithe,tuatha,gemini_hackathon}`. Share contracts via root `packages/*`, `baml_src/sruth/cianchosaint/`, or `web/packages/*`.
- **Unified BAML & Infrastructure**: Schemas compile through root `baml_src/` (`baml-cli generate --from baml_src`); deployment stacks live in root `bonneagar/stacks/` (including active `openchamber`, `openclaw`, `hermes`, `bailo`, `gaffer`, `locket`, and `pangolin-site`).
- **Model Routing**: Use `Primary` in BAML and `MODEL_REGISTRY` in Python (AI Studio Gemini → Vertex AI Gemini → Local Unsloth Gemma 4).
