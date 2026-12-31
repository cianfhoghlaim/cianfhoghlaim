---
name: schema-codegen
description: "The schema-driven codegen pipeline that takes Pydantic v2 models in schemas_src/types.py and @structured_extractor callables in schemas_src/extractors/*.py as the source of truth and emits JSON Schema 2020-12 + Zod v4 contracts + Convex schemas + CopilotKit v2 actions + AG-UI event types + per-subject TanStack Start routes for all 60 subjects × 4 stages. Use when adding a new @structured_extractor function, wiring a new Pydantic v2 schema, generating CopilotKit actions for a subject, or building the per-subject web surface. Triggers: 'StructuredModel', 'Zod v4 schema', 'Convex schema', 'CopilotKit actions', 'AG-UI types', 'per-subject routes', 'codegen', 'schema-driven codegen', '60 subjects', 'schema:generate', 'pydantic-to-zod'."
---

# Schema-Driven Codegen Pipeline

> **The canonical Pydantic v2 (`schemas_src/`) → JSON Schema 2020-12 → Zod v4 → Convex → CopilotKit v2 → AG-UI 1.0 → TanStack Start pipeline.**

## Architecture & Current Status

The 5-step generator pipeline at `scripts/schema-codegen/` takes Python Pydantic v2 `StructuredModel` / `StructuredEnum` definitions in `schemas_src/types.py` and `@structured_extractor` callables in `schemas_src/extractors/*.py` as the single source of truth:

1. **Step 1 (`pydantic-to-zod.ts` + `export_json_schemas.py`)**:
   - Invokes `uv run python scripts/schema-codegen/export_json_schemas.py` to export every `StructuredModel` (`model.model_json_schema()`) and `StructuredEnum` from `schemas_src.types` (plus extractor counts from `schemas_src.extractors.EXTRACTORS`) into `web/packages/contracts/src/generated/pydantic-schemas.json`.
   - Updates `web/apps/cianfhoghlaim-nua/convex/codegen-manifest.json` using an **idempotent key-merged map (`${stage}:${subject}`)** — running for a single `--subject` safely merges into existing sibling entries without clobbering other subjects.
   - Feeds `@cianfhoghlaim/contracts` (Zod v4 schemas) and `@cianfhoghlaim/structured-output` (`StructuredOutputProcessor` browser/edge runtime).
2. **Step 2 (`convex-from-zod.ts`)**:
   - Emits per-subject Convex table schemas and type re-exports (`web/apps/cianfhoghlaim-nua/convex/<stage>/<subject>.ts` and `<subject>.types.ts`) filtered by `app + subject`.
3. **Step 3 (`copilotkit-actions.ts`)**:
   - Emits Hono backend CopilotKit routes (`web/hono-api/src/routes/copilotkit/<stage>/<subject>.ts`) and frontend action registries (`web/apps/cianfhoghlaim-nua/src/lib/copilotkit/<stage>/<subject>.ts`).
4. **Step 4 (`ag-ui-types.ts`)**:
   - Emits typed AG-UI 1.0 protocol event wrappers (`web/apps/cianfhoghlaim-nua/src/lib/ag-ui/<stage>/<subject>.ts`).
5. **Step 5 (`per-subject-routes.ts`)**:
   - Emits TanStack Start file-based per-subject landing and topic detail routes (`web/apps/cianfhoghlaim-nua/routes/<stage>/<subject>/{index,$topicId,AGENTS}.{tsx,md}`).

For **DuckLake / DuckDB analytical table schemas**, `scripts/schema-generate.ts` (`mise run data:schema:generate`) provides the complementary SQL-catalog → Zod codegen path into `web/packages/contracts/src/generated/`.

The entire pipeline is **idempotent** — running it twice on the same `schemas_src/` state produces byte-identical output.

## Quick Start

