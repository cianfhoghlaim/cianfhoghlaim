# Self-Directed Political Research Guide (`CIANCHOSAINT`)

> **Neutrality & privacy invariant:** This guide shows how anyone can inspect a political party or politician's **own public words and own public images** offline, reproducibly, and neutrally. It enforces **no login/CAPTCHA bypass**, **no rankings or party scores**, **no threat/propaganda labels**, and **zero leakage of private `stedding/` vaults**. Every excerpt keeps its `source_url`, `observed_at`, and `attribution_note`.

---

## 1. Local Offline-First Workflow

The workflow connects four modules in the monorepo (zero cross-`sruth` imports, zero live network calls required during merge or analysis):

| Stage | Module | Role |
|---|---|---|
| 1. Profile manifest ingestion | `dlt_sources/instagram_profile_case_study.py` | Normalises manually captured public Instagram profile manifests into idempotent DuckDB merge tables (`profiles`, `posts`, `media_items`, `discourse_records`). |
| 2. Multi-source evidence merge | `dlt_sources/british_isles/unified_party_evidence.py` | Merges **up to 6 public channels** (`website`, `instagram`, `deep_research`, plus optional `legislative_debate`, `executive_statement`, and `public_opinion_survey`, all filtered strictly to `clearance_scope == "PUBLIC"`) into `party_registry` and `party_evidence_items`, plus neutral SQL views `v_party_subnation_coverage` and `v_party_topic_distribution`. |
| 2b. 1972–2027 critical events & 4-election ledger | `dlt_sources/british_isles/critical_events_1972_2027_and_elections_source.py` | Offline-first DLT source quantifying 1973–2020 UK+Ireland EEC/EU Council voting weights, 15 critical British Isles events (1972–2027), 4-lens primary statements, `BES`/`INES`/`NILT`/`BPC` public-opinion benchmarks, and 4 upcoming election readiness matrices (`Liverpool`, `NI`, `England/UK`, `ROI`). |
| 3. Read-only ADK/DuckDB tools | `agents/adk/tools/british_isles_party_analytics.py` | Parameterized, read-only lookup, coverage, verbatim excerpt, and deterministic stopword-filtered term frequency tools. |
| 4. Statistical balance & pair contrast | `agents/adk/tools/party_discourse_statistics.py` | Shannon entropy source-diversity metrics, Jaccard term overlap, shared-term frequency contrast, and paired verbatim excerpts. |

### Step 1: Capture a public profile manifest in your own browser

1. Open the official account linked from the party's own homepage (verified handles live in `dlt_sources/british_isles/fixtures/allowlist_parties.yaml`).
2. Save observable public fields (handle, follower count, `observed_at`, `source_url`, `posted_at`, `caption_text`, `language`, optional local media path & SHA-256 hash) into a local JSON manifest under:
   ```text
   stedding/lakehouse/instagram_media/<ig_username>/manifest.json
   ```
3. **Hard boundary:** `stedding/` is gitignored and stays strictly local. Never attempt to automate logins, defeat rate limits, or bypass CAPTCHAs/anti-bot checks. If a profile is login-gated or partial, record `access_status` as `"login_gated"` or `"public_partial"` rather than scraping around the gate.

### Step 2: Merge into local DuckDB with DLT

Run the offline DLT merge (or trigger the `STOPPED`-by-default Dagster Layer 1 job in `orchestration/defs/1_ingestion/instagram_case_study/`):

```bash
# Optional environment overrides (on OCI, /srv/stedding is read-only)
export OIDEACHAIS_IG_MEDIA_DIR="stedding/lakehouse/instagram_media"
export OIDEACHAIS_IG_DUCKDB_PATH="stedding/lakehouse/instagram_case_study.duckdb"

# Validate offline DLT + Dagster wiring
uv run pytest \
  tests/dlt_sources/test_instagram_profile_case_study.py \
  tests/orchestration/test_instagram_case_study_defs.py \
  tests/dlt_sources/test_unified_party_evidence.py \
  tests/agents/test_british_isles_party_analytics.py \
  tests/agents/test_party_discourse_statistics.py -v
```

**Dagster Layer 1 & OCI GitOps note:**
- Auto-discovered via `dg.load_from_defs_folder` in `orchestration/definitions.py`.
- Exports `instagram_party_allowlist`, `instagram_profile_manifests`, `instagram_case_study_duckdb`, `instagram_discourse_attribution_check`, `instagram_case_study_job`, `instagram_manifest_sensor` (`STOPPED` by default), and `instagram_case_study_weekly_schedule` (`0 6 * * 1`, `Europe/Dublin`, `STOPPED` by default).
- In `bonneagar/stacks/dagster/compose.oci.yaml`, `/srv/stedding` is mounted `:ro`, so OCI writes DuckDB to `/opt/dagster/storage/instagram_case_study.duckdb`.

