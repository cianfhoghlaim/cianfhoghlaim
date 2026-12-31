# British Isles Political Lakehouse & Google ADK Analyst

> **Licence:** `BUSL-1.1-v2-cianchosaint` ([`../LICENSE.md`](../LICENSE.md)) — British Isles public-sector OSINT only.
> **Clearance:** **Zone A (`ClearanceScope.PUBLIC`)** — zero private vault data (`stedding/chosaint_vault/`), zero partisan ranking/scoring.

---

## 1. Corpus Overview

Two complementary public-research corpora feed the centralized political lakehouse:

1. **Local Read-Only Corpus (`leabharlann/gemini_deep_research/politics/`)** — **101 files** (100 PDFs + 1 Markdown, Mar–Oct 2026), never mutated by ingestion pipelines:
   - **Republic of Ireland (`IE`, ~24 docs):** Galway West / by-election analyses, Fine Gael coalition strategy, Sinn Féin funding/history, Oireachtas & ministerial accountability, Lisbon/neutrality/economic studies.
   - **Northern Ireland (`NI`, ~15 docs):** Alliance/DUP/unionist leadership & funding, Lough Neagh governance, NI governance & law, STV centrist modelling, paramilitary-influence & legal-tactic dossiers.
   - **England / UK (`ENG`, 24 docs):** Reform UK / Farage / Clacton analyses, Liberal Democrats, Labour/Conservative/UK ministerial records, Brexit & devolution studies.
   - **Scotland (`SC`, 2 docs) & Cross-Border / Shared (`BI_SHARED`, ~36 docs):** British Isles devolution, open political datasets, and methodology briefs.
2. **Google Drive Political Deep Research (`falmetomayene@gmail.com`)** — **30 distinct core political/governance titles** (deduped from 65 docs incl. duplicates), cross-checked against `stedding/deep_research/gdrive_exports/.gdrive_manifest.json`. Includes net-new docs on NI Fiscal Devolution (`2026-10-30`), NI Language Politics (`2026-11-10`), Liberal Democrats Leadership & Polling (`2026-10-09`), and Political Advisors & Scandals (`2026-05-17`).

---

## 2. Centralized DuckDB Schema (`cianchosaint_politics.*`)

Canonical database: `stedding/lakehouse/british_isles_politics.duckdb` (hydrator: `sruth/cianchosaint/dlt_sources/cianchosaint/politics_lakehouse_hydrator.py`).

### Existing Populated Tables (6)
- `political_parties_master` (14 rows)
- `political_people_roles` (32 rows)
- `official_jurisdiction_portals` (13 rows)
- `political_social_media_timeline` (45 rows)
- `electoral_atlas_units` (49 rows)
- `statistical_unit_crosswalk` (3 rows)

### Centralized Provenance & Registry Tables (4)
- `political_document_provenance` — all 101 `leabharlann/` files + Drive political docs with `doc_id`, `title`, `relative_path`, `format`, `size_bytes`, `sha256`, `year`, `jurisdiction`, `entities_json`, `origin_surface`, `source_url_or_path`, `ingested_at`.
- `political_advisors` — unified metadata/rows from `advisors/{holyrood,ni_assembly,uk_hoc}_spad_register.py` and `oireachtas_advisors.py`.
- `political_funders_and_interests` — unified metadata/rows from the 9 `funders/*.py` modules (`companies_house_psc`, `electoral_commission_{ie,uk}`, `electoral_office_ni`, and 5 `register_of_interests_*`).
- `political_events_and_elections` — IE/NI/ENG elections, by-elections, and referendums cross-linked to matching `doc_id`s.

---

## 3. Non-Partisan Pydantic v2 + HF Transformers Provenance Contract

Defined in [`schemas_src/sruth/cianchosaint/politics/british_isles_political_provenance.py`](../../../schemas_src/sruth/cianchosaint/politics/british_isles_political_provenance.py) (auto-discovered by `notebooks/_shared/schema.py:list_structured_classes()`):

- `PoliticalJurisdiction`: `IE | NI | ENG | SC | WL | BI_SHARED`
- `PoliticalSourceProvenance`: `doc_id`, `title`, `jurisdiction`, `year`, `origin_surface`, `source_url_or_path`, `sha256`
- `PoliticalAdvisorRecord`, `PoliticalFunderInterestRecord`, `PoliticalEventRecord`
- `NeutralAttributedClaim`: requires `sources: PoliticalSourceProvenance[]`, `publication_year`, `contested_claim`, and `analyst_review_required: true`.

**Neutrality rules (enforced structurally & in prompts):**
1. **No partisan scores, ratings, endorsements, or voting recommendations.**
2. **Equal-budget cross-jurisdiction retrieval** across `IE`, `NI`, and `ENG`.
3. **Every factual claim cites `doc_id`, `title`, `year`, `jurisdiction`, and `source_url_or_path`.**
4. **Disputed interpretations are explicitly marked `contested_claim: true`.**

---

## 4. Running the Google ADK Political Analyst (`adk web`)

The multi-jurisdiction ADK analyst lives at `agents/adk/apps/political_analyst/` (`BritishIslesPoliticalAnalystRoot` → `ParallelAgent` fanning out to `RoiPoliticalResearchAgent`, `NiPoliticalResearchAgent`, and `EngUkPoliticalResearchAgent` with strictly read-only, allowlisted DuckDB tools).

```bash
# Run locally with Google ADK Web UI (Zone A PUBLIC only)
uv run adk web agents/adk/apps --port 8020
# Then select `political_analyst` in the browser at http://127.0.0.1:8020
```

### Verification Tests

```bash
uv run --no-sync pytest \
  tests/adk/test_political_neutrality_contract.py \
  tests/adk/test_political_analyst_app.py \
  sruth/cianchosaint/tests/test_politics_lakehouse_hydrator.py -v
```
