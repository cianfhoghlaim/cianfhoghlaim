# CIANDLITHE Civil-Suit Evidence Engineering & Deep Research Brief

> **Document Purpose**: A single, self-contained, cloud-safe, PII-free technical and procedural brief designed to be uploaded directly to **`gemini.google.com` Deep Research** to ground legal, evidentiary, and data-engineering research.
>
> **Not Legal Advice**: This document frames technical architecture and research questions only. It is not legal advice and does not substitute for a qualified solicitor or barrister in the relevant jurisdiction.

---

## 1. Context & Privacy Boundary Note

- **Zero raw personal evidence included**: This brief contains **no** raw personal evidence, **no** real names of individuals or accused parties, **no** medical records, **no** email bodies, **no** case reference numbers, **no** secrets/tokens, and **no** files or excerpts from the air-gapped private vault (`stedding/dlithe_vault/` or any other `stedding/` directory).
- **Only high-level framing is used**: All references to the underlying dispute are intentionally limited to the claimant's own high-level framing: a civil suit for damages against a former CEO whose conduct harmed the claimant's disability, alongside a secondary need to preserve relevant material for potential submission to a criminal investigation involving dangerous criminal associates.
- **Air-gapped processing rule**: Under the repository's privacy and governance rules, private vault evidence lives in gitignored local storage (`stedding/dlithe_vault/`) and **must never** be committed to Git or sent to external cloud services (including `gemini.google.com` or cloud LLM APIs). Any processing of raw vault documents must run exclusively on **Tier-3 Local Unsloth Studio Gemma 4** (`http://127.0.0.1:8888/v1`, `unsloth/gemma-4-26B-A4B-it-GGUF` / `gemma-4-e4b`).
- **Optional local placeholders**: Section 7 provides a blank template checklist for details the claimant may fill in **locally only** (for review with a solicitor or using local Tier-3 Gemma 4 on `:8888`). Only *redacted, anonymized, non-identifying* summaries reviewed for privilege and safety should ever leave the local vault.

---

## 2. Executive Summary — User Goal

### Primary Objective: Civil Suit for Damages (Disability Harm)
Organize, verify, and structure existing evidence held in the local private vault (`stedding/dlithe_vault/`) using **CIANDLITHE** data-engineering pipelines to prepare a litigation-ready **civil suit for damages** against a **former CEO** whose conduct caused or exacerbated harm to the claimant's **disability**. Key outcomes for the civil track:
- Provenance-tracked, SHA-256-hashed inventory of all documentary, email, and media artifacts.
- Chronological timeline and reconstructed correspondence threads linking events, statutory/procedural notices, and third-party communications.
- Structured mapping between disability context / medical baseline, alleged breaches/conduct, causation, and recoverable heads of damages (special, general, aggravated/exemplary, care/accommodation costs, and interest).
- Human-reviewed Schedule of Evidence and discovery/disclosure bundle readiness.

### Secondary Objective: Safe Criminal-Investigation Preservation & Potential Referral
Preserve and package relevant evidence in a forensically sound, chain-of-custody-friendly manner suitable for **potential submission to a criminal investigation** (involving **dangerous criminal associates**), **without** allowing the criminal track to derail, delay, or contaminate the civil-suit preparation.

Key boundary issues that Deep Research must address:
- **Parallel proceedings & sequencing**: Whether civil proceedings should be issued first, stayed, or run in parallel with a criminal investigation/prosecution, including limitation-period protection (e.g., protective writs/plenary summons or statutory applications where applicable).
- **Evidentiary contamination & disclosure risk**: Preventing premature civil discovery/disclosure from exposing criminal-investigation lines, confidential witnesses, or safety-sensitive material to the former CEO or dangerous associates.
- **Safety & witness protection**: Practical risk controls when handling evidence connected to dangerous criminal associates (restricted-access bundles, pseudonymisation, redaction of addresses/locations/identifiers, and secure solicitor-mediated handover).
- ***Sub judice* & prejudice**: Avoiding public or improper statements that could prejudice an active criminal investigation or fair trial rights.
- **Privilege & confidentiality**: Protecting legal professional privilege, litigation privilege, and without-prejudice settlement communications across both tracks, plus avoiding inadvertent waiver when disclosing material to law enforcement or regulators.

---

## 3. CIANDLITHE as a Subsystem of CIANFHOGHLAIM

