# Tasks: 2026-12-26-ciandlithe-ni-roi-lakehouse-fullstack-v1

## 1. Phase 0 — Zero-Egress Hardening & Stage-0 Forensic Intake

- [x] 1.1 Declare `client<llm> UnslothVaultOnly` (`http://127.0.0.1:8888/v1`, zero cloud fallback) once in `baml_src/clients/ciandlithe_vault.baml`, reference `client UnslothVaultOnly` in `baml_src/sruth/ciandlithe/ni_roi_civil_litigation_vault.baml`, and re-pin `baml_src/sruth/ciandlithe/private_case_and_email_chronology.baml` away from `client Primary`.
- [x] 1.2 Implement `enforce_private_vault_destination_firewall()` (`ZeroEgressViolationError` + env-var stripping for `MOTHERDUCK_TOKEN`, `PLANETSCALE_DATABASE_URL`, `CLOUDFLARE_API_TOKEN`) in `sruth/ciandlithe/dlt_sources/common/named_destinations.py`.
- [x] 1.3 Harden `agents/meaisinfhoghlaim/memory/graphiti_store.py` (loopback `:8888` `OpenAIGenericClient` + local `embeddinggemma-2` override for `PRIVATE_VAULT`) and wrap `meaisinfhoghlaim/ocr/ensemble/ensembled_extractor.py` with `assert_airgapped_endpoint()` (`OCR_WEBHOOK_URL=""`).
- [x] 1.4 Upgrade `sruth/ciandlithe/case_studies/private_case_engine.py` to prune embedded `.venv`/`__pycache__`/`node_modules` (`59,205` noise files), expand `_SUPPORTED_EXTS` across all 9 `dlithe_vault` folders (`.html`, `.mp4`, `.m4a`, `.webp`, `.gif`, `.odt`, `.csv`, `.xlsx`, `.json`, `.jsonl`, `.parquet`), and persist `case_custody_ledger` + `case_artifact_sightings` (deduplicating the `487` `instagram_output`/`politics_self` JPGs and reconciling `53` stale paths).
- [x] 1.5 Add `mise run ciandlithe:lint:zero-egress` and unit tests `sruth/ciandlithe/tests/test_zero_egress_and_custody.py`.

## 2. Phase 1 — Multimodal PDF OCR, Screenshot VLM, Diarized ASR & Email Backfill

- [x] 2.1 Add `ciandlithe_private.case_multimodal_spans` DDL and wire zero-egress `LazyPDFFactory` + local `docling-serve` (`:5001`) / `paddleocr` (`:8891`) / `gemma-4-26B-A4B` (`:8888`) page & `NormalizedBBox` extraction across all `1,309` PDFs (prioritizing the `245` scanned/image-only PDFs).
- [x] 2.2 Wire `.heic`/`.png`/`.jpg`/`.webp` decoding (`observability/document_render_service.py`) + `paddleocr` (`:8891`) + `gemma-4-E4B` (`:8888`) screenshot VLM extraction across all `2,001` unique vault images.
- [x] 2.3 Create `meaisinfhoghlaim/speech/local_vault_asr.py` (local `whisper-large-v3` + `WhisperXAligner` + speaker diarization, registered in `meaisinfhoghlaim/models/model_registry.py`) and transcribe all `153` `.opus`/`.mov`/`.mp4`/`.m4a` exhibits.
- [x] 2.4 Add `parse_html_email_capture()` (`465 .html` files) and UK/IE date normalization in `dlt_sources/local/email_correspondence.py`, lifting `case_email_chronology.sent_at_iso` fill rate from `61.3%` to `>= 95.0%` and persisting non-truncated body text.

## 3. Phase 2 — Plane 2 Lakehouse Isolation, Plane 3 `rclone crypt` & Private Pangolin Stack

- [x] 3.1 Extend `bonneagar/stacks/lakehouse/{garage_init.py,db_manifest.yaml,init-db.sql,blueprint.yaml}` with isolated `ciandlithe-private-vault` (scoped key `ciandlithe-vault`) and `ciandlithe-osint-ni-roi` buckets, move root path-style `lakehouse-s3` (`s3.lakehouse.cianfhoghlaim.ie`) to `private-resources:` AND add a Pangolin/Traefik edge deny rule rejecting `/ciandlithe-private-vault*` and `Host: ciandlithe-private-vault.*` on public ingress, and provision `ducklake_ciandlithe_private` Postgres catalog (`PLANETSCALE_DATABASE_URL` disabled) + Lakekeeper OIDC warehouse RBAC.
- [x] 3.2 Extend `dlt_sources/common/destinations/gdrive_rclone.py` with `is_crypt_remote` programmatic verification and wire `dlithe-crypt:` (`XSalsa20+Poly1305` content + `AES-EME` filename encryption via `infisical://dev-baile/ciandlithe/rclone_crypt_{password,salt}`) + `rclone cryptcheck --one-way`.
- [x] 3.3 Author the 6-file GOLD_STANDARD stack `bonneagar/stacks/ciandlithe-workbench/` (`compose.yaml`, `sidecar.yaml`, `secrets.env`, `pangolin.yaml`, `blueprint.yaml`, `.env.example`) exposing private-only `dlithe.cianfhoghlaim.ie` and `dlithe-notebooks.cianfhoghlaim.ie` behind PocketID + TinyAuth + WireGuard, and add `ciandlithe_workbench: true` to `deployment-choice.yaml`.
- [x] 3.4 Extend `scripts/pangolin/provision_ai_gateway.py` with private-only `ai-dlithe-vault` (`ai-vault.cianfhoghlaim.ie`, providers pinned strictly to `:8888` and `:8892`, excluding `litellm-bunchloch`).

