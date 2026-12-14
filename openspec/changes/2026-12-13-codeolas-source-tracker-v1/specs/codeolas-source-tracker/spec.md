## ADDED Requirements

### Requirement: Source Catalog

The system SHALL keep a single catalog of tracked sources in `packages/codeolas/catalog/*.yaml`. Each entry SHALL have a globally unique `id`, a `kind` (`github_repo`, `docs_site`, `wikipedia_page`, `local_path` or `media_dir`), a `domain`, a `title` and a `locator`.

#### Scenario: Duplicate ids are rejected

- **GIVEN** two catalog files that both declare the id `github.o.r`
- **WHEN** `codeolas validate` runs
- **THEN** it SHALL exit non-zero and name the duplicate id

#### Scenario: Clipping paths must exist

- **GIVEN** a `wikipedia_page` entry with a `clipping:` path
- **WHEN** `codeolas validate` runs and the file does not exist
- **THEN** it SHALL exit non-zero and report the missing clipping

### Requirement: Private Sources Stay Local

Sources marked `private: true` SHALL only be of kind `local_path` or `media_dir`, SHALL never be fetched over the network, and SHALL NOT have content or diffs written to a non-local destination.

#### Scenario: Private network source rejected

- **GIVEN** a `wikipedia_page` entry with `private: true`
- **WHEN** the catalog is loaded
- **THEN** validation SHALL fail

#### Scenario: Redaction for MotherDuck

- **GIVEN** `CODEOLAS_DESTINATION=motherduck`
- **WHEN** a private media source is synced
- **THEN** only its fingerprint and file/byte counts SHALL be loaded

### Requirement: Change Detection

`codeolas sync` SHALL fetch each selected source, compare its fingerprint with the latest stored snapshot, and record a `new`, `updated` or `error` change. An unchanged fingerprint SHALL record no change.

#### Scenario: Idempotent re-sync

- **GIVEN** a completed sync
- **WHEN** `codeolas sync` runs again with no upstream changes
- **THEN** it SHALL report 0 new and 0 updated sources

#### Scenario: GitHub release headline

- **GIVEN** a `github_repo` whose latest release moved from `v1` to `v2`
- **WHEN** it is synced
- **THEN** the change headline SHALL contain `release v1 → v2`

### Requirement: Clipping Freshness

For a `wikipedia_page` with a `clipping:`, the snapshot SHALL record the clipping date and whether the page has been edited since then, listing up to 50 edits made since the clipping.

#### Scenario: Page edited since clipping

- **GIVEN** a clipping with `created: 2026-06-25`, and a latest revision dated after that
- **WHEN** the page is synced
- **THEN** `edited_since_clipped` SHALL be true and the report SHALL flag the page
