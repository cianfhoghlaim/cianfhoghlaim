# ciandlithe-dlt-sources-split Specification

## Purpose

This spec captures the **end state** that the Phase 3 carve-out (per parent change §21.1) must produce:

1. **Per-jurisdiction DLT sources** for the BI legal-system slice (WRC + UK statute + courts + tribunals + regulators + ombudsmen + law societies + bar councils + legal-aid bodies + coroners + health-service complaints bodies + claimant-representation clinics) live in `dlt_sources/ciandlithe/`.

2. **The `_cross/` base class** (`dlt_sources/ciandlithe/_cross/jurisdiction_pipeline_base.py`) re-exports `JurisdictionPipelineBase` from `cianfhoghlaim.dlt_sources.british_isles._cross.jurisdiction_pipeline_base` (per parent change §11). The ciandlithe copy is a stand-in until the cross-repo import surface is wired.

3. **The `common/` helpers** (`dlt_sources/ciandlithe/common/`) re-export the 4 canonical helpers (`endpoint_recovery`, `firecrawl_source`, `http_client`, `destinations_cianfhoghlaim`) from `cianfhoghlaim.dlt_sources.common`. The ciandlithe copy is a stand-in until the cross-repo import surface is wired.

4. **The 6 cascade contracts** (per parent change §15-§19 + the v2 plan §C.6) are wired into the ciandlithe CI/CD + the cross-repo mirror path.

## Requirements

### Requirement: Per-jurisdiction DLT sources live under `dlt_sources/ciandlithe/<cohort>/<sub-nation>/<source>.py`

The system SHALL organise the BI legal-system dlt sources into the `dlt_sources/ciandlithe/` namespace, mirroring the existing `dlt_sources/cianchosaint/<vertical>/<jurisdiction>/<source>.py` pattern.

#### Scenario: An agent adds a new DLT source for the Irish Courts Service

- **WHEN** the agent creates `dlt_sources/ciandlithe/ireland/courts/courts_ie_judgments.py` with a `@dlt.source` factory
- **THEN** the source is auto-importable via `from dlt_sources.ciandlithe.ireland.courts.courts_ie_judgments import courts_ie_judgments_source`
- **AND** the source's URL is verified against `dlt_sources/ciandlithe/common/osint_allowlist.yaml` by `mise run lint:license`

### Requirement: The `JurisdictionPipelineBase` re-export lives at `dlt_sources/ciandlithe/_cross/jurisdiction_pipeline_base.py`

The system SHALL re-export `JurisdictionPipelineBase` from `cianfhoghlaim.dlt_sources.british_isles._cross.jurisdiction_pipeline_base` via the `dlt_sources/ciandlithe/_cross/__init__.py` module. Until the cross-repo import surface is wired (deferred to a follow-up change), the ciandlithe local copy is the canonical reference.

#### Scenario: A ciandlithe DLT source extends `JurisdictionPipelineBase`

- **WHEN** the agent writes `from dlt_sources.ciandlithe._cross.jurisdiction_pipeline_base import JurisdictionPipelineBase`
- **THEN** the import succeeds via the local ciandlithe copy OR the cross-repo `cianfhoghlaim.dlt_sources.british_isles._cross.jurisdiction_pipeline_base` import (the canonical Phase 1.3 base class per parent change §11)
- **AND** the merged base class API surface is identical (same `__init__` signature + same `build_pipeline_resource()` override + same `run_smoke()` + same `abort_failed_load_packages()` + same `fail_pending_job_and_retry()` + same `_tenacity_retry_context()`)

### Requirement: The `common/` helpers re-export from cianfhoghlaim

The system SHALL re-export the 4 canonical helpers (`endpoint_recovery`, `firecrawl_source`, `http_client`, `destinations_cianfhoghlaim`) from `cianfhoghlaim.dlt_sources.common` via the `dlt_sources/ciandlithe/common/__init__.py` module. Until the cross-repo import surface is wired, the ciandlithe local copies are the canonical reference.

#### Scenario: A ciandlithe DLT source imports a common helper

- **WHEN** the agent writes `from dlt_sources.ciandlithe.common.endpoint_recovery import retry_with_jitter`
- **THEN** the import succeeds via the local ciandlithe copy OR the cross-repo `cianfhoghlaim.dlt_sources.common.endpoint_recovery` import
