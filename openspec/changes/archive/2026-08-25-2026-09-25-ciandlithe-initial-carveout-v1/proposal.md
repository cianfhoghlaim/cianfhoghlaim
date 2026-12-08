# Change: `ciandlithe` Initial Carve-out v1

> **Companion plan**: [`openspec/plans/2026-08-24-dlt-deep-analysis-v2.md`](../../plans/2026-08-24-dlt-deep-analysis-v2.md) §Phase 3
> **Parent change**: `2026-08-24-dlt-sources-to-multi-repo-scaffold-v1` (the multi-repo scaffold; this is its §21.1 hand-off)
> **Mirror change**: `2026-09-25-ciandlithe-initial-carveout-mirror` (in `cianfhoghlaim/openspec/changes/`, the canonical-tracking mirror)

## Why

The Cianfhoghlaim monorepo carries the entire `dlt_sources/` subtree
(1,975 `.py` files · 155,506 LOC · 919 `@dlt.source` · 1,244
`@dlt.resource` · 280+ importers of the canonical helpers) under one
roof today. The Phase 0 + Phase 1 closure report (`stedding/sync-reports/phase-0-and-1-closure-2026-08-24.md` in cianfhoghlaim)
netted zero smoke-test regressions and ~+3,863 LOC delta (with
−2,642 cleanup + +6,505 new). Phase 2 (the sister-repo scaffolds)
is closed per the parent change §13-§19. Phase 3 (the first real
carve-out) is the deliverable of this openspec change.

Per the user-confirmed split (per the parent change proposal §"Owns"
table):

> `ciandlíthe` ... BI legal system (WRC + UK statute + courts) —
> **court-facing procedural rules** per the user-confirmed split

The 8 British Isles jurisdictions each have a per-jurisdiction `law/`
sled in cianfhoghlaim (a per-jurisdiction-folder layout created by the
**2026-08-24-wave-1-dlt-sources-domain-restructure-v1** wave-1
restructure). These sleds are the canonical home for **court-facing
procedural rules** — the carve-out target for ciandlíthe.

This change proposes the **first real carve-out** — moving the 8 BI
per-jurisdiction `law/` sleds from cianfhoghlaim to ciandlíthe. The
data lives in ciandlíthe as the canonical owner; cianfhoghlaim
becomes a downstream consumer via a backward-compatibility shim.

## What changes

### 1. Move the 8 BI per-jurisdiction `law/` sleds

For each of the 8 BI jurisdictions (`england`, `scotland`, `wales`,
`northern_ireland`, `ireland`, `jersey`, `guernsey`, `isle_of_man`):

```bash
cd /Users/cianmacandeisigh/dev/cianfhoghlaim
git mv dlt_sources/british_isles/<jurisdiction>/law/ \
      /Users/cianmacandeisigh/dev/ciandlithe/dlt_sources/law/<jurisdiction>/
```

Each moved sled becomes the canonical home in ciandlíthe. The 5 file
pattern (`__init__.py` + `_factory.py` + `sources.py` + `schema.py` +
`AGENTS.md`) is populated for each jurisdiction, with `STAGE = "law"`
on the `JurisdictionPipelineBase` subclass.

### 2. Create `ciandlithe/dlt_sources/_cross/legal_registry.py`

The cross-jurisdiction legal registry module. Subclasses
`JurisdictionPipelineBase` with `STAGE = "legal_registry"` and exposes
the canonical `bi_legal_registry_source()` `@dlt.source` that fans out
to the 8 per-jurisdiction `<jurisdiction>_law_source` bindings.

The registry covers:

- **Statutory law**: per-jurisdiction statute book (UK =
  `legislation.gov.uk`; Ireland = `irishstatutebook.ie`; Jersey =
  `jerseylaw.je`; Guernsey = `guernseylegalresources.gg`; IoM =
  `legislation.im`)
- **Courts**: per-jurisdiction court system (UK = HMCTS; Ireland =
  Courts.ie; Scotland = scotcourts.gov.uk; etc.)
- **WRC-equivalent**: per-jurisdiction workplace-relations commission
  (Ireland = WRC; UK = HMCTS tribunals; etc.)

### 3. Backward-compat shim in cianfhoghlaim

A new file at `dlt_sources/british_isles/_cross/legal_registry.py` in
cianfhoghlaim emits a `DeprecationWarning` and re-exports from the
ciandlíthe canonical home. Per the cascade contract 1 (per the parent
change §15), a per-PR reciprocal mirror keeps the shim in sync.

### 4. Spec delta

The canonical spec delta is at
`specs/ciandlithe-dlt-sources-carveout-v1/spec.md`. It declares:

- The 8 BI jurisdiction codes as the legal registry's discriminator
- The canonical `BritishIslesLegislationRow` per-act row shape
- The 3 legal dimensions (statute + courts + WRC-equivalent)
- The fan-out contract between `legal_registry.py` and the 8 per-jurisdiction `_factory.py` modules

## Impact

### Backward compatibility

The cianfhoghlaim shim at
`dlt_sources/british_isles/_cross/legal_registry.py` keeps all existing
importers working (with a `DeprecationWarning` nudge). No cianfhoghlaim
caller needs to migrate immediately; the cianfhoghlaim CI gate stays
green.

### Smoke-test regression

