# `dlt_sources/raw_files/`

> `raw_files/`: canonical file-based, personal-archive, local-archive, and removable external-drive DLT sources (superseding the retired `dlt_sources/filesystem/` and `dlt_sources/local_archive/` trees).

## Sources & Modules

- `leaving_cert_source.py` + `lc6_cross_check.py` — Leaving Certificate PDFs (`leaving_cert_source`, `lc5_documents`) routed exclusively through `MODEL_REGISTRY` (`select_ocr_backend`) and 3-tier Pydantic v2 + HF Transformers cross-checking (`ExtractSyllabusStructure` / `ExtractCurriculumSyllabus`).
- `external_drives.py` + `_external_drives.example.yaml` — General raw removable hard drives (`external_drives_source`): zero-local-copy manifest catalog in `raw_external_drives.{drive_scan_runs,drive_files}` + streaming `rclone` Plane-3 blob archive via [`../destinations/gdrive_rclone.py`](../common/destinations/gdrive_rclone.py) (`RcloneBlobDestination` / `raw_blob_gdrive`) for downstream per-`sruth/*` triage.
- `ios_backups.py` + `_ios_keybag.py` + `_ios_backups.example.yaml` — Generalized iPhone & iPad `MobileSync` backup (`<UDID>` & archived `<UDID>-YYYYMMDD-HHMMSS` snapshots, including `/Volumes/newvolume/{00008140-001611CC0102801C,00008112-000E28510CA3601E,00008112-000E28510CA3601E-20261120-012207}`) and `.ipsw` firmware DLT source (`ios_backups_source`). Supports pure-Python `BackupKeyBag` double-PBKDF2 + RFC 3394 + `AES-256-CBC` decryption, inner SQLite domain extraction (`Photos.sqlite` with WGS84 GPS retained by default, `NoteStore.sqlite`, `sms.db`, Safari, GoodNotes/App Documents), cross-snapshot longitudinal diffs, local `0600` zero-egress DuckDB, and Plane-3 `archive-crypt:` offload (see [`../../docs/IOS-IPADOS-BACKUP-AND-IPSW-INGESTION.md`](../../docs/IOS-IPADOS-BACKUP-AND-IPSW-INGESTION.md)).
- `local_archive/` (`local_documents_by_subject.py`, `local_education_documents.py`, `_local_documents_helpers.py`) — Consolidated local education PDF/Markdown archive ingestion (re-exported via legacy shims at `dlt_sources/local_archive/` and `dlt_sources/cultural_heritage/local_*`).
- `university_of_galway.py` + `uog_personal_archive.py` + `uog_personal_archive_figures.py` — UoG lecture/research archive and extracted figure manifests.
- `gemini_deep_research.py` + `gemini_corpus_source.py` + `email_inbox.py` — Gemini Deep Research exports (`_citation_extractor.py`), research PDF corpus (`gemini_corpus_source`), and mbox email ingestion (`email_inbox_source`).
- `google_takeout.py` + `takeout_v1.py` + `zotero.py` — Google Takeout and Zotero research library pipelines.
- `leabharlann_books.py` + `pdf_download_source.py` + `previews.py` — Read-only `leabharlann/` book metadata catalog and PDF preview utilities (never mutates `/Users/cianmacandeisigh/dev/leabharlann`).

## Status & Wiring

All curated `raw_files/` pipelines use `write_disposition="merge"` with deterministic content-hash / file-ID primary keys and are registered in [`../common/cli.py`](../common/cli.py) (`raw_external_drives`, `leaving_cert_lc6`, `author_archive_uog`, `author_archive_gemini`, `author_archive_takeout`, `leabharlann_books`, `leabharlann_zotero`, `leabharlann_takeout`, `leabharlann_email_inbox`).
