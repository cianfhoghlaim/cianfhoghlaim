# housekeeping-sprawl-cleanup Specification

## Purpose
The convergence saga (`openspec/plans/2026-10-01-convergence-saga-v1.md`)
shipped features but deferred 18 months of accumulated housekeeping.
This spec captures the operational hygiene + code de-sprawl that the
repo needs to start Stage 8 fresh-slate with a clean baseline.

Per the 2026-10-30-housekeeping-sprawl-cleanup-v1 change (Umbrella 1 of
the 2026-10-30-platform-reset-saga-v1).

## ADDED Requirements

### Requirement: Tracked `.DS_Store` count is 0

The system MUST have zero tracked `.DS_Store` files (the 13 currently
tracked must be `git rm --cached` and the `.gitignore` line 53 must
remain). A new CI lint MUST fail any PR that re-adds a `.DS_Store`
to git's index.

#### Scenario: A developer accidentally stages a `.DS_Store`
- **GIVEN** a developer runs `git add .` on macOS without filtering
- **WHEN** the pre-commit hook runs
- **THEN** the staged `.DS_Store` is auto-removed and the commit proceeds without it

### Requirement: Root-level orphan files move to canonical homes

The system MUST NOT have orphan files at the repo root for which a
canonical package home exists. Specifically:
- `bilingual_concept_registry.py` → `meaisinfhoghlaim/alignment/`
- `cli.py` → `cianfhoghlaim/cli.py` (or the canonical package home)
- `_tmp_lint.sh` → `scripts/lint_skills.sh` (and promoted to the `core:lint:skills` mise task)

The skill-conformance checker MUST live at `scripts/lint_skills.sh`,
not at `_tmp_lint.sh` at the repo root.

#### Scenario: A new skill is added
- **GIVEN** a developer adds a new skill at `.agents/skills/<name>/SKILL.md`
- **WHEN** `mise run core:lint:skills` runs in CI
- **THEN** the skill passes the frontmatter conformance check (name matches dir, description ≥ 40 chars)

### Requirement: Working tree is clean after housekeeping

The system MUST have ≤ 10 dirty items in the working tree at the
end of this change (the 4 known CI files: `docs/baml/ai-that-works`,
`docs/cocoindex`, `docs/copilotkit`, `docs/marimo-examples` are
acceptable; everything else must be tracked or untracked-with-intent).

#### Scenario: A new session starts
- **GIVEN** an operator clones the repo after this change is merged
- **WHEN** they run `git status --short`
- **THEN** the output is ≤ 10 lines, all of which are pre-existing dirty CI files

### Requirement: `agents/adk/tools/retro_capture.py` stub is restored

The system MUST have a minimal `agents/adk/tools/retro_capture.py`
file (recreated as a stub if it disappeared) that re-exports
`MEDIA_LIBRARY` from `media_library.py` and points downstream code
to the new `media-intel` skill.

#### Scenario: Downstream code imports from `retro_capture`
- **GIVEN** an agent or tool imports `from agents.adk.tools.retro_capture import ...`
- **WHEN** the import runs
- **THEN** the stub provides the symbol (or raises a clear deprecation warning pointing to `media_library`)

### Requirement: `CHEATSHEET.md` references the new surfaces

The system MUST have entries in `CHEATSHEET.md` for:
- The `media-intel` skill (currently 0 mentions per the live grep)
- The `core:hydrate:curriculum` mise task

The cheat sheet is the 60-second operator quick path; missing
entries mean operators don't know about the new surfaces.

#### Scenario: A new operator reads `CHEATSHEET.md`
- **GIVEN** a new operator clones the repo and reads `CHEATSHEET.md`
- **WHEN** they look for the curriculum hydration CLI
- **THEN** they find the `core:hydrate:curriculum` entry and know to run it

### Requirement: Housekeeping status is visible

The system MUST provide a marimo notebook at
`notebooks/dashboards/housekeeping_status.py` AND a `mise run
core:housekeeping:status` task that both display:
- Dirty-tree item count
- Untracked `.DS_Store` count
- `__pycache__` count
- Change backlog by progress bucket

#### Scenario: An operator wants to know the housekeeping state
- **GIVEN** an operator wants to see the housekeeping baseline
- **WHEN** they run `mise run core:housekeeping:status` OR open the marimo notebook
- **THEN** they see the 4 numbers and can drill into each

### Requirement: `openspec validate --strict` passes

The system MUST pass `openspec validate 2026-10-30-housekeeping-sprawl-cleanup-v1 --strict`
before this change can be merged. The spec MUST have at least one
`#### Scenario:` block per `### Requirement:` block.

#### Scenario: A PR opens against main
- **GIVEN** a PR is opened for this change
- **WHEN** the CI workflow runs `openspec validate --strict`
- **THEN** the check passes