```bash
# Validate Python Pydantic v2 schemas and @structured_extractor contracts first
uv run python -m schemas_src.cli check

# Preview all 5 codegen steps without writing files
bun run scripts/schema-codegen/index.ts --dry-run

# Export JSON Schema 2020-12 + Zod v4 bundle and merged manifest only (Step 1)
bun run scripts/schema-codegen/index.ts --step 1

# Run for one subject (merges cleanly into codegen-manifest.json)
bun run scripts/schema-codegen/index.ts --subject mathematics --stage lc

# Run for one qualification stage
bun run scripts/schema-codegen/index.ts --stage lc

# Emit Zod v4 + AG-UI types for the ciandlithe litigation domain
bun run scripts/schema-codegen/index.ts --domain ciandlithe

# Run the full 5-step pipeline across all subjects
bun run scripts/schema-codegen/index.ts
```

## The 5 Sub-Generators

| Step | Script | Output |
|:--|:--|:--|
| 1 | `export_json_schemas.py` → `pydantic-to-zod.ts` | `web/packages/contracts/src/generated/pydantic-schemas.json` + Zod v4 schemas + `web/apps/cianfhoghlaim-nua/convex/codegen-manifest.json` |
| 2 | `convex-from-zod.ts` | `web/apps/cianfhoghlaim-nua/convex/<stage>/<subject>.ts` + `<subject>.types.ts` |
| 3 | `copilotkit-actions.ts` | `web/hono-api/src/routes/copilotkit/<stage>/<subject>.ts` + `web/apps/cianfhoghlaim-nua/src/lib/copilotkit/<stage>/<subject>.ts` |
| 4 | `ag-ui-types.ts` | `web/apps/cianfhoghlaim-nua/src/lib/ag-ui/<stage>/<subject>.ts` |
| 5 | `per-subject-routes.ts` | `web/apps/cianfhoghlaim-nua/routes/<stage>/<subject>/{index.tsx,$topicId.tsx,AGENTS.md}` |

## The 60-Subject Matrix

The pipeline covers 60 subjects × 4 stages:

- **14 LC subjects** (Mathematics, Chemistry, Physics, Biology, English, Gaeilge, French, History, Geography, Business, Accounting, Art, Music, Computer Science)
- **8 JC subjects** (Mathematics, English, Gaeilge, Science, History, Geography, French, Business)
- **9 GCSE subjects** (Mathematics, English Literature, English Language, Biology, Chemistry, Physics, History, Geography, Modern Foreign Languages)
- **15+ A-Level subjects** (Mathematics, Further Mathematics, Chemistry, Biology, Physics, English Literature, English Language, History, Geography, Psychology, Economics, Business, Politics, Sociology, Modern Foreign Languages)

Each subject wires:

- 8 `@structured_extractor` callables (`extract_curriculum_syllabus`, `extract_exam_paper_layout`, `extract_marking_scheme`, `extract_cross_linguistic`, `extract_syllabus_diagram`, `extract_learning_outcome`, `extract_key_term`, `extract_topic_graph`) backed by `StructuredModel` schemas in `schemas_src/types.py`
- 1 Convex table schema (`app + stage + subject` composite filter)
- 13 CopilotKit actions (`get_syllabus_topics`, `get_exam_papers`, `get_marking_schemes`, `get_topic_detail`, `get_cross_jurisdictional_equivalences`, `semantic_search`, `extract_syllabus_from_pdf`, `save_annotation`, `track_progress`, `get_study_plan`, `compare_curricula`, `get_glossary_term`, `extract_learning_outcome`)
- 1 AG-UI event types module (typed event wrappers + `RunAgentInput` + `Tools` interface + `Event` union)
- 1 TanStack Start landing route + 1 topic detail route + 1 per-subject `AGENTS.md`

## CLI Flags

| Flag | Description |
|:--|:--|
| `--subject <slug>` | Run for one subject (e.g. `--subject mathematics`) |
| `--stage <stage>` | Run for one stage (`lc` \| `jc` \| `gcse` \| `a-level`) |
| `--domain <domain>` | Domain target (`education` [default] \| `ciandlithe`) |
| `--step <1-5>` | Run a single step |
| `--dry-run` | Preview emitted paths without writing files |
| `--root <path>` | Override repository root |

