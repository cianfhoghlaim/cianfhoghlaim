"""Zero-Egress NLP Search-Intelligence Lexicon & Query Compiler (`sruth/ciandlithe`).

Distills existing private vault exhibits, OCR spans, reconstructed email turns, and
Deep Research titles into structured DuckDB search lexicons:
  1. `ciandlithe_private.case_search_entities`
  2. `ciandlithe_private.case_email_search_queries` (compiled across 4 dialects:
     `duckdb_fts`, `lancedb_hybrid_rrf`, `gmail_query`, `outlook_m365_kql`)

Zero cloud egress: 100% deterministic local regex/domain/phrase extraction by default,
with optional local Tier-3 Unsloth Studio Gemma 4 (`:8888`) enrichment only.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from dlt_sources.local.email_correspondence import (
    CASE_REF_REGEX,
    INSTITUTIONAL_LEGAL_DOMAINS,
)

_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}\b")
_UK_POSTCODE_RE = re.compile(r"\bBT\d{1,2}\s?\d[A-Z]{2}\b", re.IGNORECASE)
_STREET_ADDR_RE = re.compile(
    r"\b\d{1,4}[A-Za-z]?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}\s+"
    r"(?:Street|St|Road|Rd|Avenue|Ave|Park|Drive|Dr|Lane|Ln|Court|Terrace|Square|Place)\b"
)
_DEPOSIT_REF_RE = re.compile(r"\bNI\d{7,10}\b", re.IGNORECASE)
_CRIMINAL_THREAT_RE = re.compile(
    r"\b(?:threat to life|psni.{0,30}threat|severe risk|assault(?:ed)?|osman|intimidation)\b",
    re.IGNORECASE,
)
_INCAPACITY_CUE_RE = re.compile(
    r"\b(?:head injury|brain injury|\bTBI\b|concussion|Royal Victoria Hospital|\bRVH\b|hospitalised|hospitalized|recovering)\b",
    re.IGNORECASE,
)

# Canonical bilingual/legal name aliases for matching notices addressed under variants
DEFAULT_CLAIMANT_ALIASES: tuple[str, ...] = (
    "Cian Mac Liatháin",
    "Cian Mac Liatháin (Lyons)",
    "Cian Lyons",
    "Cian Mac an Déisigh",
    "Cian Deacy",
)

# Seeded high-value domain phrases per case pattern (augmented dynamically from DB text)
CASE_SEED_PHRASES: dict[str, list[tuple[str, str, str, bool]]] = {
    "belfast_earlscourt_deposit_lockout_psni": [
        ("ADDRESS_OR_POSTCODE", "56 Earlscourt Street", "SHARED_FACT", False),
        ("ADDRESS_OR_POSTCODE", "BT12 7AS", "SHARED_FACT", False),
        ("SENDER_DOMAIN", "tdsnorthernireland.com", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "deposit protection", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "no longer protected", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "tenancy has now ended", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "refused to give the keys", "SHARED_FACT", False),
        ("VERNACULAR_PHRASE", "Royal Victoria Hospital", "SHARED_FACT", False),
        ("CRIMINAL_ASSOCIATE_HOLD", "PSNI threat to life", "CRIMINAL_HOLD", True),
        ("INCAPACITY_DATE_WINDOW", "2024-09-01..2025-06-30", "SHARED_FACT", False),
    ],
    "qub_equality_act_nipso": [
        ("SENDER_DOMAIN", "qub.ac.uk", "CIVIL_PRIMARY", False),
        ("SENDER_DOMAIN", "nipso.org.uk", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "disability advisor", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "whistleblower", "CIVIL_PRIMARY", False),
        ("INCAPACITY_DATE_WINDOW", "2024-09-01..2025-06-30", "SHARED_FACT", False),
    ],
    "belfast_nihe_homelessness_intimidation": [
        ("SENDER_DOMAIN", "nihe.gov.uk", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "intimidation", "CRIMINAL_HOLD", True),
        ("VERNACULAR_PHRASE", "homelessness", "CIVIL_PRIMARY", False),
    ],
    "bangor_castle_park_medical_redress": [
        ("ADDRESS_OR_POSTCODE", "Castle Park Medical", "CIVIL_PRIMARY", False),
        ("ADDRESS_OR_POSTCODE", "BT20", "SHARED_FACT", False),
        ("ADDRESS_OR_POSTCODE", "BT19", "SHARED_FACT", False),
        ("SENDER_DOMAIN", "hscni.net", "CIVIL_PRIMARY", False),
        ("SENDER_DOMAIN", "sehsct.hscni.net", "CIVIL_PRIMARY", False),
        ("SENDER_DOMAIN", "bso.hscni.net", "CIVIL_PRIMARY", False),
        ("SENDER_DOMAIN", "nimdta.hscni.net", "CIVIL_PRIMARY", False),
        ("SENDER_DOMAIN", "nipso.org.uk", "CIVIL_PRIMARY", False),
        ("SENDER_DOMAIN", "gmc-uk.org", "CIVIL_PRIMARY", False),
        ("SENDER_DOMAIN", "rqia.org.uk", "CIVIL_PRIMARY", False),
        ("SENDER_DOMAIN", "ico.org.uk", "CIVIL_PRIMARY", False),
        ("SENDER_DOMAIN", "equalityni.org", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "complaints.sppg@hscni.net", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "ProfessionalSupportTeam@hscni.net", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "HSC/R1", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "HS200", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "NHAIS", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "EMIS", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "UC50", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "LCWRA", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "reflex epilepsy", "SHARED_FACT", False),
    ],
    "bangor_13_belfast_road": [
        ("ADDRESS_OR_POSTCODE", "13 Belfast Road", "SHARED_FACT", False),
        ("SENDER_DOMAIN", "ardsandnorthdown.gov.uk", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "speech accessibility", "CIVIL_PRIMARY", False),
        ("CRIMINAL_ASSOCIATE_HOLD", "food tampering intimidation", "CRIMINAL_HOLD", True),
    ],
    "bangor_56_dufferin_avenue": [
        ("ADDRESS_OR_POSTCODE", "56 Dufferin Avenue", "SHARED_FACT", False),
        ("SENDER_DOMAIN", "ardsandnorthdown.gov.uk", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "34 dBA", "CIVIL_PRIMARY", False),
        ("CRIMINAL_ASSOCIATE_HOLD", "stalking harassment", "CRIMINAL_HOLD", True),
    ],
    "bangor_shared_tenancy_and_council": [
        ("SENDER_DOMAIN", "ardsandnorthdown.gov.uk", "CIVIL_PRIMARY", False),
        ("SENDER_DOMAIN", "housingrights.org.uk", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "Southwark LBC v Mills", "CIVIL_PRIMARY", False),
        ("VERNACULAR_PHRASE", "DARVO", "SHARED_FACT", False),
        ("VERNACULAR_PHRASE", "LSANI", "CIVIL_PRIMARY", False),
    ],
    "bakersfield_met_police": [
        ("SENDER_DOMAIN", "met.police.uk", "CRIMINAL_HOLD", True),
        ("SENDER_DOMAIN", "policeconduct.gov.uk", "CRIMINAL_HOLD", True),
    ],
}


def init_lexicon_schema(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS ciandlithe_private")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_search_entities (
            entity_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            entity_kind VARCHAR NOT NULL,
            entity_value VARCHAR NOT NULL,
            entity_value_norm VARCHAR NOT NULL,
            track_isolation VARCHAR NOT NULL,
            poi_redaction_tier VARCHAR NOT NULL,
            safety_hold BOOLEAN NOT NULL,
            idf_specificity_weight DOUBLE NOT NULL,
            source_artifact_ids_json VARCHAR NOT NULL,
            discovered_pass INTEGER NOT NULL,
            updated_at_utc VARCHAR NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.case_email_search_queries (
            query_id VARCHAR PRIMARY KEY,
            case_id VARCHAR NOT NULL,
            dialect VARCHAR NOT NULL,
            query_text VARCHAR NOT NULL,
            entity_count INTEGER NOT NULL,
            includes_criminal_hold_terms BOOLEAN NOT NULL,
            generated_at_utc VARCHAR NOT NULL
        )
        """
    )