### Monorepo Placement & Manifest Identity
- **CIANDLITHE** (*Ciandlíthe* = "distant laws / far statutes") lives at `sruth/ciandlithe/` as a **Tier-3 bounded domain vertical** inside the **`cianfhoghlaim`** monorepo.
- Metadata from `subapp_manifest.yaml`:
  - `pace_layer: quarterly`
  - `deployment_target: private_cloud`
  - `licence: BUSL-1.1-v2-ciandlithe`
- **Hard architectural boundaries**:
  - Zero cross-`sruth` Python imports — `sruth/ciandlithe` never imports from sibling verticals (`sruth/cianchosaint`, `sruth/ciancheiltis`, `sruth/tuatha`, `sruth/gemini_hackathon`).
  - `leabharlann/` is a strictly read-only research corpus worktree.
  - Private litigation vaults reside in gitignored `stedding/dlithe_vault/` (older docs also mention `stedding/private_case_evidence/`).

### Shared Monorepo Substrate (Tier 1)
`sruth/ciandlithe` reuses shared root infrastructure rather than duplicating platform plumbing:
- Shared packages: `model-registry`, `fleet`, `theming`, `agui-bridge`, `observability`, `dlt-common`, `auth`, `structured-output`, `ui-kit`, `db`.
- Shared Pydantic v2 + HF Transformers root: `schemas_src/sruth/ciandlithe/` and `_shared_sruth_types.py` (symlinked from `sruth/ciandlithe/schemas_src`).
- Unified web frontend: `web/apps/cianfhoghlaim-nua` with routes under `/ciandlithe/{self-rep,wrc,health-complain,piab,coroner,inquest,legal-aid}`.
- Secrets management: Infisical (`dev-baile` vault).

*(Documentation drift note: Current `README.md` and `GEMINI.md` describe the consolidated monorepo with a 3-tier model chain and unified `web/apps/cianfhoghlaim-nua` routes. Older docs—`AGENTS.md`, `docs/USAGE-GUIDELINES.md`, and `docs/HOW-BRITISH-ISLES-LITIGATION-ENTITIES-USE-CIANDLITHE.md`—still mention a legacy 4-tier Unsloth-primary chain on `:8889` and 7 standalone `web/apps/ciandlithe-<persona>/` apps.)*

### Intended Legal/Litigation Scope & Bounded Separation
- **BLIG v1 / BLIP v1**: Defensive OSINT civil, administrative, and appellate litigation preparation across the Republic of Ireland (ROI), the UK (England, Wales, Scotland, Northern Ireland), and Crown Dependencies (Jersey, Guernsey, Isle of Man).
- **7 Public-Law Cohorts**: (1) civil-litigation forms, (2) medical malpractice/clinical negligence, (3) personal injury/PIAB/NHS-litigation, (4) WRC/Employment Tribunal, (5) HSE/NHS complaints, (6) statutes/SIs/court rules, and (7) court judgments/tribunal decisions.
- **Public-source pipeline**: DLT ingestion → Pydantic v2 + HF Transformers typed extraction → CocoIndex v1 embeddings → LanceDB + DuckLake + MotherDuck (`md:ciandlithe`) → RAGAS (`ragas>=0.3.0`) + MLflow 3 evaluation → downloadable PDF/JSON dossiers for manual review.
- **Civil vs. criminal separation across verticals**: CIANDLITHE itself does **not** define an internal criminal-evidence pipeline. Architectural separation is enforced at the bounded-vertical level:
  - **`sruth/ciandlithe`**: Civil, administrative, and appellate litigation preparation for claimants and registered clinics.
  - **`sruth/cianchosaint`**: Law-enforcement evidence collection, defence, policing, and intelligence oversight for public-sector analysts (e.g., Garda, PSNI, MoD, MET).

### Security, Privacy & Governance Rules
- **Air-gapped vault / zero-egress Tier-3 inference**: Private vault corpora in `stedding/{identity,dlithe_vault,chosaint_vault}/` are gitignored, never committed, and never sent to external cloud APIs. They route exclusively to **Tier-3 Local Unsloth Studio Gemma 4** (`gemma-4-26b-a4b` / `gemma-4-e4b` at `http://localhost:8888/v1`), designated for *"Local-first extraction, private vault processing, zero egress."*
- **OSINT ceiling** (`LICENSE.md §3.8, §5.1`): External ingestion is restricted to URLs listed in `dlt_sources/ciandlithe/common/osint_allowlist.yaml` and validated by `mise run lint:license`. Every Pydantic v2 + HF Transformers schema and FunctionTool enforces `osint_ceiling_enforced: true`.
- **No automated court submission** (`LICENSE.md §3.8`): Read-only and manual-review-only. Every FunctionTool sets `analyst_review_required: true`. The UI outputs dossiers for human review and provides no automated court filing or submission affordance.
- **Person-of-Interest (PoI) clause** (`LICENSE.md §5.2`): Stricter than `cianchosaint`. Prohibits ingesting or surfacing identifiable non-public individuals without three lawful-basis conditions; Pydantic v2 + HF Transformers checks `is_public_official`, mandates analyst review, and uses `[redacted per PoI clause]` placeholders in shared views.
- **Licence & scope** (`BUSL-1.1 v2 CIANDLITHE edition`): Restricted to British Isles public-sector litigation bodies and registered claimant clinics; prohibits commercial, academic, or journalistic use; includes a 3-step foreign-use gate and warrant-to-enforce terms. Not a substitute for qualified legal advice.

