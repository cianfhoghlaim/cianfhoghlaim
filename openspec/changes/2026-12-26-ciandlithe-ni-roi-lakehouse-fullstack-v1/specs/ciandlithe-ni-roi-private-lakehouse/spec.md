## ADDED Requirements

### Requirement: Zero-Egress Three-Plane Storage and Tier-3 Inference Firewall

The system SHALL isolate all `ClearanceZone.PRIVATE_VAULT` artifacts, extracted spans, embeddings, graph episodes, and DuckDB/Iceberg tables derived from `stedding/dlithe_vault/` across three encrypted/self-hosted planes and SHALL block all egress to external cloud LLMs, MotherDuck, PlanetScale, Cloudflare, Convex Cloud, and unencrypted Google Drive.

#### Scenario: Zone-B BAML and Graphiti calls pin strictly to loopback Tier-3 Unsloth Gemma 4

- **GIVEN** a `PRIVATE_VAULT` artifact from `stedding/dlithe_vault/` is submitted for BAML labeling or Graphiti episode extraction
- **WHEN** the BAML client or `GraphitiMemoryStore` resolves its LLM and embedding endpoints
- **THEN** all LLM/VLM calls SHALL route exclusively to `UnslothVaultOnly` (`http://127.0.0.1:8888/v1` or private Pangolin `https://ai-vault.cianfhoghlaim.ie/v1` with `litellm-bunchloch` excluded) and System-1 (`http://127.0.0.1:8892/v1/systemone`, `trust_env=False`)
- **AND** zero fallback attempts SHALL be issued to Google AI Studio, Vertex AI, OpenAI, or MiniMax

#### Scenario: Private vault pipeline rejects cloud lakehouse destinations and blocks path-style public S3 ingress

- **GIVEN** a pipeline run or Dagster asset tagged `clearance_zone == "PRIVATE_VAULT"` and `bonneagar/stacks/lakehouse/blueprint.yaml` routing rules
- **WHEN** the destination resolver receives `motherduck` (`md:ciandlithe`), `cloudflare_r2`, `planetscale_ps5`, `convex_cloud`, `modal`, or `colab`, OR an external client requests `ciandlithe-private-vault` via virtual-host or path-style (`s3.lakehouse.cianfhoghlaim.ie/ciandlithe-private-vault/*`) public ingress
- **THEN** `enforce_private_vault_destination_firewall()` SHALL strip cloud tokens and raise `ZeroEgressViolationError`, root `lakehouse-s3` (`s3.lakehouse.cianfhoghlaim.ie`) SHALL reside in `private-resources:` with an explicit edge deny rule blocking `/ciandlithe-private-vault*` and `Host: ciandlithe-private-vault.*` on public ingress
- **AND** Plane 2 persistence SHALL write exclusively over loopback/WireGuard (`127.0.0.1:3900` / `127.0.0.1:8181/catalog`) to `ciandlithe-private-vault` and `ducklake_ciandlithe_private`

#### Scenario: Plane 3 Google Drive disaster-recovery backup enforces `rclone crypt`

- **GIVEN** `gdrive_rclone.py` is invoked with `allow_crypt_vault=True` for a `dlithe_vault` snapshot or blob directory
- **WHEN** the configured `rclone` remote is inspected prior to transfer
- **THEN** the runner SHALL verify `remote_type == "crypt"` (XSalsa20+Poly1305 content encryption and AES-EME filename/directory encryption keyed via Infisical `dev-baile/ciandlithe/*`) or raise `ZeroEgressViolationError`
- **AND** post-copy integrity SHALL be verified with `rclone cryptcheck --one-way`

### Requirement: Tamper-Evident Stage-0 Forensic Intake and Multimodal Span Extraction

The system SHALL prune embedded dev-environment noise during vault intake, deduplicate content-addressed exhibits via `case_artifact_sightings`, record an append-only SHA-256 hash-chain in `ciandlithe_private.case_custody_ledger`, and persist anchored page, bounding-box, and diarized ASR spans in `ciandlithe_private.case_multimodal_spans`.

#### Scenario: Embedded `.venv` trees are excluded and duplicate image blobs are deduplicated

- **GIVEN** `stedding/dlithe_vault/` contains nested legacy `.venv` directories and byte-identical image files across `instagram_output` and `politics_self`
- **WHEN** `mise run ciandlithe:vault:intake` executes
- **THEN** zero `.venv`, `__pycache__`, `node_modules`, or `.git` files SHALL enter `case_evidence_artifacts`
- **AND** byte-identical files SHALL share one canonical `sha256` exhibit identity with separate provenance rows in `case_artifact_sightings` and a verified `entry_hash` chain in `case_custody_ledger`

