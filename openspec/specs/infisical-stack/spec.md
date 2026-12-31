# infisical-stack Specification

## Purpose

Canonical surface for the Infisical secrets management stack — the source of truth for the `dev-baile` vault. Covers version pinning + the weekly release cadence policy.

## Requirements

### Requirement: Infisical pinned to v0.165.15

The system SHALL pin the Infisical container in `bonneagar/stacks/infisical/compose.yaml` to `infisical/infisical:v0.165.15` (the latest stable release).

#### Scenario: Infisical uses pinned v0.165.15 image

- **WHEN** the Infisical container starts
- **THEN** the container SHALL be running `infisical/infisical:v0.165.15` (the latest stable release)
- **AND** the `:v0.161.12` placeholder SHALL NOT appear as the default