---

## 2. Anti-Recursive-Radicalisation & Multi-Source Balance Protocol

Algorithmic social feeds reward emotional repetition. Scrolling a single party account or one ideology's posts creates a **filter bubble** that distorts what you think an entire debate looks like.

Enforce four balance checks on every research note:

1. **Minimum 3 public channels (`website` + `instagram` + `deep_research`):**
   - `website`: official party contact/policy pages (`allowlist_parties.yaml` `source_url`).
   - `instagram`: verbatim captions, media metadata, and timestamps (`instagram_profile_case_study.py`).
   - `deep_research`: processed reports strictly filtered to **`UPPER(TRIM(COALESCE(clearance_scope, ''))) = 'PUBLIC'`**. Private `ZONE_B` or missing-scope documents are excluded.
2. **Pair related AND contrasting parties:** Never examine one account in isolation. Compare parties that share voters/geography **and** parties with contrasting constitutional or economic positions.
3. **Separate executive civil-service accounts from political parties:** Government executive accounts are **not** party accounts (for example, keep **`@welshgovernment`** strictly separate from **`@plaidcymruwales`** and Welsh Labour).
4. **Always carry provenance on every excerpt:** Every quote stored in `party_evidence_items` must preserve:
   - `source_url` (original public permalink),
   - `observed_at` (UTC ISO timestamp of capture), and
   - `attribution_note` (neutral description of the source and access status).

---

## 3. Reproducible Statistical Comparison Workflow

All analysis functions open DuckDB with `read_only=True`, use `?`-parameterized SQL for every user filter, and validate `dataset_schema` against `^[A-Za-z_][A-Za-z0-9_]*$`:

```python
from agents.adk.tools.british_isles_party_analytics import (
    compare_party_coverage,
    compute_party_term_frequencies,
    get_party_evidence_samples,
    list_parties_by_subnation,
)
from agents.adk.tools.party_discourse_statistics import (
    compare_party_pair_discourse,
    compute_source_diversity_metrics,
)

DB = "stedding/lakehouse/unified_party_evidence.duckdb"

# 1. Inspect registered parties (CY normalizes to WL; UK normalizes to EN)
parties = list_parties_by_subnation(DB, subnation="IE")

# 2. Factual side-by-side channel counts & date ranges (alphabetical, no rankings)
coverage = compare_party_coverage(DB, subnation="IE")

# 3. Source-diversity check: Shannon entropy & effective channel count
#    Flags single-channel or single-party corpus imbalance (NOT a party rating)
diversity = compute_source_diversity_metrics(DB, subnation="IE")

# 4. Pairwise contrast: Jaccard term overlap, shared-term counts & verbatim excerpts
pair = compare_party_pair_discourse(DB, party_id_a="fianna-fail", party_id_b="sinn-fein-roi", top_n=15)

# 5. Deterministic term frequencies & attributed excerpt samples
terms = compute_party_term_frequencies(DB, subnation="IE", top_n=15)
samples = get_party_evidence_samples(DB, party_id="fianna-fail", channel="instagram", limit=5)
```

**How to read these metrics neutrally:**
- **Shannon entropy (`H`) & effective channels (`exp(H)`):** Tells you whether your *collected sample* leans heavily on a single channel (e.g., Instagram only) instead of spanning websites, social media, and public reports. Low entropy means **collect more channels**, not "this party is biased".
- **Jaccard term overlap:** Measures shared vocabulary between two parties' `verbatim_excerpt` corpora on the same topic. High overlap with differing framing is a signal to read the side-by-side verbatim excerpts.
- **Shared-term frequency contrast:** Shows raw stopword-filtered counts per term alongside original quotes — never convert counts into sentiment scores or loaded labels.

---

## 4. Neutral Sample Research Designs (`EN`, `IE`, `NI`)

All handles below come directly from `dlt_sources/british_isles/fixtures/allowlist_parties.yaml`. Keep executive/civil-service accounts (such as `@welshgovernment` in Wales) separate from political parties.

### England / UK-wide (`EN` — General Election & Local/Mayoral Context)

- **Verified party handles (`allowlist_parties.yaml`):**
  - `@labourparty` — Labour Party (UK) (`https://labour.org.uk/contact/`)
  - `@ukconservative` — Conservative and Unionist Party (UK) (`https://www.conservatives.com/contact`)
  - `@libdems` — Liberal Democrats (`https://www.libdems.org.uk/contact`)
  - `@reformpartyuk` — Reform UK (`https://www.reformparty.uk/contact`)
  - `@thegreenparty` — Green Party of England and Wales (`https://greenparty.org.uk/contact/`)
