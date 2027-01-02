"""Strictly read-only, allowlisted DuckDB tools for the IE / NI / ENG Political Analyst.

Security & Neutrality Guarantees:
- Opens DuckDB connections with `read_only=True`.
- Strictly allowlists table names (never accepts arbitrary SQL or write verbs).
- Uses parameterized `?` placeholders for all user-supplied filters.
- Enforces equal per-jurisdiction budgets in `compare_cross_jurisdiction_topic()`
  so no single jurisdiction dominates retrieval.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import duckdb

from observability.run_lineage import resolve_stedding_root

POLITICS_DB_PATH = resolve_stedding_root() / "lakehouse" / "british_isles_politics.duckdb"
RESEARCH_DB_PATH = resolve_stedding_root() / "lakehouse" / "cianfhoghlaim_research.duckdb"

ALLOWED_JURISDICTIONS: frozenset[str] = frozenset({"IE", "NI", "ENG", "SC", "WL", "BI_SHARED"})

ALLOWED_POLITICS_TABLES: frozenset[str] = frozenset(
    {
        "political_parties_master",
        "political_people_roles",
        "official_jurisdiction_portals",
        "political_social_media_timeline",
        "electoral_atlas_units",
        "statistical_unit_crosswalk",
        "political_document_provenance",
        "political_advisors",
        "political_funders_and_interests",
        "political_events_and_elections",
    }
)

_FORBIDDEN_INPUT_RE = re.compile(
    r"(;|--|/\*|\*/|\b(DROP|DELETE|INSERT|UPDATE|ALTER|CREATE|ATTACH|DETACH|COPY|PRAGMA|EXEC|EXECUTE)\b)",
    re.IGNORECASE,
)


def _validate_safe_term(value: str | None, field_name: str) -> str | None:
    if value is None:
        return None
    cleaned = str(value).strip()
    if not cleaned:
        return None
    if _FORBIDDEN_INPUT_RE.search(cleaned):
        raise ValueError(f"Unsafe SQL-like token rejected in {field_name}: '{cleaned}'")
    return cleaned


def _normalize_jurisdiction(jurisdiction: str | None) -> str | None:
    if jurisdiction is None or not str(jurisdiction).strip():
        return None
    norm = str(jurisdiction).strip().upper()
    aliases = {
        "ROI": "IE",
        "IRELAND": "IE",
        "UK-NIR": "NI",
        "NIR": "NI",
        "NORTHERN_IRELAND": "NI",
        "UK": "ENG",
        "GB": "ENG",
        "UK-ENG": "ENG",
        "ENGLAND": "ENG",
        "SCOTLAND": "SC",
        "WALES": "WL",
        "ALL": None,
    }
    if norm in aliases:
        return aliases[norm]
    if norm not in ALLOWED_JURISDICTIONS:
        raise ValueError(
            f"Unsupported jurisdiction '{jurisdiction}'. Allowed: {sorted(ALLOWED_JURISDICTIONS)}"
        )
    return norm


def _table_exists(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> bool:
    row = con.execute(
        """
        SELECT COUNT(*) FROM information_schema.tables
        WHERE table_schema = ? AND table_name = ?
        """,
        [schema, table],
    ).fetchone()
    return bool(row and row[0] > 0)


def _get_columns(con: duckdb.DuckDBPyConnection, schema: str, table: str) -> list[str]:
    return [r[0] for r in con.execute(f"DESCRIBE {schema}.{table}").fetchall()]


def _clamp_limit(limit: int, *, maximum: int = 100) -> int:
    try:
        val = int(limit)
    except (TypeError, ValueError):
        return 10
    return max(1, min(maximum, val))


def query_politics_duckdb(
    table: str,
    jurisdiction: str | None = None,
    search_term: str | None = None,
    limit: int = 25,
    *,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Read-only, allowlisted query against `cianchosaint_politics.<table>`."""
    raw_table = str(table).strip()
    if _FORBIDDEN_INPUT_RE.search(raw_table) or raw_table not in ALLOWED_POLITICS_TABLES:
        raise ValueError(
            f"Table '{raw_table}' is not allowed. Permitted tables: {sorted(ALLOWED_POLITICS_TABLES)}"
        )

    jur = _normalize_jurisdiction(jurisdiction)
    term = _validate_safe_term(search_term, "search_term")
    lim = _clamp_limit(limit, maximum=100)
    target_db = Path(db_path) if db_path is not None else POLITICS_DB_PATH

    if not target_db.exists():
        return {
            "ok": False,
            "error": f"Politics DuckDB not found: {target_db}",
            "table": raw_table,
            "rows": [],
            "row_count": 0,
        }

    con = duckdb.connect(str(target_db), read_only=True)
    try:
        if not _table_exists(con, "cianchosaint_politics", raw_table):
            return {
                "ok": True,
                "table": raw_table,
                "available": False,
                "note": f"Table cianchosaint_politics.{raw_table} not yet hydrated.",
                "rows": [],
                "row_count": 0,
            }

        cols = _get_columns(con, "cianchosaint_politics", raw_table)
        # Drop internal dlt metadata columns from LLM context
        select_cols = [c for c in cols if not c.startswith("_dlt_")]
        where_clauses: list[str] = []
        params: list[Any] = []

        if jur is not None:
            if "jurisdiction" in cols:
                where_clauses.append("UPPER(COALESCE(jurisdiction, '')) LIKE ?")
                params.append(f"%{jur}%")
            elif "subnation" in cols:
                where_clauses.append("UPPER(COALESCE(subnation, '')) LIKE ?")
                params.append(f"%{jur}%")

        if term is not None:
            text_cols = [
                c
                for c in select_cols
                if any(
                    tok in c.lower()
                    for tok in ("name", "title", "role", "party", "note", "caption", "doc_id", "path", "topic", "entity", "constituency")
                )
            ] or select_cols[:4]
            like_exprs = [f"LOWER(CAST(COALESCE({c}, '') AS VARCHAR)) LIKE ?" for c in text_cols]
            where_clauses.append("(" + " OR ".join(like_exprs) + ")")
            params.extend([f"%{term.lower()}%"] * len(text_cols))

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        sql = f"SELECT {', '.join(select_cols)} FROM cianchosaint_politics.{raw_table} {where_sql} LIMIT ?"
        params.append(lim)

        rows_raw = con.execute(sql, params).fetchall()
        rows = [dict(zip(select_cols, r, strict=False)) for r in rows_raw]
        return {
            "ok": True,
            "table": raw_table,
            "available": True,
            "jurisdiction_filter": jur,
            "search_term": term,
            "row_count": len(rows),
            "rows": rows,
            "clearance_scope": "PUBLIC",
            "analyst_review_required": True,
        }
    finally:
        con.close()


