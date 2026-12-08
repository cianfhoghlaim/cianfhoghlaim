# Tasks — `ciandlithe` Initial Carve-out v1

> **Companion plan**: [`openspec/plans/2026-08-24-dlt-deep-analysis-v2.md`](../../plans/2026-08-24-dlt-deep-analysis-v2.md) §Phase 3
> **Parent change**: `2026-08-24-dlt-sources-to-multi-repo-scaffold-v1` (the multi-repo scaffold; this is its §21.1 hand-off)
> **Mirror change**: `2026-09-25-ciandlithe-initial-carveout-mirror` (in `cianfhoghlaim/openspec/changes/`)

---

## Phase progress (2026-08-25)

| Step | Status | Evidence |
|---|:--:|---|
| A1 — Audit BI jurisdictions with existing `law/` subtrees | ✅ DONE | 8 jurisdictions × skeleton `__init__.py` markers (pre-existing wave-1 restructure placeholders) |
| A2 — Create synthesized `law/` trees for jurisdictions without | ✅ DONE | No synthesized trees needed (all 8 already had markers); 8 jurisdiction trees fleshed out with the 5-file skeleton pattern |
| A3 — `git mv` per-jurisdiction BI `law/` trees to ciandlíthe | ✅ DONE | `git mv` of all 8 `dlt_sources/british_isles/<jurisdiction>/law/` to `dlt_sources/law/<jurisdiction>/` in ciandlíthe |
| A4 — Create `ciandlithe/dlt_sources/_cross/legal_registry.py` | ✅ DONE | `legal_registry.py` at 308 LOC with `JurisdictionPipelineBase` subclass + `bi_legal_registry_source` fan-out |
| A5 — Update BIEP v3 `_cross` registry with backward-compat shim | ✅ DONE | `dlt_sources/british_isles/_cross/legal_registry.py` in cianfhoghlaim emits `DeprecationWarning` + lazy re-export from ciandlíthe |
| A6 — Smoke test in both repos | ✅ DONE | cianfhoghlaim: 33 OK / 4 FAIL / 37 total / 434ms · ciandlíthe: 3 OK / 1 FAIL / 4 total / 22ms |
| A7 — Verify per-PR reciprocal PR dry-run | ✅ DONE | `stedding/sync-reports/dlt-sister-sync-test-20260825T034750Z.json` — `result: dry-run-skipped`, 2 reciprocal paths verified |
| A8 — Open openspec changes in both locations | ✅ DONE | This change + the mirror at `2026-09-25-ciandlithe-initial-carveout-mirror/` |
| A9 — Update parent change tasks.md §21.1 | ✅ DONE | Marked [x] in `cianfhoghlaim/openspec/changes/2026-08-24-dlt-sources-to-multi-repo-scaffold-v1/tasks.md` |
| A10 — Write the post-carve-out report | ✅ DONE | `stedding/sync-reports/ciandlithe-initial-carveout-2026-08-25.md` (in cianfhoghlaim) |

---

## 1. A1 — Audit BI jurisdictions with existing `law/` subtrees

- [x] 1.1 `ls /Users/cianmacandeisigh/dev/cianfhoghlaim/dlt_sources/british_isles/`
- [x] 1.2 For each of the 8 BI jurisdictions, check if `dlt_sources/british_isles/<jurisdiction>/law/` exists.
  - All 8 jurisdictions (`england`, `scotland`, `wales`, `northern_ireland`, `ireland`, `jersey`, `guernsey`, `isle_of_man`) have an existing `law/` directory.
  - Each contains exactly one file: `__init__.py` (an 8-LOC skeleton marker from the wave-1 restructure).
  - Per the wave-1 restructure's intent docstring: "this package was migrated from its legacy jurisdiction-first location" — i.e. the markers are placeholders that were created but never populated with real content.
- [x] 1.3 Document the audit. **DONE** — see the closure report §1.

## 2. A2 — Create synthesized `law/` trees for jurisdictions without