## 4. Phase 3 — NI/ROI OSINT Connectors, Tier-3 BAML Labeling, CocoIndex RRF & Graphiti KG

- [x] 4.1 Add `employmenttribunalsni.org.uk` and `nipso.org.uk` to `sruth/ciandlithe/dlt_sources/ciandlithe/common/osint_allowlist.yaml` and implement NI public-law DLT connectors (`courtsni`, `judiciaryni`, `bailii_ni`, `oitfet_ni`, `equalityni_dda`, `nipso_ni`) under `sruth/ciandlithe/dlt_sources/ciandlithe/northern_ireland/courts/`.
- [x] 4.2 Add the 6 normalized litigation tables (`case_local_llm_analyses`, `case_entities_and_actors`, `case_claim_elements`, `case_disability_harm_ledger`, `case_damages_ledger`, `case_deadlines_and_bundles`) and batch-run Tier-3 BAML `LabelVaultExhibitZeroEgress` (enforcing NI DDA 1995 vs GB Equality Act 2010 guard, NI 3-yr/6-yr vs ROI 2-yr/PIAB limitation rules, and NI Green Book 6th Ed. / ROI JC PI Guidelines brackets).
- [x] 4.3 Implement CocoIndex v1.4 flows `sruth/ciandlithe/cocoindex_flows/ciandlithe/{vault/dlithe_vault_exhibits_flow.py,corpus/ni_public_law_flow.py}` (`google/embeddinggemma-2` `bfloat16`/`float32` + LanceDB hybrid vector/FTS RRF) and local Graphiti bi-temporal contradiction store `sruth/ciandlithe/agents/memory/vault_graphiti.py`.

## 5. Phase 4 — Dagster 5-Layer Orchestration, `@asset_check`s, ADK Agents & Marimo Notebooks

- [x] 5.1 Populate `sruth/ciandlithe/orchestration/defs/{1_ingestion,2_materials,3_model_lifecycle,4_asset_generation,5_agent_ops}/` and root `orchestration/defs/1_ingestion/law/ni/`, plus the 4 mandatory `@asset_check`s (`check_zero_cloud_egress_env`, `check_custody_hash_chain_continuity`, `check_criminal_hold_civil_bundle_isolation`, `check_email_iso_timestamp_coverage`).
- [x] 5.2 Replace the copied education stub in `sruth/ciandlithe/agents/adk/agent_registry.py` with 4 local Tier-3 litigation ADK agents (`ni_civil_pleading_analyst`, `disability_causation_auditor`, `chronology_contradiction_hunter`, `track_isolation_redaction_guard`).
- [x] 5.3 Author reactive Marimo audit notebooks `sruth/ciandlithe/notebooks/{01_vault_intake_and_backlog_audit,02_ni_roi_chronology_and_contradictions,03_disability_causation_and_damages_calculator}.py` and wire `ciandlithe:vault:*` tasks in `sruth/ciandlithe/mise.toml`.

## 6. Phase 5 — Full-Stack Workbench (`/ciandlithe/workbench`), A2UI & Dual-Bundle Exporters

- [x] 6.1 Add `--domain ciandlithe` BAML → Zod/AG-UI codegen in `scripts/schema-codegen/index.ts`, 5 legal cards in `web/packages/a2ui/src/index.ts`, and Zone-A-only public NI/ROI statute & damages-bracket tables in Convex (`web/packages/db/convex/schema.ts`).
- [x] 6.2 Migrate outlet-less `web/apps/cianfhoghlaim-nua/src/routes/(researcher)/ciandlithe.tsx` → `web/apps/cianfhoghlaim-nua/src/routes/(researcher)/ciandlithe/index.tsx` (preventing TanStack Router leaf-vs-layout collision), build `(researcher)/ciandlithe/workbench.tsx` (`/ciandlithe/workbench` 5-workspace studio, keeping `/ciandlithe-workbench` redirect/alias) + the 7 `(researcher)/ciandlithe/{self-rep,wrc,health-complain,piab,coroner,inquest,legal-aid}.tsx` routes, and add keyset-paginated Hono endpoints in `web/hono-api/src/routes/sruth/`.
- [x] 6.3 Implement the **NI RCJ (NI) 1980 Order 24 List of Documents (Part I Disclosed / Part II Privileged) + Bates PDF Bundle Exporter** (`stirling-pdf` + `docuseal`) and the **One-Way Sealed PSNI/PPS (or Garda) Criminal-Referral Pack Exporter** (hard-blocking `CRIMINAL_HOLD` from civil Part I and `OPPONENT_DISCOVERY` / privileged strategy from criminal referral; zero automated court submission).
- [x] 6.4 Run `openspec validate 2026-12-26-ciandlithe-ni-roi-lakehouse-fullstack-v1 --strict`, `mise run cic:stack-doctor`, `mise run lint:license`, `dg list defs`, and `mise run web:verify:bombadil`.