---

## 4. CIANDLITHE Data Engineering Pipelines & Evidence Architecture

### Two Separate Ingestion Tracks
1. **OSINT / Public-Law Track** (`dlt_sources/ciandlithe/**`, `dlt_sources/law/**`):
   - Collects public legal, statutory, and medical-regulatory sources (`courts.ie`, `irishstatutebook.ie`, `workplacerelations.ie`, `injuriesboard.ie`, `gov.ie`, NI/UK/Crown Dependencies).
   - Enforces `osint_allowlist.yaml`, `mise run lint:license`, `osint_ceiling_enforced = True`, `analyst_review_required = True`, and the PoI clause.
   - Supports `USE_LOCAL_SCRAPES=true` offline fallback.
2. **Private Vault / Local Evidence Track** (`case_studies/private_case_engine.py`, `dlt_sources/court_forms_source.py`, and shared monorepo import `dlt_sources/local/email_correspondence.py`):
   - Reads strictly local `PRIVATE_VAULT` files: `.pdf`, `.docx`, `.doc`, `.md`, `.txt`, `.eml`, `.mbox`, `.png`, `.jpg`, `.jpeg`, `.heic`, `.mov`, `.opus`.
   - Computes per-file SHA-256 hashes (`compute_sha256`), detects artifact modality (`modality_substrate.detect_modality`), and reconstructs email threads with **zero external cloud API calls**.

### End-to-End Architecture Diagram

```mermaid
flowchart TB
    subgraph OSINT["Track A: Public-Law OSINT (Allowlisted)"]
        A1["British Isles Public Sources<br/>(courts.ie, irishstatutebook.ie, gov.ie,<br/>workplacerelations.ie, injuriesboard.ie, UK/CD)"]
        A2["dlt_sources/ciandlithe/**<br/>osint_allowlist.yaml + lint:license"]
        A3["CocoIndex LeabharlannLawFlow<br/>(PyMuPDF / LazyPDFFactory +<br/>google/embeddinggemma-2)"]
        A4["LanceDB + DuckLake / MotherDuck<br/>(md:ciandlithe)"]
        A1 --> A2 --> A3 --> A4
    end

    subgraph VAULT["Track B: Air-Gapped Private Vault (stedding/dlithe_vault/)"]
        V1["Local Evidence Files<br/>PDF, DOCX, MD, TXT, EML, MBOX,<br/>PNG/JPG/HEIC, MOV/OPUS"]
        V2["private_case_engine.py<br/>SHA-256 + Modality Detection +<br/>email_correspondence.py"]
        V3["Optional Zone-B Pre-Router<br/>127.0.0.1:8892/v1/systemone<br/>(loopback, trust_env=False)"]
        V4["Tier-3 Local Unsloth Gemma 4<br/>127.0.0.1:8888/v1/chat/completions<br/>(unsloth/gemma-4-26B-A4B-it-GGUF)"]
        V5["DuckDB: ciandlithe_private_cases.duckdb<br/>Schema: ciandlithe_private (5 tables)"]
        V6["HITL Review & Local Export<br/>save_case_hitl_annotation +<br/>export_case_evidence_schedule<br/>(vault schedules/ MD + JSON)"]
        V1 --> V2
        V2 --> V3 --> V4
        V2 --> V5
        V4 --> V5
        V5 --> V6
    end

    A4 -. "Keyword-scored read-only links<br/>(case_deep_research_links)" .-> V5
```