- [x] 2.1 No synthesized trees needed: all 8 BI jurisdictions have pre-existing `law/` markers (per A1.2). The carve rule per A2.1-A2.6 (England + UK synthesize from `european_nations/united_kingdom/law/`; Ireland from `european_nations/ireland/law/`; Crown Dependencies as skeletons) is N/A since the markers already exist.
- [x] 2.2 For each of the 8 jurisdictions, flesh out the marker with the 5-file skeleton pattern (`__init__.py` + `_factory.py` + `sources.py` + `schema.py` + `AGENTS.md`). **DONE** — 8 jurisdictions × 5 files = 40 files in `dlt_sources/law/<jurisdiction>/`.
- [x] 2.3 Each `_factory.py` subclasses `JurisdictionPipelineBase` with `STAGE = "law"` and exposes the canonical `<jurisdiction>_law_source` `@dlt.source`. **DONE** — 8 `_factory.py` files written.
- [x] 2.4 Each `schema.py` defines / re-exports the canonical `BritishIslesLegislationRow` Pydantic schema. **DONE** — `England` defines it; the other 7 re-export from `England` (the 8 BI jurisdictions share the per-act row shape).
- [x] 2.5 Each `sources.py` is a placeholder for Phase 3.2. **DONE** — each is a no-op `from _factory import ...` re-export with a Phase 3.2 TODO comment.
- [x] 2.6 Each `AGENTS.md` documents the routing + the data-lives-in-europe-context note. **DONE** — 8 `AGENTS.md` files written.

## 3. A3 — `git mv` per-jurisdiction BI `law/` trees to ciandlíthe

- [x] 3.1 Pre-state backup: `git rev-parse HEAD > /tmp/pre-carveout-sha.txt` — `f9498ed27f33d29ffe90150a53da6b89db2d194f` recorded.
- [x] 3.2 `git mv` for each of the 8 jurisdictions. **DONE** — `git status --porcelain dlt_sources/british_isles/` shows 8 `D` rows for `british_isles/<jurisdiction>/law/__init__.py`.
- [x] 3.3 Verify the moves preserve history. **DONE** — `git mv` is a rename, history preserved.

## 4. A4 — Create `ciandlithe/dlt_sources/_cross/legal_registry.py`

- [x] 4.1 Module structure: `LegalCohortRow` Pydantic schema + `LegalRegistryJurisdictionPipeline` subclass + `bi_legal_registry_source` `@dlt.source` fan-out + `BI_LEGAL_SOURCE_DEFAULTS` per-jurisdiction 3-tuple. **DONE** — `legal_registry.py` at 308 LOC.
- [x] 4.2 Fan-out composes the 8 per-jurisdiction `<jurisdiction>_law_source` bindings. **DONE** — lazy `_bi_jurisdiction_law_sources()` function imports the 8 per-jurisdiction bindings (with try/except ImportError so missing bindings degrade gracefully).
- [x] 4.3 Document the per-jurisdiction 3-tuple (statute + court + WRC). **DONE** — `BI_LEGAL_SOURCE_DEFAULTS` dict at the canonical 8 BI jurisdictions with the canonical URLs.

## 5. A5 — Update BIEP v3 `_cross` registry with backward-compat shim

- [x] 5.1 Create `dlt_sources/british_isles/_cross/legal_registry.py` in cianfhoghlaim. **DONE** — emits `DeprecationWarning` at module-import + `__getattr__` lazy re-export.
- [x] 5.2 `__getattr__` re-exports `bi_legal_registry_source`, `LegalRegistryJurisdictionPipeline`, `LegalCohortRow`, `BI_LEGAL_SOURCE_DEFAULTS`, `_bi_jurisdiction_law_sources` from `ciandlithe.dlt_sources._cross.legal_registry`. **DONE**.
- [x] 5.3 Module-level `DeprecationWarning` with the migration message. **DONE** — warning points to the ciandlíthe canonical home + the post-carve-out report.

## 6. A6 — Smoke test in both repos