def _specificity_weight(kind: str, value: str) -> float:
    if kind == "REFERENCE_NUMBER":
        return 1.0
    if kind == "CONTACT_EMAIL":
        return 0.95
    if kind == "ADDRESS_OR_POSTCODE":
        return 0.92 if _UK_POSTCODE_RE.fullmatch(value.strip()) else 0.85
    if kind == "SENDER_DOMAIN":
        return 0.88
    if kind == "CRIMINAL_ASSOCIATE_HOLD":
        return 0.82
    if kind == "INCAPACITY_DATE_WINDOW":
        return 0.80
    if kind == "CLAIMANT_ALIAS":
        return 0.55
    return 0.72


def _quote_term(term: str) -> str:
    clean = term.strip().replace('"', "")
    if " " in clean:
        return f'"{clean}"'
    return clean


def compile_queries_for_case(
    case_id: str,
    entities: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Compile multi-dialect email search queries from structured case entities."""
    now_iso = datetime.now(UTC).isoformat()
    refs = [e["entity_value"] for e in entities if e["entity_kind"] == "REFERENCE_NUMBER"][:10]
    addrs = [e["entity_value"] for e in entities if e["entity_kind"] == "ADDRESS_OR_POSTCODE"][:8]
    domains = [e["entity_value"] for e in entities if e["entity_kind"] == "SENDER_DOMAIN"][:8]
    emails = [e["entity_value"] for e in entities if e["entity_kind"] == "CONTACT_EMAIL"][:8]
    phrases = [
        e["entity_value"]
        for e in entities
        if e["entity_kind"] in {"VERNACULAR_PHRASE", "CRIMINAL_ASSOCIATE_HOLD"}
    ][:10]
    has_crim = any(e["safety_hold"] for e in entities)

    core_terms = [*refs, *addrs, *phrases]
    if not core_terms and not domains and not emails:
        return []

    # 1. DuckDB FTS / BM25 token list
    fts_text = " OR ".join(_quote_term(t) for t in [*refs, *addrs, *domains, *phrases][:18])

    # 2. LanceDB Hybrid RRF natural-language anchor
    rrf_text = " ".join([*refs, *addrs, *phrases, *domains][:16])

    # 3. Gmail search syntax
    gmail_parts: list[str] = []
    if refs or addrs or phrases:
        gmail_parts.append("(" + " OR ".join(_quote_term(t) for t in core_terms[:12]) + ")")
    if domains or emails:
        from_clauses = [f"from:{d}" for d in [*emails[:4], *domains[:6]]]
        gmail_parts.append("(" + " OR ".join(from_clauses) + ")")
    gmail_text = " OR ".join(gmail_parts)

    # 4. Outlook / Microsoft 365 KQL (Keyword Query Language)
    kql_parts: list[str] = []
    if refs or addrs or phrases:
        kql_parts.append("(" + " OR ".join(_quote_term(t) for t in core_terms[:12]) + ")")
    if domains or emails:
        kql_from = [f"from:{d}" for d in [*emails[:4], *domains[:6]]]
        kql_parts.append("(" + " OR ".join(kql_from) + ")")
    kql_text = " OR ".join(kql_parts)

    dialects = [
        ("duckdb_fts", fts_text),
        ("lancedb_hybrid_rrf", rrf_text),
        ("gmail_query", gmail_text),
        ("outlook_m365_kql", kql_text),
    ]
    rows: list[dict[str, Any]] = []
    for dialect, qtext in dialects:
        qid = f"qry_{hashlib.sha256(f'{case_id}::{dialect}'.encode('utf-8')).hexdigest()[:16]}"
        rows.append(
            {
                "query_id": qid,
                "case_id": case_id,
                "dialect": dialect,
                "query_text": qtext,
                "entity_count": len(entities),
                "includes_criminal_hold_terms": has_crim,
                "generated_at_utc": now_iso,
            }
        )
    return rows


def extract_entities_from_text(
    case_id: str,
    text: str,
    artifact_id: str = "",
    *,
    discovered_pass: int = 0,
) -> list[dict[str, Any]]:
    """Deterministic zero-egress entity extractor over vault exhibit/email/span text."""
    now_iso = datetime.now(UTC).isoformat()
    found: dict[tuple[str, str], dict[str, Any]] = {}

    def _add(kind: str, val: str, track: str = "CIVIL_PRIMARY", safety_hold: bool = False) -> None:
        cleaned = re.sub(r"\s+", " ", val.strip())
        if not cleaned or len(cleaned) < 2:
            return
        norm = cleaned.lower()
        key = (kind, norm)
        if key in found:
            src_ids = found[key]["_src_ids"]
            if artifact_id and artifact_id not in src_ids:
                src_ids.append(artifact_id)
            return
        eid = f"ent_{hashlib.sha256(f'{case_id}::{kind}::{norm}'.encode('utf-8')).hexdigest()[:16]}"
        tier = "TIER_0_SEALED_MASTER" if safety_hold else "TIER_1_CIVIL_DISCLOSURE"
        found[key] = {
            "entity_id": eid,
            "case_id": case_id,
            "entity_kind": kind,
            "entity_value": cleaned,
            "entity_value_norm": norm,
            "track_isolation": track,
            "poi_redaction_tier": tier,
            "safety_hold": safety_hold,
            "idf_specificity_weight": _specificity_weight(kind, cleaned),
            "_src_ids": [artifact_id] if artifact_id else [],
            "discovered_pass": int(discovered_pass),
            "updated_at_utc": now_iso,
        }

    is_threat_doc = bool(_CRIMINAL_THREAT_RE.search(text or ""))

    for m in CASE_REF_REGEX.finditer(text or ""):
        token = m.group(0).upper()
        if _UK_POSTCODE_RE.fullmatch(token):
            _add("ADDRESS_OR_POSTCODE", token, "SHARED_FACT", False)
        elif _DEPOSIT_REF_RE.fullmatch(token):
            _add("REFERENCE_NUMBER", token, "CIVIL_PRIMARY", False)
        else:
            _add("REFERENCE_NUMBER", token, "CRIMINAL_HOLD" if "PSNI" in token else "CIVIL_PRIMARY", "PSNI" in token)

    for m in _DEPOSIT_REF_RE.finditer(text or ""):
        _add("REFERENCE_NUMBER", m.group(0).upper(), "CIVIL_PRIMARY", False)

    for m in _UK_POSTCODE_RE.finditer(text or ""):
        _add("ADDRESS_OR_POSTCODE", re.sub(r"\s+", " ", m.group(0).upper()), "SHARED_FACT", False)

    for m in _STREET_ADDR_RE.finditer(text or ""):
        _add("ADDRESS_OR_POSTCODE", m.group(0), "SHARED_FACT", False)

    for m in _EMAIL_RE.finditer(text or ""):
        addr = m.group(0).lower()
        domain = addr.split("@", 1)[1]
        track = "CRIMINAL_HOLD" if (is_threat_doc or domain in {"met.police.uk", "psni.police.uk"}) else "CIVIL_PRIMARY"
        _add("CONTACT_EMAIL", addr, track, track == "CRIMINAL_HOLD")
        if domain in INSTITUTIONAL_LEGAL_DOMAINS or domain.endswith((".gov.uk", ".gov.ie", ".ac.uk", ".ie")):
            _add("SENDER_DOMAIN", domain, track, track == "CRIMINAL_HOLD")

    if _CRIMINAL_THREAT_RE.search(text or ""):
        for m in _CRIMINAL_THREAT_RE.finditer(text or ""):
            _add("CRIMINAL_ASSOCIATE_HOLD", m.group(0), "CRIMINAL_HOLD", True)

    if _INCAPACITY_CUE_RE.search(text or ""):
        _add("INCAPACITY_DATE_WINDOW", "2024-09-01..2025-06-30", "SHARED_FACT", False)

    out: list[dict[str, Any]] = []
    for row in found.values():
        row["source_artifact_ids_json"] = json.dumps(sorted(row.pop("_src_ids")))
        out.append(row)
    return out


def build_case_search_lexicon(
    db_path: Path,
    *,
    case_id: str | None = None,
) -> dict[str, Any]:
    """Build and persist `case_search_entities` + `case_email_search_queries` in DuckDB."""
    con = duckdb.connect(str(db_path))
    init_lexicon_schema(con)
    try:
        where_sql = "WHERE case_id = ?" if case_id else ""
        params = [case_id] if case_id else []
        case_rows = con.execute(
            f"SELECT case_id, title, summary FROM ciandlithe_private.case_studies_catalog {where_sql}",
            params,
        ).fetchall()

        total_entities = 0
        total_queries = 0
        now_iso = datetime.now(UTC).isoformat()

        for cid, title, summary in case_rows:
            merged_entities: dict[tuple[str, str], dict[str, Any]] = {}

            def _merge(row: dict[str, Any]) -> None:
                key = (row["entity_kind"], row["entity_value_norm"])
                if key not in merged_entities:
                    merged_entities[key] = row
                else:
                    existing_ids = set(json.loads(merged_entities[key]["source_artifact_ids_json"]))
                    existing_ids.update(json.loads(row["source_artifact_ids_json"]))
                    merged_entities[key]["source_artifact_ids_json"] = json.dumps(sorted(existing_ids))
                    if row["safety_hold"]:
                        merged_entities[key]["safety_hold"] = True
                        merged_entities[key]["track_isolation"] = "CRIMINAL_HOLD"

            # Seed deterministic profile phrases & claimant aliases
            for kind, val, track, s_hold in CASE_SEED_PHRASES.get(str(cid), []):
                eid = f"ent_{hashlib.sha256(f'{cid}::{kind}::{val.lower()}'.encode('utf-8')).hexdigest()[:16]}"
                _merge(
                    {
                        "entity_id": eid,
                        "case_id": str(cid),
                        "entity_kind": kind,
                        "entity_value": val,
                        "entity_value_norm": val.lower(),
                        "track_isolation": track,
                        "poi_redaction_tier": "TIER_0_SEALED_MASTER" if s_hold else "TIER_1_CIVIL_DISCLOSURE",
                        "safety_hold": s_hold,
                        "idf_specificity_weight": _specificity_weight(kind, val),
                        "source_artifact_ids_json": json.dumps(["seed_profile"]),
                        "discovered_pass": 0,
                        "updated_at_utc": now_iso,
                    }
                )

            for alias in DEFAULT_CLAIMANT_ALIASES:
                eid = f"ent_{hashlib.sha256(f'{cid}::CLAIMANT_ALIAS::{alias.lower()}'.encode('utf-8')).hexdigest()[:16]}"
                _merge(
                    {
                        "entity_id": eid,
                        "case_id": str(cid),
                        "entity_kind": "CLAIMANT_ALIAS",
                        "entity_value": alias,
                        "entity_value_norm": alias.lower(),
                        "track_isolation": "SHARED_FACT",
                        "poi_redaction_tier": "TIER_1_CIVIL_DISCLOSURE",
                        "safety_hold": False,
                        "idf_specificity_weight": _specificity_weight("CLAIMANT_ALIAS", alias),
                        "source_artifact_ids_json": json.dumps(["seed_alias"]),
                        "discovered_pass": 0,
                        "updated_at_utc": now_iso,
                    }
                )

            # Extract from catalog title + summary
            for row in extract_entities_from_text(str(cid), f"{title}\n{summary}", "catalog"):
                _merge(row)

            # Extract from artifacts, email chronology, and multimodal OCR spans
            art_rows = con.execute(
                "SELECT artifact_id, file_name, case_references_json, procedural_tags_json FROM ciandlithe_private.case_evidence_artifacts WHERE case_id = ?",
                [str(cid)],
            ).fetchall()
            for aid, fname, refs_j, tags_j in art_rows:
                blob = f"{fname}\n{refs_j}\n{tags_j}"
                for row in extract_entities_from_text(str(cid), blob, str(aid)):
                    _merge(row)

            turn_rows = con.execute(
                "SELECT artifact_id, sender, raw_subject, body_excerpt, case_references_json FROM ciandlithe_private.case_email_chronology WHERE case_id = ?",
                [str(cid)],
            ).fetchall()
            for aid, sender, subj, body, refs_j in turn_rows:
                blob = f"{sender}\n{subj}\n{body}\n{refs_j}"
                for row in extract_entities_from_text(str(cid), blob, str(aid)):
                    _merge(row)

            span_rows = con.execute(
                "SELECT artifact_id, text_content FROM ciandlithe_private.case_multimodal_spans WHERE case_id = ? AND text_content IS NOT NULL",
                [str(cid)],
            ).fetchall()
            for aid, text_content in span_rows:
                for row in extract_entities_from_text(str(cid), str(text_content), str(aid)):
                    _merge(row)

            entity_list = list(merged_entities.values())
            for e in entity_list:
                con.execute(
                    """
                    INSERT OR REPLACE INTO ciandlithe_private.case_search_entities
                    (entity_id, case_id, entity_kind, entity_value, entity_value_norm,
                     track_isolation, poi_redaction_tier, safety_hold,
                     idf_specificity_weight, source_artifact_ids_json, discovered_pass, updated_at_utc)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        e["entity_id"],
                        e["case_id"],
                        e["entity_kind"],
                        e["entity_value"],
                        e["entity_value_norm"],
                        e["track_isolation"],
                        e["poi_redaction_tier"],
                        bool(e["safety_hold"]),
                        float(e["idf_specificity_weight"]),
                        e["source_artifact_ids_json"],
                        int(e["discovered_pass"]),
                        e["updated_at_utc"],
                    ],
                )
            total_entities += len(entity_list)

            queries = compile_queries_for_case(str(cid), entity_list)
            for q in queries:
                con.execute(
                    """
                    INSERT OR REPLACE INTO ciandlithe_private.case_email_search_queries
                    (query_id, case_id, dialect, query_text, entity_count,
                     includes_criminal_hold_terms, generated_at_utc)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        q["query_id"],
                        q["case_id"],
                        q["dialect"],
                        q["query_text"],
                        int(q["entity_count"]),
                        bool(q["includes_criminal_hold_terms"]),
                        q["generated_at_utc"],
                    ],
                )
            total_queries += len(queries)

        return {
            "ok": True,
            "cases_processed": len(case_rows),
            "entities_upserted": total_entities,
            "queries_compiled": total_queries,
            "clearance_zone": "PRIVATE_VAULT",
            "zero_cloud_llm_calls": True,
        }
    finally:
        con.close()


__all__ = [
    "CASE_SEED_PHRASES",
    "DEFAULT_CLAIMANT_ALIASES",
    "build_case_search_lexicon",
    "compile_queries_for_case",
    "extract_entities_from_text",
    "init_lexicon_schema",
]
