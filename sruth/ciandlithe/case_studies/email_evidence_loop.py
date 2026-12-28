"""Closed-Loop Iterative Email Evidence Discovery Engine (`sruth/ciandlithe`).

Matches `ciandlithe_private_email.email_messages` (and optional
`ciandlithe_private_email.ios_message_cross_timeline`) against the NLP search lexicon
(`ciandlithe_private.case_search_entities`) across up to `max_passes` iterations:

  - Pass 1: Scores every email using exact reference/postcode matches, normalized lexical
    RRF/BM25 overlap, actor/domain hits, unseen medical-incapacity window flags, and
    thread / same-day iOS SMS proximity.
  - Feedback Expansion (Pass k -> k+1): Harvests newly discovered reference IDs (e.g.
    `NI31001306`), sender emails/domains, and `thread_id`s from Pass k hits into
    `case_search_entities` to uncover earlier registration, dispute, or reply messages.
  - Staging Policy:
      * Score >= 0.80 -> `AUTO_STAGED_PENDING_HITL` (also staged into `case_email_chronology`)
      * 0.45 <= Score < 0.80 -> `NEEDS_REVIEW`
      * Score < 0.45 -> not persisted as a discovery hit

Hard Zero-Egress Invariant: 100% local DuckDB computation. Zero cloud LLM or network calls.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from .evidence_nlp_lexicon import (
    compile_queries_for_case,
    extract_entities_from_text,
    init_lexicon_schema,
)

AUTO_STAGE_THRESHOLD = 0.80
REVIEW_THRESHOLD = 0.45
DEFAULT_INCAPACITY_WINDOWS: tuple[tuple[str, str], ...] = (
    ("2024-09-01", "2025-06-30"),
)

_TOKEN_RE = re.compile(r"[a-z0-9]{2,}")


def init_discovery_schema(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS ciandlithe_private")
    init_lexicon_schema(con)
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ciandlithe_private.email_discovery_hits (
            hit_id VARCHAR PRIMARY KEY,
            pass_number INTEGER NOT NULL,
            case_id VARCHAR NOT NULL,
            message_pk VARCHAR NOT NULL,
            account_slug VARCHAR NOT NULL,
            thread_id VARCHAR NOT NULL,
            sent_at_iso VARCHAR,
            from_addr VARCHAR NOT NULL,
            raw_subject VARCHAR NOT NULL,
            relevance_score DOUBLE NOT NULL,
            exact_score DOUBLE NOT NULL,
            rrf_score DOUBLE NOT NULL,
            actor_score DOUBLE NOT NULL,
            incapacity_score DOUBLE NOT NULL,
            thread_score DOUBLE NOT NULL,
            matched_entities_json VARCHAR NOT NULL,
            incapacity_window_unseen_flag BOOLEAN NOT NULL,
            review_status VARCHAR NOT NULL,
            track_isolation VARCHAR NOT NULL,
            safety_hold BOOLEAN NOT NULL,
            analyst_review_required BOOLEAN NOT NULL,
            discovered_at_utc VARCHAR NOT NULL
        )
        """
    )


def _table_exists(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> bool:
    row = con.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
        [schema, table],
    ).fetchone()
    return bool(row and row[0] > 0)


def _to_iso_str(val: Any) -> str | None:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.astimezone(UTC).isoformat() if val.tzinfo else val.replace(tzinfo=UTC).isoformat()
    text = str(val).strip()
    return text or None


def _date_in_windows(sent_at_iso: Any, windows: list[tuple[str, str]]) -> bool:
    iso_s = _to_iso_str(sent_at_iso)
    if not iso_s or len(iso_s) < 10:
        return False
    day = iso_s[:10]
    return any(start <= day <= end for start, end in windows)


def _parse_windows(entities: list[dict[str, Any]]) -> list[tuple[str, str]]:
    windows: list[tuple[str, str]] = []
    for e in entities:
        if e["entity_kind"] == "INCAPACITY_DATE_WINDOW" and ".." in e["entity_value"]:
            start, end = e["entity_value"].split("..", 1)
            windows.append((start.strip()[:10], end.strip()[:10]))
    return windows or list(DEFAULT_INCAPACITY_WINDOWS)


def _tokenize(text: str) -> set[str]:
    return set(_TOKEN_RE.findall((text or "").lower()))


