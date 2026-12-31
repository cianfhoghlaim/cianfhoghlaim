# CIANDLITHE Email Evidence Discovery Loop & Statistical Case Planner

> **Clearance Zone:** `PRIVATE_VAULT` (Zero-Egress Local Only)  
> **OpenSpec Change:** `2026-12-28-ciandlithe-email-evidence-discovery-loop-v1`  
> **Status:** Implemented locally across Python (`sruth/ciandlithe`), Pydantic v2 + HF Transformers (`schemas_src/sruth/ciandlithe`), Marimo (`notebooks/45_*.py`), Hono API (`web/hono-api`), and TanStack Start (`web/apps/cianfhoghlaim-nua`).  
> **Governance Flags:** `reference_only = True` · `analyst_review_required = True` · `automated_submission_allowed = False`

This document describes the zero-egress architecture for ingesting multi-provider personal/academic email archives, compiling case-specific NLP search lexicons, running an iterative multi-pass discovery loop, and computing indicative statistical case planning estimates strictly inside local DuckDB (`stedding/dlithe_vault/ciandlithe_private_cases.duckdb`).

> **Privacy & Security Invariant:** This documentation contains **zero private vault content, zero PII, and zero secret values**. Runtime email archives, credentials, and private DuckDB files live exclusively inside gitignored `stedding/dlithe_vault/` and are never committed to Git or sent to external cloud APIs.

---

## 1. Architecture Overview

```mermaid
flowchart LR
    subgraph Providers["Multi-Provider Exports / HITL"]
        H["Hotmail / Outlook.com<br/>(.mbox / .eml / .html / XOAUTH2)"]
        G["Gmail Takeout<br/>(.mbox X-GM-THRID / .eml / IMAP)"]
        I["iCloud Mail<br/>(Apple Mail .emlx / .mbox / IMAP)"]
        M["Microsoft 365<br/>(.eml / .mbox / .html / SAR PDFs)"]
        S["iOS SMS / iMessage<br/>(sms.db / CSV / JSONL)"]
    end

    subgraph Vault["Zero-Egress Local Vault (stedding/dlithe_vault/)"]
        FW["enforce_private_vault_destination_firewall()<br/>+ Infisical URI refs only"]
        DB_E[("ciandlithe_private_email<br/>5 merge-mode dlt tables")]
        DB_C[("ciandlithe_private<br/>lexicon + hits + stats")]
        LDB[("LanceDB local-only<br/>ciandlithe_private_emails")]
    end

    subgraph Loop["Closed-Loop Discovery & Planning"]
        NLP["evidence_nlp_lexicon.py<br/>+ ExtractCaseSearchIntelligence<br/>(UnslothVaultOnly :8888)"]
        DISC["email_evidence_loop.py<br/>Multi-Pass Scoring & Expansion"]
        STAT["case_statistical_planner.py<br/>P10/P50/P90 + Guardrails"]
    end

    subgraph Surfaces["Operator Surfaces (Local / Admin-Gated)"]
        CLI["vault_cli.py"]
        NB["Marimo Notebook 45"]
        UI["/ciandlithe/workbench<br/>8. Email Loop & Stats"]
    end

    Providers --> FW --> DB_E
    DB_E --> LDB
    DB_C --> NLP --> DB_C
    DB_E --> DISC
    LDB -.-> DISC
    NLP --> DISC --> DB_C
    DB_C --> STAT --> DB_C
    CLI --> Vault
    DB_C --> NB
    DB_C --> UI
```

### Hard Zero-Egress Controls
1. **Destination Firewall (`enforce_private_vault_destination_firewall(strip_env=True)`):** Loaded via `importlib` from `sruth/ciandlithe/dlt_sources/common/named_destinations.py`. Raises `ZeroEgressViolationError` if a remote cloud destination or non-loopback endpoint is requested.
2. **Cloud Credential Stripping:** Strips `MOTHERDUCK_TOKEN`, `PLANETSCALE_DATABASE_URL`, and `CLOUDFLARE_API_TOKEN` from the process environment prior to executing any `vault_cli.py` stage.
3. **Full-Body Chain of Custody:** `vault_email_accounts_source.py` preserves complete message bodies (no 2,000-character truncation), RFC-5322 thread headers (`Message-ID`, `In-Reply-To`, `References`), read/unread flags, and SHA-256 attachment custody hashes.
4. **Public Readonly Lock:** `GET /api/sruth/ciandlithe/email-discovery-stats` in `web/hono-api/src/routes/sruth/index.ts` enforces both `blockInPublicReadonlyMode` and `requireAdminInProduction`.

