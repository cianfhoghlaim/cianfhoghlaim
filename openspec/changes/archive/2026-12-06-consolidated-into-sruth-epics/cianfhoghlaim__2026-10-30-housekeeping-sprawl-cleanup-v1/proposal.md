# Change: 2026-10-30-housekeeping-sprawl-cleanup-v1

## Why

The convergence saga (`openspec/plans/2026-10-01-convergence-saga-v1.md`)
shipped 7 of 8 plans but the 18 months of accumulated housekeeping was
deferred. The working tree has ~509 dirty items (most not authored by
this session), 13 tracked `.DS_Store` files, 1,801 untracked `.DS_Store`
files, 2,000+ `__pycache__` dirs, 5 root-level orphan files, and 8
root-level orphan dirs. The 5 root-level files (`bilingual_concept_registry.py`,
`cli.py`, `__init__.py`, `_tmp_lint.sh`, plus the operator-personal
`cian_mac*/` dir) need to move to their canonical homes or be untracked.

The `agents/adk/tools/retro_capture.py` file disappeared mid-session
during the media-intel work and was never tracked. The new
`media_library.py` supersedes the retro tier, but downstream code that
imports from `retro_capture.py` would break without a minimal stub.

The convergence saga's documentation updates (C5) included
`CHEATSHEET.md` + `AGENTS.md` + `INDEXING_AND_COGNITION.md`, but the
saga didn't add the new `media-intel` skill + `core:hydrate:curriculum`
mise task to `CHEATSHEET.md`. The live grep returns 0 matches.

Without this change, the next session (Stage 8 fresh-slate) inherits
the same dirty state + missing stub + missing cheat-sheet entries, and
the housekeeping work keeps getting deferred.

This is Umbrella 1 of 4 in
`openspec/plans/2026-10-30-platform-reset-saga-v1.md`.

## What Changes

### Code — untrack + move (8 files)

- `git rm --cached` the 13 tracked `.DS_Store` files (verify `.gitignore`
  contains `.DS_Store` — it does, per the existing line 53)
- Move `bilingual_concept_registry.py` (root) → `meaisinfhoghlaim/alignment/bilingual_concept_registry.py`
  (the canonical home per the v6-era plan §20)
- Move `cli.py` (root) → `cianfhoghlaim/cli.py` (the canonical package
  import path; verify the `__main__.py:7` reference is updated)
- Move `_tmp_lint.sh` (root) → `scripts/lint_skills.sh` and promote to
  the `mise run core:lint:skills` task
- Verify `__init__.py` at root is empty (it is, per the live ls); `git rm` it
- Move `cognee-ingest-baml_schemas.py` (root) → `scripts/cognee-ingest-baml_schemas.py`
  if not already at the right home (verify)
- Untrack the `cian_mac*/` pattern (the operator-personal dir) via
  `.gitignore` (add `cian_mac*/` if not present; the `AI-Assisted UI_UX
  and IaC Integration.pdf` is also untracked; add `*.pdf` at the
  top level if not present)

### Code — recreate the missing stub (1 file)

- `agents/adk/tools/retro_capture.py` — minimal 30-line stub that
  re-exports `MEDIA_LIBRARY` from `media_library.py` (the canonical
  surface) + a deprecation comment pointing to `media_intel/SKILL.md`

### Docs — fill the gaps (2 files)

- `CHEATSHEET.md` — add 2 entries: the `media-intel` skill + the
  `core:hydrate:curriculum` mise task
- `AGENTS.md` — verify the `media-intel` row (added by the media-intel
  change) is still present (it is, per the live read)

### Notebooks — visibility (1 new)

- `notebooks/dashboards/housekeeping_status.py` — the marimo dashboard
  showing dirty-tree count, untracked `.DS_Store` count, `__pycache__`
  count, change backlog by progress bucket

### Tooling (1 file)

- `mise.toml` — add 2 new tasks: `core:housekeeping:status` (prints the
  same numbers as the marimo) + `housekeeping:autofix` (runs the safe
  subset: untrack DS_Store, clean __pycache__)

### Specs (1 new)

- `openspec/changes/2026-10-30-housekeeping-sprawl-cleanup-v1/specs/housekeeping-sprawl-cleanup/spec.md` —
  the 7 ADDED Requirements that this change enforces

## Impact

- **Affected code**: 8 files moved, 1 file recreated, 1 new dashboard,
  1 new CI task
- **Unblocks**: the next session's operator (Stage 8 fresh-slate) can
  start with a clean working tree + the missing stub
- **Non-goals**: no sister-repo lifts, no DLT schema renames, no BAML
  changes (those are Umbrellas 2, 3, 4)
- **Out of scope**: the 49 untracked `docs/google_examples/` + `docs/tanstack_ai/`
  dirs (operator-personal research; the operator moves them to `~/` or
  `.archive/` outside the working tree — not a git operation)
