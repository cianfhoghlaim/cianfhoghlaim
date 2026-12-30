## ADDED Requirements

### Requirement: Offline Local PDF, Tesseract Image, Structured Data, and AV Forensic Extraction
The vault pipeline SHALL extract text spans locally from born-digital and scanned PDFs, images (`.png`, `.jpg`, `.jpeg`, `.webp`, `.heic`), and structured files (`.json`, `.csv`, `.xlsx`) without external network calls, and SHALL probe `.opus`, `.mov`, `.mp4`, and `.m4a` exhibits into `ciandlithe_private.case_av_forensic_inventory`.

#### Scenario: Structured JSON and XLSX files produce local multimodal spans
- **WHEN** `extract_structured_file_spans` processes a `.json`, `.csv`, or `.xlsx` exhibit
- **THEN** it returns deterministic `MultimodalSpan` rows with `is_ocr_required = False` and zero network calls.

#### Scenario: Audio and video exhibits populate AV forensic inventory
- **WHEN** `probe_vault_av_exhibits` scans a vault containing `.opus` or `.mov` exhibits
- **THEN** it records SHA-256, file size, filename timestamp hints, `ffprobe` duration/codec metadata when available, and `track_isolation` in `ciandlithe_private.case_av_forensic_inventory`.

### Requirement: Multi-Line PDF Date Recovery and Non-Email Template Hygiene
The email chronology pipeline SHALL purge non-email software-repo HTML template captures and recover verifiable dates from wrapped multi-line PDF headers, full PDF text, thread-sibling anchors, and PDF print metadata without fabricating timestamps.

#### Scenario: Wrapped Sent newline header date is recovered
- **WHEN** `backfill_email_iso_dates` processes a printed-email PDF row whose `sent_at_raw` is `'Sent:'` and whose next body line contains `'14 October 2025 11:23'`
- **THEN** it populates `sent_at_iso` with `'2025-10-14'` prefix and records verifiable provenance.

### Requirement: Eight-Section Exhibit-Cited Domain Proceeding Dossiers
The dossier builder SHALL render all 8 sections (posture/firewalls, limitation schedule, element-by-element proof & gap matrix, reconstructed timeline, cross-domain chains, dual-track exhibit & AV custody schedule, search queries, and phased Day 1–90 proceeding plan) across all 5 priority domain dossiers.

#### Scenario: Domain dossiers include all eight sections and exhibit citations
- **WHEN** `build_five_domain_master_dossiers` executes over a populated vault database
- **THEN** each of the 5 generated domain markdown files contains all 8 canonical sections with SHA-256 exhibit prefixes and phased proceeding plans.