---

## 2. Multi-Provider Ingestion Workflows

Template registry: [`sruth/ciandlithe/dlt_sources/ciandlithe/email/_vault_email_accounts.example.yaml`](../dlt_sources/ciandlithe/dlt_sources/ciandlithe/email/_vault_email_accounts.example.yaml)  
Copy locally to gitignored `stedding/dlithe_vault/email_accounts.yaml` and drop exports under `stedding/dlithe_vault/email_exports/<account_slug>/`.

| Provider (`provider`) | Account Slugs (Template) | Supported Acquisition & Formats | Browser Export / Search Portal (Allowlisted) |
| :--- | :--- | :--- | :--- |
| `hotmail_outlook_com` | `hotmail_personal` | Outlook.com Privacy Export (`.mbox`, `.pst`, `.eml`), `.html`, optional XOAUTH2 IMAP (`outlook.office365.com:993`) | `https://outlook.live.com/mail/0/options/general/export` / `https://outlook.live.com/mail/0/` |
| `gmail` | `gmail_personal`, `gmail_academic` | Google Takeout `.mbox` (preserving `X-GM-THRID` / `X-Gmail-Labels`), `.eml`, App-Password IMAP (`imap.gmail.com:993`) | `https://takeout.google.com/settings/takeout/custom/gmail` / `https://mail.google.com/mail/u/0/` |
| `icloud_mail` | `icloud_personal` | Local macOS Apple Mail `.emlx` (with Apple Cocoa epoch `2001-01-01T00:00:00Z`), `.mbox`, `.eml`, App-Password IMAP (`imap.mail.me.com:993`) | `https://privacy.apple.com/` / `https://www.icloud.com/mail/` |
| `microsoft_365` | `m365_qub`, `m365_uog`, `m365_dkit`, `m365_ucl` | Outlook `.eml`, `.mbox`, `.html`, printed SAR PDFs, optional XOAUTH2 IMAP (`outlook.office365.com:993`) | `https://outlook.office.com/mail/0/options/general/export` / `https://outlook.office.com/mail/0/` |

### `dlt` Schema: `ciandlithe_private_email`
`vault_email_accounts_source.py` defines `@dlt.source(name="ciandlithe_vault_email")` yielding 5 merge-mode tables:
1. `email_accounts_registry` — account metadata and Infisical URI pointers (never secrets).
2. `email_messages` — normalized RFC-5322 headers, full `body_text`, `is_read_flag`, `case_references_json`, `procedural_tags_json`, `is_institutional`, `source_format`, and `sent_at_iso`.
3. `email_attachments` — extracted attachment metadata and SHA-256 custody hashes under `email_attachments/`.
4. `email_threads` — reconstructed thread groupings across `Message-ID` / `In-Reply-To` / `References` / `X-GM-THRID`.
5. `ios_message_cross_timeline` — optional read-only SMS/iMessage SQLite (`sms.db` / `chat.db`) or CSV/JSONL rows aligned to UTC ISO-8601 for same-day proximity scoring.

### HITL Browser Export Assistant (`email_browser_exporter.py`)
- Enforces `ALLOWED_EMAIL_EXPORT_DOMAINS`: `outlook.live.com`, `outlook.office.com`, `outlook.office365.com`, `takeout.google.com`, `mail.google.com`, `privacy.apple.com`, `www.icloud.com`.
- Any non-HTTPS URL or host outside this allowlist raises `DisallowedDomainError`.
- Attaches to a local authenticated Chrome instance via CDP (`CIANDLITHE_EMAIL_CDP_URL`, default `http://127.0.0.1:9222`) or a gitignored profile under `stedding/browser_profiles/ciandlithe_email_export/`.
- Never automates passwords, MFA challenges, Turnstile, or CAPTCHAs (`automates_passwords_or_mfa = False`).
- Records SHA-256 custody receipts for downloaded archives via `record_export_archive_receipt()`.

