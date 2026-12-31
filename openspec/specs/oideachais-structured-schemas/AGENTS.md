> **Status:** Superseded by `2026-12-28-replace-structured-with-hf-transformers-and-pydantic-v1` (`schemas_src/` + `packages/structured-output/`).

# `oideachais-structured-schemas` — Agent Routing

> The oideachais Pydantic v2 + HF Transformers schemas surface covers the 9 Pydantic v2 + HF Transformers extraction templates for the 6 Irish Leaving Certificate priority subjects (Mathematics / Chemistry / Geography / Gaeilge / English / Computer Sci...

## Routing

Load this AGENTS.md when the parent spec (`./spec.md`) is in scope.
Use it to find the most relevant mise tasks + skills + adjacent files
without re-reading the full spec.

## Quick start

```bash
sync:all              # Run all 7 sync layers
lint:drift-docs              # Validate every AGENTS.md number claim
```

## Key sources

- `openspec/specs/oideachais-structured-schemas/spec.md` — the canonical spec
- `openspec/specs/repo-hygiene-agent-routing/spec.md` — the per-spec AGENTS.md convention

## Adjacent specs

- `openspec/specs/repo-hygiene-agent-routing/spec.md` — the per-spec AGENTS.md convention

## DO NOT

- Hand-edit this file (the generator will overwrite it). To customise,
  edit `openspec/specs/oideachais-structured-schemas/spec.md` and re-run
  `uv run python scripts/sync/spec_agents.py`.

## Skill pointers

- `ccc` — for semantic code search across the spec's implementation
- `openspec` — for the spec change workflow

<!-- generated: 2026-08-25; do not hand-edit -->