## Key Sources

| Path | Role |
|:--|:--|
| `schemas_src/types.py` | Canonical Pydantic v2 `StructuredModel` & `StructuredEnum` definitions |
| `schemas_src/extractors/*.py` | Canonical `@structured_extractor` callables (`EXTRACTORS` registry) |
| `schemas_src/cli.py` | Schema CLI (`uv run python -m schemas_src.cli {status,lint,check,codegen,test,smoke}`) |
| `scripts/schema-codegen/export_json_schemas.py` | Exports `pydantic-schemas.json` from `schemas_src.types` |
| `scripts/schema-codegen/pydantic-to-zod.ts` | Step 1 — JSON Schema 2020-12 → Zod v4 + merged `codegen-manifest.json` |
| `scripts/schema-codegen/convex-from-zod.ts` | Step 2 — Convex table definitions & validators |
| `scripts/schema-codegen/copilotkit-actions.ts` | Step 3 — Hono + frontend CopilotKit v2 actions |
| `scripts/schema-codegen/ag-ui-types.ts` | Step 4 — AG-UI 1.0 17-event-type wrappers |
| `scripts/schema-codegen/per-subject-routes.ts` | Step 5 — TanStack Start per-subject routes |
| `scripts/schema-codegen/index.ts` | Pipeline orchestrator |
| `scripts/schema-generate.ts` | DuckLake / DuckDB catalog → Zod v4 contract generator |
| `scripts/schema-validate.ts` | CI drift gate validating generated contracts |

## Adjacent Specs

- [`schema-driven-codegen`](../../../openspec/specs/schema-driven-codegen/spec.md) — Canonical codegen contract
- [`per-subject-coverage`](../../../openspec/specs/per-subject-coverage/spec.md) — 60-subject matrix
- [`per-subject-agents`](../../../openspec/specs/per-subject-agents/spec.md) — 60 per-subject specialist agents
- [`tanstack-ai-agui-integration`](../../../openspec/specs/tanstack-ai-agui-integration/spec.md) — TanStack AI + AG-UI compliance
- [`web-monorepo-consolidation`](../../../openspec/specs/web-monorepo-consolidation/spec.md) — Consolidated web architecture
- [`centralized-model-registry`](../../../openspec/specs/centralized-model-registry/spec.md) — Model & schema registry

## Hard Rules

- **Never** edit generated files under `web/packages/contracts/src/generated/` by hand — update `schemas_src/` and re-run `bun run scripts/schema-codegen/index.ts`.
- **Never** add or modify a `StructuredModel` or `@structured_extractor` without running `uv run python -m schemas_src.cli check` and regenerating Step 1 (`bun run scripts/schema-codegen/index.ts --step 1`).
- **Never** reintroduce external DSL schema files or legacy codegen wrappers outside `schemas_src/*.py` and `pydantic-to-zod.ts`.

## Related Skills

| Skill | When to load |
|:--|:--|
| [`structured-output`](../structured-output/SKILL.md) | Python `cianfhoghlaim.structured_output` & browser `@cianfhoghlaim/structured-output` runtimes |
| [`structured-schema-sync`](../structured-schema-sync/SKILL.md) | Layer 7 schema validation & JSON Schema / Zod v4 parity checks |
| [`pydantic`](../pydantic/SKILL.md) | Pure Pydantic v2 modeling & Logfire OpenTelemetry instrumentation |
| [`centralized-registry`](../centralized-registry/SKILL.md) | Model & schema registries read by codegen |
| [`tanstack-start`](../tanstack-start/SKILL.md) | TanStack Start 1.0 file-based routing |
| [`cocoindex`](../cocoindex/SKILL.md) | CocoIndex v1.4 incremental embedding layer |
| [`agentic-frontend-frameworks`](../agentic-frontend-frameworks/SKILL.md) | TanStack Start + CopilotKit + AG-UI + Hono + Convex integration |
