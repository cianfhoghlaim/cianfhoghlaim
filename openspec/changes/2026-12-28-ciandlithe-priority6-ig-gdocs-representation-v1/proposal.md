# Proposal: CIANDLITHE Priority-6 Email, Instagram Export Automation, Google Docs Merge & Representation Packs v1

- **Change ID:** `2026-12-28-ciandlithe-priority6-ig-gdocs-representation-v1`
- **Realm / Flow:** `sruth/ciandlithe`
- **Created:** `2026-12-28`

## Why

Evidence for the 6 priority tracks (`qub_equality_act_nipso`, `uog_dean_of_students_and_mgo`, `belfast_bangor_repo_tracked`, `belfast_earlscourt_deposit_lockout_psni`, `willow_park_case`, and `eric_employer_breach`) is fragmented across multi-provider email exports, Instagram media (`instagram_output/` — 487 JPGs) and Meta JSON DM/connection exports, Google Docs legal processing drafts (`stedding/deep_research/gdrive_exports/` + `stedding/Takeout/Drive/`), and 62 undated chronology rows pulling `email_iso_timestamp_sla` below 95%.

## What Changes

1. **Automated HITL Instagram Export & Ingestion (`sruth/ciandlithe/dlt_sources/ciandlithe/instagram/`)**:
   - `_vault_instagram_accounts.example.yaml` (zero-secret template; live handles live strictly in gitignored `stedding/dlithe_vault/instagram_accounts.yaml`).
   - `instagram_browser_exporter.py`: strict HTTPS Meta domain allowlist (`accountscenter.instagram.com`, `www.instagram.com`, `accountscenter.meta.com`), Chrome CDP / per-account profile HITL request & download watcher (`~/Downloads/`), SHA-256 `.receipt.json` chain of custody, and zip-slip-safe archive extraction. Never automates passwords, CAPTCHAs, or 2FA.
   - `vault_instagram_export_source.py`: zero-egress `@dlt.source(name="ciandlithe_vault_instagram")` yielding `ig_export_jobs`, `ig_media_inventory` (487 JPGs + extracted media, SHA-256 deduped), `ig_dm_messages` (UTF-8-as-Latin-1 mojibake-fixed), and `ig_connections_contacts`.
2. **Google Docs Legal Merger & Email ISO Backfill**:
   - `gdocs_legal_merger.py`: merges `.md`/`.docx`/`.json`/`.pdf` drafts from `gdrive_exports/` and `Takeout/Drive/` with shingle dedup into `case_gdocs_documents` + `case_gdocs_sections`.
   - `email_iso_backfill.py`: re-parses undated `case_email_chronology` rows from verifiable header/filename/PDF text tokens without fabricating dates.
3. **Offline Crypto / Threat-to-Life IOC Preservation & Priority-6 Representation Packs**:
   - `crypto_threat_preservation.py`: 100% offline BTC/ETH/SOL/TXID extractor quarantined to `CRIMINAL_HOLD` + `safety_hold = True`.
   - `priority6_representation_builder.py`: generates 5-file dual-track solicitor-ready dossiers under gitignored `stedding/dlithe_vault/representation_packs/<case_id>/` plus `PRIORITY-6-CASE-PLANNING-MATRIX.md`.
4. **Statutory Tracks, CLI & Duck Triad SQL Presets**:
   - Adds `roi_domestic_abuse_safety_orders` and `cross_border_crypto_threat_preservation` to `litigation_reference_models.py` (`reference_only=True`, `automated_submission_allowed=False`).
   - Adds `ig-export-plan`, `ig-sync`, `merge-gdocs`, `backfill-email-iso`, `extract-crypto-iocs`, and `build-priority6-packs` stages to `vault_cli.py`.
   - Adds `ig_media_and_dm_overview` and `priority6_representation_readiness` presets to `ciandlithe_duck_triad.py`.

## Dependencies

`Blocked by: none`
`Affected repos: cianfhoghlaim`
