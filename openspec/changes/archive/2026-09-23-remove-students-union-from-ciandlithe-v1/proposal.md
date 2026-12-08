# Change: remove-students-union-from-ciandlithe-v1

## Why

The `agents/adk/students_union/` package in ciandlithe is
UoG-specific (5 SU specialist ADK agents + 1 root orchestrator +
5 pure-Python tools) and was misfiled in ciandlithe per the
case-study-sister design. Per the user's reverted-split directive
("our previous intent to split the monorepo up into more usable case
studies is reverted to prefer the monorepo structure"), the SU
package moves to
`agents/meaisinfhoghlaim/educational/students_union/` in cianfhoghlaim
and becomes the 13th specialist in the 12-agent fleet.

The 2 marimo notebooks + the SU spec + the 3 SU mise tasks also move
out. ciandlithe's BLIP v1 (British Isles Litigation Pipeline) work
stays — that's the legitimate civil-litigation mission per the
ciandlithe README.

## What Changes

### Code — deleted

- DELETE `agents/adk/students_union/` (entire dir; 14 files moved to
  cianfhoghlaim)
- DELETE `notebooks/students_union_adk_case_studies.py`
- DELETE `notebooks/students_union_kcg_integration.py`
- DELETE `openspec/specs/ciandlithe-adk-students-union/spec.md`
  (absorbed into cianfhoghlaim's `cianfhoghlaim-tertiary-pipeline`
  spec as the "Students' Union case studies" Requirement)
- DELETE the 3 SU-related mise tasks at `mise.toml` lines ~330-336
  (`ciandlithe:adk:su-smoke-test` +
  `ciandlithe:adk:su-smoke-test-cross-repo` +
  `ciandlithe:adk:su-baml-extract`)

### Code — modified

- UPDATE `README.md` — remove the SU case-study references; keep the
  BLIP v1 framing
- UPDATE `AGENTS.md` — remove the SU agent references from the
  routing table
- UPDATE `LICENSE.md` — remove the SU-related licence clauses (the
  SU content moves to BUSL-1.1 Cianfhoghlaim edition)
- UPDATE `openspec/AGENTS.md` — remove the SU spec from the canonical
  specs list
- UPDATE `pyproject.toml` — verify no SU-only deps remain
- UPDATE `mise.toml` — remove the 3 SU tasks

### Cross-repo

The SU package is already moved to cianfhoghlaim (per the umbrella
openspec change
`2026-09-23-consolidate-uog-tertiary-pipeline-v1`). This ciandlithe
change is the symmetric deletion. The 2 repos MUST be archived in
order:

1. **cianfhoghlaim archives the umbrella change FIRST** — so the
   receiving locations in
   `agents/meaisinfhoghlaim/educational/students_union/` exist
2. **ciandlithe archives this removal change SECOND** — so the SU
   code is cleanly deleted from ciandlithe

Per the openspec/AGENTS.md sister-repo convention at line 281.

## Out of scope (kept in ciandlithe)

- All BLIP v1 civil-litigation work (the legitimate ciandlithe mission
  per `README.md:5`)
- The 7 per-persona web apps (ciandlithe-self-rep + ciandlithe-wrc +
  ciandlithe-health-complain + ciandlithe-piab + ciandlithe-coroner
  + ciandlithe-inquest + ciandlithe-legal-aid)
- The civil-litigation DLT sources + BAML + CocoIndex infrastructure
- The LITELLM fallback chain
- The OSINT allowlist + license enforcement

## Dependencies

`Blocked by (soft): 2026-09-23-consolidate-uog-tertiary-pipeline-v1`
(the umbrella change in cianfhoghlaim; the receiving locations MUST
exist first per the cross-repo-sync convention).
`Affected repos: ciandlithe + cianfhoghlaim (cross-repo-consumer).`

## Verification

```bash
cd ~/dev/ciandlithe

# 1. Strict openspec validation
openspec validate 2026-09-23-remove-students-union-from-ciandlithe-v1 --strict
# Expected: exit 0

# 2. The SU package is gone
ls ciandlithe/agents/adk/students_union/
# Expected: No such file or directory

# 3. grep returns 0 matches for SU references (except in updated README/AGENTS/LICENSE pointers)
git grep students_union
# Expected: 0 matches (except in README.md + AGENTS.md + LICENSE.md which now
# point to cianfhoghlaim)

# 4. The 3 SU mise tasks are gone
grep "adk:su-" mise.toml
# Expected: 0 matches

# 5. The SU spec is gone
ls openspec/specs/ciandlithe-adk-students-union/
# Expected: No such file or directory
```