---

## 3. Infisical URI Contract (`sruth/ciandlithe/.infisical.env`)

Only `infisical://dev-baile/ciandlithe/email/...` URI templates are committed to Git in [`sruth/ciandlithe/.infisical.env`](../.infisical.env). Runtime values are hydrated in-memory only via `mise run secrets:init` / Locket and are never persisted to DuckDB or YAML.

| Env Variable | Infisical URI Reference |
| :--- | :--- |
| `CIANDLITHE_EMAIL_HOTMAIL_USER` | `infisical://dev-baile/ciandlithe/email/hotmail/username` |
| `CIANDLITHE_EMAIL_HOTMAIL_OAUTH_CLIENT_ID` | `infisical://dev-baile/ciandlithe/email/hotmail/oauth-client-id` |
| `CIANDLITHE_EMAIL_HOTMAIL_OAUTH_REFRESH_TOKEN` | `infisical://dev-baile/ciandlithe/email/hotmail/oauth-refresh-token` |
| `CIANDLITHE_EMAIL_GMAIL_PERSONAL_USER` | `infisical://dev-baile/ciandlithe/email/gmail-personal/username` |
| `CIANDLITHE_EMAIL_GMAIL_PERSONAL_APP_PASSWORD` | `infisical://dev-baile/ciandlithe/email/gmail-personal/app-password` |
| `CIANDLITHE_EMAIL_GMAIL_ACADEMIC_USER` | `infisical://dev-baile/ciandlithe/email/gmail-academic/username` |
| `CIANDLITHE_EMAIL_GMAIL_ACADEMIC_APP_PASSWORD` | `infisical://dev-baile/ciandlithe/email/gmail-academic/app-password` |
| `CIANDLITHE_EMAIL_ICLOUD_USER` | `infisical://dev-baile/ciandlithe/email/icloud/username` |
| `CIANDLITHE_EMAIL_ICLOUD_APP_PASSWORD` | `infisical://dev-baile/ciandlithe/email/icloud/app-password` |
| `CIANDLITHE_EMAIL_M365_QUB_USER` | `infisical://dev-baile/ciandlithe/email/m365-qub/username` |
| `CIANDLITHE_EMAIL_M365_QUB_OAUTH_REFRESH_TOKEN` | `infisical://dev-baile/ciandlithe/email/m365-qub/oauth-refresh-token` |
| `CIANDLITHE_EMAIL_M365_UOG_USER` | `infisical://dev-baile/ciandlithe/email/m365-uog/username` |
| `CIANDLITHE_EMAIL_M365_UOG_OAUTH_REFRESH_TOKEN` | `infisical://dev-baile/ciandlithe/email/m365-uog/oauth-refresh-token` |
| `CIANDLITHE_EMAIL_M365_DKIT_USER` | `infisical://dev-baile/ciandlithe/email/m365-dkit/username` |
| `CIANDLITHE_EMAIL_M365_DKIT_OAUTH_REFRESH_TOKEN` | `infisical://dev-baile/ciandlithe/email/m365-dkit/oauth-refresh-token` |
| `CIANDLITHE_EMAIL_M365_UCL_USER` | `infisical://dev-baile/ciandlithe/email/m365-ucl/username` |
| `CIANDLITHE_EMAIL_M365_UCL_OAUTH_REFRESH_TOKEN` | `infisical://dev-baile/ciandlithe/email/m365-ucl/oauth-refresh-token` |

---

## 4. NLP Lexicon & 4-Dialect Query Compiler

Implemented in [`sruth/ciandlithe/case_studies/evidence_nlp_lexicon.py`](../case_studies/evidence_nlp_lexicon.py) with optional local Tier-3 Pydantic v2 + HF Transformers enrichment via `ExtractCaseSearchIntelligence` (`client UnslothVaultOnly`, defined in `schemas_src/sruth/ciandlithe/private_case_and_email_chronology.py`).

