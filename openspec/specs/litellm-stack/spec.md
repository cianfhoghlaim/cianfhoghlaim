# litellm-stack Specification

## Purpose

Canonical surface for the Litellm LLM gateway stack — the OpenAI-compatible proxy that fronts the 4-tier provider chain (Unsloth Studio → Litellm → MiniMax → Gemini). Covers version pinning + the rolling-window policy.

## Requirements

### Requirement: Litellm pinned to v1.102.0

The system SHALL pin the Litellm proxy container in `bonneagar/stacks/litellm/compose.yaml` to `ghcr.io/berriai/litellm-database:v1.102.0` (exact pin).

#### Scenario: Litellm proxy uses pinned v1.102.0 image

- **WHEN** the Litellm proxy container starts
- **THEN** the container SHALL be running `ghcr.io/berriai/litellm-database:v1.102.0` (the canonical latest release)
- **AND** the `v1.97.0` placeholder SHALL NOT appear in the compose file

### Requirement: Litellm rolling-window policy documented

The system SHALL document the Litellm release-support policy in the canonical Litellm skill: *"LiteLLM will only actively support the four most recent stable minor lines."*

#### Scenario: User checks whether a Litellm version is supported

- **WHEN** a user asks "is Litellm v1.97 still supported?"
- **THEN** the Litellm skill SHALL reference the rolling-window policy and indicate that v1.97 is approaching EOL (4 lines behind the current latest)