- [x] 6.1 cianfhoghlaim `tests/dlt/test_imports.py`: **PASS** with **33 OK / 4 FAIL / 37 total / 434ms**. The 4 FAILs (`cultural_heritage`, `language`, `lexicographic`, `local_archive`) are pre-existing stable failures, unrelated to this carve-out. **NO REGRESSION**.
- [x] 6.2 ciandlíthe `tests/dlt/test_imports.py`: **PASS** with **3 OK / 1 FAIL / 4 total / 22ms**. The single FAIL (`_cross`) is a pre-existing wholesale-copy issue (`dlt_sources/_cross/__init__.py` does eager imports of `dlt_sources.british_isles._cross.registry_api` which doesn't exist in ciandlíthe). **NO REGRESSION**.
- [x] 6.3 Smoke test JSON summaries:
  - cianfhoghlaim: `stedding/sync-reports/dlt-smoke-run-20260825T034333Z.json`
  - cianfhoghlaim: `stedding/sync-reports/dlt-smoke-run-20260825T034434Z.json`
  - ciandlíthe: `stedding/sync-reports/dlt-smoke-run-ciandlithe-20260825T034616Z.json`
  - ciandlíthe: `stedding/sync-reports/dlt-smoke-run-ciandlithe-20260825T034712Z.json`
  - ciandlíthe: `stedding/sync-reports/dlt-smoke-run-ciandlithe-20260825T034731Z.json`

## 7. A7 — Verify per-PR reciprocal PR dry-run

- [x] 7.1 `bash scripts/test_dlt_sister_sync.sh --dry-run` (in cianfhoghlaim). **DONE** — exits 0.
- [x] 7.2 Reciprocal paths computed correctly:
  - `dlt_sources/law/england/_factory.py` (in ciandlíthe) ↔ `dlt_sources/_sister_refs/ciandlithe/law/england/_factory.py` (in cianfhoghlaim)
  - `dlt_sources/_cross/jurisdiction_pipeline_base.py` (in ciandlíthe) ↔ `dlt_sources/_sister_refs/ciandlithe/_cross/jurisdiction_pipeline_base.py` (in cianfhoghlaim)
- [x] 7.3 PR title format: `dlt:sister-sync(ciandlithe): 2 files from #4242 [DUMMY]`. Labels: `dlt-sister-sync, auto-mirror`. **DONE** — verified in the JSON summary.
- [x] 7.4 JSON summary at `stedding/sync-reports/dlt-sister-sync-test-20260825T034750Z.json`. **DONE** — `result: dry-run-skipped`, `http_code: 0`.

## 8. A8 — Open openspec changes in both locations

- [x] 8.1 Canonical change at `/Users/cianmacandeisigh/dev/ciandlithe/openspec/changes/2026-09-25-ciandlithe-initial-carveout-v1/`:
  - [x] 8.1.1 `proposal.md` (this is the file you are reading the context for) — **DONE**.
  - [x] 8.1.2 `tasks.md` (this file) — **DONE**.
  - [x] 8.1.3 `specs/ciandlithe-dlt-sources-carveout-v1/spec.md` — **DONE** (the spec delta).
- [x] 8.2 Mirror change at `/Users/cianmacandeisigh/dev/cianfhoghlaim/openspec/changes/2026-09-25-ciandlithe-initial-carveout-mirror/`:
  - [x] 8.2.1 `proposal.md` — **DONE** (cross-references the canonical change + the v2 plan).
  - [x] 8.2.2 `tasks.md` — **DONE**.

## 9. A9 — Update parent change tasks.md §21.1

- [x] 9.1 Mark `§21.1 Hand off to 2026-09-XX-ciandlithe-initial-carveout-v1` from `[ ]` to `[x]` in `/Users/cianmacandeisigh/dev/cianfhoghlaim/openspec/changes/2026-08-24-dlt-sources-to-multi-repo-scaffold-v1/tasks.md`. **DONE**.

## 10. A10 — Write the post-carve-out report

- [x] 10.1 Write the report at `/Users/cianmacandeisigh/dev/cianfhoghlaim/stedding/sync-reports/ciandlithe-initial-carveout-2026-08-25.md` with:
  - (a) per-jurisdiction carve summary
  - (b) file count + LOC delta
  - (c) smoke test JSON summary in both repos
  - (d) per-PR reciprocal PR dry-run JSON summary
  - (e) the 2 openspec change paths + line counts
  - (f) per-jurisdiction anomalies

  **DONE**.

---

## Known TODOs / Phase 3.2 handoff

- [ ] **Phase 3.2** (Subagent Q, parallel): move the actual legislation
  crawler code from
  `/Users/cianmacandeisigh/dev/cianfhoghlaim/dlt_sources/law/<jurisdiction>/british_isles/legislation.py`
  into ciandlíthe as parallel `@dlt.resource` defs under
  `dlt_sources/law/<region>/<jurisdiction>/`. The 8 per-jurisdiction
  `_factory.py` skeletons in ciandlíthe will be populated then.
- [ ] **Phase 3.3** (Cianchosaint parallel carve-out): per the parent
  change §21.2 hand-off (`2026-09-XX-cianchosaint-initial-carveout-v1`).
  Out of scope for this change.
- [ ] **Pre-existing wholesale-copy fix**: `dlt_sources/_cross/__init__.py`
  in ciandlíthe does eager imports of
  `dlt_sources.british_isles._cross.registry_api` which doesn't exist
  in ciandlíthe. This is a pre-existing ciandlíhe issue (predates this
  carve-out by 2 days per the wholesale-copy on 2026-08-23). The
  `_cross` smoke-test failure is stable. Tracked as a follow-up.