### Entity Kinds & Specificity Weights (`ciandlithe_private.case_search_entities`)
- `REFERENCE_NUMBER` (`1.00`): e.g. tenancy deposit refs (`NI` + 7–10 digits), ombudsman refs (`OMB-...`), internal refs (`INT:YYYY:...`).
- `CONTACT_EMAIL` (`0.95`): matched email addresses across exhibits, OCR spans, and correspondence.
- `ADDRESS_OR_POSTCODE` (`0.92` for NI postcode `BTxx xxx`, `0.85` for street address).
- `SENDER_DOMAIN` (`0.88`): institutional, housing, deposit-escrow, hospital, and policing domains.
- `CRIMINAL_ASSOCIATE_HOLD` (`0.82`): threat-to-life / intimidation cues quarantined under `track_isolation = "CRIMINAL_HOLD"`, `poi_redaction_tier = "TIER_0_SEALED_MASTER"`, `safety_hold = True`.
- `INCAPACITY_DATE_WINDOW` (`0.80`): `YYYY-MM-DD..YYYY-MM-DD` windows detected from medical recovery cues (head injury/TBI/hospitalisation).
- `VERNACULAR_PHRASE` (`0.72`): seeded and extracted key dispute phrases.
- `CLAIMANT_ALIAS` (`0.55`): bilingual/legal name variants for matching notices addressed under variant spellings.

### 4-Dialect Query Compiler (`ciandlithe_private.case_email_search_queries`)
`compile_queries_for_case()` emits one row per case per dialect:
1. **`duckdb_fts`** — quoted boolean `OR` tokens across references, addresses, domains, and phrases (up to 18 terms).
2. **`lancedb_hybrid_rrf`** — natural-language anchor string combining refs, addresses, phrases, and domains (up to 16 terms) for local-only LanceDB hybrid vector/BM25 RRF (`ciandlithe_private_emails`).
3. **`gmail_query`** — Gmail search syntax pairing `(ref OR address OR phrase)` with `(from:<email> OR from:<domain>)` clauses.
4. **`outlook_m365_kql`** — Outlook / Microsoft 365 Keyword Query Language (`KQL`) pairing content clauses with `from:` clauses.

---

## 5. Multi-Pass Iterative Email Discovery Loop

Implemented in [`sruth/ciandlithe/case_studies/email_evidence_loop.py`](../case_studies/email_evidence_loop.py). Runs up to `max_passes = 3` iterations per case against `ciandlithe_private_email.email_messages` (and optional `ios_message_cross_timeline`), persisting hits into `ciandlithe_private.email_discovery_hits`.

### Relevance Scoring Formula
For each message `m` and case `c`:

$$S(m, c) = \min\Bigl(1.0,\; 0.35 \cdot I_{\text{exact}} + 0.25 \cdot R_{\text{rrf}} + 0.20 \cdot A_{\text{actor}} + 0.10 \cdot W_{\text{incap}} + 0.10 \cdot T_{\text{thread}}\Bigr)$$

| Component | Weight | Computation |
| :--- | :---: | :--- |
| `exact_score` ($I_{\text{exact}}$) | `0.35` | `0.90 + 0.10 * max(0, unique_exact_matches - 1)` capped at `1.0` when matching `REFERENCE_NUMBER` or `ADDRESS_OR_POSTCODE`; else `0.0`. |
| `rrf_score` ($R_{\text{rrf}}$) | `0.25` | Normalized lexical overlap curve (`rrf_k = 60`): $\min(1.0, \frac{\text{recall} \cdot (k + 1)}{0.12 k + \text{recall}})$ where $\text{recall} = \frac{|D \cap Q|}{\sqrt{|Q|}}$. |
| `actor_score` ($A_{\text{actor}}$) | `0.20` | `0.70 + 0.30 * max(0, unique_actor_matches - 1)` capped at `1.0` when matching `CONTACT_EMAIL`, `SENDER_DOMAIN`, `CRIMINAL_ASSOCIATE_HOLD`, or `SUSPECT_OR_COUNTERPARTY`; else `0.0`. |
| `incapacity_score` ($W_{\text{incap}}$) | `0.10` | `1.0` if sent inside an `INCAPACITY_DATE_WINDOW` and unread/unknown (`is_read_flag` is `False` or `None`, setting `incapacity_window_unseen_flag = True`); `0.5` if in window and read; else `0.0`. |
| `thread_score` ($T_{\text{thread}}$) | `0.10` | `1.0` if `thread_id` already matched in a prior pass; `0.6` if same-day iOS SMS/iMessage exists in `ios_message_cross_timeline`; else `0.0`. |

