# CIANDLITHE NI/ROI Private Lakehouse & Vault Pipeline — Rollout & Intake Log (`2026-12-27`)

> **Privacy boundary:** This log contains **zero** personal names, emails, filenames, excerpts, secrets, or `stedding/` file contents — only commit references, sanitized aggregate DuckDB row counts, and runnable local commands.

## 1. Pushed Milestones on `origin/main`

| Commit | Scope | Summary |
| :--- | :--- | :--- |
| `ffbd227c7` | Phases 0–5 (`85` files, `+14,797 / -343`) | Zero-egress `UnslothVaultOnly` Pydantic v2 + HF Transformers client + NI/ROI vault schema, destination firewall, Graphiti/OCR air-gap locks, `.venv`-pruned Stage-0 custody/sightings engine, `case_multimodal_spans` PDF/image extractors, local `whisper-large-v3` + `whisperx` ASR, HTML email capture + UK/IE date parser, Garage/DuckLake isolation + `blueprint.yaml` private S3 + `rclone crypt` helpers + 6-file GOLD_STANDARD `ciandlithe-workbench` stack + `ai-dlithe-vault` gateway config, 6 NI public-law DLT connectors + `osint_allowlist.yaml`, 6 normalized litigation tables + `vault_labeler.py`, CocoIndex v1.4 vault/NI flows + local Graphiti contradiction client, 5-layer Dagster defs + 4 `@asset_check`s, 4 local litigation ADK agents, 3 Marimo audit notebooks, `--domain ciandlithe` codegen, 5 A2UI cards, Zone-A Convex tables, `/ciandlithe/workbench` + 7 persona routes, `bundle_exporters.py` (`Order 24` & sealed criminal-referral pack), and OpenSpec package (`archived` at `openspec/changes/archive/2026-12-26-ciandlithe-ni-roi-lakehouse-fullstack-v1/`). |
| `9a896552a` | `WIRE` Track B (`8` files, `+1,216 / -76`) | Unified `vault_cli.py` + `ciandlithe:vault:pipeline` task, `CianfhoghlaimOS.tsx` `/ciandlithe*` zero-egress lock (`privacyTier: "vault_zero_egress"`), Hono SQL keyset pagination (`GET /ciandlithe/artifacts`) & live `bundle_exporters.py` wiring (`POST /ciandlithe/export-order24`, `POST /ciandlithe/export-criminal-pack`), Garage `v2.4.1` `/v2/*` Admin API migration in `garage_init.py`, and root `mise.toml` `lint:license` task. |

*(Hygiene: removed local `schemas_src/.DS_Store` and `schemas_src/sruth/.DS_Store`.)*

## 2. Verification Baseline

- **Pytest (Phases 0–5):** `83 passed, 0 failed` across 6 suites.
- **Pytest (`WIRE` Track B):** `11 passed, 0 failed` (`--import-mode=importlib`) across `test_wire_integration.py` and `test_phase5_bundles_and_fullstack.py`.
- **TypeScript & Hono:** `web/apps/cianfhoghlaim-nua`, `web/hono-api`, `web/packages/a2ui`, and `web/packages/db` typechecks all exited `0`; `public-oci.test.ts` `5 passed, 0 failed`.
- **OpenSpec & Zero-Egress Lints:** `openspec validate 2026-12-26-ciandlithe-ni-roi-lakehouse-fullstack-v1 --strict` valid; `mise run ciandlithe:lint:zero-egress` OK.
- **Air-Gap Git Check:** `git status --porcelain | grep -i stedding` clean across all commits.

## 3. First Live Local `HYDRATE` Run (Sanitized Aggregate Counts)

Backup created strictly inside gitignored `stedding/dlithe_vault/` before running:
- `ciandlithe_private_cases.duckdb.bak-2026-12-27`

### Dry-Run Scan (`vault_cli.py --stage all --dry-run`)
- `zero_egress_firewall_active`: `true`
- `intake`: `7,882` pruned candidate files (`.venv`/`__pycache__`/`node_modules` excluded)
- `emails`: `16` standalone `.html` captures outside skipped subtrees
- `ocr`: `1,005` candidate PDFs + `2,362` candidate images (`3,367` total)
- `asr`: `149` candidate audio/video files (diarization enabled)
- `label`: `7,882` candidate files pinned to `UnslothVaultOnly`
- `export-order24` / `export-criminal`: `analyst_review_required: true`, `auto_submitted: false`

### Live Stage-0 `intake` & `emails` Backfill (`zero_cloud_llm_calls: true`)

| DuckDB Table (`ciandlithe_private.*`) | Row Count | Notes |
| :--- | ---: | :--- |
| `case_custody_ledger` | `1,756` | Append-only SHA-256 hash chain (`GENESIS` → latest `entry_hash`) |
| `case_artifact_sightings` | `1,756` | `145` byte-identical duplicates flagged (`is_duplicate_content = TRUE`); originals preserved |
| `case_evidence_artifacts` | `1,665` | Up from `1,529` (+136 newly cataloged) |
| `case_studies_catalog` | `20` | Up from `17` (`17` indexed in this pass) |
| `case_email_chronology` | `161` | Up from `150` (`6` HTML captures parsed; `sent_at_iso` fill `102/161 = 63.4%`, up from `61.3%`) |
| `case_deep_research_links` | `100` | Up from `97` |
| `case_multimodal_spans` | `0` | Initialized — ready for local OCR/ASR pass |
| `case_local_llm_analyses`, `case_entities_and_actors`, `case_claim_elements`, `case_disability_harm_ledger`, `case_damages_ledger`, `case_deadlines_and_bundles`, `case_hitl_annotations` | `0` | Initialized — ready for Tier-3 `:8888` labeling & HITL review |

## 4. Infrastructure Dry-Run Prerequisites

- `bonneagar/stacks/lakehouse/garage_init.py --dry-run` (Garage `/v2/*` Admin API): requires `GARAGE_ADMIN_TOKEN` and `GARAGE_SECRET_ACCESS_KEY`.
- `scripts/pangolin/provision_ai_gateway.py --dry-run`: requires a fresh `PANGOLIN_API_KEY` from `https://pangolin.cianfhoghlaim.ie → Settings → API Keys`.
- Plane-3 DR backup (`dlithe-crypt:`): requires `dev-baile/ciandlithe/rclone_crypt_{password,salt}` in Infisical and an `rclone` `crypt` remote wrapping `gdrive:`.

## 5. Next Commands (Local-Only / Zero-Egress)

```bash
# 1) Inspect live DuckDB state in Marimo (works offline now)
CIANDLITHE_VAULT_DUCKDB_PATH=/Users/cianmacandeisigh/dev/stedding/dlithe_vault/ciandlithe_private_cases.duckdb \
  mise --cd /Users/cianmacandeisigh/dev/cianfhoghlaim/sruth/ciandlithe run ciandlithe:vault:notebook:intake

# 2) After starting local Tier-3 services (:8888, :8891, :5001)
cd /Users/cianmacandeisigh/dev/cianfhoghlaim/sruth/ciandlithe
mise run ciandlithe:vault:pipeline -- --stage ocr --max-pdfs 50
mise run ciandlithe:vault:pipeline -- --stage asr --limit 25
mise run ciandlithe:vault:pipeline -- --stage label --limit 50

# 3) Verify encrypted Plane-3 DR backup after configuring dlithe-crypt:
rclone cryptcheck /Users/cianmacandeisigh/dev/stedding/dlithe_vault dlithe-crypt: --one-way
```