### Text Extraction & Pre-Classification
- **PDFs**: `PdfTextExtractor` in `cocoindex_flows/ciandlithe/corpus/leabharlann_law_flow.py` (with `_pdf_text.py`) extracts page-anchored `PdfSpan` chunks using `LazyPDFFactory` (`meaisinfhoghlaim.document_factory`) first, falling back to PyMuPDF (`fitz`). Companion `.md` files are read directly.
- **Emails**: `parse_eml_file`, `parse_mbox_file(limit=200)`, and `parse_printed_email_pdf` (splits quoted Outlook/Exchange/Gmail chains via header regexes) emit `EmailTurnRecord` rows with regex-extracted case references (`CASE_REF_REGEX`) and statutory/procedural tags (`STATUTORY_AND_PROCEDURAL_PATTERNS`).
- **Heuristic Classifiers**:
  - `CohortClassifier` (`cocoindex_flows/ciandlithe/corpus/_classifier.py`): filename + first-4000-character heuristic classifier for corpus ingestion.
  - `classify_complaint` (`dlt_sources/ciandlithe/cross/complaint_classifier.py`): keyword scorer covering `MedicalMalpractice`, `EmployerBreach`, `GardaDiscrimination`, `EducationDiscrimination`, `AdmissionBreach`, `CivilActionOutline`, and `TenancyHarassment`.
- **Zone-B Court Form Pre-Router**: `pre_route_court_form_zone_b()` calls loopback-only System-1 (`http://127.0.0.1:8892/v1/systemone`, `httpx.Client(trust_env=False)`) to score urgency, filled-PII presence, form type, and evidentiary completeness before escalating to local Gemma 4 on `:8888`.

### Pydantic v2 + HF Transformers Structured Schemas (`schemas_src` → `../../schemas_src/sruth/ciandlithe`)
- **`private_case_and_email_chronology.py`** (zero-egress, local Tier-3 `:8888`):
  - Classes: `PrintedEmailTurnExtraction`, `ReconstructedCaseEmailThread` (`actors_involved`, `third_party_misinformation_indicators`, `procedural_fairness_issues`, `confidence`), `DisabilityAccommodationAssessment` (`statutes_engaged`, `medical_or_disability_context_summary`, `accommodation_gaps_identified`, `recommended_evidentiary_exhibits`, `analyst_review_required`).
  - Functions: `ExtractCaseEmailChronology`, `AssessDisabilityAndProceduralFairness`.
- **`_shared/templates/ciandlithe_litigation_content.py`**: `LitigationDomainExtractor` (client `ExtractEn`; OSINT-allowlisted web content; PoI clause zeroes confidence on non-public individuals).
- **`_shared/templates/ciandlithe_litigation_stage.py`**: `LitigationStageExtractor` (client `ExtractEn`; extracts `cohort`, `jurisdiction`, `court_level`, `cited_statutes`, `cited_precedents`, `filing_requirements`, `damages_headings`, `extraction_confidence`).
- **`transnational_jurisprudence.py`**: `TransnationalJurisprudenceDossier` and `ExtractTransnationalJurisprudence`.
- *(Note: `docs/configuration-surface.md` documents the 4-tier `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py` chain, whereas `private_case_engine.py` explicitly enforces loopback-only Tier-3 `127.0.0.1:8888/v1/chat/completions` with a deterministic local fallback.)*

### DuckDB Private Case Storage (`ciandlithe_private_cases.duckdb`, schema `ciandlithe_private`)
| Table | Primary Key | Key Columns |
|---|---|---|
| `ciandlithe_private.case_studies_catalog` | `case_id` | `title`, `jurisdiction`, `institution`, `summary`, `statutes_json`, `artifact_count`, `email_turn_count`, `deep_research_link_count`, `disability_link_count`, `legacy_labels_imported`, `clearance_zone`, `updated_at_utc` |
| `ciandlithe_private.case_evidence_artifacts` | `artifact_id` (`case_id::sha256`) | `case_id`, `sub_folder`, `file_name`, `source_path`, `sha256`, `modality`, `file_ext`, `file_size_bytes`, `page_count`, `case_references_json`, `procedural_tags_json`, `legacy_label`, `indexed_at_utc` |
| `ciandlithe_private.case_email_chronology` | `turn_id` | `case_id`, `artifact_id`, `sub_folder`, `source_path`, `source_file_name`, `source_format`, `turn_index`, `thread_subject_norm`, `raw_subject`, `sender`, `sender_domain`, `recipients_json`, `sent_at_raw`, `sent_at_iso`, `body_excerpt`, `full_body_chars`, `case_references_json`, `procedural_tags_json`, `is_institutional` |
| `ciandlithe_private.case_deep_research_links` | `link_id` | `case_id`, `research_title`, `research_file_name`, `research_path`, `source_origin`, `topic_folder`, `matched_keywords_json`, `relevance_score` |
| `ciandlithe_private.case_hitl_annotations` | `annotation_id` | `case_id`, `artifact_id`, `verified_event_date`, `actor_role`, `breach_tags_json`, `disability_context_linked`, `exhibit_priority`, `analyst_notes`, `updated_at_utc` |

