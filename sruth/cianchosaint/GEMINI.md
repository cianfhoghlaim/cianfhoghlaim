# `sruth/cianchosaint` — OSINT, Cyber Defence & BIPP v2 Flow

## Scope & Intent
- British Isles defence, policing, cyber-security (HMGCC / CyberChef), and intelligence-oversight open-source data platform (`dlt_sources/`, `cocoindex_flows/`, `orchestration/`), plus British Isles Political Intelligence & Accountability (BIPP v2).
- Enforces strict public vs internal clearance surfaces for Garda, PSNI, and Met intelligence analytics.
- Private case/clearance vaults reside in `../../stedding/chosaint_vault` (gitignored symlink).

## Boundaries & Contracts
- **No cross-`sruth` imports**: Do not import directly from `sruth/{ciancheiltis,ciandlithe,tuatha,gemini_hackathon}`. Share contracts via root `packages/*`, `schemas_src/`, or `web/packages/*`.
- **Unified Schemas & Infrastructure**: Pydantic v2 models live in root `schemas_src/` (`uv run python -m schemas_src.cli check`); deployment stacks live in root `bonneagar/stacks/` (including `paseo`, `adk-web`, `locket`, and `pangolin-site`).
- **Model Routing**: Use `StructuredClientRegistry` (`Primary`) in `packages/structured-output/` and `MODEL_REGISTRY` in Python (AI Studio Gemini → Vertex AI Gemini → Local Unsloth Gemma 4).
