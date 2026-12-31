# CIANDLITHE NI (Primary) & ROI (Secondary/Cross-Border) Civil Litigation Lakehouse & Full-Stack Master Plan

- **Date**: `2026-12-26`
- **Subsystem**: `sruth/ciandlithe` (Tier-3 Bounded Vertical in `cianfhoghlaim`)
- **OpenSpec Change**: `openspec/changes/2026-12-26-ciandlithe-ni-roi-lakehouse-fullstack-v1/`
- **Clearance Boundary**: Two-Zone Split — **Zone A (`PUBLIC_OSINT`)** vs **Zone B (`PRIVATE_VAULT` / Zero-Egress Air-Gap)**
- **Legal Disclaimer**: This engineering master plan defines software architecture, forensic evidence pipelines, and jurisdictional workflow schemas only. It is not legal advice and does not substitute for advice from a qualified Northern Ireland or Republic of Ireland solicitor or counsel.

---

## 1. Executive Summary & Zero-Egress Governance

### 1.1 Strategic Objective
This master plan upgrades `sruth/ciandlithe` from an ROI-heavy public-law prototype and partial local DuckDB indexer (`sruth/ciandlithe/case_studies/private_case_engine.py`) into an end-to-end, litigation-grade **Northern Ireland (Primary) and Republic of Ireland (Secondary / Cross-Border)** evidence lakehouse and Human-in-the-Loop (HITL) full-stack workbench.