### CocoIndex, DLT, Orchestration & Agents Status
- **CocoIndex / Vector layer**: `LeabharlannLawFlow` (`@coco.fn(memo=True)`) chunks text (`target_chars=1000`, `overlap_chars=200`) into `ChunkRecord` using `google/embeddinggemma-2` (`EMBEDDER`, `LANCE_DB`, `shared_lifespan`), with graceful fallback when CocoIndex is absent and optional JSONL export (`write_to`). No graph DB writer (Graphiti/Memgraph/Cognee) is currently wired inside `sruth/ciandlithe` itself (only `sync:cognee` in `mise.toml` for `docs/`).
- **DLT scaffolding**: `dlt_sources/_cross/5_stage_registry.py` still holds copied 5-stage education template tables (`biep_subject_extraction_runs`, `ireland_lc_extractions`, etc.), and `dlt_sources/law/ireland/schema.py` is currently a skeleton re-exporting `BritishIslesLegislationRow`. `dlt_sources/court_forms_source.py` currently covers District Court Domestic Violence forms (Safety/Barring/Emergency Barring Orders) with DocuSeal specs rather than civil plenary/PIAB bundles.
- **Dagster / Orchestration**: `orchestration/defs/` has 5 empty layer packages (`1_ingestion` through `5_agent_ops`, `__init__.py` only) — no concrete Dagster `@asset` definitions exist yet in `sruth/ciandlithe`.
- **Agents**: `agents/ciandlithe/tools/composite_pilot.py` exposes `composite_pilot_tool` plus 7 cohort wrappers (`medical_malpractice_tool`, `employer_breach_tool`, `garda_discrimination_tool`, `education_discrimination_tool`, `admission_breach_tool`, `civil_action_outline_tool`, `tenancy_harassment_tool`) returning placeholder `CompositePilotDossier` dicts (`burden_of_proof="BalanceOfProbabilities"`, `limitation_period_years=2.0`, `damages_estimate=None`, PoI-redacted claimant display name). `agents/adk/agent_registry.py` is still a copied education stub (`lc_subject_agent`, etc.); litigation-specific ADK agents are deferred.

### Key `mise` Tasks (`sruth/ciandlithe/mise.toml`)
- Core & validation: `core`, `lint` (`lint:license`, `lint:drift-docs`, `lint:skills`, `lint:openspec`), `test:smoke`.
- Sync & spec management: `sync:all` (14 layers including `sync:paths`, `sync:ccc`, `sync:cognee`, `sync:skills`, `sync:mcp`, `sync:drift-docs`, `sync:schemas`, `sync:dlt`, `sync:cocoindex-flows`, `sync:agents`, `sync:deploy`), `openspec:{validate-all,validate,archive,list,view}`.
- CIANDLITHE domain tasks: `ciandlithe:provider:{health-check,osint-audit}`, `ciandlithe:browser-tool:health-check`, `ciandlithe:osint:{audit,case-study-load}`, `ciandlithe:blip:v1:{m1,m2,m3,ga}`, `ciandlithe:composite-pilot:v1`, `ciandlithe:ccc:{init,index,search}`, `ciandlithe:web:list`, `ciandlithe:dlt:destination-validate`, `ciandlithe:adk:su-smoke-test`.

### Current Capabilities vs. Key Litigation Gaps in `private_case_engine.py`
**Already implemented**:
- Per-file SHA-256 hashing (`compute_sha256`), deterministic `artifact_id` (`case_id::sha256`), size/page metadata, source paths, `indexed_at_utc`, and read-only import of legacy `case_pipeline/` JSON labels.
- Threaded email chronology sorted by `sent_at_iso` with sender/domain/recipient/institutional metadata.
- Regex case-reference and statutory/procedural tagging.
- Keyword-scored joins to read-only legal/medical Deep Research docs.
- HITL review annotations (`save_case_hitl_annotation`) with verified event date, actor role, breach tags, `disability_context_linked`, exhibit priority, and notes.
- Local-only Tier-3 inference (`analyze_case_artifact_local`, `zero_egress_verified=True`) with deterministic fallback.
- Local export (`export_case_evidence_schedule`) writing Markdown + JSON Schedules of Evidence inside vault `schedules/` (note: Markdown caps at 150 email turns / 25 DR links; JSON is full dump).