**Promotional Floors & Staging Policy:**
- Exact deposit/case reference regex match (`NI\d{7,10}`, `OMB-\d{4,}-[A-Z0-9]+`, `INT:\d{4}:\d+`): floor `0.85`.
- Same-thread ancestor/descendant discovered in Pass `k+1` with an exact or actor match: floor `0.82`.
- **`relevance_score >= 0.80`** (`AUTO_STAGE_THRESHOLD`): `review_status = "AUTO_STAGED_PENDING_HITL"` (also staged into `case_email_chronology`).
- **`0.45 <= relevance_score < 0.80`** (`REVIEW_THRESHOLD`): `review_status = "NEEDS_REVIEW"`.
- **`relevance_score < 0.45`**: not persisted as a discovery hit.

**Feedback Expansion (`Pass k -> Pass k+1`):** Newly discovered `REFERENCE_NUMBER`, `SENDER_DOMAIN`, `CONTACT_EMAIL`, and `ADDRESS_OR_POSTCODE` entities from Pass `k` hits are inserted into `ciandlithe_private.case_search_entities` (with `discovered_pass = k`) and matched `thread_id`s are added to the thread expansion set so subsequent passes pull in earlier registration, dispute, and reply emails. The loop terminates early if a pass yields zero new hits and zero new entities.

---

## 6. NI Statutory Models, Limitation Review & NIPSO Non-Stay Guardrails

Implemented in [`sruth/ciandlithe/case_studies/litigation_reference_models.py`](../case_studies/litigation_reference_models.py), [`sruth/ciandlithe/case_studies/vault_labeler.py`](../case_studies/vault_labeler.py), and [`sruth/ciandlithe/case_studies/case_statistical_planner.py`](../case_studies/case_statistical_planner.py).

### Track: `ni_tenancy_deposit_and_unlawful_eviction`
- **Jurisdiction / Currency:** `NI` / `GBP` (strictly currency-locked; `EUR` used only for `ROI` tracks).
- **Forum:** NI County Court (up to £30,000; higher claims in High Court KBD) / Belfast City Council Enforcement / TDS NI / NIHE.
- **Key Statutory Authorities:**
  - *Tenancy Deposit Schemes Regulations (NI) 2012* — deposit escrow audit, protection expiry notices, dispute window.
  - *Private Tenancies (NI) Order 2006* (as amended by *Private Tenancies Act (NI) 2022*) — landlord compliance & council enforcement.
  - *Rent (NI) Order 1978, Art. 54* — unlawful eviction and harassment of residential occupier.
  - *Housing (NI) Order 1988 (Part II)* — homelessness & intimidation duties.
  - *Limitation (NI) Order 1989* — 6-year civil tort/contract clock; 3-year personal injury / **Art. 7** Date of Knowledge (`DoK`); **Arts. 48–50** disability/incapacity review (indicative only — solicitor must verify; never rely on unverified tolling).
  - *Judgments Enforcement (NI) Order 1981* — Enforcement of Judgments Office (`EJO`) post-decree.

### Mandatory NIPSO Non-Stay Warning
> **NIPSO NON-STAY WARNING:** A Public Services Ombudsman (`NIPSO`) investigation (e.g., involving a university, `NIHE`, or `HSC`) **does NOT pause or stay statutory limitation clocks** against private landlords or other civil defendants.

`compute_limitation_deadlines()` sets `nipso_non_stay_warning = True` when `nipso_review_active = True`, appends the warning to `stop_clock_note`, and records `reference_only = True` and `analyst_review_required = True`.

### Statistical Case Planner (`ciandlithe_private.case_statistical_estimates`)
Computes per-case indicative analytics across `case_evidence_artifacts`, `case_email_chronology`, and `email_discovery_hits`:
- **Corroboration Index** (`[0.0, 1.0]`): weighted blend of unique modalities (max 4), total artifacts + discovered email hits (max 10), and email turns (max 10).
- **Temporal Latency & Silence Gaps:** sorted inter-message gaps yielding `median_response_gap_days`, `p90_response_gap_days`, and `max_silence_gap_days`.
- **Contradiction Density:** `contradiction_count` via `detect_date_contradictions(..., min_day_delta=14)`.
- **P10 / P50 / P90 Timelines & Quantum Ranges:** procedural track min/typical/max months; currency-locked `GBP` / `EUR` indicative brackets anchored by corroboration index.

