---
name: tuatha
description: |
  The British Isles Formative Assessment MMO (`sruth/tuatha/`).
  Covers the 8 NCCA Leaving Certificate subject realms, the dual-renderer
  client (`@tuatha/realm-canvas` 2.5D PixiJS v8 mobile/Chromebook default +
  `@tuatha/realm-3d` 3D Babylon.js chambers with FIBO PBR textures & 3D
  syllabus apparatus/infographic pedestals), the authoritative SpacetimeDB
  `tuath-game` module + `wgpu` `celtic-particle-system` / `celtic-shaders`
  Rust workspace, the Sol-inspired turquoise/gold `ANAM` companion swarm
  with the **1.5× Native Celtic Vernacular Multiplier** (`ga`/`gd`/`cy`/
  `gv`/`kw`/`br`/`sco`/`nrf`), the 5-rung Evidence Ladder & Statutory
  School Safeguarding Drawer, the 3 educational agents, the 4 BIEP
  hackathon features, and the 11-tool `media_intel` descriptor pipeline.
when_to_use: "tuatha sruth/tuatha British Isles Formative Assessment MMO PixiJS 2.5D Babylon.js 3D SpacetimeDB tuath-game wgpu particle-system ANAM Sol companion Pydantic v2 + HF Transformers DLT Dagster CocoIndex marimo"
---

# `tuatha` — The British Isles Formative Assessment MMO (`sruth/tuatha/`)

> **Canonical sub-project root**: `sruth/tuatha/` inside the Cianfhoghlaim monorepo (strict `sruth` isolation: never import from `sruth/gemini_hackathon`, `sruth/ciancheiltis`, `sruth/cianchosaint`, or `sruth/ciandlithe`).

## Active Architecture (Epic 06 Dual-Renderer + SpacetimeDB + `wgpu` + `ANAM`)

Per `openspec/changes/epic-06-sruth-tuatha-mmo-3d-and-media-intel` (which explicitly rejected the Oct-6 clean-break ADR):

1. **Dual 2.5D + 3D Client Surface (`tuatha/web/`)**:
   - **`@tuatha/realm-canvas` (2.5D PixiJS v8)**: Mobile & Chromebook default renderer with 8 subject palettes and 8 procedural particle emitter families.
   - **`@tuatha/realm-3d` (3D Babylon.js)**: Full 3D Celtic formative chambers consuming FIBO PBR texture sets, 3D syllabus apparatus/infographic pedestals (`mountSyllabusDiagramPedestal`), and orbiting Sol-inspired `ANAM` companion swarms (`spawnSolCompanionSwarm`, `resolveAnamFormationState`).
   - **`@tuatha/tuatha-ui` (TanStack Start / Router + React 19)**:
     - Per-subject `<RealmPage>` with live **Renderer Mode Switcher** (`2.5D PixiJS (Mobile / Chromebook Default)` ↔ `3D Babylon.js + ANAM Sol Swarm`), **Interactive Formative Chamber Panel** (inline apparatus/infographic SVG + rubric evaluation), **Jurisdiction & Native Celtic Language Selector** (`IE Gaeilge`, `WL Cymraeg`, `SC Gàidhlig`, `IM Gaelg`, `EN/Cornwall Kernewek`, `NI Gaeilge / Ulster Scots` granting **`1.5× ANAM Spirit Bonus`**), and **"Vis History & School Safeguarding"** drawer (`ProvenanceSafeguardingDrawer.tsx`) surfacing all 5 Evidence Ladder rungs.
     - Single-screen 4-pane Developer Workbench at `/dev/workbench` (`DevWorkbenchPage.tsx`).
   - **`tuatha/web/hono-api/routes.ts`**: Dynamic rubric keyword/step scoring (`POST /api/score`), syllabus-grounded tutor responses (`POST /api/agent/chat`), Evidence Ladder Gate G7 `provenance_sha256` validation, and `1.5×` Celtic vernacular `ANAM` reward calculation.