def search_political_documents(
    query: str,
    jurisdiction: str | None = None,
    limit: int = 10,
    *,
    politics_db_path: Path | None = None,
    research_db_path: Path | None = None,
) -> dict[str, Any]:
    """Search political source documents with full provenance metadata.

    Queries `cianchosaint_politics.political_document_provenance` first (if hydrated)
    and supplements with `deep_research.deep_research_documents` from the lakehouse.
    """
    term = _validate_safe_term(query, "query") or ""
    jur = _normalize_jurisdiction(jurisdiction)
    lim = _clamp_limit(limit, maximum=50)
    results: list[dict[str, Any]] = []

    p_db = Path(politics_db_path) if politics_db_path is not None else POLITICS_DB_PATH
    if p_db.exists():
        con = duckdb.connect(str(p_db), read_only=True)
        try:
            if _table_exists(con, "cianchosaint_politics", "political_document_provenance"):
                cols = [
                    c
                    for c in _get_columns(con, "cianchosaint_politics", "political_document_provenance")
                    if not c.startswith("_dlt_")
                ]
                where: list[str] = []
                params: list[Any] = []
                if jur is not None and "jurisdiction" in cols:
                    where.append("UPPER(COALESCE(jurisdiction, '')) LIKE ?")
                    params.append(f"%{jur}%")
                if term:
                    like_cols = [c for c in cols if c in {"doc_id", "title", "relative_path", "entities_json"}]
                    if like_cols:
                        where.append(
                            "(" + " OR ".join(f"LOWER(CAST(COALESCE({c}, '') AS VARCHAR)) LIKE ?" for c in like_cols) + ")"
                        )
                        params.extend([f"%{term.lower()}%"] * len(like_cols))
                where_sql = f"WHERE {' AND '.join(where)}" if where else ""
                sql = f"SELECT {', '.join(cols)} FROM cianchosaint_politics.political_document_provenance {where_sql} LIMIT ?"
                params.append(lim)
                for r in con.execute(sql, params).fetchall():
                    row = dict(zip(cols, r, strict=False))
                    row.setdefault("source_table", "cianchosaint_politics.political_document_provenance")
                    results.append(row)
        finally:
            con.close()

    r_db = Path(research_db_path) if research_db_path is not None else RESEARCH_DB_PATH
    if len(results) < lim and r_db.exists():
        remaining = lim - len(results)
        con = duckdb.connect(str(r_db), read_only=True)
        try:
            if _table_exists(con, "deep_research", "deep_research_documents"):
                where = []
                params = []
                if term:
                    where.append(
                        "(LOWER(COALESCE(file_name, '')) LIKE ? OR LOWER(COALESCE(title, '')) LIKE ?)"
                    )
                    params.extend([f"%{term.lower()}%", f"%{term.lower()}%"])
                where_sql = f"WHERE {' AND '.join(where)}" if where else ""
                rows = con.execute(
                    f"""
                    SELECT file_hash, file_name, gdrive_doc_id, title,
                           gdrive_url, gdrive_modified_time, origin_surface, primary_quadrant
                    FROM deep_research.deep_research_documents
                    {where_sql}
                    LIMIT ?
                    """,
                    [*params, remaining],
                ).fetchall()
                for row in rows:
                    mod = str(row[5] or "")
                    year = int(mod[:4]) if len(mod) >= 4 and mod[:4].isdigit() else None
                    results.append(
                        {
                            "doc_id": row[2] or row[0],
                            "title": row[3] or row[1],
                            "relative_path": row[1],
                            "jurisdiction": jur or "BI_SHARED",
                            "year": year,
                            "origin_surface": row[6] or "deep_research_lakehouse",
                            "source_url_or_path": row[4] or row[1],
                            "source_table": "deep_research.deep_research_documents",
                        }
                    )
        finally:
            con.close()

    return {
        "ok": True,
        "query": term,
        "jurisdiction_filter": jur,
        "result_count": len(results),
        "documents": results[:lim],
        "clearance_scope": "PUBLIC",
        "analyst_review_required": True,
    }