- **Balanced pair ideas:**
  - *Related/competing economic framings:* `@labourparty` vs `@libdems` or `@thegreenparty` on energy, housing, and public services.
  - *Contrasting policy framings:* `@reformpartyuk` vs `@ukconservative` or `@labourparty` on taxation, border/migration administration, and net-zero transition timelines.
- **Multi-source check:** Require `website` + `instagram` + `PUBLIC` `deep_research` records across the same date window before running `compare_party_pair_discourse()`.

### Republic of Ireland (`IE` — Dáil Éireann / General Election Context)

- **Verified party handles (`allowlist_parties.yaml`):**
  - `@fiannafailparty` — Fianna Fáil (`https://www.fiannafail.ie/contact`)
  - `@finegael` — Fine Gael (`https://www.finegael.ie/our-party/contact/`)
  - `@sinnfeinireland` — Sinn Féin (ROI branch) (`https://www.sinnfein.ie/contact`)
  - `@socialdemocrats` — Social Democrats (`https://www.socialdemocrats.ie/contact/`)
  - `@labourparty_ie` — Irish Labour Party (`https://www.labour.ie/contact/`)
  - `@greenpartyie` — Green Party / Comhaontas Glas (`https://www.greenparty.ie/contact/`)
  - `@aontu` — Aontú (all-island) (`https://aontu.ie/contact/`)
  - `@pbp_solidarity` — People Before Profit–Solidarity (`https://www.pbp.ie/contact/`)
- **Balanced pair ideas:**
  - *Coalition partners (related):* `@fiannafailparty` vs `@finegael` on housing supply and fiscal policy.
  - *Government vs opposition (contrasting):* `@fiannafailparty` or `@finegael` vs `@sinnfeinireland` or `@socialdemocrats` on housing affordability, healthcare capacity, and cost-of-living measures.
  - *Climate vs rural/cost framings:* `@greenpartyie` vs `@aontu` or `@independentirelandparty` on energy and transport policy.
- **Multi-source check:** Filter `language` (`en`, `ga`) so bilingual Irish-language posts are preserved verbatim without flattening them to English.

### Northern Ireland (`NI` — NI Assembly / PR-STV Context)

- **Verified party handles (`allowlist_parties.yaml`):**
  - `@sinnfeinbelfast` — Sinn Féin (NI branch) (`https://www.sinnfein.ie/contact`)
  - `@dupofficial` — Democratic Unionist Party (`https://mydup.com/contact`)
  - `@allianceparty` — Alliance Party of Northern Ireland (`https://www.allianceparty.org/contact`)
  - `@sdlp` — Social Democratic and Labour Party (`https://www.sdlp.ie/contact/`)
  - `@uuponline` — Ulster Unionist Party (`https://uup.org/contact/`)
  - `@tuvni` — Traditional Unionist Voice (`https://www.tuv.org.uk/contact/`)
- **Balanced pair ideas:**
  - *Shared-designation / related:* `@sinnfeinbelfast` vs `@sdlp` (nationalist/all-island) and `@dupofficial` vs `@uuponline` or `@tuvni` (unionist).
  - *Cross-designation / contrasting:* `@sinnfeinbelfast` vs `@dupofficial`, and either vs `@allianceparty` (other/non-aligned) on Stormont governance, the Windsor Framework, health waiting lists, and public-sector budgets.
- **Note on devolved Scotland & Wales context:** When extending beyond `EN`/`IE`/`NI`, `@thesnp` (Scotland) and `@plaidcymruwales` (Wales) are verified party handles; keep `@welshgovernment` strictly in an executive/civil-service category, separate from parties.

---

## Related Surfaces

- 1972–2027 Critical Events, Legislative Recordings & 4-Election Handbook: [`BRITISH-ISLES-1972-2027-CRITICAL-EVENTS-AND-FOUR-ELECTIONS-DATA-ENGINEERING.md`](BRITISH-ISLES-1972-2027-CRITICAL-EVENTS-AND-FOUR-ELECTIONS-DATA-ENGINEERING.md)
- Códeolas Legislative Video, Hansard & Public-Opinion Catalog: `packages/codeolas/catalog/british_isles_events_legislatures_and_opinion.yaml`
- Interactive Elections Atlas: `/cianchosaint-elections` (`web/apps/cianfhoghlaim-nua/src/routes/cianchosaint-elections.tsx`)
- CIANCHOSAINT Hub: `/cianchosaint` (`web/apps/cianfhoghlaim-nua/src/routes/cianchosaint.tsx`)
- Party allowlist fixture: `dlt_sources/british_isles/fixtures/allowlist_parties.yaml`
- Dagster ingestion module: `orchestration/defs/1_ingestion/instagram_case_study/__init__.py`
