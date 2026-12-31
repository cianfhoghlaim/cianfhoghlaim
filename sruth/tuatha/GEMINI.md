# `sruth/tuatha` — Formative Assessment MMO & Media-Intel Flow

## Scope & Intent
- Canonical implementation of `openspec/specs/tuatha-educational-mmo/spec.md`: British Isles Formative Assessment MMO combining 2D Convex/TanStack web surfaces with **active Babylon.js 3D rendering and SpacetimeDB / `wgpu` Rust crates** for multiplayer and 3D experimentation.
- Houses `tuatha_media_intel/` and FIBO visual asset pipelines unified from previous top-level directories and `tuatha-clean`.

## Boundaries & Contracts
- **Active 3D/Rust Engines**: Do **not** remove or archive Babylon.js packages or SpacetimeDB / `wgpu` Rust crates (ADR `spacetimedb-babylonjs-adr-clean-break-v1` was explicitly rejected).
- **Cloud & Self-Hosted Profiles**: Keep GCP Cloud Run + OTLP ADK telemetry functional as an opt-in cloud profile alongside `bonneagar/` (`bunchloch` + `arm1-oci`).
- **No cross-`sruth` imports**: Do not import directly from `sruth/{cianchosaint,ciancheiltis,ciandlithe,gemini_hackathon}`; consume curriculum contracts via root `schemas_src` / `@cianfhoghlaim/contracts` and `@cianfhoghlaim/*` packages.