def get_source_provenance(
    doc_id_or_title: str,
    *,
    politics_db_path: Path | None = None,
    research_db_path: Path | None = None,
) -> dict[str, Any]:
    """Retrieve exact provenance metadata (`doc_id`, `title`, `year`, `jurisdiction`, `url/path`)."""
    needle = _validate_safe_term(doc_id_or_title, "doc_id_or_title")
    if not needle:
        return {"ok": False, "error": "doc_id_or_title must be non-empty", "found": False}

    res = search_political_documents(
        needle,
        limit=5,
        politics_db_path=politics_db_path,
        research_db_path=research_db_path,
    )
    docs = res.get("documents", [])
    if not docs:
        return {
            "ok": True,
            "found": False,
            "query": needle,
            "provenance": None,
            "analyst_review_required": True,
        }

    top = docs[0]
    return {
        "ok": True,
        "found": True,
        "query": needle,
        "provenance": {
            "doc_id": top.get("doc_id"),
            "title": top.get("title"),
            "year": top.get("year"),
            "jurisdiction": top.get("jurisdiction"),
            "origin_surface": top.get("origin_surface"),
            "source_url_or_path": top.get("source_url_or_path") or top.get("relative_path"),
            "sha256": top.get("sha256"),
            "source_table": top.get("source_table"),
        },
        "matches_count": len(docs),
        "analyst_review_required": True,
    }


def compare_cross_jurisdiction_topic(
    topic: str,
    limit_per_jurisdiction: int = 5,
    *,
    politics_db_path: Path | None = None,
    research_db_path: Path | None = None,
) -> dict[str, Any]:
    """Balanced, equal-budget cross-jurisdiction lookup across `IE`, `NI`, and `ENG`."""
    clean_topic = _validate_safe_term(topic, "topic") or ""
    lim = _clamp_limit(limit_per_jurisdiction, maximum=20)
    by_jurisdiction: dict[str, dict[str, Any]] = {}

    for jur in ("IE", "NI", "ENG"):
        docs = search_political_documents(
            clean_topic,
            jurisdiction=jur,
            limit=lim,
            politics_db_path=politics_db_path,
            research_db_path=research_db_path,
        )
        parties = query_politics_duckdb(
            "political_parties_master",
            jurisdiction=jur,
            search_term=clean_topic,
            limit=lim,
            db_path=politics_db_path,
        )
        by_jurisdiction[jur] = {
            "documents": docs.get("documents", []),
            "parties": parties.get("rows", []),
            "document_count": len(docs.get("documents", [])),
            "party_count": len(parties.get("rows", [])),
        }

    return {
        "ok": True,
        "topic": clean_topic,
        "limit_per_jurisdiction": lim,
        "jurisdictions_compared": ["IE", "NI", "ENG"],
        "results": by_jurisdiction,
        "neutrality_policy": (
            "Descriptive, source-attributed comparison only. "
            "No partisan rankings, endorsements, or evaluative scores permitted."
        ),
        "clearance_scope": "PUBLIC",
        "analyst_review_required": True,
    }