It serves two strictly partitioned objectives over the existing air-gapped vault (`stedding/dlithe_vault/`):
1. **Primary Track — Civil Suit for Damages (Disability Harm by Former CEO)**:
   - Organize, OCR/transcribe, deduplicate, and tag **9,302 true content files (5.418 GB)** across `stedding/dlithe_vault/` (plus **11 files / 53.09 MB** in cross-linked `stedding/new_disability_allowance_application/`) to prepare a **Northern Ireland High Court (King's Bench Division)** civil claim for damages (and parallel/protective **Republic of Ireland** or cross-border claims where applicable) arising from conduct by a former CEO that caused or exacerbated harm to the claimant's disability.
   - Produce verifiable **Order 24 List of Documents (Part I Disclosed / Part II Privileged)** schedules, longitudinal medical baseline-vs-exacerbation causation matrices (*talem qualem* / eggshell-skull principle), **NI Green Book (6th Ed.)** and **ROI Judicial Council Personal Injuries Guidelines** damages ledgers, and Bates-numbered court bundles for solicitor/counsel instruction.
2. **Secondary Track — Forensically Isolated Criminal-Referral Preservation Pack**:
   - Preserve original digital exhibits under an append-only SHA-256 hash-chain and Custody Ledger so relevant material involving **dangerous criminal associates** can be exported via a **one-way, solicitor-reviewed forensic referral pack** for the **PSNI / Public Prosecution Service (PPS NI)** (or **An Garda Síochána / DPP** in ROI).
   - Enforce a hard **Track Isolation Firewall** (`TrackIsolation.CriminalHold` vs `CivilPrimary` vs `SharedFact`) so criminal-referral holds, witness/safety-sensitive identifiers, and law-enforcement correspondence never leak into civil Order 24 Part I routine disclosure, and civil litigation privilege / strategy never contaminates a criminal evidential package.

### 1.2 Hard Zero-Egress & Licence Governance Invariants
All architecture decisions enforce five non-negotiable invariants (`GEMINI.md`, `sruth/ciandlithe/LICENSE.md`, `openspec/specs/ciandlithe-pipeline/spec.md`):
1. **Zero External Cloud LLM / SaaS Egress for `stedding/`**:
   - Raw files, filenames, OCR/ASR spans, email bodies, medical records, and DuckDB/Iceberg rows derived from `stedding/dlithe_vault/` **MUST NEVER** leave local/self-hosted encrypted boundaries. They **MUST NOT** touch Google AI Studio / Gemini API, Vertex AI, MiniMax, OpenAI, MotherDuck (`md:ciandlithe`), PlanetScale (`PS-5`), Convex Cloud, Cloudflare R2/Workers, Modal, or unencrypted Google Drive.
   - All Zone-B LLM/VLM/NER inference routes exclusively to loopback/self-hosted **Tier-3 Unsloth Studio Gemma 4** (`http://127.0.0.1:8888/v1` — `unsloth/gemma-4-26B-A4B-it-GGUF` & `unsloth/gemma-4-E4B-it-GGUF`), **Zone-B System-1 Router** (`http://127.0.0.1:8892/v1/systemone` — `kev-4b-gguf`), local `CLASSICAL_OCR` containers (`:5001`, `:8001`, `:8889`–`:8891`), local ASR, and local `google/embeddinggemma-2` (`bfloat16`/`float32`).
2. **Four Codebase Egress Vulnerabilities Discovered & Remediated in Phase 0**:
   - **Vulnerability A (`schemas_src/sruth/ciandlithe/private_case_and_email_chronology.py`)**: Currently declares `client Primary`, which in root `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py` tries cloud `GoogleAIUltraNeonEnv` and `VertexGemini35Flash` before `UnslothGemma4`. **Fix**: Define `client<llm> UnslothVaultOnly` once in `schemas_src/clients/ciandlithe_vault.py` (zero cloud fallback chain), re-pin all Zone-B `.py` functions to `client UnslothVaultOnly`, and enforce via `build_schemas_src_registry(source_path=...)` (`packages/model-registry/src/cianfhoghlaim/model_registry/offline_registry.py`) + CI gate `mise run ciandlithe:lint:zero-egress`.
   - **Vulnerability B (`bonneagar/stacks/lakehouse/blueprint.yaml`)**: Exposes root `lakehouse-s3` (`s3.lakehouse.cianfhoghlaim.ie` → `lakehouse-garage:3900`) and `{iceberg,lance,ducklake}.s3.lakehouse.cianfhoghlaim.ie` under Pangolin `public-resources:`. Because Garage `[s3_api]` accepts path-style requests (`https://s3.lakehouse.cianfhoghlaim.ie/ciandlithe-private-vault/...`), omitting a virtual-host subdomain alone does not block public ingress! **Fix**: Never store vault data in shared `iceberg`/`lance`/`ducklake` buckets; provision isolated `ciandlithe-private-vault` Garage bucket with scoped key `ciandlithe-vault`, move root `lakehouse-s3` (`s3.lakehouse.cianfhoghlaim.ie`) to `private-resources:` (leaving only explicit OSINT virtual-host buckets public) AND add a Pangolin/Traefik edge deny rule rejecting `/ciandlithe-private-vault*` and `Host: ciandlithe-private-vault.*` on any public ingress so the vault bucket is reachable exclusively over loopback/WireGuard (`127.0.0.1:3900`).
   - **Vulnerability C (`scripts/pangolin/provision_ai_gateway.py`)**: Attaches `litellm-bunchloch` (which has cloud fallbacks) alongside `unsloth-gemma4-bunchloch` on `ai.cianfhoghlaim.ie`. **Fix**: Mint dedicated private-only Pangolin AI Gateway resource `ai-dlithe-vault` at `ai-vault.cianfhoghlaim.ie` (`public: none`, `litellm-bunchloch` excluded, providers pinned strictly to `unsloth-gemma4-bunchloch` `:8888` and `kev-system1-bunchloch` `:8892`).
   - **Vulnerability D (`agents/meaisinfhoghlaim/memory/graphiti_store.py` & `ensembled_extractor.py`)**: `GraphitiMemoryStore._get_client()` omits custom `llm_client`/`embedder` (defaulting `graphiti-core 0.32.1` to cloud OpenAI), and `EnsembledExtractor` fires `OCR_WEBHOOK_URL` if set. **Fix**: Inject loopback `OpenAIGenericClient(base_url="http://127.0.0.1:8888/v1")` + local `embeddinggemma-2` whenever `clearance_zone == "PRIVATE_VAULT"`, and wrap OCR calls with `assert_airgapped_endpoint()` + `OCR_WEBHOOK_URL=""`.
3. **Zero Cross-`sruth` Imports**: `sruth/ciandlithe` never imports from `sruth/{cianchosaint,ciancheiltis,tuatha,gemini_hackathon}`; reusable helpers promote to `packages/*` or `meaisinfhoghlaim/*`.
4. **Read-Only `leabharlann/` & Immutable Vault Originals**: `leabharlann/` is never mutated; Stage 0 intake treats original evidence files in `stedding/dlithe_vault/` as write-once read-only exhibits.
5. **BUSL-1.1 v2 CIANDLITHE Compliance (`LICENSE.md §3.8, §5.1, §5.2`)**: `osint_ceiling_enforced = True` on all public crawlers (`dlt_sources/ciandlithe/common/osint_allowlist.yaml`), Person-of-Interest (`PoI`) redaction tiers enforced on shared/working views, `analyst_review_required = True` on every Pydantic v2 + HF Transformers schema and agent tool, and **zero automated court/tribunal/police form submission** (human-reviewed PDF/ZIP/JSON/DocuSeal bundle export only).

---

## 2. Current-State Audit (Codebase + Sanitized `dlithe_vault` Backlog)

### 2.1 Sanitized Structural Audit of `stedding/dlithe_vault`
A zero-egress structural audit (emitting only anonymized aggregate statistics; zero filenames, text excerpts, or PII read into cloud context) established the exact baseline of `stedding/dlithe_vault/`:

- **True Content Footprint (excluding embedded legacy `.venv`/`__pycache__`)**: **9,302 pre-audit content files** (**5,547.87 MB / 5.418 GB**) across 9 top-level folders, plus `ciandlithe_private_cases.duckdb` (**2.51 MB** / `2,633,728 B`) at the vault root.
- **Cross-Linked Sibling Folder (`stedding/new_disability_allowance_application`)**: **11 files (53.09 MB)** across 2 topic subdirs (`5 .pdf` [50.36 MB: 2 scanned/zero-text, 3 text-bearing], `2 .jpg` [0.20 MB], `4` other [2.53 MB]; **7/7** engine-eligible files indexed).
- **Embedded Legacy `.venv` Noise Alert**: **59,205 files (1,766.95 MB / 1.726 GB)** sit inside nested legacy `.venv`/`__pycache__` trees (`59,028` files / `1,742.37 MB` in `private_case_evidence`; `177` files / `24.58 MB` in `law`), inflating raw disk count to **68,507 files (7.143 GB)**. Stage 0 intake MUST prune/quarantine `.venv`, `__pycache__`, `node_modules`, and `.git` from all hashing, backup, and indexing loops.

| Top-Level Vault Folder | Case/Topic Subdirs | Nested Subdirs (Max Depth) | True Content Files | Content Size MB (GB) | Embedded `.venv` Files (MB) | mtime Span (`YYYY-MM`) | Engine-Eligible Today | Live Indexed in DuckDB | Unindexed Eligible Gap |
| :--- | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | ---: |
| `private_case_evidence` | 14 | 658 (13) | 4,544 | 2,329.38 (2.275) | 59,028 (1,742.37) | `2018-06`..`2026-12` | 1,283 *(+719 skipped legacy)* | 1,172 *(+53 stale DB)* | **111** *(+719 skipped)* |
| `law` | 7 | 607 (14) | 3,357 | 2,084.01 (2.035) | 177 (24.58) | `2018-06`..`2026-08` | 1,356 | 0 | **1,356 (100%)** |
| `health` | 11 | 37 (3) | 392 | 715.67 (0.699) | 0 (0.00) | `2018-10`..`2026-11` | 386 | 297 | **89** |
| `politics_self` | 1 | 1 (1) | 496 | 223.77 (0.219) | 0 (0.00) | `2026-03`..`2026-10` | 496 | 0 | **496 (100%)** |
| `instagram_output` | 0 | 0 (0) | 487 | 189.56 (0.185) | 0 (0.00) | `2026-05`..`2026-10` | 487 | 0 | **487 (100%)** |
| `leabharlann_extracted` | 0 | 0 (0) | 2 | 2.36 (0.002) | 0 (0.00) | `2026-12`..`2026-12` | 0 | 0 | 0 |
| `docuseal` | 1 | 1 (1) | 3 | 0.56 (0.001) | 0 (0.00) | `2026-12`..`2026-12` | 0 | 0 | 0 |
| `sync-reports` | 0 | 0 (0) | 19 | 0.04 (0.000) | 0 (0.00) | `2026-08`..`2026-12` | 0 | 0 | 0 |
| `langfuse_prompts` | 0 | 0 (0) | 1 | 0.02 (0.000) | 0 (0.00) | `2026-12`..`2026-12` | 0 | 0 | 0 |
| **Vault Subtotal** | **34** | **1,304 (14)** | **9,301** *(pre-audit)* | **5,545.37 (5.415)** | **59,205 (1,766.95)** | `2018-06`..`2026-12` | **4,008** *(+719)* | **1,469** *(+7 sibling = 1,476)* | **2,539** *(+719)* |

### 2.2 Multimodal Backlog & Deduplication Findings by Modality
1. **PDF Corpus (`1,304` vault PDFs / `2,094.16 MB` + `5` sibling DA PDFs = `1,309` PDFs)**:
   - Only `647` vault PDFs (+ `5` sibling) are live-indexed on disk; **`657` PDFs are completely unindexed** (`355` in `private_case_evidence`, `218` in `law`, `81` in `health`, `3` in `politics_self`).
   - PyMuPDF character-density probe across all `1,309` PDFs confirms **`245` PDFs (`18.7%` — `144` in `private_case_evidence`, `82` in `health`, `15` in `law`, `2` in `politics_self`, `2` in sibling DA)** are **scanned / image-only (`<20` chars on pages 1–2)** and currently yield empty text without OCR.
   - **0 / 1,309 PDFs (0.0%)** have persisted full-page or bounding-box text spans in DuckDB (`private_case_engine.py` samples pages 1–3 in memory for regex matching and discards the text).
2. **Images & Screenshots (`2,488` files / `1,173.91 MB`: `1,363 .jpg`, `947 .png`, `126 .jpeg`, `43 .heic`, `6 .gif`, `3 .webp`)**:
   - Only `519` (`20.9%`) are cataloged in `case_evidence_artifacts`; **`1,969` images are unindexed** (`817` in `law`, `493` in `politics_self`, `487` in `instagram_output`, `164` in `private_case_evidence`, `8` in `health`), and `.webp`/`.gif` are excluded from `_SUPPORTED_EXTS`.
   - **100% (`2,488 / 2,488`) have ZERO OCR or VLM scene/message extraction.**
   - **Exact Byte-Identical Deduplication Finding**: `instagram_output` contains `487 .jpg` (`198,769,478 B` / `189.56 MB`), and `politics_self` contains an **exact byte-identical copy of all `487 .jpg` (`198,769,478 B`)** plus `6 .png` (`32.11 MB`) and `3 .pdf` (`2.10 MB`). Stage 0 SHA-256 content-addressed deduplication will collapse these 487 duplicate blobs into single canonical exhibits with multi-path provenance aliases.
3. **Audio & Video Exhibits (`153` true content files / `1,910.52 MB`: `105 .opus` [32.05 MB], `25 .mov` [1,672.21 MB, incl. 7 `.mov` totaling `1,127.76 MB` in `law`], `20 .mp4` [198.42 MB], `3 .m4a` [7.75 MB])**:
   - Only `48` (`35 .opus` + `13 .mov`) are cataloged; **`105` AV exhibits are unindexed** (including all `20 .mp4` and `3 .m4a`, which are missing from `_SUPPORTED_EXTS`).
   - **100% (`153 / 153`) have ZERO ASR transcripts or speaker diarization.**
4. **Emails, HTML Captures & Structured Files**:
   - **`0` native `.eml` or `.mbox` files** exist on disk; email evidence consists of printed-email PDFs, **`465 .html` files (`0%` indexed: `455` in `private_case_evidence`, `10` in `law`)**, and messaging/email screenshots.
   - **`1,282` office/text documents** (`.md` 711, `.html` 465, `.txt` 62, `.docx` 40, `.doc` 2, `.odt` 2) have only `255` metadata-only rows and **0 persisted body texts** (`.html` and `.odt` are missing from `_SUPPORTED_EXTS`).
   - **`291` structured data files** (`.json` 187, `.yml`/`.yaml` 96, `.csv` 3, `.xlsx` 2, `.jsonl` 2, `.parquet` 1) + `10 .zip` archives (`237.34 MB`) + `719` legacy `case_pipeline` / backup files are **0% indexed** (`0` legacy labels imported because `_load_legacy_uog_case_pipeline_labels` returned 0 matches).

### 2.3 Current `ciandlithe_private_cases.duckdb` Schema & Fill-Rate Audit
Read-only inspection of `ciandlithe_private_cases.duckdb` (`2.51 MB`, schema `ciandlithe_private`) confirms **5 existing tables** and major relational/fill-rate gaps:

| Table (`ciandlithe_private.*`) | Rows | Key Audit Findings & Fill-Rate Gaps |
| :--- | ---: | :--- |
| `case_studies_catalog` | **19** | 5 curated + 14 auto-discovered sibling cases (`PRIVATE_VAULT`: 19; `IE / UK-NIR`: 15, `IE`: 2, `UK-NIR`: 1, `UK-ENG`: 1). `legacy_labels_imported = 0` across all 19 rows. Sum of `artifact_count` (`1,671`) drifts from actual `case_evidence_artifacts` (`1,529`) by **142 rows** due to non-atomic `INSERT OR REPLACE` without stale-row cleanup. |
| `case_evidence_artifacts` | **1,529** | Covers `2.053 GB` & `11,452` PDF pages (`pdf_office_document`: 832, `visual_av_exhibit`: 591, `email_correspondence`: 59, `deep_research_report`: 47). Contains **`184` duplicate-SHA256 rows** (`1,345` unique `sha256`) and **`53` stale/missing disk paths** (`1,476` live). Fill rates: `case_references_json` **2.6%** (`39/1,529`), `procedural_tags_json` **12.3%** (`188/1,529`), `legacy_label` **0.0%** (`0/1,529`). |
| `case_email_chronology` | **150** | Extracted from `60` printed-email PDFs (`2019-09`..`2026-09`, avg `3,032.6` chars; `is_institutional`: 55 True / 95 False). Fill-rate gaps: `sent_at_iso` **61.3%** (`92/150` — **58 turns lack parsed ISO timestamps**), `recipients_json` **52.0%** (`78/150`), `sender_domain` **74.7%** (`112/150`), `case_references_json` **19.3%**, and `body_excerpt` truncates full text. |
| `case_deep_research_links` | **97** | `leabharlann_corpus`: 96, `gdrive_gdoc_export`: 1 (100% fill rate, keyword-heuristic relevance only). |
| `case_hitl_annotations` | **0** | **0 / 1,529 artifacts (0.0%)** annotated. Flat university-centric schema lacks NI/ROI causes of action, `TrackIsolation`, `PrivilegeClass`, `PoIRedactionTier`, `safety_hold`, or bbox/timestamp span anchors. |
| *(Missing)* `case_local_llm_analyses` | **N/A** | **Table does not exist** — `analyze_case_artifact_local()` returns ephemeral JSON and discards local Gemma 4 outputs. |

### 2.4 Local Runtime & Full-Stack Maturity Matrix
Live loopback health probes during the audit showed local services currently **stopped/unmounted** on `127.0.0.1` (`:8888` Unsloth Gemma 4 offline, `:8892` System-1 `kev-4b-gguf` offline, `:8181` Lakekeeper & `:3900`/`:3903` Garage S3 tunnel down), underscoring the need for deterministic offline fallbacks and a one-command bootstrap (`mise run ciandlithe:vault:up`).

| Stack Layer | Repo Location | Current Maturity | Critical Gap for NI/ROI Civil Suit + Criminal-Referral Isolation |
| :--- | :--- | :---: | :--- |
| **NI Public-Law DLT** | `sruth/ciandlithe/dlt_sources/ciandlithe/northern_ireland/` | **15% (2 files)** | Only `legislation.py` & `nidirect.py` exist; `courts/` is empty; **15+ allowlisted NI bodies** (`courtsni.gov.uk`, `judiciaryni.uk`, `bailii.org`, `equalityni.org`, `psni.police.uk`, `ppsni.gov.uk`, OITFET, NIPSO) have zero DLT crawlers; 8-jurisdiction `dlt_sources/law/**` returns `[]`. |
| **ROI Public-Law DLT** | `sruth/ciandlithe/dlt_sources/ciandlithe/ireland/` | **75% (13 files)** | `courts_ie`, `irish_statute_book`, `injuries_ie`, `workplace_relations` wired; `court_forms_source.py` covers District Court Domestic Violence forms only (missing Plenary/PI Summons & NI Writ/Order 24). |
| **Multimodal OCR & ASR** | `meaisinfhoghlaim/{document_factory,ocr,alignment,media}/` | **50% (Unwired)** | `LazyPDFFactory`, `EnsembledExtractor`, `document_render_service.py` (`.heic`/bbox/diff), and `WhisperXAligner` exist in monorepo, **none** are called by `private_case_engine.py`; standalone local diarized ASR extractor is missing. |
| **Pydantic v2 + HF Transformers Legal Schemas** | `schemas_src/sruth/ciandlithe/` | **35%** | 4 `.py` files exist; `private_case_and_email_chronology.py` uses cloud-first `client Primary` instead of `UnslothVaultOnly` and lacks NI/ROI claim-element, track-isolation, privilege, PoI, contradiction, and damages types. |
| **DuckDB / DuckLake / Iceberg** | `case_studies/private_case_engine.py` & `bonneagar/stacks/lakehouse/` | **30%** | Local 5-table DuckDB only; missing 9 litigation tables, stale-row reconciliation, isolated `ciandlithe-private-vault` Garage bucket, `ducklake_ciandlithe_private` catalog, and `ZeroEgressViolationError` MotherDuck guard. |
| **CocoIndex 1.4 & LanceDB** | `sruth/ciandlithe/cocoindex_flows/` & root `cocoindex_flows/` | **40% (OSINT only)** | `LeabharlannLawFlow` and 6 ROI law flows exist; **0 NI law flows** and **0 private vault (`dlithe_vault`) hybrid vector+FTS RRF flows**. |
| **Graphiti / FalkorDB KG** | `agents/meaisinfhoghlaim/memory/graphiti_store.py` | **25% (Unsafe default)** | Zone-B `:8892` admission gate exists, `_get_client()` lacks local `:8888` LLM/embedder override, and `sruth/ciandlithe` writes zero bi-temporal episodes/contradictions. |
| **Dagster 5-Layer Orchestration** | `sruth/ciandlithe/orchestration/defs/1..5_*/` | **0% (Empty stubs)** | All 5 layer packages contain empty `__init__.py` files; root `orchestration/defs/1_ingestion/law/` has `ie/` only (`ni/` missing). |
| **Marimo Dashboards** | `sruth/ciandlithe/notebooks/` & `notebooks/45_*.py` | **20%** | `sruth/ciandlithe/notebooks/` has 0 `.py` files; root `45_unified_deep_research_and_ciandlithe_cases.py` is read-only overview without backlog audit, contradiction matrix, or damages modeling. |
| **Web UI / Hono / Convex / A2UI** | `web/apps/cianfhoghlaim-nua` & `web/hono-api/src/routes/sruth/` | **45%** | `/ciandlithe` & 3-pane `/ciandlithe-workbench` + 6 Hono endpoints work locally, capped at 250 artifacts / 300 turns / 150-turn `.md` export; university-only tags; 0 `@cianfhoghlaim/a2ui` legal cards; 0 `schema-codegen` targets. |
| **Private Pangolin & Plane 3 DR** | `bonneagar/stacks/` & `gdrive_rclone.py` | **40%** | `docuseal` stack & `gdrive_rclone.py` (`DEFAULT_VAULT_EXCLUDES`) exist; `bonneagar/stacks/ciandlithe-workbench/`, `ai-vault.cianfhoghlaim.ie`, and `dlithe-crypt` (`rclone crypt`) DR sync are not yet provisioned. |

---

## 3. 3-Plane Storage & Zero-Trust Pangolin Infrastructure Design

### 3.1 Multi-Plane Architecture Diagram

```mermaid
flowchart TB
    subgraph PLANE1["Plane 1: Local Air-Gapped Hot Vault (MacBook M4 Max — bunchloch)"]
        V_RAW["stedding/dlithe_vault/<br/>9,302 files (5.42 GB) — Write-Once Originals"]
        V_DB["ciandlithe_private_cases.duckdb<br/>+ Local LanceDB + FalkorDB Lite"]
        V_LLM["Loopback Tier-3 AI<br/>Unsloth Gemma 4 (:8888/v1)<br/>System-1 kev-4b (:8892/v1/systemone)<br/>Classical OCR (:5001/:8001/:8889-8891) + Local WhisperX"]
        V_RAW --> V_DB
        V_LLM <--> V_DB
    end

    subgraph PANGOLIN["Zero-Trust Private Pangolin Access Plane (WireGuard + PocketID + TinyAuth)"]
        PG_WB["https://dlithe.cianfhoghlaim.ie<br/>ciandlithe-workbench (:7780 UI / :8788 Hono)"]
        PG_MO["https://dlithe-notebooks.cianfhoghlaim.ie<br/>ciandlithe-marimo (:2719)"]
        PG_DS["https://forms.cianfhoghlaim.ie (DocuSeal :3030)<br/>+ stirling.cianfhoghlaim.ie (Bates/PDF)"]
        PG_AI["https://ai-vault.cianfhoghlaim.ie<br/>Private AI Gateway (ai-dlithe-vault)<br/>ONLY :8888 + :8892 (LiteLLM EXCLUDED)"]
        PG_WB <--> V_DB
        PG_MO <--> V_DB
        PG_WB --> PG_DS
        PG_WB --> PG_AI
        PG_AI --> V_LLM
    end

    subgraph PLANE2["Plane 2: Deployed Self-Hosted Lakehouse (bonneagar/stacks/lakehouse on arm1-oci)"]
        subgraph P2_PRIV["Zone-B Private Vault Namespace (127.0.0.1 Tunnel ONLY — NO Public S3)"]
            G_PRIV["Garage S3 (:3900)<br/>Bucket: ciandlithe-private-vault<br/>Scoped Key: ciandlithe-vault"]
            LK_PRIV["Lakekeeper (:8181/catalog) + PG (:5433)<br/>DB: ducklake_ciandlithe_private<br/>(PlanetScale PS-5 HARD-DISABLED)"]
            G_PRIV <--> LK_PRIV
        end
        subgraph P2_PUB["Zone-A Public OSINT Namespace"]
            G_PUB["Garage S3 (:3900)<br/>Bucket: ciandlithe-osint-ni-roi<br/>Scoped Key: ciandlithe-osint"]
            MD_PUB["MotherDuck (md:ciandlithe)<br/>+ Convex Zone-A Public Statutes/Brackets"]
            G_PUB --> MD_PUB
        end
    end

    subgraph PLANE3["Plane 3: Google Drive 20 TB Disaster Recovery & Public Archive"]
        GD_CRYPT["rclone crypt Remote: dlithe-crypt:<br/>XSalsa20+Poly1305 Content + AES-EME Filenames<br/>Keys in Infisical dev-baile/ciandlithe/*"]
        GD_RAW["Unencrypted Remote: archive-raw:<br/>public/ciandlithe/{ni_authorities,roi_authorities,court_forms_blank}/<br/>(DEFAULT_VAULT_EXCLUDES Enforced)"]
    end

    V_DB -- "PyIceberg Commit / DuckLake Snapshot<br/>over WireGuard/SSH 127.0.0.1 Tunnel" --> LK_PRIV
    V_RAW -- "Client-Side Encrypted DR Copy<br/>+ rclone cryptcheck --one-way" --> GD_CRYPT
    MD_PUB -. "Read-Only Statutory &<br/>NI Green Book / JC Guidelines Lookup" .-> V_DB
    G_PUB --> GD_RAW
```

### 3.2 Plane 1 — Local Hot Vault (`bunchloch` M4 Max)
- **Role**: Authoritative low-latency ingestion, Apple Silicon Metal GPU OCR/VLM/ASR execution, primary DuckDB (`stedding/dlithe_vault/ciandlithe_private_cases.duckdb`), local LanceDB (`stedding/dlithe_vault/lancedb/`), and embedded FalkorDB Lite (`stedding/dlithe_vault/falkordb.db`).
- **Immutability Contract**: Evidence roots (`private_case_evidence/`, `health/`, `law/`, `instagram_output/`, `politics_self/`, `../new_disability_allowance_application/`) are mounted read-only (`:ro`) into containers. Derived OCR crops, diarized transcripts, DuckDB tables, and export bundles write only to `stedding/dlithe_vault/{derived,schedules,bundles,sync-reports}/`.
- **Loopback Service Fleet**:
  - `http://127.0.0.1:8888/v1`: Unsloth Studio Gemma 4 (`unsloth/gemma-4-26B-A4B-it-GGUF:UD-Q4_K_XL` for Pydantic v2 + HF Transformers reasoning/dense 2048px page VLM; `unsloth/gemma-4-E4B-it-GGUF:UD-Q4_K_XL` for high-throughput screenshot triage).
  - `http://127.0.0.1:8892/v1/systemone`: Zone-B System-1 `kev-4b-gguf` fast pre-router (`httpx.Client(trust_env=False)`).
  - `127.0.0.1:{5001,8001,8889,8891}`: Local `docling-serve`, `dots-ocr`, `tesseract`, and `paddleocr` containers (`CLASSICAL_OCR` in `meaisinfhoghlaim/models/registry.py`).

### 3.3 Plane 2 — Deployed Self-Hosted Lakehouse (`bonneagar/stacks/lakehouse`) & Hard MotherDuck Firewall
- **Topology**: Uses the 16-service `bonneagar/stacks/lakehouse/` stack (`compose.yaml` + `compose.oci.yaml` binding ports to `127.0.0.1` on `arm1-oci`, bridged to `bunchloch` via `mise run data:lakehouse:connect start` or local offline mode `mise run lakehouse:up -- --local`):
  - **Garage S3 (`dxflrs/garage:v2.4.1`, `:3900`)**: Extend `bonneagar/stacks/lakehouse/garage_init.py` (`LAKEHOUSE_BUCKETS`) with two cryptographically and IAM-key separated buckets, paired with path-style public-ingress hardening in `bonneagar/stacks/lakehouse/blueprint.yaml`:
    1. `ciandlithe-private-vault` (dedicated Garage key `ciandlithe-vault`, read/write ONLY to this bucket; **omitted from `public-resources:` in `bonneagar/stacks/lakehouse/blueprint.yaml`, backed by moving root path-style `lakehouse-s3` `s3.lakehouse.cianfhoghlaim.ie` to `private-resources:` AND enforcing a Traefik/Pangolin edge deny rule blocking `/ciandlithe-private-vault*` and `Host: ciandlithe-private-vault.*` on public ingress**). Stores hash-addressed Iceberg/DuckLake Parquet snapshots (`s3://ciandlithe-private-vault/{ducklake,iceberg}/`), reachable only via `127.0.0.1:3900` loopback/WireGuard tunnel.
    2. `ciandlithe-osint-ni-roi` (dedicated Garage key `ciandlithe-osint`). Stores allowlisted public NI/ROI legislation, court rules, BAILII/Judiciary NI/Courts.ie judgments, and blank court templates.
  - **Catalog Isolation (`db_manifest.yaml` + `init-db.sql` on `lakehouse-postgres:5432` / host `:5433`)**:
    - Provision `ducklake_ciandlithe_private` owned by dedicated Postgres role `ciandlithe_vault_role` (`PLANETSCALE_DATABASE_URL` hard-disabled so metadata never replicates to PlanetScale `PS-5`) and `ducklake_ciandlithe_osint` for Zone-A public tables.
  - **Lakekeeper Iceberg REST (`quay.io/lakekeeper/catalog:v0.13.1`, `:8181/catalog`)**:
    - Register isolated warehouse `s3://ciandlithe-private-vault/iceberg/` protected by `LAKEKEEPER__PG_ENCRYPTION_KEY` and PocketID OIDC (`LAKEKEEPER__OPENID_PROVIDERS=https://auth.cianfhoghlaim.ie`, `Admin` role only).
    - Follow the canonical **Two-Read / One-Write** contract (`.agents/skills/iceberg-lakekeeper/SKILL.md`): commit ACID snapshots via `PyIceberg 0.11.1+` (`/v1/transactions/commit`) for immutable pre-filing/Order-24 court freeze tags; query time-travel snapshots JVM-free via native DuckDB core `iceberg` & `ducklake` extensions:
      ```sql
      CREATE OR REPLACE SECRET gs3_ciandlithe_vault (
          TYPE S3, PROVIDER config,
          KEY_ID getenv('CIANDLITHE_GARAGE_VAULT_ACCESS_KEY'),
          SECRET getenv('CIANDLITHE_GARAGE_VAULT_SECRET_KEY'),
          REGION 'garage', ENDPOINT '127.0.0.1:3900',
          USE_SSL false, URL_STYLE 'path'
      );
      ATTACH 'ducklake:postgres:host=127.0.0.1 port=5433 dbname=ducklake_ciandlithe_private'
          AS ciandlithe_lake (DATA_PATH 's3://ciandlithe-private-vault/ducklake/');
      ATTACH 'ciandlithe_private' AS ic_priv (
          TYPE iceberg, SECRET gs3_ciandlithe_vault,
          ENDPOINT 'http://127.0.0.1:8181/catalog'
      );
      -- Reproducible Order 24 discovery snapshot query:
      SELECT * FROM ic_priv.ciandlithe_private.case_claim_elements AT (VERSION => 42);
      ```
- **Hard MotherDuck (`md:ciandlithe`) & Cloud Egress Firewall**:
  - `md:ciandlithe` and Cloudflare R2 remain **100% Zone-A OSINT-only** (`dlt_sources/ciandlithe/common/osint_allowlist.yaml`).
  - Add `enforce_private_vault_destination_firewall(clearance_zone, destination_name)` in `sruth/ciandlithe/dlt_sources/common/named_destinations.py`: whenever `clearance_zone == "PRIVATE_VAULT"`, strip `MOTHERDUCK_TOKEN`, `CLOUDFLARE_API_TOKEN`, and `PLANETSCALE_DATABASE_URL` from the worker subprocess environment and raise `ZeroEgressViolationError` if `destination_name` resolves to `motherduck`, `cloudflare_r2`, `planetscale_ps5`, `convex_cloud`, `modal`, or `colab`.

### 3.4 Plane 3 — Google Drive Backup & Archive (`rclone crypt` vs `gdrive_rclone.py`)
- **Two-Remote Cryptographic Split** (extending `dlt_sources/common/destinations/gdrive_rclone.py` and `bonneagar/config/archive_storage.example.yaml`):
  1. **Unencrypted Public Remote (`archive-raw:`) — Public NI/ROI Legal Authorities & Blank Forms Only**:
     - Path: `archive-raw:cianfhoghlaim_raw/public/ciandlithe/{ni_authorities,roi_authorities,court_forms_blank}/`.
     - `DEFAULT_VAULT_EXCLUDES = ("**/dlithe_vault/**", "**/chosaint_vault/**", "**/identity/**", "**/.gnupg/**", "**/*.key", "**/*.pem")` remains unconditionally enforced on `archive-raw`.
  2. **Zero-Knowledge Encrypted Vault Remote (`dlithe-crypt:`) — `stedding/dlithe_vault` Disaster Recovery**:
     - Hydrated at runtime to `0600` tmpfs via Infisical/Locket (`mise run ciandlithe:archive:bootstrap`):
       ```ini
       [dlithe-crypt]
       type = crypt
       remote = archive-raw:cianfhoghlaim_raw/encrypted/ciandlithe_vault
       filename_encryption = standard
       directory_name_encryption = true
       data_encryption = true
       password = <rclone-obscured 256-bit key from infisical://dev-baile/ciandlithe/rclone_crypt_password>
       password2 = <rclone-obscured 256-bit salt from infisical://dev-baile/ciandlithe/rclone_crypt_salt>
       ```
     - **Cryptographic Guarantees**: Client-side **XSalsa20 + Poly1305** authenticated stream encryption (64 KiB blocks + 24-byte random nonce) for file bytes and **AES-EME** (base32hex) for file and directory names. Google Drive observes only opaque ciphertext; zero filenames, folder depth, EXIF, or document contents are visible to Google.
     - **Key Isolation**: Dedicated `infisical://dev-baile/ciandlithe/rclone_crypt_{password,salt}` keys (separate blast radius from general media archive; `forbid_crypt_secrets: true` prevents syncing these keys to GitHub Actions, Modal, or Colab).
     - **Guardrail in `gdrive_rclone.py`**: Add `is_crypt_remote: bool = False` and `allow_crypt_vault: bool = False` to `RcloneBlobConfig`. Before permitting any `dlithe_vault` source path, programmatically inspect `rclone listremotes --long` to verify the target remote's type is `crypt` (raising `ZeroEgressViolationError` otherwise), always excluding `.venv`/`__pycache__`/`node_modules`, using copy-only semantics (`rclone copy`, never `sync --delete`), and verifying backup parity via **`rclone cryptcheck <local_dir> dlithe-crypt:blobs/ --one-way`**.

### 3.5 Private Pangolin Access Plane (`bonneagar/stacks/ciandlithe-workbench/`)
Create a new 6-file GOLD_STANDARD stack at `bonneagar/stacks/ciandlithe-workbench/` (validated by `mise run cic:stack-doctor` and `mise run sync:stacks`, modeled on the existing vault-backed `bonneagar/stacks/docuseal/` stack):
- **The 6 Required GOLD_STANDARD Files**:
  1. `compose.yaml`: Runs `ciandlithe-workbench` (`127.0.0.1:7780:3000` TanStack Start UI + `127.0.0.1:8788:8788` Hono/Python `_sruth_bridge.py` API) and `ciandlithe-marimo` (`127.0.0.1:2719:2719`), mounting `${STEDDING_DIR}/dlithe_vault:/vault:ro` and `${STEDDING_DIR}/dlithe_vault/derived:/vault_derived:rw`, with `PUBLIC_READONLY_MODE=false`, `CIANDLITHE_CLEARANCE_ZONE=PRIVATE_VAULT`, and `UNSLOTH_BASE_URL=http://host.docker.internal:8888/v1`.
  2. `sidecar.yaml`: `ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.2` (`--mode=watch`, user `65532:65532`, `cap_drop: [ALL]`, `security_opt: [no-new-privileges:true]`, `tmpfs: [/run/secrets/locket]`).
  3. `secrets.env`: Strictly `infisical://dev-baile/...` references (`CIANDLITHE_VAULT_DUCKLAKE_PG_URI`, `CIANDLITHE_GARAGE_VAULT_ACCESS_KEY`, `CIANDLITHE_GARAGE_VAULT_SECRET_KEY`, `RCLONE_CRYPT_DLITHE_PASSWORD`, `RCLONE_CRYPT_DLITHE_SALT`, `DOCUSEAL_API_KEY`).
  4. `pangolin.yaml`: 6-label private-resource pattern (`pangolin.private-resources.ciandlithe-workbench.*` and `ciandlithe-marimo.*`, `roles[0]=Admin`, `roles[1]=tinyauth@file`).
  5. `blueprint.yaml`: `public-resources: {}` (empty — **zero public exposure**); defines `private-resources` for `dlithe.cianfhoghlaim.ie` (`:3000`) and `dlithe-notebooks.cianfhoghlaim.ie` (`:2719`), locked to `users: ["${ADMIN_EMAIL}"]` behind PocketID (`ghcr.io/pocket-id/pocket-id:v3.0.0` passkey WebAuthn) + TinyAuth v5 (`tinyauth@file`) + Pangolin WireGuard/Newt site. Pairs with existing private `forms.cianfhoghlaim.ie` (`bonneagar/stacks/docuseal/`) and `stirling.cianfhoghlaim.ie` (`bonneagar/stacks/stirling-pdf/`).
  6. `.env.example`: Documented non-secret template variables.
- **Dedicated Vault AI Gateway (`ai-vault.cianfhoghlaim.ie`)**:
  - Extend `scripts/pangolin/provision_ai_gateway.py` to create private-only AI Gateway resource `ai-dlithe-vault` on `ai-vault.cianfhoghlaim.ie` (no overlapping `ai-public` resource on this FQDN, `auth: "client_identity"`, `roles: ["Admin"]`, `providers: ["unsloth-gemma4-bunchloch", "kev-system1-bunchloch"]`, **`litellm-bunchloch` excluded**).
  - Should `arm1-oci` host any Plane 2 catalog component, enforce the **4-Gate `arm1-oci` Pangolin Deploy Invariant** (`preflight:arm-oci` + `devops:validate-stacks` → `newt_default` attachment & `RestartCount == 0` → `apply-blueprint.sh` dual-site preflight → HTTPS non-404/502 verification).

---

## 4. End-to-End Multimodal Data Engineering Pipeline (Organize, Tag, Label, Process, Audit)

### 4.1 Stage 0 — Forensic Intake, Noise Pruning & Tamper-Evident Chain of Custody
- **Dev-Env Pruning & Expanded Modality Coverage**:
  - Hard-exclude `.venv`, `__pycache__`, `node_modules`, `.git` (eliminating the **59,205 `.venv` noise files / 1.726 GB**).
  - Expand `_SUPPORTED_EXTS` in `private_case_engine.py` to add `.html`, `.mp4`, `.m4a`, `.webp`, `.gif`, `.odt`, `.csv`, `.xlsx`, `.json`, `.jsonl`, `.parquet`, and read-only `.zip` manifest inspection, bringing **all 9 top-level vault folders** (`law` [1,356], `politics_self` [496], `instagram_output` [487], `private_case_evidence` [+111 live & +719 `case_pipeline` read-only labels], `health` [+89]) under unified intake.
- **Content-Addressed Deduplication & Stale-Path Reconciliation**:
  - Separate **Canonical Content Blobs (`sha256` PK)** from **File Path Sightings (`artifact_sightings`)**. The **487 byte-identical `.jpg` files** shared between `instagram_output` and `politics_self` (and the **184 existing duplicate-SHA256 rows**) resolve to single canonical `exhibit_sha256` records with multiple provenance sightings, while the **53 stale/missing paths** in `case_evidence_artifacts` are flagged `disk_status = 'MISSING_RELOCATED'` (matched by `sha256` to relocated files without breaking exhibit IDs) and `case_studies_catalog` counts are recomputed transactionally.
- **Append-Only Hash-Chain & Metadata Preservation**:
  - Capture raw `stat` timestamps, PDF XMP/Info metadata, image EXIF (`DateTimeOriginal` `0x9003`, device model, dimensions via `packages/codeolas/src/cianfhoghlaim/codeolas/fetchers/media.py`), and media container headers (`ffprobe` creation time, duration, codec) *before* any processing.
  - Append every intake, hash re-verification, redaction, and bundle-export event to an append-only `case_custody_ledger` where `entry_hash = sha256(prev_entry_hash || event_payload_canonical_json)` plus detached local GPG/Ed25519 signature and RFC-3161/BagIt manifest export for criminal-referral evidentiary integrity.

### 4.2 Stage 1 — Multimodal Extraction via `meaisinfhoghlaim` (Zero-Egress)
1. **PDF Text & Scanned-PDF Layout OCR (`1,309` PDFs incl. `245` scanned/image-only PDFs)**:
   - Text-native PDFs (`>= 50` non-whitespace chars/page): extract page- and paragraph-anchored `NormalizedBBox` spans + PDF annotations/hyperlinks via `LazyPDFFactory` (`meaisinfhoghlaim/document_factory/pdf_factory.py` → `docling` / `pymupdf4llm`) and `pdf_annotation_extractor.py`.
   - Scanned/image-only PDFs (`245` PDFs: `144` `private_case_evidence`, `82` `health`, `15` `law`, `2` `politics_self`, `2` sibling DA) and mixed pages: route through `assert_airgapped_endpoint()` (`OCR_WEBHOOK_URL=""`) to local `docling-serve` (`:5001`) + `paddleocr` (`:8891`) / `dots-ocr` (`:8001`), escalating low-confidence/handwritten clinical tables to local `gemma-4-26B-A4B` Vision (`:8888`, 2048px).
2. **Screenshots, Social Captures (`instagram_output` / `politics_self`) & `.heic` Photos (`2,488` images)**:
   - Decode `.heic`/`.png`/`.jpg`/`.webp` via `observability/document_render_service.py` (`pillow_heif` / macOS `sips`).
   - Run fast 2-stage local extraction: (a) `paddleocr` (`:8891`) / Apple Vision text + bbox detection, followed by (b) local `gemma-4-E4B` Vision (`:8888`) structured VLM extraction for messaging/social-media screenshots (platform UI chrome, handle/sender, visible timestamp, quoted reply context, threat/harassment indicators).
3. **Audio & Video Diarized ASR (`153` true content files / `1.91 GB`: `105 .opus`, `25 .mov`, `20 .mp4`, `3 .m4a`)**:
   - Build standalone zero-egress module `meaisinfhoghlaim/speech/local_vault_asr.py` (and register in `meaisinfhoghlaim/models/model_registry.py` for `mise run lint:registry`): extract 16 kHz mono WAV stream in memory/tmpfs via `ffmpeg`, transcribe locally with `whisper-large-v3` (`mlx-whisper` on Apple Silicon Metal / `faster-whisper` fallback), force-align word timestamps via `meaisinfhoghlaim/alignment/transcript_aligner.py` (`WhisperXAligner`), and attach local speaker diarization labels (`SPEAKER_00`, `SPEAKER_01`) with millisecond `[start_ms, end_ms]` spans.
4. **Email, Printed-Email PDF & `.html` Thread Reconstruction (`150` existing turns + `465 .html` + `657` unindexed PDFs)**:
   - Extend `dlt_sources/local/email_correspondence.py` with `parse_html_email_capture()` (Gmail/Outlook/Apple Mail saved `.html` DOM parser) and multi-locale UK/IE date parser (`DD/MM/YYYY`, `D Month YYYY`, RFC-2822) + Pydantic v2 + HF Transformers Tier-3 fallback to close the **38.7% (`58/150`) missing `sent_at_iso` gap** and **48.0% missing `recipients_json` gap**, storing full non-truncated turn text in `case_email_chronology.full_body_text`.

### 4.3 Stage 2 — Pydantic v2 + HF Transformers Tier-3 Taxonomy & Labeling Schema
Because `schemas_src.cli` compiles all `schemas_src/**/*.py` files into a single flat global namespace, declare `client<llm> UnslothVaultOnly` **once** in `schemas_src/clients/ciandlithe_vault.py` (`http://127.0.0.1:8888/v1`, **zero cloud fallback**), reference `client UnslothVaultOnly` inside `schemas_src/sruth/ciandlithe/ni_roi_civil_litigation_vault.py`, and re-pin `schemas_src/sruth/ciandlithe/private_case_and_email_chronology.py` away from `client Primary`:

```python
// 1. schemas_src/clients/ciandlithe_vault.py (Declared ONCE in flat global Pydantic v2 + HF Transformers namespace)
client<llm> UnslothVaultOnly {
  provider "openai-generic"
  options {
    base_url "http://127.0.0.1:8888/v1"
    api_key  "local-unsloth-vault"
    model    "unsloth/gemma-4-26B-A4B-it-GGUF"
    temperature 0.1
  }
  retry_policy Tier3
}
```

```python
// 2. schemas_src/sruth/ciandlithe/ni_roi_civil_litigation_vault.py
// STRICT ZERO-EGRESS: References UnslothVaultOnly (from schemas_src/clients/ciandlithe_vault.py).

enum JurisdictionScope {
  NI_PRIMARY          @description("Northern Ireland High Court KBD / County Court / OITFET")
  ROI_SECONDARY       @description("Republic of Ireland High/Circuit Court / PIAB / WRC")
  CROSS_BORDER_NI_ROI @description("Cross-border tort, employment, enforcement, or dual-domicile facts")
  UK_ENG_ANCILLARY    @description("Ancillary England & Wales statutory/regulatory records")
}

enum TrackIsolation {
  CIVIL_PRIMARY  @description("Disclosable or pleading-relevant in NI/ROI civil damages action")
  CRIMINAL_HOLD  @description("Quarantined for PSNI/PPS NI or Garda referral; EXCLUDED from routine civil bundle")
  SHARED_FACT    @description("Underlying primary exhibit usable in civil track and sealed criminal pack under separate redaction")
}

enum PrivilegeClass {
  NONE
  LEGAL_ADVICE_PRIVILEGE  @description("Confidential solicitor/counsel legal advice — Order 24 Part II")
  LITIGATION_PRIVILEGE    @description("Dominant purpose litigation preparation / expert instruction — Order 24 Part II")
  WITHOUT_PREJUDICE       @description("Genuine settlement negotiation correspondence")
  PUBLIC_INTEREST_SAFETY  @description("Safety-sensitive third-party/associate material flagged for solicitor protective-order review")
}

enum PoIRedactionTier {
  TIER_0_SEALED_MASTER     @description("Unredacted original hash-verified exhibit for court/PSNI sealed master only")
  TIER_1_CIVIL_DISCLOSURE  @description("Order 24 Part I civil disclosure — non-party PII & safety-hold identifiers redacted")
  TIER_2_COUNSEL_BRIEF     @description("Pseudonymized criminal-associate tokens & redacted personal contact coordinates")
  TIER_3_CLOUD_SAFE_ABSTRACT @description("Zero names, dates, refs, or excerpts — structural/legal categories only")
}

enum ActorRole {
  CLAIMANT
  FORMER_CEO_DEFENDANT
  CORPORATE_EMPLOYER_ENTITY
  DANGEROUS_CRIMINAL_ASSOCIATE
  TREATING_CLINICIAN_EXPERT
  INSTITUTIONAL_OFFICER
  WITNESS_THIRD_PARTY
  LEGAL_REPRESENTATIVE
  LAW_ENFORCEMENT_REGULATOR
}

class DisabilityHarmCausalLink {
  condition_domain string @description("e.g., T1D glycemic autonomy, TBI/neurological, C-PTSD/psychiatric exacerbation")
  pre_conduct_baseline_summary string
  alleged_ceo_conduct_or_omission string
  post_conduct_exacerbation_delta string
  thin_skull_foreseeability_note string @description("Eggshell-skull / talem qualem causal mechanism")
  supporting_span_anchors string[] @description("artifact_id#p=<page>&bbox=<...> or #t=<start_ms>-<end_ms>")
  clinical_corroboration_level "CLINICAL_RECORD" | "CONTEMPORANEOUS_REPORT" | "SELF_REPORT_ONLY"
}

class ContradictionFlag {
  contradiction_type "DATE_MISMATCH" | "PRIOR_INCONSISTENT_STATEMENT" | "METADATA_VS_ASSERTED_DATE" | "POLICY_VS_CONDUCT"
  statement_a_anchor string
  statement_b_anchor string
  analytic_explanation string
  impeachment_value "HIGH" | "MEDIUM" | "LOW"
}

class ClaimElementMapping {
  jurisdiction JurisdictionScope
  cause_of_action "NI_DDA_1995" | "NI_HARASSMENT_ORDER_1997" | "NEGLIGENCE_PERSONAL_INJURY" | "WILKINSON_V_DOWNTON_TORT" | "BREACH_OF_CONTRACT_IMPLIED_TRUST" | "ROI_EQUAL_STATUS_EMPLOYMENT_EQUALITY" | "ROI_CIVIL_LIABILITY_PI"
  legal_element "DUTY_OR_STATUTORY_SCOPE" | "BREACH_OR_COURSE_OF_CONDUCT" | "CAUSATION_THIN_SKULL" | "REMOTENESS_KNOWLEDGE" | "QUANTIFIABLE_LOSS_DAMAGE"
  strength_score float
  rationale string
  span_anchors string[]
}

class VaultExhibitLitigationLabel {
  artifact_id string
  jurisdiction_scope JurisdictionScope
  track_isolation TrackIsolation
  privilege_class PrivilegeClass
  poi_redaction_tier PoIRedactionTier
  safety_hold bool
  asserted_event_date_iso string?
  actors ActorRole[]
  claim_elements ClaimElementMapping[]
  disability_causal_links DisabilityHarmCausalLink[]
  contradictions ContradictionFlag[]
  green_book_or_jc_bracket_hint string?
  osint_ceiling_enforced bool
  analyst_review_required bool
}

function LabelVaultExhibitZeroEgress(
  artifact_id: string,
  modality: string,
  metadata_json: string,
  extracted_spans_text: string
) -> VaultExhibitLitigationLabel {
  client UnslothVaultOnly
  prompt #"
    {{ _.role("user") }}
    Analyze this air-gapped vault exhibit for Northern Ireland (primary) and Republic of Ireland
    (secondary/cross-border) civil litigation preparation and track isolation.
    Cite exact span anchors, never fabricate dates or quotes, flag criminal-associate safety risks
    under CRIMINAL_HOLD, and set analyst_review_required = true.

    {{ ctx.output_format }}

    Artifact ID: {{ artifact_id }} ({{ modality }})
    Metadata: {{ metadata_json }}
    Extracted Spans:
    {{ extracted_spans_text }}
  "#
}
```

### 4.4 Stage 3 — Normalized DuckLake / Iceberg Schema DDL + CocoIndex 1.4 RRF + Graphiti KG
Extend `ciandlithe_private.*` in `ciandlithe_private_cases.duckdb` (Plane 1) and replicate curated snapshots to `ducklake_ciandlithe_private` / Lakekeeper Iceberg `ic_priv.ciandlithe_private.*` (Plane 2) with **9 new normalized tables** alongside the 5 reconciled core tables:

```sql
-- 1. Append-only Tamper-Evident Chain of Custody Ledger
CREATE TABLE IF NOT EXISTS ciandlithe_private.case_custody_ledger (
    custody_seq BIGINT PRIMARY KEY,
    artifact_id VARCHAR NOT NULL,
    sha256 VARCHAR NOT NULL,
    event_type VARCHAR NOT NULL, -- 'INTAKE_HASHED' | 'REVERIFIED' | 'OCR_EXTRACTED' | 'REDACTED_EXPORT' | 'CRIMINAL_PACK_SEALED'
    source_rel_path VARCHAR NOT NULL,
    file_mtime_utc TIMESTAMP,
    exif_or_header_json VARCHAR NOT NULL,
    actor_id VARCHAR NOT NULL,
    prev_entry_hash VARCHAR NOT NULL,
    entry_hash VARCHAR NOT NULL,
    signature_detached VARCHAR,
    recorded_at_utc TIMESTAMP NOT NULL
);

-- 2. Deduplicated File Sightings (resolves 487 instagram_output/politics_self duplicates & 53 relocated files)
CREATE TABLE IF NOT EXISTS ciandlithe_private.case_artifact_sightings (
    sighting_id VARCHAR PRIMARY KEY,
    sha256 VARCHAR NOT NULL,
    artifact_id VARCHAR NOT NULL,
    case_id VARCHAR NOT NULL,
    top_folder VARCHAR NOT NULL,
    rel_path VARCHAR NOT NULL,
    disk_status VARCHAR NOT NULL, -- 'LIVE' | 'MISSING_RELOCATED' | 'QUARANTINED_VENV'
    first_seen_utc TIMESTAMP NOT NULL,
    last_verified_utc TIMESTAMP NOT NULL
);

-- 3. Multimodal Page, BBox & Diarized ASR Spans (replaces discarded PDF samples & zero-OCR/ASR gaps)
CREATE TABLE IF NOT EXISTS ciandlithe_private.case_multimodal_spans (
    span_id VARCHAR PRIMARY KEY,
    artifact_id VARCHAR NOT NULL,
    case_id VARCHAR NOT NULL,
    modality VARCHAR NOT NULL, -- 'PDF_TEXT' | 'PDF_OCR' | 'IMAGE_OCR_VLM' | 'AUDIO_ASR_DIARIZED' | 'HTML_EMAIL_TURN'
    page_number INTEGER,
    bbox_norm_json VARCHAR,    -- [x0, y0, x1, y1] normalized 0..1 for /api/render/crop
    start_ms BIGINT,
    end_ms BIGINT,
    speaker_label VARCHAR,
    extractor_model_id VARCHAR NOT NULL,
    confidence DOUBLE NOT NULL,
    span_text VARCHAR NOT NULL,
    created_at_utc TIMESTAMP NOT NULL
);

-- 4. Persisted Local Tier-3 Pydantic v2 + HF Transformers / Gemma-4 Analyses & Track Isolation Classification
CREATE TABLE IF NOT EXISTS ciandlithe_private.case_local_llm_analyses (
    analysis_id VARCHAR PRIMARY KEY,
    artifact_id VARCHAR NOT NULL,
    case_id VARCHAR NOT NULL,
    model_id VARCHAR NOT NULL,
    prompt_sha256 VARCHAR NOT NULL,
    jurisdiction_scope VARCHAR NOT NULL, -- 'NI_PRIMARY' | 'ROI_SECONDARY' | 'CROSS_BORDER_NI_ROI' | 'UK_ENG_ANCILLARY'
    track_isolation VARCHAR NOT NULL,    -- 'CIVIL_PRIMARY' | 'CRIMINAL_HOLD' | 'SHARED_FACT'
    privilege_class VARCHAR NOT NULL,    -- 'NONE' | 'LEGAL_ADVICE_PRIVILEGE' | 'LITIGATION_PRIVILEGE' | 'WITHOUT_PREJUDICE' | 'PUBLIC_INTEREST_SAFETY'
    poi_redaction_tier VARCHAR NOT NULL,
    safety_hold BOOLEAN NOT NULL DEFAULT FALSE,
    asserted_event_date DATE,
    structured_structured_json VARCHAR NOT NULL,
    review_status VARCHAR NOT NULL DEFAULT 'PENDING_HITL', -- 'PENDING_HITL' | 'HITL_APPROVED' | 'HITL_REJECTED'
    zero_egress_verified BOOLEAN NOT NULL DEFAULT TRUE,
    analyzed_at_utc TIMESTAMP NOT NULL
);

-- 5. Unified Actor & Entity Graph Table (Pseudonym-Token Capable)
CREATE TABLE IF NOT EXISTS ciandlithe_private.case_entities_and_actors (
    entity_id VARCHAR PRIMARY KEY,
    case_id VARCHAR NOT NULL,
    pseudonym_token VARCHAR NOT NULL, -- e.g. 'CLAIMANT', 'FORMER_CEO_01', 'CORP_ENTITY_A', 'CRIM_ASSOC_01'
    display_label_vault VARCHAR NOT NULL,
    actor_role VARCHAR NOT NULL,
    jurisdiction_domicile VARCHAR,
    safety_redaction_mandatory BOOLEAN NOT NULL DEFAULT FALSE,
    first_mention_span_id VARCHAR,
    notes VARCHAR
);

-- 6. NI / ROI Cause-of-Action & Claim-Element Matrix
CREATE TABLE IF NOT EXISTS ciandlithe_private.case_claim_elements (
    element_row_id VARCHAR PRIMARY KEY,
    case_id VARCHAR NOT NULL,
    jurisdiction_scope VARCHAR NOT NULL,
    forum VARCHAR NOT NULL,            -- 'NI_HIGH_COURT_KBD' | 'NI_COUNTY_COURT' | 'NI_OITFET' | 'ROI_HIGH_COURT' | 'ROI_PIAB' | 'ROI_WRC'
    cause_of_action VARCHAR NOT NULL,
    legal_element VARCHAR NOT NULL,    -- 'DUTY' | 'BREACH' | 'CAUSATION_THIN_SKULL' | 'REMOTENESS' | 'LOSS'
    artifact_id VARCHAR NOT NULL,
    span_id VARCHAR,
    bates_ref VARCHAR,
    strength_score DOUBLE NOT NULL,
    hitl_verified BOOLEAN NOT NULL DEFAULT FALSE,
    counsel_note VARCHAR,
    updated_at_utc TIMESTAMP NOT NULL
);

-- 7. Longitudinal Disability Baseline-vs-Exacerbation Causation Ledger
CREATE TABLE IF NOT EXISTS ciandlithe_private.case_disability_harm_ledger (
    harm_id VARCHAR PRIMARY KEY,
    case_id VARCHAR NOT NULL,
    condition_domain VARCHAR NOT NULL,
    baseline_date_range VARCHAR NOT NULL,
    baseline_span_ids_json VARCHAR NOT NULL,
    trigger_incident_date DATE,
    conduct_span_ids_json VARCHAR NOT NULL,
    post_event_exacerbation_summary VARCHAR NOT NULL,
    exacerbation_span_ids_json VARCHAR NOT NULL,
    treating_clinician_entity_id VARCHAR,
    green_book_6th_category VARCHAR,
    roi_jc_guidelines_category VARCHAR,
    hitl_verified BOOLEAN NOT NULL DEFAULT FALSE
);

-- 8. Special, General & Aggravated Damages Quantification Ledger
CREATE TABLE IF NOT EXISTS ciandlithe_private.case_damages_ledger (
    damage_item_id VARCHAR PRIMARY KEY,
    case_id VARCHAR NOT NULL,
    jurisdiction_scope VARCHAR NOT NULL,
    currency VARCHAR NOT NULL,          -- 'GBP' (NI) | 'EUR' (ROI)
    head_of_damage VARCHAR NOT NULL,    -- 'SPECIAL_MEDICAL' | 'SPECIAL_EARNINGS_PAST' | 'FUTURE_LOSS_CARE' | 'GENERAL_PSYCH_NEURO' | 'AGGRAVATED_INJURY_TO_FEELINGS' | 'STATUTORY_INTEREST'
    description VARCHAR NOT NULL,
    incurred_date DATE,
    amount_low DECIMAL(14, 2) NOT NULL,
    amount_mid DECIMAL(14, 2) NOT NULL,
    amount_high DECIMAL(14, 2) NOT NULL,
    guideline_authority VARCHAR,        -- e.g. 'NI Green Book 6th Ed. Ch. 4(A)' or 'ROI JC PI Guidelines §4'
    receipt_artifact_id VARCHAR,
    receipt_span_id VARCHAR,
    interest_rate_pct DOUBLE,
    hitl_verified BOOLEAN NOT NULL DEFAULT FALSE
);

-- 9. Statutory Limitation, Pre-Action Protocol & Dual-Bundle Export Tracker
CREATE TABLE IF NOT EXISTS ciandlithe_private.case_deadlines_and_bundles (
    record_id VARCHAR PRIMARY KEY,
    case_id VARCHAR NOT NULL,
    record_kind VARCHAR NOT NULL,       -- 'LIMITATION_DEADLINE' | 'PRE_ACTION_NOTICE' | 'ORDER_24_CIVIL_BUNDLE' | 'CRIMINAL_REFERRAL_PACK'
    jurisdiction_scope VARCHAR NOT NULL,
    statutory_basis VARCHAR NOT NULL,   -- e.g. 'Limitation (NI) Order 1989 Art. 7 (3-yr PI)' | 'Statute of Limitations 1991 s.3 (2-yr ROI PI)'
    accrual_or_knowledge_date DATE NOT NULL,
    stop_clock_date DATE,
    hard_deadline_date DATE NOT NULL,
    bundle_manifest_sha256 VARCHAR,
    output_vault_path VARCHAR,
    excluded_criminal_hold_count INTEGER DEFAULT 0,
    excluded_privileged_part2_count INTEGER DEFAULT 0,
    status VARCHAR NOT NULL,
    updated_at_utc TIMESTAMP NOT NULL
);
```

- **CocoIndex v1.4 Hybrid Vector + FTS RRF (`sruth/ciandlithe/cocoindex_flows/ciandlithe/`)**:
  1. `vault/dlithe_vault_exhibits_flow.py` (`coco.App` + `@coco.fn(memo=True)` + `localfs.walk_dir(..., live=True, debounce=2.0)`): embeds `case_multimodal_spans` using local `google/embeddinggemma-2` (`768-d`, strictly `bfloat16`/`float32`) into local LanceDB table `stedding/dlithe_vault/lancedb/vault_exhibit_spans.lance` with `declare_fts_index("span_text")` for Reciprocal Rank Fusion (RRF) + partition filters on `track_isolation` and `privilege_class`.
  2. `corpus/ni_public_law_flow.py`: fills the empty Northern Ireland law CocoIndex gap (`courtsni`, `judiciaryni`, `bailii_ni`, `ecni_dda`, `ni_green_book_osint`) using `BAAI/bge-m3` / `embeddinggemma-2`.
- **Graphiti Bi-Temporal Knowledge Graph (`sruth/ciandlithe/agents/memory/vault_graphiti.py`)**:
  - Wraps `GraphitiMemoryStore` (`graphiti-core 0.32.1`, embedded `falkordblite` at `stedding/dlithe_vault/falkordb.db` or tunnel `falkor://127.0.0.1:6379`) with explicit loopback `OpenAIGenericClient(base_url="http://127.0.0.1:8888/v1", model="unsloth/gemma-4-26B-A4B-it-GGUF")` and local `embeddinggemma-2` embedder.
  - Models bi-temporal `(valid_at = event/incident timestamp, created_at = communication/filing receipt timestamp)` episodes so contradictions (e.g., an institutional actor claiming ignorance on date $T_2$ when an email/medical notice was delivered on $T_1 < T_2$) surface automatically via `ContradictionFlag` queries.

### 4.5 Stage 4 — Dagster 5-Layer `orchestration/defs/` Asset Graph, `@asset_check`s & `mise` Tasks
Populate the 5 empty layer packages in `sruth/ciandlithe/orchestration/defs/` (omitting `from __future__ import annotations` on `@dg.asset` files per Dagster 1.13 rules) plus root `orchestration/defs/1_ingestion/law/ni/`:
- **`1_ingestion/`**:
  - `ni_public_law_assets.py`: DLT assets for `courtsni_gov_uk`, `judiciary_ni`, `bailii_ni_decisions`, `equality_ni_dda`, `oitfet_ni_tribunals`, `nipso_ni` (Zone A → `ciandlithe-osint-ni-roi` + `md:ciandlithe`).
  - `vault_stage0_intake_assets.py`: `dlithe_vault_pruned_inventory`, `dlithe_vault_custody_hash_chain`, `dlithe_vault_dedup_sightings` (Zone B → Plane 1 DuckDB).
- **`2_materials/`**:
  - `vault_stage1_multimodal_assets.py`: `vault_pdf_layout_ocr_spans` (prioritizing the `245` scanned PDFs), `vault_image_vlm_ocr_spans` (`2,488` deduplicated images), `vault_av_diarized_asr_spans` (`153` AV exhibits), `vault_reconstructed_email_threads` (`465 .html` + printed PDFs).
  - `vault_stage2_structured_labeling_assets.py`: `vault_structured_litigation_labels`, `vault_ni_roi_claim_matrix`, `vault_disability_harm_ledger`, `vault_damages_quantification`.
- **`3_model_lifecycle/`**:
  - `vault_ragas_and_cer_eval_assets.py`: Local RAGAS (`ragas>=0.3.0` pointed at `:8888`) citation-faithfulness scoring + OCR CER/WER checks (`compute_text_diff`).
- **`4_asset_generation/`**:
  - `vault_index_and_bundle_assets.py`: `vault_cocoindex_lance_rrf`, `vault_graphiti_bitemporal_kg`, `ni_order24_civil_bundle_manifest`, `psni_pps_sealed_criminal_pack_manifest`, `plane2_iceberg_snapshot_commit`, `plane3_rclone_crypt_backup`.
- **`5_agent_ops/`**:
  - `litigation_adk_agents.py`: Replace copied LC education stub in `sruth/ciandlithe/agents/adk/agent_registry.py` with 4 local Tier-3 ADK litigation agents (`ni_civil_pleading_analyst`, `disability_causation_auditor`, `chronology_contradiction_hunter`, `track_isolation_redaction_guard` — all enforcing `analyst_review_required = True`).
- **Mandatory Dagster `@asset_check` Gates**:
  1. `check_zero_cloud_egress_env`: Fails if `MOTHERDUCK_TOKEN`, `GEMINI_API_KEY`, or non-loopback `UNSLOTH_BASE_URL` is active in Zone-B runs or if any `.py` vault function uses `client Primary`.
  2. `check_custody_hash_chain_continuity`: Recomputes every `entry_hash` in `case_custody_ledger` and verifies `0` `.venv` files entered `case_evidence_artifacts`.
  3. `check_criminal_hold_civil_bundle_isolation`: Asserts `0` rows with `track_isolation == 'CRIMINAL_HOLD'` or `privilege_class IN ('LEGAL_ADVICE_PRIVILEGE', 'LITIGATION_PRIVILEGE', 'WITHOUT_PREJUDICE')` appear in Order 24 Part I civil disclosure manifests.
  4. `check_email_iso_timestamp_coverage`: Asserts `sent_at_iso` fill rate rises from `61.3%` to `>= 95.0%` (with remaining undated items explicitly flagged `DATE_UNPARSEABLE_HITL_REQUIRED`).
- **New `sruth/ciandlithe/mise.toml` Task Suite**:
  - `ciandlithe:vault:up` (verifies `:8888`, `:8892`, `:5001`, `:8891`, and optional `data:lakehouse:connect` tunnel)
  - `ciandlithe:vault:audit` (runs zero-egress sanitized vault & DuckDB health audit)
  - `ciandlithe:vault:intake` (Stage 0 prune, SHA-256 dedup, custody ledger)
  - `ciandlithe:vault:extract-multimodal` (Stage 1 PDF OCR + screenshot VLM + WhisperX ASR + HTML emails)
  - `ciandlithe:vault:label-structured` (Stage 2 Tier-3 Pydantic v2 + HF Transformers labeling on `:8888`)
  - `ciandlithe:vault:export-order24` & `ciandlithe:vault:export-criminal-pack`
  - `ciandlithe:archive:crypt-backup` (`rclone copy` + `rclone cryptcheck --one-way` to `dlithe-crypt:`)
  - `ciandlithe:lint:zero-egress` (static + runtime egress firewall check)

### 4.6 Stage 5 — Full-Stack Software UI & Workbench (`Marimo` + `cianfhoghlaim-nua` + Hono/Convex/A2UI)
1. **Marimo Case-Audit Notebooks (`sruth/ciandlithe/notebooks/`)**:
   - `01_vault_intake_and_backlog_audit.py`: Live reactive dashboard over `ciandlithe_private_cases.duckdb` tracking OCR/ASR/Pydantic v2 + HF Transformers/HITL completion across all 9 vault folders, deduplicated sightings, and custody hash-chain verification.
   - `02_ni_roi_chronology_and_contradictions.py`: Multi-source timeline joining email turns, medical visits, screenshots, and ASR transcripts (`metadata_ts` vs `asserted_date` vs `hitl_verified_date`) + Graphiti contradiction inspector.
   - `03_disability_causation_and_damages_calculator.py`: Interactive baseline-vs-exacerbation chart + NI Green Book (6th Ed., GBP) & ROI Judicial Council PI Guidelines (EUR) bracket modeler with statutory interest sensitivity sliders.
2. **Unified Web Workbench (`web/apps/cianfhoghlaim-nua`)**:
   - **Avoid TanStack Router Leaf-vs-Layout Collision on `/ciandlithe`**: Because `web/apps/cianfhoghlaim-nua/src/routes/(researcher)/ciandlithe.tsx` currently registers `createFileRoute("/ciandlithe")` as an outlet-less leaf route, migrate `(researcher)/ciandlithe.tsx` → `(researcher)/ciandlithe/index.tsx` first, then add sibling routes `(researcher)/ciandlithe/workbench.tsx` (`/ciandlithe/workbench`, preserving legacy `/ciandlithe-workbench` redirect/alias) and `(researcher)/ciandlithe/{self-rep,wrc,health-complain,piab,coroner,inquest,legal-aid}.tsx`.
   - Upgrade the 3-pane workbench into a **5-Workspace Litigation Studio**:
     - **Workspace A — Multimodal Exhibit Viewer & Span Tagger**: Integrates `observability/document_render_service.py` (`/api/render/{page,crop,meta}`) for interactive PDF/image/`.heic` bounding-box highlighting + synchronized HTML5 local `.mov`/`.opus`/`.mp4` waveform player with clickable `[start_ms, end_ms]` diarized transcript spans. Replaces university-only `BREACH_TAG_PRESETS` with NI/ROI civil tort/DDA/harassment presets + mandatory **`TrackIsolation`**, **`PrivilegeClass`**, **`PoIRedactionTier`**, and **`safety_hold`** controls.
     - **Workspace B — Master Chronology & Contradiction Builder**: Keyset-paginated timeline (removing the hardcoded 250-artifact / 300-turn cap in `get_private_case_detail()`) unifying emails, `.html` captures, clinical records, screenshots, and audio transcripts, highlighting `ContradictionFlag` pairs side-by-side.
     - **Workspace C — NI / ROI Claim-Element & Thin-Skull Causation Matrix**: Drag-and-pin exhibit spans onto every statutory/tort element (`Duty`, `Breach`, `Causation / Thin-Skull`, `Remoteness`, `Loss`) with live limitation-period countdown banners.
     - **Workspace D — Damages Quantification Ledger**: Receipt-linked Special Damages ledger + NI Green Book (6th Ed.) / ROI JC Guidelines General Damages bracket picker + past/future care & loss calculator.
     - **Workspace E — Dual-Track Bundle & DocuSeal Exporter**: Generates (i) **NI High Court RCJ Order 24 List of Documents (Part I & Part II)** + Bates-numbered PDF bundle (via local `stirling-pdf` + `docuseal` cover templates at `forms.cianfhoghlaim.ie`), and (ii) **One-Way Sealed PSNI/PPS Criminal-Referral Pack** (with hard pre-flight assertion that zero privileged civil strategy items leak).
3. **Hono API, `@cianfhoghlaim/a2ui`, `schema-codegen` & Zone-A Convex Boundary**:
   - Extend `scripts/schema-codegen/index.ts` with a `--domain ciandlithe` target generating TypeScript Zod schemas and AG-UI event contracts directly from `schemas_src/sruth/ciandlithe/*.py`.
   - Extend `web/packages/a2ui/src/index.ts` (`@cianfhoghlaim/a2ui`) with 5 legal catalog components: `ClaimElementMatrixCard`, `ChronologyContradictionCard`, `DisabilityDeltaCard`, `DamagesBracketCard`, and `Order24SchedulePreviewCard`.
   - Keep **Convex** (`web/packages/db/convex/schema.ts`) strictly **Zone-A Public OSINT** (`ciandlithe_public_statutes`, `ciandlithe_court_forms_catalog`, `ciandlithe_damages_guidelines_brackets` for NI Green Book & ROI JC tables). Zone-B `dlithe_vault` reads/mutations flow exclusively through self-hosted Hono (`web/hono-api/src/routes/sruth/index.ts` → `_sruth_bridge.py` → local DuckDB / Plane 2 `ducklake_ciandlithe_private`).

---

## 5. Northern Ireland (Primary) & Republic of Ireland (Secondary/Cross-Border) Civil Litigation Engineering Blueprint

### 5.1 Northern Ireland Primary Civil Track (Courts, Statutes, Limitation, Damages & Discovery)
1. **Primary Forums & Procedural Rules**:
   - **High Court of Justice in Northern Ireland — King's Bench Division (KBD)** (Royal Courts of Justice, Chichester Street, Belfast): Primary forum where combined general, special, future-loss, and aggravated damages exceed the NI County Court general civil jurisdiction ceiling (`£30,000`, or `£15,000` personal-injury District Judge tier). Governed by the **Rules of the Court of Judicature (Northern Ireland) 1980 (`RCJ (NI) 1980`)**:
     - Originating process: **Writ of Summons** (`RCJ Order 6`) indorsed with concise nature of claim (preserving limitation immediately upon sealing), followed by **Statement of Claim** (`RCJ Order 18`) pleading material facts, particulars of personal injury/disability exacerbation, and schedule of special loss.
     - Discovery: **`RCJ (NI) 1980 Order 24` List of Documents** — **Schedule 1 Part I** (documents in possession/custody/power which the party does *not* object to produce) vs **Schedule 1 Part II** (documents withheld under Legal Advice Privilege, Litigation Privilege, Without-Prejudice privilege, or public-interest/safety objection) + Schedule 2 (documents formerly held).
   - **NI County Court** (`County Court Rules (NI) 1981` — Civil Bill): Statutory forum for non-employment **Disability Discrimination Act 1995 Part III** goods/facilities/services/education claims (`s.25 DDA 1995`, 6-month primary time limit subject to "just and equitable" extension, with injured-feelings + personal-injury damages).
   - **Office of the Industrial Tribunals and the Fair Employment Tribunal (`OITFET`, Belfast)**: Exclusive statutory forum for **DDA 1995 Part II** employment/office-holder disability discrimination, failure to make reasonable adjustments (`s.4A`), harassment (`s.3B`), and victimisation (`s.55`) against both corporate employer and personally liable aiding/instructing directors/CEOs (`ss.57–58 DDA 1995` — **critical personal-liability hook against a former CEO!**). Strict **3-month primary limitation** (subject to Labour Relations Agency [`LRA`] Early Conciliation stop-clock extension and "just and equitable" discretion).
2. **Core Northern Ireland Substantive Causes of Action**:
   - **CRITICAL STATUTORY DISTINCTION**: **The UK `Equality Act 2010` generally DOES NOT APPLY in Northern Ireland!** NI disability law remains governed by the **`Disability Discrimination Act 1995` (as amended in Northern Ireland** by the `Disability Discrimination (NI) Order 2006`, `SENDO 2005`, and `Autism Act (NI) 2011`, which broadened NI's definition of disability to include social/communication impairment). All Pydantic v2 + HF Transformers validators and UI presets for `NI_PRIMARY` MUST cite **DDA 1995 (NI as amended)** and ECNI Codes of Practice, never mistakenly pleading the GB Equality Act 2010.
   - **Protection from Harassment (Northern Ireland) Order 1997 (`S.I. 1997/1180 (N.I. 9)`)**:
     - `Article 3` prohibition of a course of conduct (`>= 2` occasions) amounting to harassment; **`Article 5` civil remedy** in the NI High Court or County Court granting **damages for anxiety, psychiatric/disability exacerbation, and financial loss** plus civil restraining injunctions (**`Article 5(6)`** makes breach of an `Article 5` civil injunction without reasonable excuse a criminal offence, backed by arrest-warrant powers in `Article 5(3)–(5)`). Personal liability attaches directly to the individual former CEO (and vicariously to the company under *Majrowski v Guy's and St Thomas' NHS Trust* `[2006] UKHL 34`). Limitation under `Limitation (NI) Order 1989` is **6 years** for statutory harassment damages (or **3 years** where framed/pleaded as personal injury — CIANDLITHE's deadline engine conservatively tracks the **3-year** date first!).
   - **Common-Law Negligence, Psychiatric/Neurological Injury & Intentional Infliction of Harm (*Wilkinson v Downton* / *O (A Child) v Rhodes* `[2015] UKSC 32`)**:
     - Direct tortious duty and intentional/reckless conduct calculated to cause physical, neurological, or recognized psychiatric harm.
     - **Eggshell-Skull / *Talem Qualem* Rule**: Once foreseeable risk of personal/psychiatric injury or unlawful harassment/discrimination is established, the defendant CEO takes the disabled claimant *as found* (*Page v Smith*; *Corr v IBC Vehicles*), rendering the defendant liable for the full severity of neurological (TBI), endocrine/metabolic (T1D glycemic destabilization), or C-PTSD decompensation even if an non-disabled person would have suffered lesser harm.
   - **Breach of Contract (Implied Term of Mutual Trust & Confidence — *Malik v BCCI*) & Unlawful Means / Lawful Means Conspiracy**: Available where the former CEO coordinated with associates to inflict damage.
3. **NI Limitation Engine (`Limitation (Northern Ireland) Order 1989`, `S.I. 1989/1339 (N.I. 11)`)**:
   - **Personal Injury / Negligence / Clinical or Disability Exacerbation (`Article 7`)**: **3 years** from the date of accrual *or* the **date of knowledge** (`Article 7(4)–(5)`: when the claimant first had knowledge that the injury/exacerbation was significant and attributable to the defendant's act/omission), subject to the court's equitable override under **`Article 50`**.
   - **General Tort / Contract / Harassment non-PI (`Article 4`)**: **6 years** from accrual (`Article 4(a)` simple contract and `Article 4` general tort; Defamation / Malicious Falsehood: **1 year**, `Article 6`).
   - **Disability/Incapacity Tolling (`Article 48`)**: Tolls limitation during periods where a claimant was under a qualifying legal incapacity ("unsoundness of mind" rendering them unable to manage affairs).
   - **NI High Court Pre-Action Protocol for Personal Injury Litigation**: Requires a formal **Letter of Claim** setting out summary facts, injuries/disability impact, and heads of loss, with **21 days** for acknowledgment and **3 months** for liability investigation response (plus joint/nominated independent medical expert instruction for baseline-vs-exacerbation reports).
4. **NI General Damages Quantification — The NI "Green Book" (6th Edition)**:
   - Northern Ireland awards significantly different (and historically higher) general damages than England & Wales or ROI, governed by the **Judicial Studies Board for Northern Ireland *Guidelines for the Assessment of General Damages in Personal Injury Cases in Northern Ireland* (6th Edition, "The Green Book")**.
   - `case_damages_ledger` models NI Green Book 6th Ed. brackets in **GBP (`£`)** across Psychiatric & Psychological Damage (general psychiatric damage & PTSD/C-PTSD: Minor / Moderate / Moderately Severe / Severe), Head & Brain / Neurological exacerbation, Endocrine/Chronic-Condition exacerbation, **Aggravated Damages** (high-handed, malicious, insulting, or oppressive conduct by a CEO injuring dignity/feelings), **Injury to Feelings** (*Vento* bands as applied by NI Court of Appeal / OITFET), Special Damages (medical, therapy, assistive tech, past earnings), and *Ogden* Actuarial Table multipliers (NI statutory discount rate) for future loss/care, plus High Court statutory interest (`Judicature (NI) Act 1978 s.33A`).
5. **PSNI / PPS NI Criminal-Referral Isolation Firewall**:
   - Criminal offences (e.g., `Protection from Harassment (NI) Order 1997 Art. 4/6` harassment/fear of violence, threats, blackmail, conspiracy, perverting the course of justice, fraud) fall under **PSNI** investigation and **Public Prosecution Service (`PPS NI`)** prosecution (`Test for Prosecution`: Evidential Test — beyond reasonable doubt + Public Interest Test).
   - **Parallel-Proceedings & Contamination Controls**:
     - Issuing a civil Writ in the NI High Court is **not** automatically stayed merely because a PSNI investigation exists; NI courts stay civil proceedings only where the defendant proves a real risk of serious prejudice to a pending criminal trial (*Jefferson Ltd v Bhetcha* principles).
     - **Implied Undertaking Warning**: Documents obtained *from the opponent* via compulsory civil discovery (`RCJ Order 24`) are bound by the strict implied undertaking not to use them for collateral purposes (including handing them to police) without leave of the High Court! Conversely, the claimant's **own pre-existing vault exhibits** (`stedding/dlithe_vault`) carry no such prohibition — *provided* they are packaged from `TIER_0_SEALED_MASTER` originals before being mixed with opponent discovery or privileged civil counsel work-product.
     - Therefore, CIANDLITHE enforces a hard schema rule: any opponent-disclosed documents ingested later carry `origin_source = 'OPPONENT_DISCOVERY_ORDER24'` and are **programmatically blocked** from the PSNI/PPS Criminal-Referral Exporter without an explicit court-leave override flag.

### 5.2 Republic of Ireland Secondary / Cross-Border Track & NI↔ROI Comparison Matrix
- **CRITICAL 2-YEAR LIMITATION & PIAB ALERT FOR ROI**:
  - Under the ROI **`Statute of Limitations (Amendment) Act 1991 s.3`** and **`Civil Liability and Courts Act 2004 s.7`**, personal injury claims (including negligently inflicted psychiatric/disability harm) expire in **2 YEARS** (not 3 years as in NI!), and **`Civil Liability and Courts Act 2004 s.8`** requires a formal **Letter of Claim within 1 month** of the cause of action (delay risks adverse cost penalties).
  - Most ROI personal-injury claims (including employer negligence causing personal injury) **MUST first be submitted to the Injuries Resolution Board (`PIAB`, formerly Personal Injuries Assessment Board)** under the `PIAB Acts 2003–2023` to stop the 2-year clock (`s.50`) and obtain a **`Section 14` / `Section 17` Authorisation** before issuing a High Court Personal Injuries Summons (verified by `s.14` Affidavit of Verification).
  - ROI Workplace Relations Commission (`WRC`) claims under the `Employment Equality Acts 1998–2015` / `Equal Status Acts 2000–2018` carry a **6-month** deadline (extendable to **12 months** for reasonable cause; note Equal Status Act `Form ES.1` requires notification within **2 months**!).

| Dimension | Northern Ireland (Primary — `UK-NIR`) | Republic of Ireland (Secondary — `IE`) | Cross-Border NI ↔ ROI Engineering Rule |
| :--- | :--- | :--- | :--- |
| **Superior & Lower Civil Courts** | **NI High Court (King's Bench Division)** (`>£30k`, Writ + Statement of Claim) · **NI County Court** (`<=£30k`, Civil Bill) | **ROI High Court** (`>€75k` general / `>€60k` PI, Plenary or PI Summons) · **Circuit Court** (`<=€75k` / `<=€60k` PI) | Track claim value in both `GBP` and `EUR`; evaluate forum convenience, place of harmful event (*lex loci delicti*), and defendant domicile. |
| **Employment / Equality Forum** | **OITFET** (DDA 1995 Part II; **3-month** limit + LRA Early Conciliation) · County Court (Part III; **6-month** limit) | **WRC** (Employment Equality Acts / Equal Status Acts; **6-month** limit; **2-month** `ES.1` notice for Equal Status!) | Alert banner fires at **45 days** (`ES.1`), **75 days** (`OITFET`), and **150 days** (`WRC` / NI County Court DDA). |
| **Disability Statute** | **Disability Discrimination Act 1995 (NI as amended)** *(Equality Act 2010 does NOT apply in NI!)* | **Employment Equality Acts 1998–2015** & **Equal Status Acts 2000–2018** + **Disability Act 2005** | Pydantic v2 + HF Transformers schema rejects `Equality Act 2010` citations on `NI_PRIMARY` claims. |
| **Personal Injury Limitation** | **3 years** from accrual or Art. 7 Date of Knowledge (`Limitation (NI) Order 1989`; Art. 50 override) | **2 years** from accrual or Date of Knowledge (`Statute of Limitations 1991 s.3`) — **1 year shorter than NI!** | `case_deadlines_and_bundles` computes BOTH 2-yr ROI and 3-yr NI hard deadlines for every `CROSS_BORDER_NI_ROI` case. |
| **Mandatory Pre-Issue Gate** | NI High Court **Pre-Action Protocol** (Letter of Claim: 21d ack / 3m response); LRA Early Conciliation (OITFET) | **Civil Liability & Courts Act 2004 s.8** (**1-month** letter) + **Injuries Resolution Board (PIAB)** s.50 stop-clock | Require PIAB `Authorisation` check before unlocking ROI PI Summons bundle export; allow protective NI Writ where limitation is imminent. |
| **Discovery / Disclosure Standard** | **`RCJ (NI) 1980 Order 24`** List of Documents (**Part I** Disclosed / **Part II** Privileged; *Peruvian Guano* train-of-inquiry test) | **`Rules of the Superior Courts Order 31`** Affidavit of Discovery (First Schedule Part 1 & Part 2 — voluntary request required first) | Single `PrivilegeClass` + `TrackIsolation` tagging generates both NI Order 24 Lists and ROI Order 31 Discovery Schedules. |
| **General Damages Tariff** | **NI "Green Book" (6th Ed.)** (`GBP £`) + *Vento* Injury-to-Feelings bands + Aggravated Damages | **Judicial Council Personal Injuries Guidelines (2021)** (`EUR €`) | `case_damages_ledger` stores dual-guideline bracket references (`green_book_6th_category` & `roi_jc_guidelines_category`). |
| **Cross-Border Jurisdiction & Enforcement** | Post-Brexit UK domestic private international law (`Civil Jurisdiction and Judgments Act 1982` as amended / `RCJ Order 11` service out; **Hague 2019 Judgments Convention** in force between UK & EU from **1 July 2025**!) | Common-law / `RSC Order 11` service out for UK-domiciled defendants (Brussels Ia for EU); **Hague 2019 Judgments Convention** for mutual UK↔Ireland civil judgment recognition & enforcement! | Model **Hague 2019 Convention** enforcement eligibility (excludes defamation/privacy; covers general tort/contract/PI money judgments arising after entry into force) in cross-border venue checklist. |
| **Criminal Referral Body** | **PSNI** & **Public Prosecution Service (`PPS NI`)** | **An Garda Síochána** & **Office of the DPP** | Separate one-way sealed referral packs per jurisdiction; hard-block `OPPONENT_DISCOVERY` exhibits from collateral export. |

---

## 6. Phased Execution Roadmap (Phases 0–5)

| Phase | Scope & Concrete File Targets | Verification Gates & Immediate Commands |
| :--- | :--- | :--- |
| **Phase 0: Zero-Egress Hardening & Forensic Stage-0 Intake** | 1. Fix Pydantic v2 + HF Transformers client leak: declare `UnslothVaultOnly` once in `schemas_src/clients/ciandlithe_vault.py`, create `schemas_src/sruth/ciandlithe/ni_roi_civil_litigation_vault.py` referencing `client UnslothVaultOnly`, & re-pin `private_case_and_email_chronology.py` off `client Primary`.<br/>2. Add `enforce_private_vault_destination_firewall()` in `sruth/ciandlithe/dlt_sources/common/named_destinations.py`.<br/>3. Fix `GraphitiMemoryStore._get_client()` (`agents/meaisinfhoghlaim/memory/graphiti_store.py`) & `EnsembledExtractor` webhook guard for `PRIVATE_VAULT`.<br/>4. Upgrade `sruth/ciandlithe/case_studies/private_case_engine.py`: prune **59,205 `.venv` files**, expand `_SUPPORTED_EXTS` across all 9 vault folders, add `case_custody_ledger` + `case_artifact_sightings` (deduping the **487 `instagram_output`/`politics_self` JPGs** & reconciling **53 stale paths**). | `mise run ciandlithe:lint:zero-egress`<br/>`uv run pytest sruth/ciandlithe/tests/test_zero_egress_and_custody.py`<br/>`mise run ciandlithe:vault:intake` → verify `0` `.venv` rows, `9,302` content files accounted for, custody hash-chain valid, `git status` shows `0` `stedding/` files. |
| **Phase 1: Multimodal OCR, Screenshot VLM, Diarized ASR & Email Backfill** | 1. Add `case_multimodal_spans` DDL & wire `LazyPDFFactory` + local `docling-serve` (`:5001`) / `paddleocr` (`:8891`) / `gemma-4-26B-A4B` (`:8888`) across all `1,309` PDFs (prioritizing the **`245` scanned PDFs**).<br/>2. Wire `.heic`/`.png`/`.jpg`/`.webp` OCR + `gemma-4-E4B` VLM screenshot parser across **`2,001` unique images** (`2,488` raw minus `487` exact dupes).<br/>3. Create `meaisinfhoghlaim/speech/local_vault_asr.py` (register in `model_registry.py`) & transcribe/diarize all **`153` `.opus`/`.mov`/`.mp4`/`.m4a` exhibits**.<br/>4. Add `.html` email parser (`465` files) + UK/IE date normalizer in `dlt_sources/local/email_correspondence.py` to lift `sent_at_iso` from `61.3%` to `>=95%`. | `mise run lint:registry`<br/>`mise run ciandlithe:vault:up`<br/>`mise run ciandlithe:vault:extract-multimodal`<br/>Verify `245/245` scanned PDFs, `153/153` AV files, and `2,001/2,001` unique images populate `case_multimodal_spans` with `zero_egress_verified = True`. |
| **Phase 2: Plane 2 Lakehouse, Plane 3 `rclone crypt` & Private Pangolin Stack** | 1. Extend `bonneagar/stacks/lakehouse/{garage_init.py,db_manifest.yaml,init-db.sql,blueprint.yaml}` with isolated `ciandlithe-private-vault` & `ciandlithe-osint-ni-roi` buckets + `ducklake_ciandlithe_private` DB, moving root path-style `lakehouse-s3` (`s3.lakehouse.cianfhoghlaim.ie`) to `private-resources:` and adding an explicit Traefik/Pangolin edge deny rule blocking `/ciandlithe-private-vault*` & `Host: ciandlithe-private-vault.*` on public ingress.<br/>2. Extend `dlt_sources/common/destinations/gdrive_rclone.py` with `is_crypt_remote` verification + configure `dlithe-crypt:` (`XSalsa20+Poly1305` + `AES-EME` via Infisical `dev-baile/ciandlithe/*`).<br/>3. Create 6-file GOLD_STANDARD `bonneagar/stacks/ciandlithe-workbench/` (`dlithe.cianfhoghlaim.ie` & `dlithe-notebooks.cianfhoghlaim.ie`) + `ai-vault.cianfhoghlaim.ie` in `scripts/pangolin/provision_ai_gateway.py` (excluding `litellm-bunchloch`). | `mise run cic:stack-doctor && mise run sync:stacks`<br/>`mise run ciandlithe:archive:crypt-backup --dry-run` + `rclone cryptcheck --one-way`<br/>Verify `ai-vault.cianfhoghlaim.ie` blocks cloud models and both virtual-host & path-style public requests to `ciandlithe-private-vault` are denied (`403`/`404`). |
| **Phase 3: NI/ROI OSINT Sources, Tier-3 Pydantic v2 + HF Transformers Labeling, CocoIndex RRF & Graphiti KG** | 1. Build NI public-law DLT connectors (`sruth/ciandlithe/dlt_sources/ciandlithe/northern_ireland/courts/{courtsni,judiciaryni,bailii_ni,oitfet_ni,ecni_dda}.py` + update `osint_allowlist.yaml` for `employmenttribunalsni.org.uk` & `nipso.org.uk`).<br/>2. Add remaining 6 DuckDB/Iceberg tables (`case_local_llm_analyses`, `case_entities_and_actors`, `case_claim_elements`, `case_disability_harm_ledger`, `case_damages_ledger`, `case_deadlines_and_bundles`) & run Tier-3 Pydantic v2 + HF Transformers `LabelVaultExhibitZeroEgress`.<br/>3. Wire `vault/dlithe_vault_exhibits_flow.py` & `corpus/ni_public_law_flow.py` (CocoIndex 1.4 LanceDB RRF) + `vault_graphiti.py` bi-temporal contradiction graph. | `mise run lint:license && mise run sync:schemas && mise run sync:dlt`<br/>`mise run core:cocoindex:scan`<br/>`mise run ciandlithe:vault:label-structured`<br/>Verify NI DDA 1995 / Harassment Order 1997 / Limitation (NI) Order 1989 / Green Book 6th Ed. & ROI 2-yr PIAB deadlines populate cleanly. |
| **Phase 4: Dagster 5-Layer Asset Graph, `@asset_check`s & Marimo Notebooks** | 1. Populate `sruth/ciandlithe/orchestration/defs/{1_ingestion,2_materials,3_model_lifecycle,4_asset_generation,5_agent_ops}/` + root `orchestration/defs/1_ingestion/law/ni/` + 4 mandatory zero-egress/isolation `@asset_check`s.<br/>2. Replace `sruth/ciandlithe/agents/adk/agent_registry.py` education stub with 4 local Tier-3 litigation ADK agents.<br/>3. Author 3 reactive Marimo notebooks in `sruth/ciandlithe/notebooks/01..03_*.py`. | `dg list defs` (0 load errors)<br/>`mise run sync:dagster && mise run sync:agents && mise run sync:notebooks`<br/>Execute all 4 `@asset_check`s (`check_zero_cloud_egress_env`, `check_custody_hash_chain_continuity`, `check_criminal_hold_civil_bundle_isolation`, `check_email_iso_timestamp_coverage`). |
| **Phase 5: Full-Stack Workbench (`/ciandlithe/workbench`), A2UI & Dual-Bundle Exporter** | 1. Extend `scripts/schema-codegen/index.ts` (`--domain ciandlithe`) & `web/packages/a2ui/src/index.ts` (5 legal A2UI cards); add Zone-A public statute/bracket tables to Convex.<br/>2. Migrate `web/apps/cianfhoghlaim-nua/src/routes/(researcher)/ciandlithe.tsx` → `(researcher)/ciandlithe/index.tsx` (avoiding leaf-vs-layout collision), build 5-workspace `(researcher)/ciandlithe/workbench.tsx` + 7 persona routes + keyset-paginated Hono endpoints (`web/hono-api/src/routes/sruth/`).<br/>3. Implement **NI RCJ Order 24 Part I/II + Bates PDF Bundle Exporter** (`stirling-pdf` + `docuseal`) & **One-Way Sealed PSNI/PPS (or Garda) Criminal-Referral Pack Exporter** (`OPPONENT_DISCOVERY` & privileged strategy hard-excluded). | `mise run web:verify:bombadil`<br/>`mise run ciandlithe:vault:export-order24` & `mise run ciandlithe:vault:export-criminal-pack`<br/>End-to-end audit verifying zero `CRIMINAL_HOLD` or `Part II` privileged rows in Order 24 Part I bundle and zero automated court-filing affordances. |

---

## 7. References & Codebase Anchors
- Baseline Research Brief: `sruth/ciandlithe/docs/research/ciandlithe-civil-suit-deep-research-brief.md`
- Private Case Engine: `sruth/ciandlithe/case_studies/private_case_engine.py`
- Zero-Egress Pydantic v2 + HF Transformers Registry: `packages/model-registry/src/cianfhoghlaim/model_registry/offline_registry.py` & `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py`
- Multimodal Substrate: `meaisinfhoghlaim/document_factory/pdf_factory.py`, `meaisinfhoghlaim/models/registry.py`, `observability/document_render_service.py`, `dlt_sources/local/email_correspondence.py`
- Storage & Zero-Trust IaC: `bonneagar/stacks/lakehouse/{compose.yaml,garage_init.py,blueprint.yaml}`, `bonneagar/stacks/docuseal/`, `dlt_sources/common/destinations/gdrive_rclone.py`, `scripts/pangolin/provision_ai_gateway.py`
- Web & API Surface: `web/apps/cianfhoghlaim-nua/src/routes/ciandlithe-workbench.tsx`, `web/hono-api/src/routes/sruth/{index.ts,_sruth_bridge.py}`, `web/packages/a2ui/src/index.ts`
- OpenSpec Governance: `openspec/specs/ciandlithe-pipeline/spec.md` & `openspec/changes/2026-12-26-ciandlithe-ni-roi-lakehouse-fullstack-v1/`
