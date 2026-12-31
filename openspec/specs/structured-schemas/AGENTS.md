> **Status:** Superseded by `2026-12-28-replace-structured-with-hf-transformers-and-pydantic-v1` (`schemas_src/` + `packages/structured-output/`).

# `structured-schemas` — Agent Routing

> The Pydantic v2 + HF Transformers schemas surface codifies the Pydantic v2 + HF Transformers ClientRegistry pattern for OCR ensemble fallback chains across the Cianfhoghlaim monorepo. It defines 2 invariants: the canonical Pydantic v2 + HF Transformers file layout (per the c...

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

- `openspec/specs/structured-schemas/spec.md` — the canonical spec
- `openspec/specs/repo-hygiene-agent-routing/spec.md` — the per-spec AGENTS.md convention

## Adjacent specs

- `openspec/specs/repo-hygiene-agent-routing/spec.md` — the per-spec AGENTS.md convention

## DO NOT

- Hand-edit this file (the generator will overwrite it). To customise,
  edit `openspec/specs/structured-schemas/spec.md` and re-run
  `uv run python scripts/sync/spec_agents.py`.

## Skill pointers

- `ccc` — for semantic code search across the spec's implementation
- `openspec` — for the spec change workflow

<!-- generated: 2026-08-25; do not hand-edit -->