2. **SpacetimeDB & `wgpu` Rust Engine (`Cargo.toml` + `rust_crates/`)**:
   - **`tuath-game` (`rust_crates/stdb-modules/tuath-game/`)**: Authoritative SpacetimeDB 1.11+ WASM module hosting `player_progress`, `anam_companion_state`, and `player_runtime_state` tables plus reducers `award_anam_spirit` (enforcing G7 non-empty `provenance_sha256` + `1.5×` Native Celtic Vernacular Multiplier), `record_chamber_mastery`, `award_xp`, and `update_zone`. Matched 1-to-1 by `tuatha/api/spacetimedb_client.py` (with automatic offline fallback ledger).
   - **`celtic-shaders` & `celtic-particle-system` (`rust_crates/wgpu/`)**: WGSL compute (`PARTICLE_COMPUTE_SHADER`) & instanced billboard render (`PARTICLE_SHADER`) pipelines initialized via `ParticleSystem::init_gpu()`, `dispatch_compute()`, and `render()`, supporting `AnamFormation` (`AmbientCloak`, `ProtectiveBarrier`, `KineticSwarm`, `OghamGlyphProjection`, `ScoutWisp`), `AnamParticleConfig`, and `EmitterConfig::sol_krypton_dust_companion(...)` translating *Absolute Superman* Sol/Dust-of-Krypton swarm kinematics into Tuatha's turquoise (`#2DD4BF`) & Celtic gold (`#F59E0B`) `ANAM` palette.

3. **Agents, Asset Generation & Pipelines (`tuatha/`)**:
   - **8 NCCA Subject Specialists** (`tuatha/subjects/`): `mathematics`, `applied_mathematics`, `chemistry`, `geography`, `history`, `english`, `gaeilge` (6 tools including `review_gael_gramadach`), `computer_science`.
   - **3 Educational Agents** (`tuatha/agents/educational/`) + **4 BIEP Hackathon Agents** (`tuatha/agents/hackathon/`).
   - **11-Tool Media-Intel Descriptor Agent** (`tuatha/agents/media_intel/`): 6 Pydantic v2 + HF Transformers extractors (`from schemas_src import b`) + 5 corpus introspection tools, resolved via `MODEL_REGISTRY` with `shippable: False` enforced on every record.
   - **FIBO & Unsloth Local Endpoints** (`tuatha/asset_generation/`): VLM validation defaults to `unsloth/gemma-4-E4B-it-GGUF` on `http://localhost:8888/v1`; image generation defaults to `http://localhost:8890/v1` (with `/v1` normalization so `/v1/v1` never occurs).
   - **Data & Orchestration**: `google-adk>=2.16`, `cocoindex>=1.3.1` v1 Apps (`tuatha/cocoindex/anam/`), `dagster>=1.13.32` (`tuatha/dagster/`), and non-financial educational credential badges (`tuatha/badges/`).

## Quick Verification Commands

```bash
cd sruth/tuatha

# Python unit & boundary tests + hygiene gate
uv sync --extra dev
uv run pytest
uv run pytest tuatha/tests/
uv run python scripts/doctor.py

# Rust workspace tests & SpacetimeDB WASM compilation
cargo test -p cianfhoghlaim-shared-types -p celtic-shaders -p celtic-particle-system
cargo build -p tuath-game --target wasm32-unknown-unknown

# Web TypeScript & Vitest suite
cd tuatha/web && bun install && bun run --cwd apps/tuatha-ui test
```

## Hard Invariants (DO NOT Violate)

- **Strict `sruth` Isolation**: Never import from `cianfhoghlaim` sibling `sruth/*` apps (`gemini_hackathon`, `ciancheiltis`, `cianchosaint`, `ciandlithe`) inside `sruth/tuatha`.
- **Evidence Ladder Gate G7**: Never award mastery or `ANAM` Spirit without a non-empty `provenance_sha256` anchored to an official syllabus/exam PDF.
- **Non-Financial `ANAM` Spirit**: `ANAM` Spirit is an in-game formative mastery & Celtic-vernacular incentive currency powering companion formations — never a speculative financial token (`crypteolas` financial-token theming remains retired in favour of `tuatha/badges/` verifiable educational credentials).
- **Description-Only Media Corpus (`shippable: false`)**: Never commit copyrighted comic panels, animation frames, or game screenshots; all `MediaDescriptor` records enforce `shippable: False`.
- **No Hardcoded Model Strings in Routers/Agents**: Resolve models via `MODEL_REGISTRY` / `tuatha.models.resolve`.
