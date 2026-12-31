# langfuse-stack Specification

## Purpose

Canonical surface for the Langfuse observability stack — the LLM tracing + prompt management + cost tracking layer. Covers version pinning + the Python SDK ≥4.7.0 requirement for real-time ingestion.

## Requirements

### Requirement: Langfuse Docker image pinned to v4.7.0

The system SHALL pin the Langfuse containers in `bonneagar/stacks/langfuse/compose.yaml` to `langfuse/langfuse:4.7.0` + `langfuse/langfuse-worker:4.7.0` (exact pins).

#### Scenario: Langfuse server uses pinned v4.7.0 image

- **WHEN** the Langfuse server + worker containers start
- **THEN** both containers SHALL be running `langfuse/langfuse:4.7.0` + `langfuse/langfuse-worker:4.7.0`
- **AND** the `:4` (major-only) placeholder SHALL NOT appear in the compose file

### Requirement: Langfuse Python SDK pinned to ≥4.7.0

The system SHALL pin the Langfuse Python SDK in `pyproject.toml` (cianchosaint) to `langfuse>=4.7.0,<5.0` (the lower bound is the real-time ingestion requirement; the upper bound is the v4 cycle).

#### Scenario: Real-time ingestion works

- **WHEN** a Langfuse trace is sent via the Python SDK
- **AND** the SDK version is ≥4.7.0
- **THEN** the trace SHALL appear in the Langfuse UI without the 15-minute delay that data from <4.7.0 SDKs experiences
