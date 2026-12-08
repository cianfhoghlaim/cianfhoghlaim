# Tasks: 2026-09-23-remove-students-union-from-ciandlithe-v1

## 1. Delete the SU package from ciandlithe

- [ ] **A1** `rm -rf agents/adk/students_union/`
- [ ] **A2** `rm notebooks/students_union_adk_case_studies.py`
- [ ] **A3** `rm notebooks/students_union_kcg_integration.py`
- [ ] **A4** `rm openspec/specs/ciandlithe-adk-students-union/spec.md`

## 2. Remove the SU references from ciandlithe's top-level files

- [ ] **B1** Edit `README.md` — remove the SU case-study references; keep the BLIP v1 framing
- [ ] **B2** Edit `AGENTS.md` — remove the SU agent references from the routing table
- [ ] **B3** Edit `LICENSE.md` — remove the SU-related licence clauses
- [ ] **B4** Edit `openspec/AGENTS.md` — remove the SU spec from the canonical specs list
- [ ] **B5** Edit `pyproject.toml` — verify no SU-only deps remain

## 3. Remove the SU mise tasks

- [ ] **C1** Edit `mise.toml` — delete the 3 SU-related tasks (`ciandlithe:adk:su-smoke-test` + `ciandlithe:adk:su-smoke-test-cross-repo` + any `ciandlithe:adk:su-baml-extract` task)
- [ ] **C2** `mise tasks ls | grep "adk:su-"` returns 0 matches

## 4. Validation

- [ ] **D1** `openspec validate 2026-09-23-remove-students-union-from-ciandlithe-v1 --strict` exits 0
- [ ] **D2** `git grep students_union` in ciandlithe returns 0 matches (except updated README/AGENTS/LICENSE pointers)
- [ ] **D3** `ls ciandlithe/agents/adk/students_union/` fails (dir removed)
- [ ] **D4** `ls ciandlithe/notebooks/students_union_*.py` fails (files removed)
- [ ] **D5** `ls ciandlithe/openspec/specs/ciandlithe-adk-students-union/` fails (dir removed)

## 5. Archive

- [ ] **E1** `mise run openspec:archive 2026-09-23-remove-students-union-from-ciandlithe-v1`
- [ ] **E2** `git commit -m "remove-students-union-from-ciandlithe-v1"` (per ciandlithe commit conventions)
- [ ] **E3** `git push origin 2026-08-27-kcg-rename-v1` (or the canonical ciandlithe branch)
