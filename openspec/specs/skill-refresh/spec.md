# skill-refresh Specification

## Purpose

Canonical surface for the skill version-header refresh — covering the 79 `.agents/skills/*/SKILL.md` files + the canonical refresh policy + the audit script + the canonical package→skill mapping.

## Requirements

### Requirement: All skills have updated version headers

The system SHALL keep the version header in each of the 79 `.agents/skills/*/SKILL.md` files up to date with the canonical PACKAGE-VERSIONS.md table.

#### Scenario: All 79 skills have version headers that match the canonical table

- **WHEN** `python3 scripts/audit/refresh_skill_versions.py` is run
- **THEN** the script SHALL report 0 stale skills (each skill's version header matches the canonical PACKAGE-VERSIONS.md entry for its corresponding package)

### Requirement: Skills have a "Version policy" section

The system SHALL add a "Version policy" section to each skill documenting:
- The canonical refresh cadence (per the Stage 7 monitoring workflow)
- The canonical command to refresh: `python3 scripts/audit/refresh_skill_versions.py`
- The canonical mapping: `scripts/audit/PACKAGE_TO_SKILL_MAP.md`

#### Scenario: Operator reads the Version policy section

- **WHEN** the operator inspects any skill's SKILL.md
- **THEN** the skill SHALL contain a "Version policy" section near the top

### Requirement: The refresh audit script is the canonical surface

The system SHALL provide `scripts/audit/refresh_skill_versions.py` as the canonical audit script that:
- Scans all 79 skills
- Compares each skill's version header against the canonical PACKAGE-VERSIONS.md entry
- Reports stale skills + suggested refresh actions

#### Scenario: Operator runs the refresh audit

- **WHEN** `python3 scripts/audit/refresh_skill_versions.py` is run
- **THEN** it SHALL print a per-skill status table (up to date / stale / unknown)
