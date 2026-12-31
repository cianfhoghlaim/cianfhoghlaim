# garage-stack Specification

## Purpose

Canonical surface for the Garage S3-compatible object storage stack — the lakehouse blob layer. Covers version pinning + the no-breaking-changes migration policy from v2.3.

## Requirements

### Requirement: Garage pinned to v2.4.1

The system SHALL pin the Garage container in `bonneagar/stacks/lakehouse/compose.yaml` to `dxflrs/garage:v2.4.1` (the latest stable release).

#### Scenario: Garage uses pinned v2.4.1 image

- **WHEN** the Garage container starts
- **THEN** the container SHALL be running `dxflrs/garage:v2.4.1` (the latest stable release)
- **AND** the `:v2.3.0` placeholder SHALL NOT appear as the default
