# Capability: CIANDLITHE Priority-6 Representation

## ADDED Requirements

### Requirement: HITL Instagram Export Automation and Zero-Egress Ingestion
The system SHALL enforce a strict HTTPS Meta allowlist (`accountscenter.instagram.com`, `www.instagram.com`, `accountscenter.meta.com`), validate zip-slip safety during extraction, record SHA-256 receipts, fix Meta UTF-8-as-Latin-1 mojibake in DM JSON files, and ingest media/DMs/connections into `ciandlithe_private_instagram.*` with zero cloud egress.

#### Scenario: Unallowlisted URL or zip-slip archive is rejected
- **WHEN** `assert_allowed_instagram_url()` receives a non-Meta or HTTP URL, or `safe_extract_zip()` encounters `../`
- **THEN** the system SHALL raise `DisallowedDomainError` or `UnsafeArchiveError`

### Requirement: Offline Crypto Threat IOC Preservation and Dual-Track Quarantine
The system SHALL extract BTC/ETH/SOL wallet addresses and TXIDs strictly offline into `ciandlithe_private.case_crypto_threat_iocs` tagged `track_isolation = "CRIMINAL_HOLD"` and `safety_hold = True`, excluding them from Track A civil bundles.

#### Scenario: Criminal-hold IOC excluded from civil bundle index
- **WHEN** `build_priority6_representation_packs()` writes `04_dual_track_bundle_index.json`
- **THEN** `CRIMINAL_HOLD` artifacts and crypto threat IOCs SHALL appear strictly under `track_b_criminal_hold` and never under `track_a_civil`

### Requirement: Google Docs Legal Merge and Verifiable Email ISO Backfill
The system SHALL deduplicate and merge Google Docs/Takeout legal processing documents into `case_gdocs_documents` and `case_gdocs_sections`, and backfill undated `case_email_chronology` rows only from verifiable date tokens without fabricating dates.

#### Scenario: Undated email row receives provenance-tracked ISO date
- **WHEN** `backfill_email_iso_dates()` parses a row with a verifiable UK/IE date in `sent_at_raw` or filename
- **THEN** it SHALL populate `sent_at_iso` and record the backfill source