def _compute_bm25_like_rrf(
    doc_tokens: set[str],
    query_tokens: set[str],
    rrf_k: int = 60,
) -> float:
    """Normalized lexical overlap mapped through an RRF-style monotonic curve into [0, 1]."""
    if not doc_tokens or not query_tokens:
        return 0.0
    overlap = len(doc_tokens & query_tokens)
    if overlap == 0:
        return 0.0
    recall = overlap / math.sqrt(len(query_tokens))
    # Map strong multi-token recall cleanly into [0.2, 1.0]
    return min(1.0, (recall * (rrf_k + 1.0)) / (rrf_k * 0.12 + recall))


def _load_messages(con: duckdb.DuckDBPyConnection) -> list[dict[str, Any]]:
    if not _table_exists(con, "ciandlithe_private_email", "email_messages"):
        return []
    rows = con.execute(
        """
        SELECT account_slug, message_pk, thread_id, message_id, raw_subject,
               thread_subject_norm, from_addr, from_display_name, from_domain,
               to_addrs_json, cc_addrs_json, sent_at_raw, sent_at_iso,
               is_read_flag, body_text, case_references_json, procedural_tags_json,
               is_institutional, source_path, source_format
        FROM ciandlithe_private_email.email_messages
        """
    ).fetchall()
    keys = (
        "account_slug",
        "message_pk",
        "thread_id",
        "message_id",
        "raw_subject",
        "thread_subject_norm",
        "from_addr",
        "from_display_name",
        "from_domain",
        "to_addrs_json",
        "cc_addrs_json",
        "sent_at_raw",
        "sent_at_iso",
        "is_read_flag",
        "body_text",
        "case_references_json",
        "procedural_tags_json",
        "is_institutional",
        "source_path",
        "source_format",
    )
    return [
        {
            **dict(zip(keys, r, strict=True)),
            "sent_at_iso": _to_iso_str(r[12]),
        }
        for r in rows
    ]


def _load_sms_dates(con: duckdb.DuckDBPyConnection) -> set[str]:
    if not _table_exists(con, "ciandlithe_private_email", "ios_message_cross_timeline"):
        return set()
    rows = con.execute(
        "SELECT sent_at_iso FROM ciandlithe_private_email.ios_message_cross_timeline WHERE sent_at_iso IS NOT NULL"
    ).fetchall()
    out: set[str] = set()
    for r in rows:
        iso_s = _to_iso_str(r[0])
        if iso_s and len(iso_s) >= 10:
            out.add(iso_s[:10])
    return out


def _load_case_entities(con: duckdb.DuckDBPyConnection, case_id: str) -> list[dict[str, Any]]:
    rows = con.execute(
        """
        SELECT entity_id, case_id, entity_kind, entity_value, entity_value_norm,
               track_isolation, poi_redaction_tier, safety_hold,
               idf_specificity_weight, source_artifact_ids_json, discovered_pass
        FROM ciandlithe_private.case_search_entities
        WHERE case_id = ?
        """,
        [case_id],
    ).fetchall()
    keys = (
        "entity_id",
        "case_id",
        "entity_kind",
        "entity_value",
        "entity_value_norm",
        "track_isolation",
        "poi_redaction_tier",
        "safety_hold",
        "idf_specificity_weight",
        "source_artifact_ids_json",
        "discovered_pass",
    )
    return [dict(zip(keys, r, strict=True)) for r in rows]