#### Scenario: Scanned PDFs, screenshots, `.html` emails, and AV exhibits produce anchored spans

- **GIVEN** image-only PDFs (`<20` native chars on pages 1–2), `.heic`/`.png`/`.jpg` screenshots, `.html` saved emails, and `.opus`/`.mov`/`.mp4`/`.m4a` recordings in `stedding/dlithe_vault/`
- **WHEN** `mise run ciandlithe:vault:extract-multimodal` executes
- **THEN** local OCR/VLM (`:5001`, `:8891`, `:8888` with `OCR_WEBHOOK_URL=""`) and local WhisperX diarized ASR SHALL populate `case_multimodal_spans` with `page_number`/`bbox_norm_json` or `[start_ms, end_ms]`/`speaker_label` anchors
- **AND** `case_email_chronology.sent_at_iso` non-null coverage SHALL reach at least `95.0%`

### Requirement: Northern Ireland Primary and ROI Cross-Border Litigation Matrix and Dual-Track Bundle Isolation

The system SHALL model Northern Ireland (primary) and Republic of Ireland (secondary/cross-border) causes of action, limitation deadlines, thin-skull disability causation links, and damages ledgers, and SHALL enforce strict isolation between civil `RCJ (NI) 1980 Order 24` bundles and sealed criminal-referral packs.

#### Scenario: Northern Ireland disability claims enforce DDA 1995 (NI) and NI Green Book brackets

- **GIVEN** a case or claim element with `jurisdiction_scope == "NI_PRIMARY"`
- **WHEN** statutory causes of action, limitation dates, and general damages brackets are evaluated
- **THEN** the validator SHALL apply the `Disability Discrimination Act 1995` (as amended in Northern Ireland), the `Protection from Harassment (NI) Order 1997`, the `Limitation (NI) Order 1989` (`3-year` personal injury / Art. 7 date-of-knowledge; `6-year` tort/contract; `3-month` OITFET / `6-month` County Court DDA), and the **NI Green Book (6th Edition)** (`GBP`)
- **AND** SHALL reject GB `Equality Act 2010` citations for `NI_PRIMARY` pleadings while simultaneously tracking ROI `2-year` personal-injury / `PIAB` stop-clock deadlines (`EUR`, Judicial Council PI Guidelines) on `CROSS_BORDER_NI_ROI` matters

#### Scenario: Order 24 civil bundle and PSNI/PPS criminal-referral pack enforce mutual contamination firewall

- **GIVEN** vault exhibits tagged across `TrackIsolation` (`CIVIL_PRIMARY`, `CRIMINAL_HOLD`, `SHARED_FACT`), `PrivilegeClass`, and `origin_source`
- **WHEN** the operator exports an NI High Court `Order 24` civil bundle and a sealed `PSNI/PPS` (or `Garda/DPP`) criminal-referral pack from `/ciandlithe/workbench`
- **THEN** zero `CRIMINAL_HOLD` items SHALL appear in `Order 24` Schedule 1 Part I (and `LEGAL_ADVICE_PRIVILEGE` / `LITIGATION_PRIVILEGE` / `WITHOUT_PREJUDICE` items SHALL be segregated into Part II without exposing privileged text)
- **AND** zero `OPPONENT_DISCOVERY_ORDER24` items or privileged civil-strategy records SHALL enter the sealed criminal-referral pack
- **AND** every export SHALL set `analyst_review_required = True` and SHALL provide zero automated court, tribunal, or police submission affordances

### Requirement: Private Pangolin 6-File GOLD_STANDARD Litigation Workbench Stack

The system SHALL provide a 6-file GOLD_STANDARD stack at `bonneagar/stacks/ciandlithe-workbench/` serving `/ciandlithe/workbench` and Marimo case-audit notebooks exclusively as Pangolin `private-resources` gated by WireGuard/Pangolin Site, PocketID passkey OIDC, and TinyAuth.

#### Scenario: `stack-doctor` validates `ciandlithe-workbench` with zero public resources

- **GIVEN** `bonneagar/stacks/ciandlithe-workbench/` contains `compose.yaml`, `sidecar.yaml`, `secrets.env`, `pangolin.yaml`, `blueprint.yaml`, and `.env.example` using Infisical `dev-baile` references and Locket `tmpfs` injection
- **WHEN** `mise run cic:stack-doctor` runs
- **THEN** all 6 GOLD_STANDARD files SHALL pass validation with zero plaintext secrets
- **AND** `blueprint.yaml` SHALL define `public-resources: {}` while restricting `dlithe.cianfhoghlaim.ie` and `dlithe-notebooks.cianfhoghlaim.ie` to `Admin` via PocketID + `tinyauth@file`
