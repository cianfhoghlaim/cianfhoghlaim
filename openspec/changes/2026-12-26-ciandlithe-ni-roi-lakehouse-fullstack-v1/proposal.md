# Proposal: CIANDLITHE NI/ROI Zero-Egress Litigation Lakehouse & Full-Stack Workbench v1

- **Change ID:** `2026-12-26-ciandlithe-ni-roi-lakehouse-fullstack-v1`
- **Realm / Flow:** `sruth/ciandlithe` + `bonneagar/stacks/` + `meaisinfhoghlaim/` + `web/apps/cianfhoghlaim-nua`
- **Created:** `2026-12-26`
- **Master Plan:** [`sruth/ciandlithe/docs/research/2026-12-26-ciandlithe-ni-roi-lakehouse-fullstack-master-plan.md`](../../../sruth/ciandlithe/docs/research/2026-12-26-ciandlithe-ni-roi-lakehouse-fullstack-master-plan.md)

## Why

A sanitized structural audit of `stedding/dlithe_vault/` (**9,302 true content files / 5.418 GB** + **59,205 embedded legacy `.venv` noise files / 1.726 GB** + **11 sibling DA files / 53.09 MB**) and `sruth/ciandlithe/` uncovered critical data-engineering, security, and jurisdictional gaps blocking preparation of a **Northern Ireland (primary) and Republic of Ireland (secondary/cross-border)** civil damages suit (disability harm by a former CEO) alongside a forensically isolated criminal-referral preservation pack:

1. **Four Zero-Egress Security Risks Requiring Immediate Hardening**:
   - `baml_src/sruth/ciandlithe/private_case_and_email_chronology.baml` declares `client Primary` (cloud-first `GoogleAIUltraNeonEnv` → `VertexGemini35Flash`) rather than a loopback-only Tier-3 Unsloth Gemma 4 client (`127.0.0.1:8888/v1`).
   - `bonneagar/stacks/lakehouse/blueprint.yaml` exposes root path-style `lakehouse-s3` (`s3.lakehouse.cianfhoghlaim.ie` → `lakehouse-garage:3900`) and `{iceberg,lance,ducklake}.s3.lakehouse.cianfhoghlaim.ie` under `public-resources:`, requiring a separate `ciandlithe-private-vault` Garage S3 bucket, moving root `lakehouse-s3` (`s3.lakehouse.cianfhoghlaim.ie`) to `private-resources:` + edge-denying `/ciandlithe-private-vault*` and `Host: ciandlithe-private-vault.*` on public ingress, and isolating `ducklake_ciandlithe_private` (`PLANETSCALE_DATABASE_URL` disabled, MotherDuck `md:ciandlithe` hard-firewalled).
   - `scripts/pangolin/provision_ai_gateway.py` attaches `litellm-bunchloch` (cloud fallbacks) to `ai.cianfhoghlaim.ie`, requiring a dedicated private-only `ai-vault.cianfhoghlaim.ie` AI Gateway resource (`:8888` + `:8892` only).
   - `GraphitiMemoryStore._get_client()` defaults `graphiti-core` to cloud LLM clients unless overridden with loopback `:8888`, and `EnsembledExtractor` fires `OCR_WEBHOOK_URL` unless explicitly cleared.
2. **Multimodal & Relational Backlog in `ciandlithe_private_cases.duckdb`**:
   - Only `1,476` files are live-indexed (`53` stale paths, `184` duplicate-SHA256 rows, `0` HITL rows, `0` persisted local LLM rows); `law` (`1,356` eligible), `politics_self` (`496`), and `instagram_output` (`487`, exact byte-duplicates of `politics_self` JPGs) are `0%` indexed.
   - `245` scanned/image-only PDFs (`18.7%` of `1,309` PDFs), `2,488` images/screenshots, `153` `.opus`/`.mov`/`.mp4`/`.m4a` AV exhibits (`1.91 GB`), and `465 .html` files have **0% persisted OCR/VLM/ASR spans**, and `38.7%` (`58/150`) of reconstructed email turns lack `sent_at_iso`.
3. **NI-Primary & Cross-Border Legal Coverage Gaps**:
   - `sruth/ciandlithe` has 13 ROI crawlers vs only 2 NI crawlers (`courts/` empty; 15+ allowlisted NI bodies unimplemented), zero Dagster assets across all 5 `orchestration/defs/` layers, university-only HITL breach tags in `/ciandlithe-workbench`, and no normalized tables or exporters for **DDA 1995 (NI as amended)**, **Protection from Harassment (NI) Order 1997**, **Limitation (NI) Order 1989** (3-yr PI / 6-yr tort) vs **ROI 2-yr PI / PIAB**, **NI Green Book (6th Ed.)** vs **ROI Judicial Council PI Guidelines**, **RCJ (NI) 1980 Order 24 Part I/II** discovery schedules, or **one-way PSNI/PPS (or Garda) criminal-referral packs**.

## What Changes

1. **Zero-Egress Firewall & 3-Plane Storage Isolation**:
   - Declare `client<llm> UnslothVaultOnly` once in `baml_src/clients/ciandlithe_vault.baml` (`127.0.0.1:8888/v1`) and reference `client UnslothVaultOnly` across all Zone-B `.baml` functions, enforce `ZeroEgressViolationError` against MotherDuck/PlanetScale/R2/Convex Cloud on `PRIVATE_VAULT` runs, isolate `ciandlithe-private-vault` Garage S3 (blocking both virtual-host and path-style public S3 ingress) + `ducklake_ciandlithe_private` + Lakekeeper Iceberg on Plane 2, wire `dlithe-crypt:` (`rclone crypt` XSalsa20+Poly1305 + AES-EME via Infisical/Locket) on Plane 3, and add the 6-file GOLD_STANDARD `bonneagar/stacks/ciandlithe-workbench/` stack + `ai-vault.cianfhoghlaim.ie`.
2. **Stage 0–3 Multimodal Evidence Pipeline**:
   - Prune `.venv` noise, add append-only `case_custody_ledger` + `case_artifact_sightings` deduplication, wire zero-egress PDF OCR (`245` scanned PDFs), screenshot VLM/OCR (`2,488` images), local WhisperX diarized ASR (`153` AV files), `.html` email parsing, 9 new normalized `ciandlithe_private.*` DuckLake/Iceberg tables, CocoIndex 1.4 LanceDB RRF, and local Graphiti bi-temporal contradiction tracking.
3. **NI (Primary) & ROI (Secondary/Cross-Border) Full-Stack Workbench**:
   - Add allowlisted NI court/tribunal/equality OSINT DLT sources, 5-layer Dagster assets + 4 zero-egress/isolation `@asset_check`s, 3 Marimo case-audit notebooks, 5 `@cianfhoghlaim/a2ui` legal cards, `--domain ciandlithe` `schema-codegen`, and the 5-workspace `/ciandlithe/workbench` exporting **NI RCJ Order 24 Part I/II + Bates PDF bundles** and **one-way sealed PSNI/PPS criminal-referral packs** (`analyst_review_required = True`, zero automated court filing).

## Dependencies

`Blocked by: none`
`Blocked by (soft): 2026-12-multimodal-curation-and-eval-loop-v1`
`Affected repos: cianfhoghlaim`
