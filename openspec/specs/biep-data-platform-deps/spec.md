# biep-data-platform-deps Specification

## Purpose

Canonical surface for the Python BIEP data platform deps — the load-bearing deps that run the Dagster + CocoIndex + DLT + DuckDB + LanceDB + MotherDuck + Langfuse + Litellm + Google ADK + Pydantic v2 Structured Output stack. Covers version pinning policy + per-dep carets.

## Requirements

### Requirement: Python BIEP data platform deps pinned per the policy

The system SHALL pin the 12 canonical Python BIEP data platform deps in `pyproject.toml` (both repos) per the version policy (`>=X.Y,<X+1.0` caret, or `==X.Y.Z` exact for security-critical deps):

| Package | Pinned (caret range) | Rationale |
|---|---|---|
| dagster | `>=1.13,<2.0` | Bugfixes auto-flow within v1.x |
| dagster-dlt | `>=0.29,<1.0` | New releases follow the 0.x cadence |
| dagster-dbt | `>=0.29,<1.0` | New releases follow the 0.x cadence |
| cocoindex | `>=1.0.20,<2.0` | Bugfixes auto-flow within v1.x |
| structured-output-py | `>=0.223,<1.0` | Tracks the Pydantic v2 Structured Output language v0.x cadence |
| dlt | `>=1.30,<2.0` | Bugfixes auto-flow within v1.x |
| duckdb | `>=1.5.5,<1.6.0` | MotherDuck CLI minimum; v1.5.5 LTS |
| motherduck | `>=0.10,<1.0` | New releases follow the 0.x cadence |
| lancedb | `>=0.39,<1.0` | New releases follow the 0.x cadence |
| google-adk | `>=2.9.0,<3.0` | Bugfixes auto-flow within v2.x |
| langfuse | `>=4.7.0,<5.0` | Python SDK ≥4.7.0 for real-time ingestion |
| litellm | `>=1.102,<2.0` | LiteLLM rolling-window: 4 most recent minor lines |

#### Scenario: All 12 deps resolve at uv sync

- **WHEN** `uv sync` is run in either repo
- **THEN** all 12 deps SHALL resolve at the latest compatible version within their pinned range
- **AND** `python3 scripts/audit/audit_package_versions.py` SHALL show all 12 deps as `aligned`