**Identified gaps to close**:
1. **Append-only chain-of-custody log** (acquisition, copy, hash re-verification, export, sealing, RFC-3161/GPG signing or BagIt manifests).
2. **Civil vs. criminal track & privilege separation** (missing `proceeding_track`, `privilege_status`, `disclosure_risk`, and `safety_hold` columns).
3. **Normalized claim-element & causation matrix** (flat `breach_tags_json` and `disability_context_linked` flags instead of `cause_of_action → element → exhibit_id → medical_baseline_vs_post_event`).
4. **Damages quantification ledger** (no structured table for special/general/aggravated/exemplary damages, receipts/invoices, care costs, loss of earnings, or statutory interest).
5. **Deterministic redaction & dual-export builder** (currently prompt-level `[redacted per PoI clause]` rather than automated PII scrubbing producing separate sealed vs. redacted packs).
6. **Full-text indexing, pagination & media OCR/transcription** (`body_excerpt` truncation; `get_private_case_detail` caps at 250 artifacts / 300 email turns; `.png`/`.heic`/`.mov`/`.opus` hashed but not OCR'd/transcribed inside `private_case_engine.py`).
7. **Civil court-form automation & Dagster orchestration** (`court_forms_source.py` covers District Court DV forms only; `orchestration/defs/` layers are empty stubs).
8. **Limitation-period & litigation-hold register** (rough text hints exist in `complaint_classifier.py`, but no `limitation_deadline_utc`, statutory-notice tracker, or spoliation/hold register in DuckDB).

---

## 5. Civil-Suit Preparation Workflow Using CIANDLITHE Pipelines

Below is the practical 8-stage blueprint mapping real litigation-preparation tasks to **existing** CIANDLITHE capabilities and **targeted local extensions** (all run strictly inside the air-gapped local environment).

| Stage | Litigation Preparation Goal | Existing CIANDLITHE Capability | Recommended Local Extension |
|---|---|---|---|
| **1. Preservation & Provenance** | Freeze originals read-only; hash every artifact for authenticity and tampering detection. | `private_case_engine.py` computes `sha256`, `artifact_id` (`case_id::sha256`), `file_size_bytes`, `page_count`, `indexed_at_utc`. | Add immutable `raw_originals/` write-once policy, append-only `custody_events` ledger, periodic hash re-verification, and BagIt/RFC-3161/GPG seal manifests. |
| **2. Ingestion, OCR & Transcription** | Extract searchable text from PDFs, emails, scans, screenshots, audio, and video without cloud egress. | `parse_eml_file`, `parse_mbox_file`, `parse_printed_email_pdf`, `PdfTextExtractor` (`LazyPDFFactory` / PyMuPDF fallback). | Wire local offline OCR (images/`.heic`/scanned PDFs) and local Whisper/audio transcription (`.mov`/`.opus`), remove `body_excerpt` truncation, and store full text locally with page/timestamp anchors. |
| **3. Pydantic v2 + HF Transformers Legal Entity & Event Typing** | Turn unstructured artifacts into typed records under zero-egress local inference. | `private_case_and_email_chronology.py` (`ExtractCaseEmailChronology`, `AssessDisabilityAndProceduralFairness`) via `127.0.0.1:8888`. | Add typed Pydantic v2 schemas (`schemas_src/`) for `CivilCauseOfActionElement`, `DisabilityHarmDelta`, `DamagesLineItem`, and `PrivilegeAndSafetyClassification` (strictly keeping `analyst_review_required = true`). |
| **4. Chronological Timeline Construction** | Build a unified, verifiable event sequence across emails, letters, medical notes, and filings. | `ciandlithe_private.case_email_chronology` sorted by `sent_at_iso` + `case_hitl_annotations.verified_event_date`. | Unify non-email events (incidents, medical visits, notices, complaints) into a single `master_event_timeline` view distinguishing *asserted date* vs. *verified date* vs. *metadata date*. |
| **5. Disability-Harm & Causation Mapping** | Document pre-event baseline, conduct/omission, foreseeability/eggshell-skull principles, and worsening of disability. | `DisabilityAccommodationAssessment` Pydantic v2 + HF Transformers class + `disability_context_linked` HITL flag + `case_deep_research_links`. | Add normalized `claim_elements` and `causation_links` tables mapping each cause of action element (`duty`, `breach`, `causation`, `remoteness`, `loss`) to specific `artifact_id`s and page/timestamp spans. |
| **6. Damages Quantification Ledger** | Build an auditable, receipt-backed claim for compensation. | `LitigationStageExtractor.damages_headings` (OSINT) and placeholder `damages_estimate` field in `CompositePilotDossier`. | Add `damages_ledger` table separating special damages (receipts/invoices, medical/therapy, assistive tech, travel), future care/earnings loss, general damages indicators, aggravated/exemplary heads, and interest accrual. |
| **7. Civil Discovery & Disclosure Bundle Readiness** | Prepare a clean, Bates-numbered civil exhibit schedule while withholding privileged/safety-sensitive items. | `export_case_evidence_schedule` outputs local Markdown + JSON schedules inside vault `schedules/`. | Add `proceeding_track` (`civil` \| `criminal_referral` \| `shared_source`), `privilege_status`, and `disclosure_risk` columns; remove the 150-turn Markdown cap and emit paginated, Bates-indexed disclosure bundles + privilege logs. |
| **8. Separate Criminal-Referral Export Pack** | Preserve a forensically sound, uncontaminated referral package for solicitor-reviewed handover to law enforcement. | `sha256` integrity metadata and local-only `stedding/dlithe_vault/` isolation (plus conceptual boundary separating `ciandlithe` from `cianchosaint`). | Build a **one-way, read-only export** producing: (a) sealed forensic master pack (originals + hashes + custody log + source metadata), and (b) redacted working summary omitting civil strategy, privileged advice, and unnecessary claimant safety data. |

---

## 6. Ready-to-Paste Deep Research Prompt for `gemini.google.com`

> Upload **this Markdown file** (`ciandlithe-civil-suit-deep-research-brief.md`) to `gemini.google.com`, select **Deep Research**, and paste the prompt below verbatim.

```text
You are conducting deep legal, procedural, and evidentiary-engineering research grounded in the attached CIANDLITHE brief. This is research support only (NOT legal advice). Notice that the brief intentionally contains ZERO raw personal evidence, names, or vault contents—do not ask for or assume private facts.

My situation at a high level:
- PRIMARY GOAL: Using my local, air-gapped CIANDLITHE data-engineering pipelines (sruth/ciandlithe in the cianfhoghlaim monorepo), organize existing evidence to prepare a civil suit for damages against a former CEO whose conduct harmed my disability.
- SECONDARY GOAL: Preserve and package relevant evidence in a forensically sound, chain-of-custody-friendly way suitable for potential submission to a criminal investigation involving dangerous criminal associates—WITHOUT letting the criminal track derail, delay, or contaminate my civil-suit preparation.

Please produce a structured, deeply sourced research report covering all 6 areas below (focus primarily on Ireland / ROI and note key UK / Northern Ireland contrasts where helpful):

1. Potential Civil Causes of Action & Liability Theories (Individual vs. Corporate)
   - Identify plausible civil causes of action where a former CEO's conduct caused or worsened a claimant's disability (e.g., personal injury / negligence, breach of statutory duty, intentional infliction of harm / Wilkinson v. Downton-type torts, harassment/defamation/conspiracy, disability discrimination / failure to provide reasonable accommodation, breach of fiduciary/director duties or vicarious vs. personal liability).
   - Explain the burden of proof, key elements to prove, common defences (e.g., remoteness, causation, limitation periods, corporate veil), and how the "eggshell skull" / thin-skull rule applies to pre-existing disability.

2. Evidentiary Standards, Authenticity & Chain of Custody
   - Compare civil admissibility / authentication standards against criminal-investigation evidentiary standards for digital evidence (emails, PDFs, screenshots, messages, audio/video).
   - Recommend concrete forensic preservation practices suitable for a solo claimant using local Python/DuckDB pipelines: SHA-256 hashing, RFC-3161 trusted timestamps or GPG signatures, BagIt packaging, metadata preservation, handling printed email chains vs. native .eml/.mbox, OCR/transcription verification, and documenting custody events.

3. Civil-vs-Criminal Sequencing, Parallel Proceedings & Safety Risks
   - Analyze how to pursue/prepare a civil suit without letting a potential criminal investigation derail it (e.g., protective issuing to preserve limitation periods, stay applications, parallel-proceedings dynamics, civil discovery risks).
   - Address *sub judice*, fair-trial prejudice, privilege protection (legal professional privilege, litigation privilege, without-prejudice rule, inadvertent waiver when sharing with police/Garda/PSNI), and practical safety/witness-protection considerations where dangerous criminal associates are involved.
   - Recommend how to structure a clean "two-track" evidence export (civil disclosure bundle vs. sealed criminal-referral pack).

4. Disability-Related Damages Frameworks
   - Summarize how courts categorize and quantify damages for harm to a disability: general damages (e.g., Personal Injuries Guidelines / Judicial Council guidelines in Ireland vs. JCG in England & Wales/NI), special damages (medical/therapy, assistive technology, accommodation/care, travel, past loss of earnings), future loss/care multipliers, and aggravated/exemplary damages.
   - Outline what documentary proof strengthens each damages head and what baseline-vs-post-event medical evidence is typically expected.

5. Litigation-Ready Data-Engineering Best Practices
   - Evaluate best practices for structuring an air-gapped, solo-claimant evidence warehouse (DuckDB + local LLM + Pydantic v2 + HF Transformers + LanceDB): immutable raw-source layer vs. derived-analytics layer, normalized chronology/event schema, claim-element-to-exhibit matrix, automated PII redaction workflows, deterministic vs. LLM-assisted extraction auditing (hallucination control & HITL verification), and export formats expected by solicitors/counsel (Bates-numbered schedules, hyperlinked indices, privilege logs).

6. Prioritized Enhancement Roadmap for CIANDLITHE (`private_case_engine.py`)
   - Directly map your findings onto the gaps listed in Section 4 of the attached brief (custody log, `proceeding_track`/privilege/safety flags, claim-element & causation tables, damages ledger, deterministic redaction & dual-export builder, full-text/media OCR, Dagster orchestration, limitation-period register).
   - Provide a ranked Phase 1 / Phase 2 / Phase 3 engineering roadmap optimized for maximum legal value and zero-egress privacy.
   - End with a short list of targeted questions I should bring to my solicitor to validate jurisdiction, limitation dates, sequencing, and safe criminal-referral handling.
```

---

## 7. Local Air-Gapped Placeholder Checklist

> **WARNING — LOCAL ONLY**: Copy this table into a **gitignored** file inside `stedding/dlithe_vault/` before filling it in. **Never** commit populated rows to Git and **never** upload unredacted entries to `gemini.google.com` or any cloud API. Use **Tier-3 local Unsloth Studio Gemma 4 (`http://127.0.0.1:8888/v1`)** for any AI-assisted drafting or redaction inside the vault.

| Field | Local-Only Content to Record (Do NOT Commit / Do NOT Upload Unredacted) | Safe Abstraction Allowed in Cloud Prompts | Verified With Solicitor? |
|---|---|---|---|
| **Jurisdiction & Forum** | `[e.g., ROI High Court / Circuit Court / PIAB / WRC / UK High Court / ET]` | Country / general legal system only | ☐ |
| **Key Limitation Dates** | `[Exact incident dates, date of knowledge, statutory deadlines]` | General timeframe category only (e.g., "multi-year period") | ☐ |
| **Parties & Pseudonyms** | `[Real names mapped to local tokens: CLAIMANT, FORMER_CEO, ENTITY_A, ASSOC_1]` | Pseudonym tokens only (never real names) | ☐ |
| **Disability Baseline & Harm** | `[Medical diagnoses, pre-event baseline, treating clinicians, post-event worsening]` | "Claimant's disability / exacerbation" only | ☐ |
| **Core Evidence Inventory** | `[Vault paths, SHA-256 hashes, native EML/MBOX vs. PDF/media counts]` | File types & rough counts only | ☐ |
| **Witnesses & Safety Risk** | `[Real identities, addresses, threat indicators, protective measures needed]` | **NEVER include in cloud prompts** — keep local/solicitor-only | ☐ |
| **Criminal-Associate Nexus** | `[Specific incidents, dates, suspected offences, reporting status]` | "Potential criminal investigation involving dangerous associates" only | ☐ |
| **Damages Heads & Receipts** | `[Invoices, lost earnings figures, care/equipment costs, bank/medical refs]` | Categories of loss only (no figures/account refs) | ☐ |
| **Privilege & Without-Prejudice Log** | `[Solicitor letters, draft pleadings, settlement offers, legal advice]` | **NEVER upload contents** — track status flags locally only | ☐ |
| **Existing Reports / Regulators** | `[Prior complaints, reference numbers, agency correspondence]` | Regulator *type* only (no case numbers or names) | ☐ |