def query_uk_ireland_eu_voting_weights(era_id: str | None = None) -> dict[str, Any]:
    """Read-only lookup of 1973-2020 UK & Ireland EEC/EU Council QMV & blocking-minority shares."""
    from dlt_sources.british_isles.critical_events_1972_2027_and_elections_source import (
        compute_uk_ireland_council_voting_trajectory,
    )

    clean_era = _validate_safe_term(era_id, "era_id")
    rows = compute_uk_ireland_council_voting_trajectory()
    if clean_era is not None:
        rows = [r for r in rows if clean_era.lower() in str(r["era_id"]).lower()]
    return {
        "ok": True,
        "era_filter": clean_era,
        "row_count": len(rows),
        "rows": rows,
        "clearance_scope": "PUBLIC",
        "analyst_review_required": True,
    }


def query_critical_events_1972_2027_all_perspectives(
    jurisdiction: str | None = None,
    category: str | None = None,
    search_term: str | None = None,
) -> dict[str, Any]:
    """Read-only multi-perspective lookup across 1972-2027 British Isles events, statements & surveys."""
    from dlt_sources.british_isles.critical_events_1972_2027_and_elections_source import (
        CRITICAL_EVENT_MULTIPERSPECTIVE_STATEMENTS,
        CRITICAL_EVENT_PUBLIC_OPINION_AND_REFERENDUMS,
        CRITICAL_EVENTS_1972_2027,
    )

    jur = _normalize_jurisdiction(jurisdiction)
    jur_match = "EN" if jur == "ENG" else jur
    cat = _validate_safe_term(category, "category")
    term = _validate_safe_term(search_term, "search_term")

    events: list[dict[str, Any]] = []
    for evt in CRITICAL_EVENTS_1972_2027:
        if jur_match is not None and jur_match not in evt["jurisdictions"] and "BI_SHARED" not in evt["jurisdictions"]:
            continue
        if cat is not None and cat.upper() not in str(evt["category"]).upper():
            continue
        if term is not None:
            hay = f"{evt['event_id']} {evt['title']} {evt['summary']}".lower()
            if term.lower() not in hay:
                continue
        ev_id = evt["event_id"]
        stmts = [dict(s) for s in CRITICAL_EVENT_MULTIPERSPECTIVE_STATEMENTS if s["event_id"] == ev_id]
        polls = [dict(p) for p in CRITICAL_EVENT_PUBLIC_OPINION_AND_REFERENDUMS if p["event_id"] == ev_id]
        events.append(
            {
                **evt,
                "multiperspective_statements": stmts,
                "public_opinion_and_referendums": polls,
            }
        )

    return {
        "ok": True,
        "jurisdiction_filter": jur,
        "category_filter": cat,
        "search_term": term,
        "event_count": len(events),
        "events": events,
        "partisan_ranking_or_scoring_applied": False,
        "clearance_scope": "PUBLIC",
        "analyst_review_required": True,
    }


def query_four_election_readiness_matrix(election_horizon_id: str | None = None) -> dict[str, Any]:
    """Read-only all-perspective readiness lookup for Liverpool, NI, England/UK & ROI elections."""
    from dlt_sources.british_isles.critical_events_1972_2027_and_elections_source import (
        UPCOMING_ELECTIONS_ALL_PERSPECTIVES_READINESS,
    )

    clean_id = _validate_safe_term(election_horizon_id, "election_horizon_id")
    rows = [dict(r) for r in UPCOMING_ELECTIONS_ALL_PERSPECTIVES_READINESS]
    if clean_id is not None:
        rows = [r for r in rows if clean_id.lower() in str(r["election_horizon_id"]).lower()]

    return {
        "ok": True,
        "election_horizon_filter": clean_id,
        "horizon_count": len(rows),
        "horizons": rows,
        "partisan_ranking_or_scoring_applied": False,
        "clearance_scope": "PUBLIC",
        "analyst_review_required": True,
    }


__all__ = [
    "ALLOWED_JURISDICTIONS",
    "ALLOWED_POLITICS_TABLES",
    "POLITICS_DB_PATH",
    "RESEARCH_DB_PATH",
    "compare_cross_jurisdiction_topic",
    "get_source_provenance",
    "query_critical_events_1972_2027_all_perspectives",
    "query_four_election_readiness_matrix",
    "query_politics_duckdb",
    "query_uk_ireland_eu_voting_weights",
    "search_political_documents",
]
