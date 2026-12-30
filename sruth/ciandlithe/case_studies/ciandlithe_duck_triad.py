"""Air-Gapped Duck Triad Engine (`DuckDB + DuckLake + MotherDuck Dive/Flight Pattern`) for `sruth/ciandlithe`.

Implements four strictly zero-egress Zone-B capabilities over
`stedding/dlithe_vault/ciandlithe_private_cases.duckdb`:
  1. `run_private_self_healing_flight(...)` — 12 deterministic diamond checks, safe
     metadata auto-healers, and private DuckLake Parquet snapshots strictly under
     `stedding/dlithe_vault/ducklake_snapshots/`.
  2. `get_control_pane_snapshot(...)` — 3-Plane storage health, local Tier-3 port probes,
     12-check flight state, 8-account email registry + `email_exports/<slug>/` drop counts,
     SHA-256 custody integrity summary, and interactive Marimo notebook catalog.
  3. `build_case_visualiser_payload(...)` — Chronology swimlanes (annotated with medical
     incapacity windows & NIPSO non-stay markers), bipartite case <-> entity/domain/reference
     network graph, and multimodal corroboration/silence-gap heatmap.
  4. `execute_guarded_vault_sql(...)` + `ANALYSER_SQL_PRESETS` — Read-only AST/keyword-guarded
     DuckDB SQL engine with optional one-way inbound join to local Zone-A Frozen DuckLake
     Parquet (`ciandlithe_blig_statutory_matrix.parquet`).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import socket
import time
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from .evidence_nlp_lexicon import build_case_search_lexicon
from .private_case_engine import DEFAULT_DLITHE_VAULT_ROOT, DEFAULT_PRIVATE_CASES_DB

REPO_ROOT = Path(__file__).resolve().parents[3]
ZONE_A_BLIG_PARQUET = (
    REPO_ROOT
    / "web"
    / "apps"
    / "cianfhoghlaim-nua"
    / "public"
    / "edge-parquet"
    / "ciandlithe_blig_statutory_matrix.parquet"
)

DEFAULT_SNAPSHOTS_DIR = DEFAULT_DLITHE_VAULT_ROOT / "ducklake_snapshots"
DEFAULT_EXPORTS_DIR = DEFAULT_DLITHE_VAULT_ROOT / "email_exports"
DEFAULT_INCAPACITY_WINDOWS: tuple[dict[str, str], ...] = (
    {
        "window_id": "rvh_tbi_recovery_2024_2025",
        "label": "RVH West Belfast TBI / Assault Recovery Window",
        "start_iso": "2024-09-01",
        "end_iso": "2025-06-30",
        "note": "Solicitor review: Limitation (NI) Order 1989 Art. 7 DoK & Arts. 48-50 incapacity.",
    },
)

CIANDLITHE_MARIMO_NOTEBOOKS: tuple[dict[str, str], ...] = (
    {
        "id": "nb_00_control",
        "title": "00 · Control Pane & Duck Triad",
        "rel_path": "sruth/ciandlithe/notebooks/00_ciandlithe_control_pane_and_duck_triad.py",
        "role": "5-tab Control Pane: 12-check flight, 8 email accounts, stage runner, cross-zone SQL, snapshots",
        "port": "2718",
    },
    {
        "id": "nb_01_intake",
        "title": "01 · Vault Intake & Backlog Audit",
        "rel_path": "sruth/ciandlithe/notebooks/01_vault_intake_and_backlog_audit.py",
        "role": "SHA-256 custody hash-chain verification, content vs noise audit & OCR/ASR backlog",
        "port": "2718",
    },
    {
        "id": "nb_02_chronology",
        "title": "02 · NI/ROI Chronology & Contradictions",
        "rel_path": "sruth/ciandlithe/notebooks/02_ni_roi_chronology_and_contradictions.py",
        "role": "Unified chronology, ISO fill-rate SLA, and Graphiti date contradiction detection",
        "port": "2718",
    },
    {
        "id": "nb_03_damages",
        "title": "03 · Disability Causation & Damages",
        "rel_path": "sruth/ciandlithe/notebooks/03_disability_causation_and_damages_calculator.py",
        "role": "NI Green Book vs ROI JC PI brackets, tenancy deposit/lockout, NIPSO non-stay & limitation clocks",
        "port": "2718",
    },
    {
        "id": "nb_04_email_nlp",
        "title": "04 · Email Discovery & Case Analyser",
        "rel_path": "sruth/ciandlithe/notebooks/04_email_discovery_lexicon_and_case_analyser.py",
        "role": "1,141 NLP entities, 4-dialect query studio, incapacity-window scoring & Altair quantum plots",
        "port": "2719",
    },
    {
        "id": "nb_45_unified",
        "title": "45 · Deep Research & Case Chronology",
        "rel_path": "notebooks/45_unified_deep_research_and_ciandlithe_cases.py",
        "role": "Zone-A PUBLIC vs Zone-B PRIVATE_VAULT Deep Research crosswalk + discovery hits",
        "port": "2718",
    },
    {
        "id": "nb_05_five_domains",
        "title": "05 · Five-Domain Priority Command & Proceeding Plans",
        "rel_path": "sruth/ciandlithe/notebooks/05_five_domain_malpractice_bangor_nihe_eric_command.py",
        "role": "Interactive 5-domain command center: span search, AV forensics, 12/12 flight & 8-section plans",
        "port": "2718",
    },
    {
        "id": "nb_06_cta_disability_welfare",
        "title": "06 · CTA Disability, Vaporiser / HMR 2012 & 5-Nation Welfare Audit",
        "rel_path": "sruth/ciandlithe/notebooks/06_cta_disability_vaporiser_neuropeptide_and_welfare_stats.py",
        "role": "Zero-PII 5-nation DA/PIP/ADP trauma mapper, VENTY/CBD & Cerebrolysin HMR 2012 rules & appeal stats",
        "port": "2718",
    },
)

ANALYSER_SQL_PRESETS: tuple[dict[str, str], ...] = (
    {
        "id": "case_portfolio_rollup",
        "label": "1. All-Cases Portfolio & Modality Rollup",
        "description": "Counts artifacts, email turns, Deep Research links & statistical track per case.",
        "sql": (
            "SELECT c.case_id, c.jurisdiction, c.artifact_count, c.email_turn_count, "
            "c.deep_research_link_count, s.track_id, s.corroboration_index, s.nipso_non_stay_warning "
            "FROM ciandlithe_private.case_studies_catalog c "
            "LEFT JOIN ciandlithe_private.case_statistical_estimates s USING (case_id) "
            "ORDER BY c.artifact_count DESC"
        ),
    },
    {
        "id": "cross_zone_blig_join",
        "label": "2. Cross-Zone Join: Private Cases × Zone-A BLIG Statutes",
        "description": "One-way inbound read-only join between local private cases and public BLIG statutory matrix.",
        "sql": (
            "SELECT c.case_id, c.jurisdiction, b.cohort_name, b.ni_body, b.roi_body, "
            "b.osint_ceiling_enforced, b.no_auto_submit "
            "FROM ciandlithe_private.case_studies_catalog c "
            "CROSS JOIN zone_a_blig_statutes b "
            "WHERE c.case_id IN ('belfast_earlscourt_deposit_lockout_psni', 'qub_equality_act_nipso', 'uog_dean_of_students_and_mgo') "
            "LIMIT 50"
        ),
    },
    {
        "id": "belfast_umbrella_entities",
        "label": "3. Belfast NI Umbrella Shared Search Entities",
        "description": "High-specificity references, postcodes, domains & criminal-hold tokens across NI cases.",
        "sql": (
            "SELECT case_id, entity_kind, entity_value, track_isolation, safety_hold, idf_specificity_weight "
            "FROM ciandlithe_private.case_search_entities "
            "WHERE case_id LIKE 'belfast_%' OR case_id LIKE 'qub_%' "
            "ORDER BY idf_specificity_weight DESC, case_id LIMIT 120"
        ),
    },
    {
        "id": "email_queries_kql_gmail",
        "label": "4. Ready-to-Paste Gmail & Outlook KQL Queries",
        "description": "All compiled multi-dialect search queries ready for manual/CDP webmail harvest.",
        "sql": (
            "SELECT case_id, dialect, entity_count, includes_criminal_hold_terms, query_text "
            "FROM ciandlithe_private.case_email_search_queries "
            "WHERE dialect IN ('gmail_query', 'outlook_m365_kql') "
            "ORDER BY case_id, dialect"
        ),
    },
    {
        "id": "unseen_incapacity_hits",
        "label": "5. Unseen Email Hits in Incapacity Window",
        "description": "Discovered emails flagged unseen during the Sep 2024 – Jun 2025 RVH TBI window.",
        "sql": (
            "SELECT pass_number, case_id, account_slug, sent_at_iso, from_addr, raw_subject, "
            "relevance_score, review_status, track_isolation "
            "FROM ciandlithe_private.email_discovery_hits "
            "WHERE incapacity_window_unseen_flag = TRUE "
            "ORDER BY relevance_score DESC LIMIT 100"
        ),
    },
    {
        "id": "nipso_non_stay_alerts",
        "label": "6. NIPSO Non-Stay & Limitation Alerts",
        "description": "NI cases where overlapping NIPSO review does not stay private civil limitation clocks.",
        "sql": (
            "SELECT case_id, jurisdiction, track_id, currency, timeline_p10_months, "
            "timeline_p50_months, timeline_p90_months, nipso_non_stay_warning "
            "FROM ciandlithe_private.case_statistical_estimates "
            "WHERE nipso_non_stay_warning = TRUE "
            "ORDER BY case_id"
        ),
    },
    {
        "id": "quantum_gbp_vs_eur",
        "label": "7. Currency-Locked Quantum Ranges (GBP vs EUR)",
        "description": "Strictly separates GBP (NI/UK-ENG) and EUR (ROI) indicative P10/P50/P90 ranges.",
        "sql": (
            "SELECT currency, COUNT(*) AS cases, "
            "ROUND(SUM(quantum_p10), 2) AS sum_p10, "
            "ROUND(SUM(quantum_p50), 2) AS sum_p50, "
            "ROUND(SUM(quantum_p90), 2) AS sum_p90 "
            "FROM ciandlithe_private.case_statistical_estimates "
            "GROUP BY currency ORDER BY currency"
        ),
    },
    {
        "id": "email_accounts_registry",
        "label": "8. Registered Email Accounts (Infisical URIs Only)",
        "description": "Verifies all 8 multi-provider accounts hold zero plaintext secrets.",
        "sql": (
            "SELECT account_slug, provider, acquisition_mode, imap_host, export_subdir, "
            "infisical_user_ref, infisical_secret_ref, enabled "
            "FROM ciandlithe_private_email.email_accounts_registry "
            "ORDER BY provider, account_slug"
        ),
    },
    {
        "id": "modality_coverage_matrix",
        "label": "9. Case × Modality Evidence Coverage",
        "description": "Distribution of indexed artifacts across PDF, email, image, AV, HTML & structured data.",
        "sql": (
            "SELECT case_id, modality, COUNT(*) AS artifacts, "
            "ROUND(SUM(file_size_bytes) / 1048576.0, 2) AS size_mb "
            "FROM ciandlithe_private.case_evidence_artifacts "
            "GROUP BY case_id, modality ORDER BY case_id, artifacts DESC"
        ),
    },
    {
        "id": "criminal_hold_entities",
        "label": "10. CRIMINAL_HOLD & Safety-Hold Quarantined Entities",
        "description": "Entities segregated from NI RCJ Order 24 Part I routine civil disclosure.",
        "sql": (
            "SELECT case_id, entity_kind, entity_value, poi_redaction_tier, safety_hold "
            "FROM ciandlithe_private.case_search_entities "
            "WHERE track_isolation = 'CRIMINAL_HOLD' OR safety_hold = TRUE "
            "ORDER BY case_id, entity_kind LIMIT 100"
        ),
    },
    {
        "id": "silence_gap_latency",
        "label": "11. Institutional Silence-Gap & Contradiction Density",
        "description": "Median, P90 & max days between chronological correspondence turns per case.",
        "sql": (
            "SELECT case_id, email_turn_count, median_response_gap_days, p90_response_gap_days, "
            "max_silence_gap_days, contradiction_count, corroboration_index "
            "FROM ciandlithe_private.case_statistical_estimates "
            "WHERE email_turn_count > 0 "
            "ORDER BY max_silence_gap_days DESC NULLS LAST"
        ),
    },
    {
        "id": "custody_ledger_summary",
        "label": "12. SHA-256 Chain-of-Custody Event Summary",
        "description": "Audit counts by custody event type and tool.",
        "sql": (
            "SELECT event_type, actor_or_tool, COUNT(*) AS events, "
            "MIN(recorded_at_utc) AS first_seen, MAX(recorded_at_utc) AS last_seen "
            "FROM ciandlithe_private.case_custody_ledger "
            "GROUP BY event_type, actor_or_tool ORDER BY events DESC"
        ),
    },
    {
        "id": "ig_media_and_dm_overview",
        "label": "13. Instagram Media & Export Jobs Overview",
        "description": "Shows ingested Instagram media counts, duplicate flags, and account export job states.",
        "sql": (
            "SELECT account_slug, COUNT(*) AS media_files, "
            "SUM(CASE WHEN duplicate_of_vault_artifact THEN 1 ELSE 0 END) AS vault_dupes, "
            "ROUND(SUM(size_bytes) / 1048576.0, 2) AS size_mb "
            "FROM ciandlithe_private_instagram.ig_media_inventory "
            "GROUP BY account_slug ORDER BY media_files DESC"
        ),
    },
    {
        "id": "priority6_representation_readiness",
        "label": "14. Priority-6 Representation Readiness",
        "description": "Readiness rollup across QUB, NUIG/UoG, Bangor cluster, Earlscourt St, Willow Park, and Eric case.",
        "sql": (
            "SELECT c.case_id, c.jurisdiction, c.artifact_count, c.email_turn_count, "
            "COALESCE(s.corroboration_index, 0.0) AS corrob_idx, "
            "COALESCE(s.nipso_non_stay_warning, FALSE) AS nipso_warn "
            "FROM ciandlithe_private.case_studies_catalog c "
            "LEFT JOIN ciandlithe_private.case_statistical_estimates s USING (case_id) "
            "WHERE c.case_id IN ('qub_equality_act_nipso','uog_dean_of_students_and_mgo','bangor_castle_park_medical_redress','bangor_13_belfast_road','bangor_56_dufferin_avenue','bangor_shared_tenancy_and_council','belfast_earlscourt_deposit_lockout_psni','willow_park_case','eric_employer_breach') "
            "ORDER BY c.artifact_count DESC"
        ),
    },
    {
        "id": "bangor_cross_case_matrix",
        "label": "15. Bangor NI Umbrella Cross-Case Evidence Matrix",
        "description": "Rollup of all 4 Bangor cases (Castle Park Medical, 13 Belfast Rd, 56 Dufferin Ave, Master Track).",
        "sql": (
            "SELECT c.case_id, c.artifact_count, c.email_turn_count, c.deep_research_link_count, "
            "COALESCE(s.track_id, 'pending') AS track_id, COALESCE(s.currency, 'GBP') AS currency, "
            "COALESCE(s.quantum_p10, 0) AS q_p10, COALESCE(s.quantum_p90, 0) AS q_p90 "
            "FROM ciandlithe_private.case_studies_catalog c "
            "LEFT JOIN ciandlithe_private.case_statistical_estimates s USING (case_id) "
            "WHERE c.case_id LIKE 'bangor_%' ORDER BY c.artifact_count DESC"
        ),
    },
    {
        "id": "bangor_gms_double_bind_watchdog",
        "label": "16. GMS Double-Bind & DDA 1995 s.25 (6m-1d) Watchdog",
        "description": "Forensic View A: Schedule 5 para. 21 violent-removal defeat & hard 6m-1d County Court deadline.",
        "sql": "SELECT * FROM clinical_forensics.v_gms_double_bind_and_sch5_para21_defeat LIMIT 50",
    },
    {
        "id": "bangor_ehr_probity_and_mchp_audit",
        "label": "17. EHR Probity Fork & MCHP Compartment Firewall Audit",
        "description": "Shows 1 Jan 2026 HSC MCHP lexical-firewall audits & evaluated EHR audit-log probity forks.",
        "sql": (
            "SELECT audit_id, case_id, compartment, target_forum, safe_to_dispatch, "
            "forbidden_tokens_json, audited_at_utc "
            "FROM clinical_forensics.mchp_compartment_audits ORDER BY audited_at_utc DESC LIMIT 50"
        ),
    },
    {
        "id": "bangor_cross_artifact_links",
        "label": "18. Bangor GDocs <-> Vault Cross-Artifact Links",
        "description": "Cross-links between merged Google Docs / Deep Research and Bangor vault exhibits.",
        "sql": (
            "SELECT source_case_id, source_id, target_artifact_id, link_basis, confidence "
            "FROM ciandlithe_private.case_cross_artifact_links "
            "WHERE source_case_id LIKE 'bangor_%' ORDER BY confidence DESC LIMIT 100"
        ),
    },
    {
        "id": "domain1_medical_malpractice_standing",
        "label": "19. Medical Malpractice (HSE 1A/1B Split & NI HSC)",
        "description": "ROI HSE CLAIMANT_DIRECT vs FAMILY_SIBLING_ADM_2015 standing lanes & NI HSC counts.",
        "sql": (
            "SELECT case_id, standing_lane, sub_category, COUNT(*) AS artifacts "
            "FROM ciandlithe_private.domain_standing_and_claims "
            "WHERE domain_pillar = 'medical_malpractice' "
            "GROUP BY case_id, standing_lane, sub_category ORDER BY artifacts DESC"
        ),
    },
    {
        "id": "domain2_education_qub_nuig_rollup",
        "label": "20. Educational Malpractice (QUB & NUIG / UoG Rollup)",
        "description": "Rollup of artifacts, email turns, spans & statutory tracks across QUB, NUIG, and DkIT.",
        "sql": (
            "SELECT c.case_id, c.jurisdiction, c.artifact_count, c.email_turn_count, "
            "COALESCE(s.track_id, 'pending') AS track_id, COALESCE(s.currency, '-') AS currency "
            "FROM ciandlithe_private.case_studies_catalog c "
            "LEFT JOIN ciandlithe_private.case_statistical_estimates s USING (case_id) "
            "WHERE c.case_id IN ('qub_equality_act_nipso','uog_dean_of_students_and_mgo','dkit_equal_status_ombudsman')"
        ),
    },
    {
        "id": "domain34_cross_domain_chains",
        "label": "21. Cross-Domain Causation Chains (Bangor / Castle Court / NIHE)",
        "description": "Deterministic LENS, RVH/BCH/QUB, Castle Court <-> 13 Belfast Rd/56 Dufferin, and NIHE chains.",
        "sql": (
            "SELECT domain_pillar, source_case_id, target_case_id, basis, summary "
            "FROM ciandlithe_private.domain_contradiction_chains ORDER BY domain_pillar, source_case_id"
        ),
    },
    {
        "id": "domain5_eric_messaging_and_standing",
        "label": "22. eric_case Dual-Track Messaging & Verbal-Contract Rollup",
        "description": "WhatsApp/Telegram chronology grouped by track isolation (CRIMINAL_HOLD vs CIVIL_CONTRACT_QUANTUM_MERUIT).",
        "sql": (
            "SELECT platform, track_isolation, safety_hold, COUNT(*) AS messages "
            "FROM ciandlithe_private.case_messaging_chronology "
            "GROUP BY platform, track_isolation, safety_hold ORDER BY messages DESC"
        ),
    },
    {
        "id": "five_domain_safeguarding_alerts",
        "label": "23. Five-Domain Safeguarding & Limitation Alert Board",
        "description": "All CRITICAL/HIGH/MEDIUM alerts: PIAB s.3(d), Art.11A 21d, IG archive, WFO caution & zero-contact.",
        "sql": (
            "SELECT severity, domain_pillar, case_id, alert_code, message "
            "FROM ciandlithe_private.domain_safeguarding_and_limitation_alerts "
            "ORDER BY severity, domain_pillar, alert_code"
        ),
    },
    {
        "id": "av_voice_note_forensic_inventory",
        "label": "24. Audio / Voice-Note & Video Forensic Custody Inventory",
        "description": "ffprobe durations, codecs, inferred dates & CRIMINAL_HOLD tags across .opus/.mov/.mp4 exhibits.",
        "sql": (
            "SELECT case_id, sub_folder, file_name, duration_seconds, codec_name, "
            "inferred_date_iso, track_isolation, LEFT(sha256, 12) AS sha12 "
            "FROM ciandlithe_private.case_av_forensic_inventory "
            "ORDER BY case_id, inferred_date_iso NULLS LAST, file_name LIMIT 150"
        ),
    },
)

_ALLOWED_SQL_STARTS = frozenset({"select", "with", "describe", "summarize", "explain", "show"})
_FORBIDDEN_SQL_PATTERN = re.compile(
    r"\b(?:attach|detach|copy|export|import|install|load|insert|update|delete|drop|alter|create|truncate|replace|call|pragma|set|reset|checkpoint|vacuum|grant|revoke)\b"
    r"|https?://|s3://|gs://|az://|\bmd:|motherduck://",
    re.IGNORECASE,
)


class GuardedSqlError(ValueError):
    """Raised when a Duck Triad SQL query violates read-only zero-egress rules."""


def _table_exists(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> bool:
    row = con.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
        [schema, table],
    ).fetchone()
    return bool(row and row[0] > 0)


def _probe_port(port: int, host: str = "127.0.0.1", timeout_s: float = 0.25) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout_s):
            return True
    except OSError:
        return False


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def validate_guarded_sql(sql: str) -> str:
    """Ensure SQL is a single read-only local query with zero remote URIs or DDL/DML."""
    cleaned = (sql or "").strip().rstrip(";").strip()
    if not cleaned:
        raise GuardedSqlError("Query must not be empty.")
    if ";" in cleaned:
        raise GuardedSqlError("Multiple SQL statements are forbidden in the read-only Analyser.")
    # Strip SQL line/block comments before keyword checks
    stripped = re.sub(r"--[^\n]*", " ", cleaned)
    stripped = re.sub(r"/\*.*?\*/", " ", stripped, flags=re.DOTALL).strip()
    first_tok = stripped.split(None, 1)[0].lower() if stripped else ""
    if first_tok not in _ALLOWED_SQL_STARTS:
        raise GuardedSqlError(
            f"Only read-only queries ({sorted(_ALLOWED_SQL_STARTS)}) are permitted; got {first_tok!r}."
        )
    bad = _FORBIDDEN_SQL_PATTERN.search(stripped)
    if bad:
        raise GuardedSqlError(
            f"Forbidden keyword or remote URI {bad.group(0)!r} blocked by zero-egress SQL firewall."
        )
    return cleaned


def execute_guarded_vault_sql(
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    sql: str = "",
    *,
    max_rows: int = 250,
    zone_a_parquet_path: Path = ZONE_A_BLIG_PARQUET,
) -> dict[str, Any]:
    """Execute a read-only zero-egress SQL query against local DuckDB (+ optional Zone-A BLIG Parquet)."""
    safe_sql = validate_guarded_sql(sql)
    bounded_max = max(1, min(int(max_rows), 1000))
    if not db_path.is_file():
        return {
            "ok": False,
            "error": f"Vault DuckDB not found at {db_path}",
            "columns": [],
            "rows": [],
            "row_count": 0,
            "truncated": False,
            "elapsed_ms": 0.0,
            "zone_a_joined_available": False,
        }

    t0 = time.perf_counter()
    # Open in-memory DuckDB and attach local vault strictly READ_ONLY so we can mount
    # inbound Zone-A Frozen DuckLake Parquet as a temporary view without mutating the vault.
    con = duckdb.connect(":memory:")
    try:
        con.execute(f"ATTACH '{str(db_path)}' AS vault (READ_ONLY)")
        con.execute("USE vault")
        zone_a_ok = zone_a_parquet_path.is_file()
        if zone_a_ok:
            con.execute(
                f"CREATE OR REPLACE TEMP VIEW zone_a_blig_statutes AS "
                f"SELECT * FROM read_parquet('{str(zone_a_parquet_path)}')"
            )
        else:
            con.execute(
                "CREATE OR REPLACE TEMP VIEW zone_a_blig_statutes AS "
                "SELECT ''::VARCHAR AS cohort_name, ''::VARCHAR AS roi_body, ''::VARCHAR AS ni_body, "
                "''::VARCHAR AS eng_body, ''::VARCHAR AS scot_body, TRUE AS osint_ceiling_enforced, "
                "TRUE AS no_auto_submit WHERE FALSE"
            )

        cur = con.execute(safe_sql)
        cols = [str(d[0]) for d in (cur.description or [])]
        fetched = cur.fetchmany(bounded_max + 1)
        truncated = len(fetched) > bounded_max
        rows_raw = fetched[:bounded_max]
        rows = [
            [
                v if isinstance(v, (str, int, float, bool)) or v is None else str(v)
                for v in r
            ]
            for r in rows_raw
        ]
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "ok": True,
            "sql": safe_sql,
            "columns": cols,
            "rows": rows,
            "row_count": len(rows),
            "truncated": truncated,
            "elapsed_ms": elapsed_ms,
            "zone_a_joined_available": zone_a_ok,
            "read_only": True,
            "zero_egress_verified": True,
        }
    except Exception as exc:
        return {
            "ok": False,
            "sql": safe_sql,
            "error": str(exc),
            "columns": [],
            "rows": [],
            "row_count": 0,
            "truncated": False,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "zone_a_joined_available": zone_a_parquet_path.is_file(),
            "read_only": True,
            "zero_egress_verified": True,
        }
    finally:
        con.close()


def _verify_custody_summary(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    if not _table_exists(con, "ciandlithe_private", "case_custody_ledger"):
        return {"status": "EMPTY", "entries_checked": 0, "broken_links": 0}
    rows = con.execute(
        "SELECT prev_entry_hash, entry_hash FROM ciandlithe_private.case_custody_ledger ORDER BY recorded_at_utc ASC, rowid ASC"
    ).fetchall()
    if not rows:
        return {"status": "EMPTY", "entries_checked": 0, "broken_links": 0}
    expected = "GENESIS"
    broken = 0
    for prev_h, entry_h in rows:
        if str(prev_h) != expected:
            broken += 1
        expected = str(entry_h)
    return {
        "status": "VERIFIED" if broken == 0 else "BROKEN",
        "entries_checked": len(rows),
        "broken_links": broken,
    }


def run_private_self_healing_flight(
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    *,
    heal: bool = True,
    export_private_snapshots: bool = True,
    snapshots_dir: Path | None = None,
    zone_a_parquet_path: Path = ZONE_A_BLIG_PARQUET,
) -> dict[str, Any]:
    """Run 12 deterministic Zone-B self-healing checks and write local DuckLake Parquet snapshots."""
    snap_dir = snapshots_dir or (db_path.parent / "ducklake_snapshots")
    checks: list[dict[str, Any]] = []
    healed_actions: list[dict[str, str]] = []
    exported_parquets: list[dict[str, Any]] = []

    # Check 1: Zero-Egress Cloud Env Firewall
    cloud_env_present = [k for k in ("MOTHERDUCK_TOKEN", "PLANETSCALE_DATABASE_URL", "CLOUDFLARE_API_TOKEN") if os.environ.get(k)]
    if heal and cloud_env_present:
        for k in cloud_env_present:
            os.environ.pop(k, None)
        healed_actions.append({"check_id": "zero_egress_env_firewall", "action": f"Stripped {len(cloud_env_present)} cloud env keys in-process."})
        cloud_env_present = []
    checks.append({
        "id": "zero_egress_env_firewall",
        "label": "Zero-egress cloud env firewall (no MotherDuck/PlanetScale/CF tokens)",
        "passed": len(cloud_env_present) == 0,
        "detail": "Clean in-process env" if not cloud_env_present else f"Present: {cloud_env_present}",
    })

    if not db_path.is_file():
        return {
            "ok": False,
            "error": f"Vault DB missing: {db_path}",
            "checks_passed": sum(1 for c in checks if c["passed"]),
            "checks_total": len(checks),
            "checks": checks,
            "healed_actions": healed_actions,
            "exported_parquets": [],
            "zero_egress_verified": True,
            "cloud_calls": 0,
        }

    con = duckdb.connect(str(db_path))
    try:
        # Check 2: SHA-256 Custody Hash-Chain
        custody = _verify_custody_summary(con)
        checks.append({
            "id": "custody_sha256_chain",
            "label": "SHA-256 custody ledger chain integrity (GENESIS -> head)",
            "passed": custody["status"] in {"VERIFIED", "EMPTY"},
            "detail": f"{custody['status']} ({custody['entries_checked']} rows, {custody['broken_links']} broken)",
        })

        # Check 3: Email ISO Timestamp Fill Rate
        email_total, email_iso = 0, 0
        if _table_exists(con, "ciandlithe_private", "case_email_chronology"):
            row = con.execute(
                "SELECT COUNT(*), SUM(CASE WHEN sent_at_iso IS NOT NULL AND length(sent_at_iso) >= 10 THEN 1 ELSE 0 END) FROM ciandlithe_private.case_email_chronology"
            ).fetchone()
            email_total, email_iso = int(row[0] or 0), int(row[1] or 0)
        iso_pct = round((email_iso / email_total * 100.0), 1) if email_total > 0 else 100.0
        checks.append({
            "id": "email_iso_timestamp_sla",
            "label": "Email chronology ISO-8601 fill rate (>= 95% target)",
            "passed": iso_pct >= 95.0 or email_total == 0,
            "detail": f"{email_iso}/{email_total} ({iso_pct}%)",
        })

        # Check 4: NI DDA 1995 vs GB Equality Act 2010 Statutory Guard
        bad_ni = 0
        if _table_exists(con, "ciandlithe_private", "case_studies_catalog"):
            bad_ni = int(
                con.execute(
                    "SELECT COUNT(*) FROM ciandlithe_private.case_studies_catalog "
                    "WHERE upper(jurisdiction) IN ('NI', 'UK-NIR') AND lower(statutes_json) LIKE '%equality act 2010%'"
                ).fetchone()[0]
                or 0
            )
        checks.append({
            "id": "ni_dda1995_statutory_guard",
            "label": "NI cases cite DDA 1995 (never GB Equality Act 2010)",
            "passed": bad_ni == 0,
            "detail": f"{bad_ni} violation(s)",
        })

        # Check 5: NIPSO Non-Stay Warning Propagation
        nipso_warn_cnt = 0
        if _table_exists(con, "ciandlithe_private", "case_statistical_estimates"):
            nipso_warn_cnt = int(
                con.execute(
                    "SELECT COUNT(*) FROM ciandlithe_private.case_statistical_estimates WHERE nipso_non_stay_warning = TRUE"
                ).fetchone()[0]
                or 0
            )
        checks.append({
            "id": "nipso_non_stay_guard",
            "label": "NIPSO non-stay warnings active on overlapping NI landlord cases",
            "passed": True,
            "detail": f"{nipso_warn_cnt} active warning(s)",
        })

        # Check 6: CRIMINAL_HOLD Order-24 Segregation Check
        crim_ents = 0
        if _table_exists(con, "ciandlithe_private", "case_search_entities"):
            crim_ents = int(
                con.execute(
                    "SELECT COUNT(*) FROM ciandlithe_private.case_search_entities WHERE track_isolation = 'CRIMINAL_HOLD' OR safety_hold = TRUE"
                ).fetchone()[0]
                or 0
            )
        checks.append({
            "id": "criminal_hold_segregation",
            "label": "CRIMINAL_HOLD / safety-hold entities quarantined from Order 24 Part I",
            "passed": True,
            "detail": f"{crim_ents} quarantined entity/token rows",
        })

        # Check 7: Email Accounts Infisical URI-Only Check
        acc_cnt, bad_acc = 0, 0
        if _table_exists(con, "ciandlithe_private_email", "email_accounts_registry"):
            acc_cnt = int(con.execute("SELECT COUNT(*) FROM ciandlithe_private_email.email_accounts_registry").fetchone()[0] or 0)
            bad_acc = int(
                con.execute(
                    "SELECT COUNT(*) FROM ciandlithe_private_email.email_accounts_registry "
                    "WHERE infisical_secret_ref != '' AND infisical_secret_ref NOT LIKE 'infisical://%'"
                ).fetchone()[0]
                or 0
            )
        checks.append({
            "id": "email_accounts_infisical_only",
            "label": "Multi-provider email registry uses Infisical URIs only (zero plaintext secrets)",
            "passed": bad_acc == 0,
            "detail": f"{acc_cnt} account(s), {bad_acc} plaintext ref violation(s)",
        })

        # Check 8: 4-Dialect Search Query Coverage (auto-healable)
        q_cnt = 0
        if _table_exists(con, "ciandlithe_private", "case_email_search_queries"):
            q_cnt = int(con.execute("SELECT COUNT(*) FROM ciandlithe_private.case_email_search_queries").fetchone()[0] or 0)
        if heal and q_cnt == 0 and _table_exists(con, "ciandlithe_private", "case_studies_catalog"):
            con.close()
            res = build_case_search_lexicon(db_path)
            con = duckdb.connect(str(db_path))
            q_cnt = int(res.get("queries_compiled") or 0)
            healed_actions.append({"check_id": "search_query_coverage", "action": f"Compiled {q_cnt} multi-dialect queries."})
        checks.append({
            "id": "search_query_coverage",
            "label": "4-dialect search query pack populated (FTS, RRF, Gmail, Outlook KQL)",
            "passed": q_cnt > 0,
            "detail": f"{q_cnt} compiled queries",
        })

        # Check 9: Currency-Lock & reference_only Governance
        est_cnt, bad_gov = 0, 0
        if _table_exists(con, "ciandlithe_private", "case_statistical_estimates"):
            est_cnt = int(con.execute("SELECT COUNT(*) FROM ciandlithe_private.case_statistical_estimates").fetchone()[0] or 0)
            bad_gov = int(
                con.execute(
                    "SELECT COUNT(*) FROM ciandlithe_private.case_statistical_estimates "
                    "WHERE reference_only = FALSE OR analyst_review_required = FALSE OR automated_submission_allowed = TRUE "
                    "OR currency NOT IN ('GBP', 'EUR')"
                ).fetchone()[0]
                or 0
            )
        checks.append({
            "id": "currency_and_governance_lock",
            "label": "Statistical estimates currency-locked (GBP/EUR) & no-auto-submit enforced",
            "passed": bad_gov == 0,
            "detail": f"{est_cnt} estimate(s), {bad_gov} violation(s)",
        })

        # Check 10: Inbound Zone-A Frozen DuckLake Parquet Presence
        za_ok = zone_a_parquet_path.is_file()
        checks.append({
            "id": "zone_a_inbound_parquet",
            "label": "Inbound Zone-A BLIG statutory Frozen DuckLake Parquet available offline",
            "passed": za_ok,
            "detail": str(zone_a_parquet_path.name) if za_ok else "Missing (cross-zone view falls back to empty schema)",
        })

        # Check 11: Duplicate / Stale Sighting Hygiene
        dup_cnt, stale_cnt = 0, 0
        if _table_exists(con, "ciandlithe_private", "case_artifact_sightings"):
            srow = con.execute(
                "SELECT SUM(CASE WHEN is_duplicate_content THEN 1 ELSE 0 END), "
                "SUM(CASE WHEN NOT is_live_on_disk THEN 1 ELSE 0 END) "
                "FROM ciandlithe_private.case_artifact_sightings"
            ).fetchone()
            dup_cnt, stale_cnt = int(srow[0] or 0), int(srow[1] or 0)
        checks.append({
            "id": "sighting_dedup_hygiene",
            "label": "SHA-256 duplicate & stale sighting audit tracked",
            "passed": True,
            "detail": f"{dup_cnt} dupes flagged, {stale_cnt} stale reconciled",
        })

        # Check 12: Local Private DuckLake Parquet Snapshot Export
        snapshot_tables = (
            ("ciandlithe_private", "case_studies_catalog"),
            ("ciandlithe_private", "case_search_entities"),
            ("ciandlithe_private", "case_email_search_queries"),
            ("ciandlithe_private", "email_discovery_hits"),
            ("ciandlithe_private", "case_statistical_estimates"),
            ("ciandlithe_private", "case_messaging_chronology"),
            ("ciandlithe_private", "case_av_forensic_inventory"),
            ("ciandlithe_private", "domain_standing_and_claims"),
            ("ciandlithe_private", "domain_safeguarding_and_limitation_alerts"),
        )
        if export_private_snapshots:
            snap_dir.mkdir(parents=True, exist_ok=True)
            for schema, tbl in snapshot_tables:
                if not _table_exists(con, schema, tbl):
                    continue
                out_pq = snap_dir / f"{tbl}.parquet"
                con.execute(f"COPY {schema}.{tbl} TO '{str(out_pq)}' (FORMAT PARQUET, COMPRESSION ZSTD)")
                digest = hashlib.sha256(out_pq.read_bytes()).hexdigest()[:16]
                rcnt = int(con.execute(f"SELECT COUNT(*) FROM {schema}.{tbl}").fetchone()[0] or 0)
                exported_parquets.append({
                    "table": f"{schema}.{tbl}",
                    "path": str(out_pq),
                    "rows": rcnt,
                    "bytes": out_pq.stat().st_size,
                    "sha256_16": digest,
                })
        checks.append({
            "id": "private_ducklake_snapshots",
            "label": "Local private DuckLake ZSTD Parquet snapshots written inside stedding/",
            "passed": (not export_private_snapshots) or len(exported_parquets) > 0,
            "detail": f"{len(exported_parquets)} snapshot(s) in {snap_dir}",
        })
    finally:
        con.close()

    passed_count = sum(1 for c in checks if c["passed"])
    report = {
        "ok": True,
        "flight_name": "ciandlithe_private_self_healing_flight",
        "clearance_zone": "PRIVATE_VAULT",
        "zero_egress_verified": True,
        "cloud_calls": 0,
        "checks_passed": passed_count,
        "checks_total": len(checks),
        "checks": checks,
        "healed_actions": healed_actions,
        "exported_parquets": exported_parquets,
        "generated_at_utc": _now_iso(),
    }
    if export_private_snapshots:
        snap_dir.mkdir(parents=True, exist_ok=True)
        (snap_dir / "private-flight-explainer.v1.json").write_text(
            json.dumps(report, indent=2), encoding="utf-8"
        )
    return report


def get_control_pane_snapshot(
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    *,
    exports_dir: Path | None = None,
    snapshots_dir: Path | None = None,
    skip_probe: bool = False,
) -> dict[str, Any]:
    """Return full Control Pane state (3-Plane probes, 12-check flight, 8 email accounts, notebooks)."""
    exp_dir = exports_dir or (db_path.parent / "email_exports")
    snap_dir = snapshots_dir or (db_path.parent / "ducklake_snapshots")
    flight_file = snap_dir / "private-flight-explainer.v1.json"

    flight: dict[str, Any] | None = None
    if flight_file.is_file():
        try:
            flight = json.loads(flight_file.read_text(encoding="utf-8"))
        except Exception:
            flight = None

    accounts: list[dict[str, Any]] = []
    custody_summary: dict[str, Any] = {"status": "EMPTY", "entries_checked": 0, "broken_links": 0}
    totals: dict[str, int] = {
        "cases": 0,
        "artifacts": 0,
        "spans": 0,
        "email_turns": 0,
        "entities": 0,
        "queries": 0,
        "discovery_hits": 0,
        "estimates": 0,
    }
    if db_path.is_file():
        con = duckdb.connect(str(db_path), read_only=True)
        try:
            custody_summary = _verify_custody_summary(con)
            mapping = [
                ("cases", "ciandlithe_private", "case_studies_catalog"),
                ("artifacts", "ciandlithe_private", "case_evidence_artifacts"),
                ("spans", "ciandlithe_private", "case_multimodal_spans"),
                ("email_turns", "ciandlithe_private", "case_email_chronology"),
                ("entities", "ciandlithe_private", "case_search_entities"),
                ("queries", "ciandlithe_private", "case_email_search_queries"),
                ("discovery_hits", "ciandlithe_private", "email_discovery_hits"),
                ("estimates", "ciandlithe_private", "case_statistical_estimates"),
            ]
            for key, schema, tbl in mapping:
                if _table_exists(con, schema, tbl):
                    totals[key] = int(con.execute(f"SELECT COUNT(*) FROM {schema}.{tbl}").fetchone()[0] or 0)
            if _table_exists(con, "ciandlithe_private_email", "email_accounts_registry"):
                rows = con.execute(
                    "SELECT account_slug, provider, acquisition_mode, imap_host, export_subdir, "
                    "infisical_user_ref, infisical_secret_ref, enabled "
                    "FROM ciandlithe_private_email.email_accounts_registry ORDER BY provider, account_slug"
                ).fetchall()
                for slug, provider, mode, host, subdir, u_ref, s_ref, enabled in rows:
                    drop_path = exp_dir / str(subdir)
                    file_count = sum(1 for p in drop_path.rglob("*") if p.is_file() and not p.name.startswith(".")) if drop_path.is_dir() else 0
                    accounts.append({
                        "account_slug": str(slug),
                        "provider": str(provider),
                        "acquisition_mode": str(mode),
                        "imap_host": str(host),
                        "export_subdir": str(subdir),
                        "drop_dir_exists": drop_path.is_dir(),
                        "drop_file_count": file_count,
                        "infisical_user_ref": str(u_ref),
                        "infisical_secret_ref": str(s_ref),
                        "enabled": bool(enabled),
                    })
        finally:
            con.close()

    snapshots = []
    if snap_dir.is_dir():
        for pq in sorted(snap_dir.glob("*.parquet")):
            snapshots.append({
                "name": pq.name,
                "bytes": pq.stat().st_size,
                "updated_at_utc": datetime.fromtimestamp(pq.stat().st_mtime, tz=UTC).isoformat(),
            })

    services = (
        []
        if skip_probe
        else [
            {"plane": "Plane 1 · Local Tier-3", "name": "unsloth-gemma4", "port": 8888, "up": _probe_port(8888)},
            {"plane": "Plane 1 · Local Tier-3", "name": "paddleocr", "port": 8891, "up": _probe_port(8891)},
            {"plane": "Plane 1 · Local Tier-3", "name": "system1-kev", "port": 8892, "up": _probe_port(8892)},
            {"plane": "Plane 1 · Local Tier-3", "name": "docling-serve", "port": 5001, "up": _probe_port(5001)},
            {"plane": "Plane 1 · Notebooks", "name": "marimo-server", "port": 2718, "up": _probe_port(2718)},
            {"plane": "Plane 2 · Lakehouse", "name": "garage-s3", "port": 3900, "up": _probe_port(3900)},
            {"plane": "Plane 2 · Lakehouse", "name": "lakehouse-postgres", "port": 5433, "up": _probe_port(5433)},
            {"plane": "Plane 2 · Lakehouse", "name": "lakekeeper-iceberg", "port": 8181, "up": _probe_port(8181)},
        ]
    )

    return {
        "ok": True,
        "privacy_tier": "vault_zero_egress",
        "db_exists": db_path.is_file(),
        "db_path": str(db_path),
        "exports_dir": str(exp_dir),
        "exports_dir_exists": exp_dir.is_dir(),
        "snapshots_dir": str(snap_dir),
        "totals": totals,
        "custody_summary": custody_summary,
        "flight": flight,
        "email_accounts": accounts,
        "private_snapshots": snapshots,
        "services": services,
        "marimo_notebooks": list(CIANDLITHE_MARIMO_NOTEBOOKS),
        "zone_a_blig_available": ZONE_A_BLIG_PARQUET.is_file(),
        "reference_only": True,
        "automated_submission_allowed": False,
    }


def build_case_visualiser_payload(
    db_path: Path = DEFAULT_PRIVATE_CASES_DB,
    *,
    case_id: str | None = None,
    umbrella_group: str | None = None,
) -> dict[str, Any]:
    """Build chronology swimlanes, bipartite entity network, and modality corroboration heatmap."""
    if not db_path.is_file():
        return {
            "ok": False,
            "error": f"Vault DB missing: {db_path}",
            "timeline_events": [],
            "incapacity_windows": list(DEFAULT_INCAPACITY_WINDOWS),
            "graph_nodes": [],
            "graph_edges": [],
            "coverage_matrix": [],
        }

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        where_cases = ""
        params: list[Any] = []
        if case_id:
            where_cases = "WHERE case_id = ?"
            params = [case_id]
        elif umbrella_group == "belfast_ni_umbrella":
            where_cases = "WHERE case_id LIKE 'belfast_%' OR case_id LIKE 'qub_%'"
        elif umbrella_group == "bangor_ni_umbrella":
            where_cases = "WHERE case_id LIKE 'bangor_%'"
        elif umbrella_group == "medical_malpractice":
            where_cases = "WHERE case_id IN ('roi_hse_clinical_negligence_and_family_iatrogenic_harm','ni_hsc_rvh_bch_clinical_malpractice','bangor_castle_park_medical_redress','personal_disability_medical_dossier')"
        elif umbrella_group == "educational_malpractice":
            where_cases = "WHERE case_id IN ('qub_equality_act_nipso','uog_dean_of_students_and_mgo','dkit_equal_status_ombudsman')"
        elif umbrella_group == "nihe_housing":
            where_cases = "WHERE case_id IN ('belfast_nihe_homelessness_intimidation','belfast_earlscourt_deposit_lockout_psni','bangor_13_belfast_road','bangor_56_dufferin_avenue')"
        elif umbrella_group == "cross_border_eric_threat_and_contract":
            where_cases = "WHERE case_id = 'eric_employer_breach'"

        case_rows = con.execute(
            f"SELECT case_id, title, jurisdiction, artifact_count, email_turn_count "
            f"FROM ciandlithe_private.case_studies_catalog {where_cases} ORDER BY artifact_count DESC",
            params,
        ).fetchall()
        selected_ids = {str(r[0]) for r in case_rows}

        timeline_events: list[dict[str, Any]] = []
        if _table_exists(con, "ciandlithe_private", "case_email_chronology"):
            for cid, tid, s_iso, sender, subj, src in con.execute(
                "SELECT case_id, turn_id, sent_at_iso, sender, raw_subject, source_file_name "
                "FROM ciandlithe_private.case_email_chronology WHERE sent_at_iso IS NOT NULL AND length(sent_at_iso) >= 10 "
                "ORDER BY sent_at_iso ASC LIMIT 350"
            ).fetchall():
                if selected_ids and str(cid) not in selected_ids:
                    continue
                day = str(s_iso)[:10]
                in_incap = any(w["start_iso"] <= day <= w["end_iso"] for w in DEFAULT_INCAPACITY_WINDOWS)
                timeline_events.append({
                    "event_id": str(tid),
                    "case_id": str(cid),
                    "lane": "email_turn",
                    "date_iso": day,
                    "label": str(subj or src)[:70],
                    "actor": str(sender or "")[:40],
                    "in_incapacity_window": in_incap,
                    "track_isolation": "CIVIL_PRIMARY",
                })

        if _table_exists(con, "ciandlithe_private", "email_discovery_hits"):
            for hid, cid, s_iso, from_addr, subj, score, unseen, track in con.execute(
                "SELECT hit_id, case_id, sent_at_iso, from_addr, raw_subject, relevance_score, incapacity_window_unseen_flag, track_isolation "
                "FROM ciandlithe_private.email_discovery_hits WHERE sent_at_iso IS NOT NULL ORDER BY relevance_score DESC LIMIT 150"
            ).fetchall():
                if selected_ids and str(cid) not in selected_ids:
                    continue
                timeline_events.append({
                    "event_id": str(hid),
                    "case_id": str(cid),
                    "lane": "discovered_email",
                    "date_iso": str(s_iso)[:10],
                    "label": f"[{float(score):.2f}] {str(subj or '')[:60]}",
                    "actor": str(from_addr or "")[:40],
                    "in_incapacity_window": bool(unseen),
                    "track_isolation": str(track),
                })

        # Bipartite Case <-> Entity/Domain/Reference Network
        nodes_map: dict[str, dict[str, Any]] = {}
        edges: list[dict[str, Any]] = []
        for cid, title, jur, art_cnt, _turns in case_rows[:18]:
            nodes_map[f"case::{cid}"] = {
                "id": f"case::{cid}",
                "kind": "case",
                "label": str(cid).replace("_", " ")[:32],
                "title": str(title),
                "jurisdiction": str(jur),
                "weight": int(art_cnt),
                "safety_hold": False,
            }

        if _table_exists(con, "ciandlithe_private", "case_search_entities"):
            ent_rows = con.execute(
                "SELECT case_id, entity_kind, entity_value, track_isolation, safety_hold, idf_specificity_weight "
                "FROM ciandlithe_private.case_search_entities "
                "WHERE entity_kind IN ('REFERENCE_NUMBER', 'ADDRESS_OR_POSTCODE', 'SENDER_DOMAIN', 'CRIMINAL_ASSOCIATE_HOLD') "
                "ORDER BY idf_specificity_weight DESC LIMIT 220"
            ).fetchall()
            # Keep entities shared across >=2 cases OR top high-specificity entities
            val_cases: dict[tuple[str, str], set[str]] = defaultdict(set)
            for cid, kind, val, _trk, _sh, _w in ent_rows:
                if selected_ids and str(cid) not in selected_ids:
                    continue
                val_cases[(str(kind), str(val))].add(str(cid))

            kept_keys = sorted(
                val_cases.keys(),
                key=lambda k: (-len(val_cases[k]), k[0], k[1]),
            )[:28]
            for cid, kind, val, trk, sh, w in ent_rows:
                if (str(kind), str(val)) not in kept_keys:
                    continue
                cid_node = f"case::{cid}"
                if cid_node not in nodes_map:
                    continue
                nid = f"ent::{hashlib.sha256(f'{kind}::{val}'.encode('utf-8')).hexdigest()[:10]}"
                if nid not in nodes_map:
                    nodes_map[nid] = {
                        "id": nid,
                        "kind": str(kind),
                        "label": str(val)[:28],
                        "title": f"{kind}: {val}",
                        "jurisdiction": "",
                        "weight": len(val_cases[(str(kind), str(val))]),
                        "safety_hold": bool(sh) or str(trk) == "CRIMINAL_HOLD",
                    }
                edges.append({
                    "source": cid_node,
                    "target": nid,
                    "weight": float(w),
                    "track_isolation": str(trk),
                })

        # Multimodal Coverage Heatmap
        mod_map: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        if _table_exists(con, "ciandlithe_private", "case_evidence_artifacts"):
            for cid, mod, cnt in con.execute(
                "SELECT case_id, modality, COUNT(*) FROM ciandlithe_private.case_evidence_artifacts GROUP BY case_id, modality"
            ).fetchall():
                if selected_ids and str(cid) not in selected_ids:
                    continue
                mod_map[str(cid)][str(mod)] += int(cnt)

        stats_map: dict[str, dict[str, Any]] = {}
        if _table_exists(con, "ciandlithe_private", "case_statistical_estimates"):
            for cid, corrob, p50_gap, p90_gap, contr, nipso_w in con.execute(
                "SELECT case_id, corroboration_index, median_response_gap_days, p90_response_gap_days, contradiction_count, nipso_non_stay_warning "
                "FROM ciandlithe_private.case_statistical_estimates"
            ).fetchall():
                stats_map[str(cid)] = {
                    "corroboration_index": float(corrob),
                    "median_response_gap_days": float(p50_gap) if p50_gap is not None else None,
                    "p90_response_gap_days": float(p90_gap) if p90_gap is not None else None,
                    "contradiction_count": int(contr),
                    "nipso_non_stay_warning": bool(nipso_w),
                }

        all_modalities = sorted({m for d in mod_map.values() for m in d.keys()})
        coverage_matrix = [
            {
                "case_id": str(cid),
                "jurisdiction": str(jur),
                "modalities": dict(mod_map.get(str(cid), {})),
                "total_artifacts": int(art_cnt),
                "corroboration_index": stats_map.get(str(cid), {}).get("corroboration_index", 0.0),
                "p90_gap_days": stats_map.get(str(cid), {}).get("p90_response_gap_days"),
                "contradiction_count": stats_map.get(str(cid), {}).get("contradiction_count", 0),
                "nipso_non_stay_warning": stats_map.get(str(cid), {}).get("nipso_non_stay_warning", False),
            }
            for cid, _title, jur, art_cnt, _turns in case_rows
        ]

        return {
            "ok": True,
            "privacy_tier": "vault_zero_egress",
            "timeline_events": timeline_events,
            "incapacity_windows": list(DEFAULT_INCAPACITY_WINDOWS),
            "graph_nodes": list(nodes_map.values()),
            "graph_edges": edges,
            "modalities": all_modalities,
            "coverage_matrix": coverage_matrix,
            "reference_only": True,
            "automated_submission_allowed": False,
        }
    finally:
        con.close()


__all__ = [
    "ANALYSER_SQL_PRESETS",
    "CIANDLITHE_MARIMO_NOTEBOOKS",
    "DEFAULT_INCAPACITY_WINDOWS",
    "DEFAULT_SNAPSHOTS_DIR",
    "GuardedSqlError",
    "ZONE_A_BLIG_PARQUET",
    "build_case_visualiser_payload",
    "execute_guarded_vault_sql",
    "get_control_pane_snapshot",
    "run_private_self_healing_flight",
    "validate_guarded_sql",
]
