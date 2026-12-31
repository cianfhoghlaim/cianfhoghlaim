# Capability Spec: `tuatha-educational-mmo`

## Purpose
Unified British Isles & Celtic Formative Assessment MMO (`sruth/tuatha/`), consolidating the former `cianfhoghlaim-educational-mmo`, `tuatha-british-isles-mmo`, and `tuatha-platform` specs. Supports both 2D TanStack Start + Convex reactive quest surfaces AND active 3D Babylon.js + SpacetimeDB/wgpu multiplayer experimentation, backed by ADK 2 subject coordinators, FIBO bilingual asset generation, and CocoIndex gameplay media-intelligence.

## Requirements

### Requirement: Unified `sruth/tuatha` Architecture & Multi-Modal Engine Support
The system SHALL house all Túatha MMO agents, quest packs, FIBO asset pipelines, media-intel capture workflows, 2D Convex/TanStack apps, and 3D Babylon.js + SpacetimeDB/wgpu crates under `sruth/tuatha/`, consuming shared Pydantic v2 Structured Output contracts from `schemas_src/` and `MODEL_REGISTRY` (Gemini -> Vertex -> Unsloth Gemma 4).

#### Scenario: Dual 2D and 3D/Multiplayer Execution
- **WHEN** a learner or developer runs either the 2D TanStack Start/Convex quest client or the 3D Babylon.js + SpacetimeDB/wgpu experimental surfaces
- **THEN** both surfaces resolve formative mastery state, curriculum quest packs, and bilingual Celtic FIBO assets without cross-spec conflict.