def run_email_evidence_discovery_loop(
    db_path: Path,
    *,
    case_id: str | None = None,
    max_passes: int = 3,
    auto_stage_threshold: float = AUTO_STAGE_THRESHOLD,
    review_threshold: float = REVIEW_THRESHOLD,
    stage_into_chronology: bool = True,
) -> dict[str, Any]:
    """Run the iterative multi-pass closed-loop email evidence discovery engine."""
    con = duckdb.connect(str(db_path))
    init_discovery_schema(con)
    now_iso = datetime.now(UTC).isoformat()

    try:
        messages = _load_messages(con)
        sms_days = _load_sms_dates(con)

        if case_id:
            case_ids = [case_id]
        else:
            case_ids = [
                str(r[0])
                for r in con.execute(
                    "SELECT case_id FROM ciandlithe_private.case_studies_catalog ORDER BY case_id"
                ).fetchall()
            ]

        total_hits = 0
        total_auto_staged = 0
        total_needs_review = 0
        total_unseen_incapacity = 0
        pass_telemetry: list[dict[str, Any]] = []

        for cid in case_ids:
            entities = _load_case_entities(con, cid)
            if not entities:
                continue

            windows = _parse_windows(entities)
            seen_hits: dict[str, dict[str, Any]] = {}
            matched_threads: set[str] = set()
            known_entity_keys = {(e["entity_kind"], e["entity_value_norm"]) for e in entities}

            for pass_no in range(1, max(1, max_passes) + 1):
                new_hits_in_pass = 0
                new_entities_in_pass = 0

                query_tokens: set[str] = set()
                for e in entities:
                    if e["entity_kind"] != "INCAPACITY_DATE_WINDOW":
                        query_tokens.update(_tokenize(e["entity_value"]))

                for msg in messages:
                    blob = " ".join(
                        [
                            str(msg["raw_subject"] or ""),
                            str(msg["from_addr"] or ""),
                            str(msg["from_display_name"] or ""),
                            str(msg["body_text"] or ""),
                            str(msg["case_references_json"] or ""),
                        ]
                    )
                    blob_low = blob.lower()
                    doc_tokens = _tokenize(blob)

                    matched_exact: list[str] = []
                    matched_actor: list[str] = []
                    matched_other: list[str] = []
                    hit_safety_hold = False
                    hit_criminal = False

                    for e in entities:
                        val_low = e["entity_value_norm"]
                        kind = e["entity_kind"]
                        if kind == "INCAPACITY_DATE_WINDOW":
                            continue
                        if not val_low:
                            continue
                        if val_low in blob_low:
                            if kind in {"REFERENCE_NUMBER", "ADDRESS_OR_POSTCODE"}:
                                matched_exact.append(e["entity_value"])
                            elif kind in {"CONTACT_EMAIL", "SENDER_DOMAIN", "CRIMINAL_ASSOCIATE_HOLD", "SUSPECT_OR_COUNTERPARTY"}:
                                matched_actor.append(e["entity_value"])
                            else:
                                matched_other.append(e["entity_value"])
                            if e["safety_hold"]:
                                hit_safety_hold = True
                            if e["track_isolation"] == "CRIMINAL_HOLD":
                                hit_criminal = True

                    # Weighted components matching the plan formula:
                    # S(m,c) = min(1.0, 0.35*I_exact + 0.25*R_rrf + 0.20*A_actor + 0.10*W_incap + 0.10*T_thread)
                    exact_score = min(1.0, 0.65 * len(set(matched_exact))) if matched_exact else 0.0
                    if exact_score >= 0.65 and len(set(matched_exact)) >= 1:
                        # High-specificity exact ref/postcode match receives strong credit
                        exact_score = min(1.0, 0.90 + 0.10 * max(0, len(set(matched_exact)) - 1))

                    rrf_score = _compute_bm25_like_rrf(doc_tokens, query_tokens)
                    actor_score = min(1.0, 0.70 + 0.30 * max(0, len(set(matched_actor)) - 1)) if matched_actor else 0.0

                    in_window = _date_in_windows(msg["sent_at_iso"], windows)
                    is_unseen = in_window and (msg["is_read_flag"] is False or msg["is_read_flag"] is None)
                    incapacity_score = 1.0 if is_unseen else (0.5 if in_window else 0.0)

                    same_day_sms = bool(msg["sent_at_iso"] and msg["sent_at_iso"][:10] in sms_days)
                    in_matched_thread = msg["thread_id"] in matched_threads
                    thread_score = 1.0 if in_matched_thread else (0.6 if same_day_sms else 0.0)

                    relevance = min(
                        1.0,
                        round(
                            0.35 * exact_score
                            + 0.25 * rrf_score
                            + 0.20 * actor_score
                            + 0.10 * incapacity_score
                            + 0.10 * thread_score,
                            4,
                        ),
                    )
                    # Exact deposit/case reference match (e.g. NI31001306) guarantees staging floor
                    has_exact_ref = any(
                        re.fullmatch(r"NI\d{7,10}|OMB-\d{4,}-[A-Z0-9]+|INT:\d{4}:\d+", m, re.IGNORECASE)
                        for m in matched_exact
                    )
                    if has_exact_ref and relevance < auto_stage_threshold:
                        relevance = max(relevance, 0.85)
                    # Same-thread ancestor/descendant discovered in Pass k+1 boosts into review/stage
                    if in_matched_thread and (matched_exact or matched_actor) and relevance < auto_stage_threshold:
                        relevance = max(relevance, 0.82)

                    if relevance < review_threshold:
                        continue

                    matched_all = sorted(set([*matched_exact, *matched_actor, *matched_other]))
                    if not matched_all and not in_matched_thread:
                        continue

                    review_status = (
                        "AUTO_STAGED_PENDING_HITL"
                        if relevance >= auto_stage_threshold
                        else "NEEDS_REVIEW"
                    )
                    track = "CRIMINAL_HOLD" if hit_criminal else ("SHARED_FACT" if in_window and matched_exact else "CIVIL_PRIMARY")
                    mpk = str(msg["message_pk"])

                    if mpk in seen_hits and seen_hits[mpk]["relevance_score"] >= relevance:
                        continue

                    is_new_hit = mpk not in seen_hits
                    hit_id = f"hit_{hashlib.sha256(f'{cid}::{mpk}'.encode('utf-8')).hexdigest()[:16]}"
                    hit_record = {
                        "hit_id": hit_id,
                        "pass_number": pass_no,
                        "case_id": cid,
                        "message_pk": mpk,
                        "account_slug": str(msg["account_slug"]),
                        "thread_id": str(msg["thread_id"]),
                        "sent_at_iso": msg["sent_at_iso"],
                        "from_addr": str(msg["from_addr"] or ""),
                        "raw_subject": str(msg["raw_subject"] or ""),
                        "relevance_score": relevance,
                        "exact_score": round(exact_score, 4),
                        "rrf_score": round(rrf_score, 4),
                        "actor_score": round(actor_score, 4),
                        "incapacity_score": round(incapacity_score, 4),
                        "thread_score": round(thread_score, 4),
                        "matched_entities_json": json.dumps(matched_all),
                        "incapacity_window_unseen_flag": bool(is_unseen),
                        "review_status": review_status,
                        "track_isolation": track,
                        "safety_hold": bool(hit_safety_hold),
                        "analyst_review_required": True,
                        "discovered_at_utc": now_iso,
                    }
                    seen_hits[mpk] = hit_record
                    matched_threads.add(str(msg["thread_id"]))

                    if is_new_hit:
                        new_hits_in_pass += 1
                        # Feedback expansion: harvest new reference numbers & sender domains from hit
                        harvested = extract_entities_from_text(
                            cid,
                            f"{msg['from_addr']}\n{msg['raw_subject']}\n{msg['body_text']}",
                            mpk,
                            discovered_pass=pass_no,
                        )
                        for he in harvested:
                            hkey = (he["entity_kind"], he["entity_value_norm"])
                            if hkey in known_entity_keys:
                                continue
                            if he["entity_kind"] not in {"REFERENCE_NUMBER", "SENDER_DOMAIN", "CONTACT_EMAIL", "ADDRESS_OR_POSTCODE"}:
                                continue
                            known_entity_keys.add(hkey)
                            entities.append(he)
                            con.execute(
                                """
                                INSERT OR REPLACE INTO ciandlithe_private.case_search_entities
                                (entity_id, case_id, entity_kind, entity_value, entity_value_norm,
                                 track_isolation, poi_redaction_tier, safety_hold,
                                 idf_specificity_weight, source_artifact_ids_json, discovered_pass, updated_at_utc)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                """,
                                [
                                    he["entity_id"],
                                    he["case_id"],
                                    he["entity_kind"],
                                    he["entity_value"],
                                    he["entity_value_norm"],
                                    he["track_isolation"],
                                    he["poi_redaction_tier"],
                                    bool(he["safety_hold"]),
                                    float(he["idf_specificity_weight"]),
                                    he["source_artifact_ids_json"],
                                    int(pass_no),
                                    now_iso,
                                ],
                            )
                            new_entities_in_pass += 1

                pass_telemetry.append(
                    {
                        "case_id": cid,
                        "pass_number": pass_no,
                        "new_hits": new_hits_in_pass,
                        "new_entities_harvested": new_entities_in_pass,
                    }
                )
                if new_hits_in_pass == 0 and new_entities_in_pass == 0:
                    break

            # Refresh compiled queries with any newly harvested references/domains
            if entities:
                for q in compile_queries_for_case(cid, entities):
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

            # Persist hits & auto-stage high-confidence hits into case_email_chronology
            msg_by_pk = {str(m["message_pk"]): m for m in messages}
            has_chronology = _table_exists(con, "ciandlithe_private", "case_email_chronology")
            for hit in seen_hits.values():
                con.execute(
                    """
                    INSERT OR REPLACE INTO ciandlithe_private.email_discovery_hits
                    (hit_id, pass_number, case_id, message_pk, account_slug, thread_id,
                     sent_at_iso, from_addr, raw_subject, relevance_score,
                     exact_score, rrf_score, actor_score, incapacity_score, thread_score,
                     matched_entities_json, incapacity_window_unseen_flag, review_status,
                     track_isolation, safety_hold, analyst_review_required, discovered_at_utc)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        hit["hit_id"],
                        int(hit["pass_number"]),
                        hit["case_id"],
                        hit["message_pk"],
                        hit["account_slug"],
                        hit["thread_id"],
                        hit["sent_at_iso"],
                        hit["from_addr"],
                        hit["raw_subject"],
                        float(hit["relevance_score"]),
                        float(hit["exact_score"]),
                        float(hit["rrf_score"]),
                        float(hit["actor_score"]),
                        float(hit["incapacity_score"]),
                        float(hit["thread_score"]),
                        hit["matched_entities_json"],
                        bool(hit["incapacity_window_unseen_flag"]),
                        hit["review_status"],
                        hit["track_isolation"],
                        bool(hit["safety_hold"]),
                        True,
                        hit["discovered_at_utc"],
                    ],
                )
                total_hits += 1
                if hit["incapacity_window_unseen_flag"]:
                    total_unseen_incapacity += 1
                if hit["review_status"] == "AUTO_STAGED_PENDING_HITL":
                    total_auto_staged += 1
                    if stage_into_chronology and has_chronology:
                        m = msg_by_pk[hit["message_pk"]]
                        con.execute(
                            """
                            INSERT OR REPLACE INTO ciandlithe_private.case_email_chronology
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            [
                                f"{cid}::disc_{hit['message_pk']}",
                                cid,
                                f"email_{hit['message_pk']}",
                                f"email_discovery/{hit['account_slug']}",
                                str(m["source_path"] or ""),
                                Path(str(m["source_path"] or "email.eml")).name,
                                str(m["source_format"] or "eml"),
                                0,
                                str(m["thread_subject_norm"] or ""),
                                str(m["raw_subject"] or ""),
                                str(m["from_addr"] or ""),
                                str(m["from_domain"] or ""),
                                str(m["to_addrs_json"] or "[]"),
                                str(m["sent_at_raw"] or ""),
                                m["sent_at_iso"],
                                str(m["body_text"] or "")[:2000],
                                len(str(m["body_text"] or "")),
                                str(m["case_references_json"] or "[]"),
                                str(m["procedural_tags_json"] or "[]"),
                                bool(m["is_institutional"]),
                            ],
                        )
                else:
                    total_needs_review += 1

        # Count hits grouped by case_id for summary
        by_case = defaultdict(int)
        for row in con.execute(
            "SELECT case_id, COUNT(*) FROM ciandlithe_private.email_discovery_hits GROUP BY case_id"
        ).fetchall():
            by_case[str(row[0])] = int(row[1])

        return {
            "ok": True,
            "messages_scanned": len(messages),
            "cases_evaluated": len(case_ids),
            "total_hits": total_hits,
            "auto_staged_count": total_auto_staged,
            "needs_review_count": total_needs_review,
            "incapacity_window_unseen_hits": total_unseen_incapacity,
            "hits_by_case": dict(by_case),
            "pass_telemetry": pass_telemetry,
            "clearance_zone": "PRIVATE_VAULT",
            "zero_cloud_llm_calls": True,
            "analyst_review_required": True,
        }
    finally:
        con.close()


__all__ = [
    "AUTO_STAGE_THRESHOLD",
    "DEFAULT_INCAPACITY_WINDOWS",
    "REVIEW_THRESHOLD",
    "init_discovery_schema",
    "run_email_evidence_discovery_loop",
]