---

## 7. `vault_cli` Runbook

Run from `/Users/cianmacandeisigh/dev/cianfhoghlaim` using the repo venv. All stages enforce the zero-egress firewall and strip cloud credentials automatically.

```bash
# 1. Dry-run verification (no DB writes, no directories created)
for stage in intake email-sync extract-lexicon discover-emails case-stats; do
  .venv/bin/python -m sruth.ciandlithe.case_studies.vault_cli --stage "$stage" --dry-run
done

# 2. Live zero-egress execution against stedding/dlithe_vault/ciandlithe_private_cases.duckdb
.venv/bin/python -m sruth.ciandlithe.case_studies.vault_cli --stage intake
.venv/bin/python -m sruth.ciandlithe.case_studies.vault_cli --stage email-sync
.venv/bin/python -m sruth.ciandlithe.case_studies.vault_cli --stage extract-lexicon
.venv/bin/python -m sruth.ciandlithe.case_studies.vault_cli --stage discover-emails
.venv/bin/python -m sruth.ciandlithe.case_studies.vault_cli --stage case-stats

# 3. Optional: scope to a single case_id
.venv/bin/python -m sruth.ciandlithe.case_studies.vault_cli --stage discover-emails --case-id <case_id>
.venv/bin/python -m sruth.ciandlithe.case_studies.vault_cli --stage case-stats --case-id <case_id>
```

All 11 supported `STAGES`: `intake`, `email-sync`, `emails`, `ocr`, `asr`, `extract-lexicon`, `discover-emails`, `case-stats`, `label`, `export-order24`, `export-criminal`.

---

## 8. Operator Surfaces

### Marimo Notebook 45
- Path: [`notebooks/45_unified_deep_research_and_ciandlithe_cases.py`](../../../notebooks/45_unified_deep_research_and_ciandlithe_cases.py)
- Queries `ciandlithe_private.case_statistical_estimates` (currency, track ID, corroboration index, P10/P50/P90 timelines & quantum, `nipso_non_stay_warning`) alongside deep research links and case queries in read-only local mode.

### Workbench Workspace 8 (`8. Email Loop & Stats`)
- Route: `/ciandlithe/workbench` (`web/apps/cianfhoghlaim-nua/src/routes/(researcher)/ciandlithe/workbench.tsx`, tab id `email_discovery_stats`, label `8. Email Loop & Stats`, subtitle `Queries + hits + quantum`).
- Component: [`EmailDiscoveryAndStatsPanel.tsx`](../../../web/apps/cianfhoghlaim-nua/src/routes/(researcher)/ciandlithe/components/EmailDiscoveryAndStatsPanel.tsx).
- API endpoint: `GET /api/sruth/ciandlithe/email-discovery-stats?case_id=<case_id>` (`web/hono-api/src/routes/sruth/index.ts`), protected by `blockInPublicReadonlyMode` and `requireAdminInProduction`.
- Displays compiled 4-dialect search queries, multi-pass discovery hits with unseen medical-incapacity flags, and currency-locked P10/P50/P90 statistical estimates with explicit `reference_only = true` and `automated_submission_allowed = false` banners.

---

## 9. Verification & Security Gates

- **OpenSpec strict validation:** `openspec validate 2026-12-28-ciandlithe-email-evidence-discovery-loop-v1 --strict`
- **Targeted pytest suite:** `DLT_DISABLE_PLUGINS=true .venv/bin/pytest -c pyproject.toml --import-mode=importlib sruth/ciandlithe/tests/test_phase6_email_discovery_and_stats.py -q`
- **OSINT allowlist check:** `mise run lint:license`
- **Notebook syntax check:** `.venv/bin/python -m py_compile notebooks/45_unified_deep_research_and_ciandlithe_cases.py`
- **Git boundary check:** Confirm zero files under `stedding/` or any secret values appear in `git status --short`.