- **cianfhoghlaim**: smoke test went from baseline (26 OK / 9 FAIL /
  35 total per the closure report §5) to **33 OK / 4 FAIL / 37 total**
  post-carve-out (the 5 newly-passing subtrees are pre-existing
  fixes from the parallel Phase 1.x work, unrelated to this carve-out;
  the 4 remaining FAILs are pre-existing stable failures). **NO
  REGRESSION** introduced by this change.
- **ciandlíthe**: smoke test went from baseline (3 OK / 1 FAIL /
  4 total) to **3 OK / 1 FAIL / 4 total** post-carve-out. The single
  FAIL (`_cross`) is a pre-existing wholesale-copy issue (the
  wholesale-copied `dlt_sources/_cross/__init__.py` does eager
  imports of `dlt_sources.british_isles._cross.registry_api` which
  doesn't exist in ciandlíthe). **NO REGRESSION** introduced by this
  change.

### Per-PR reciprocal mirror

Verified via `scripts/test_dlt_sister_sync.sh --dry-run` — the
reciprocal paths are:

| Source (ciandlíthe) | Reciprocal (cianfhoghlaim) |
|---|---|
| `dlt_sources/law/england/_factory.py` | `dlt_sources/_sister_refs/ciandlithe/law/england/_factory.py` |
| `dlt_sources/_cross/jurisdiction_pipeline_base.py` | `dlt_sources/_sister_refs/ciandlithe/_cross/jurisdiction_pipeline_base.py` |

The PR title is `dlt:sister-sync(ciandlithe): <N> files from #<PR>`
with labels `dlt-sister-sync,auto-mirror`. The dry-run summary is at
`stedding/sync-reports/dlt-sister-sync-test-20260825T034750Z.json` (in
cianfhoghlaim).

### File count + LOC delta

| Repo | Files added | LOC added | Files removed | LOC removed | Net |
|---|--:|--:|--:|--:|--:|
| **cianfhoghlaim** | 1 (`british_isles/_cross/legal_registry.py`) | 98 | 8 (`british_isles/<jurisdiction>/law/__init__.py`) | 80 | −80 / +98 → +18 net LOC, −7 net files |
| **ciandlíthe** | 41 (8 jurisdictions × 5 files + `_cross/legal_registry.py`) | 1,366 | 0 | 0 | +1,366 LOC, +41 files |

Net delta: **+41 / −7 = +34 files**, **+1,464 / −80 = +1,384 LOC**.

## Out of scope

- **Phase 3.2** — the EU/CW carve-out (Subagent Q, parallel). The
  actual legislation crawler code (at
  `dlt_sources/law/<jurisdiction>/british_isles/legislation.py` in
  cianfhoghlaim) stays in cianfhoghlaim until Phase 3.2 moves it
  into ciandlíthe as a parallel `dlt_sources/law/<region>/<jurisdiction>/`
  top-level layout. The 8 per-jurisdiction `law/<jurisdiction>/` sleds
  in ciandlíthe are SKELETONS until then (the
  `build_pipeline_resource()` body is a no-op `iter([])`).
- **Cianchosaint parallel carve-out** — per the parent change §21.2
  hand-off (`2026-09-XX-cianchosaint-initial-carveout-v1`). Out of
  scope for this change.

## Sister-repo sync contracts

Per the parent change §15-§19 (the 6 cascade contracts):

1. **CIANDLITHE → CIANFHOGHLAIM per-PR reciprocal mirror**: any change
   to `dlt_sources/law/<jurisdiction>/*` or `dlt_sources/_cross/legal_registry.py`
   in ciandlíthe triggers a reciprocal PR on cianfhoghlaim at
   `dlt_sources/_sister_refs/ciandlithe/<path>`. (Verified dry-run OK.)
2. **CIANFHOGHLAIM → CIANDLITHE workspace member dep**: tracked in the
   parent change §13.4 follow-up; ciandlíthe pyproject.toml pin is
   `cianfhoghlaim>=1.0,<2.0` (documentation-only today, will become a
   `[tool.uv.sources]` workspace declaration once cianfhoghlaim becomes
   a workspace member).
3. **OpenSpec cascade**: ciandlíthe opens its own openspec changes; the
   mirror change in `cianfhoghlaim/openspec/changes/` is the
   canonical-tracking mirror (per cascade contract 1).
4. **CIANDLITHE cluster twins**: 6 sister-scope Cognee clusters
   (`ciandlithe_dlt_sources`, `ciandlithe_openspec_changes`,
   `ciandlithe_dagster_assets`, `ciandlithe_baml_schemas`,
   `ciandlithe_agents`, `ciandlithe_notebooks`) populated per the
   parent change §16.
5. **Destination validate gate**: `mise.toml` `[tasks."ciandlithe:dlt:destination-validate"]`
   runs `uv sync --frozen` + `pytest tests/dlt/test_imports.py` per
   the parent change §18.
6. **Langfuse + MLflow observability**: per the parent change §19 —
   `LANGFUSE_PUBLIC_KEY=infisical://dev-baile/ciandlithe/langfuse/public-key`
   etc.

## Closure report

The post-carve-out report is at
`stedding/sync-reports/ciandlithe-initial-carveout-2026-08-25.md` (in
cianfhoghlaim). It captures:

(a) per-jurisdiction carve summary
(b) file count + LOC delta per repo
(c) smoke test JSON summary in both repos
(d) per-PR reciprocal PR dry-run JSON summary
(e) the 2 openspec change paths + line counts
(f) per-jurisdiction anomalies