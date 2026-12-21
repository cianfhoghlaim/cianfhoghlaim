"""DuckLake reader for the Cianfhoghlaim Leaving Certificate & Multi-Domain API.

Reads Parquet files from Garage S3 (`s3://ducklake/cianfhoghlaim/`) when live,
and seamlessly falls back to `cianfhoghlaim.dlt_common.lakehouse_connection`
(`lake.cianfhoghlaim.{ie_documents,extracted_documents}`, `lake.education.subjects`)
in local/offline environments.
"""
from __future__ import annotations

import logging
import os
import threading
from functools import lru_cache
from typing import Any

from cianfhoghlaim.dlt_common import lakehouse_connection

logger = logging.getLogger(__name__)

_GARAGE_HOST = os.environ.get("GARAGE_HOST", "lakehouse-garage")
_GARAGE_PORT = os.environ.get("GARAGE_PORT", "3900")
_GARAGE_ACCESS_KEY = os.environ.get(
    "AWS_ACCESS_KEY_ID",
    os.environ.get("GARAGE_ACCESS_KEY_ID", ""),
)
_GARAGE_SECRET_KEY = os.environ.get(
    "AWS_SECRET_ACCESS_KEY",
    os.environ.get("GARAGE_SECRET_ACCESS_KEY", ""),
)
_DUCKLAKE_DATA_PATH = os.environ.get(
    "DUCKLAKE_DATA_PATH",
    "s3://ducklake/cianfhoghlaim",
)

_LEAVING_CERT_SUBJECTS: tuple[str, ...] = (
    "mathematics",
    "applied_mathematics",
    "chemistry",
    "physics",
    "biology",
    "geography",
    "gaeilge",
    "irish",
    "english",
    "french",
    "history",
    "business",
    "accounting",
    "art",
    "music",
    "computer_science",
    "construction_studies",
)

_LOCK = threading.Lock()


@lru_cache(maxsize=1)
def _get_conn() -> Any:
    """Return a cached in-memory DuckDB connection with S3 + httpfs preloaded."""
    import duckdb

    conn = duckdb.connect(":memory:")
    try:
        conn.execute("INSTALL httpfs; LOAD httpfs;")
    except Exception as exc:
        logger.debug("duckdb_httpfs_install_skipped: %s", exc)

    if _GARAGE_ACCESS_KEY:
        conn.execute(f"SET s3_access_key_id='{_GARAGE_ACCESS_KEY}';")
    if _GARAGE_SECRET_KEY:
        conn.execute(f"SET s3_secret_access_key='{_GARAGE_SECRET_KEY}';")
    conn.execute(f"SET s3_endpoint='{_GARAGE_HOST}:{_GARAGE_PORT}';")
    conn.execute("SET s3_url_style='path';")
    conn.execute("SET s3_use_ssl=false;")
    conn.execute("SET s3_region='garage';")
    conn.execute(
        f"SELECT count(*) FROM glob('{_DUCKLAKE_DATA_PATH}/leaving_cert_mathematics/syllabus/*.parquet')"
    ).fetchone()
    return conn


def _fallback_lakehouse_rows(table_suffix: str) -> list[dict[str, Any]]:
    """Fallback to canonical `lakehouse_connection` (`lake.cianfhoghlaim.*`) when Garage S3 is offline."""
    rows_out: list[dict[str, Any]] = []
    try:
        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as conn:
            for sql in (
                "SELECT document_id, filename, subject, jurisdiction, s3_uri, markdown_text FROM lake.cianfhoghlaim.extracted_documents LIMIT 200",
                "SELECT document_id, filename, '' AS subject, jurisdiction, s3_uri, '' AS markdown_text FROM lake.cianfhoghlaim.ie_documents LIMIT 200",
            ):
                try:
                    cur = conn.execute(sql)
                    cols = [d[0] for d in cur.description]
                    for r in cur.fetchall():
                        d = dict(zip(cols, r, strict=False))
                        raw_subj = str(d.get("subject") or "").strip().lower().replace(" ", "_")
                        fname = str(d.get("filename") or "")
                        hay_low = f"{raw_subj} {fname}".lower().replace("_", " ")
                        matched_subj = "mathematics"
                        for cand in _LEAVING_CERT_SUBJECTS:
                            if cand.replace("_", " ") in hay_low:
                                matched_subj = "irish" if cand == "gaeilge" else cand
                                break
                        rows_out.append(
                            {
                                "id": str(d.get("document_id") or ""),
                                "title": fname or str(d.get("document_id") or ""),
                                "subject": matched_subj,
                                "year": 2026,
                                "level": "higher",
                                "language": "ga" if matched_subj in {"gaeilge", "irish"} else "en",
                                "url": str(d.get("s3_uri") or ""),
                                "doc_type": table_suffix,
                                "content_hash": str(d.get("document_id") or fname),
                            }
                        )
                    if rows_out:
                        return rows_out
                except Exception:
                    continue
    except Exception as exc:
        logger.debug("ducklake_reader offline lakehouse fallback skipped: %s", exc)
    return rows_out


def _read_table(table_suffix: str) -> list[dict[str, Any]]:
    """Read parquet files across per-subject DuckLake datasets with offline catalog fallback."""
    glob_paths: list[str] = []
    try:
        with _LOCK:
            conn = _get_conn()
            for subject in _LEAVING_CERT_SUBJECTS:
                subject_path = f"{_DUCKLAKE_DATA_PATH}/leaving_cert_{subject}/{table_suffix}"
                files = conn.execute(f"SELECT file FROM glob('{subject_path}/*.parquet')").fetchall()
                for (file_path,) in files:
                    if "-delete.parquet" not in file_path:
                        glob_paths.append(file_path)
    except Exception:
        _get_conn.cache_clear()
        return _fallback_lakehouse_rows(table_suffix)

    if not glob_paths:
        return _fallback_lakehouse_rows(table_suffix)

    paths_csv = ", ".join(f"'{p}'" for p in glob_paths)
    try:
        with _LOCK:
            conn = _get_conn()
            result = conn.execute(
                f"SELECT * FROM read_parquet([{paths_csv}], union_by_name=True) ORDER BY year DESC, level"
            ).fetchdf()
        return result.to_dict(orient="records")
    except Exception as exc:
        logger.debug("ducklake_read_failed table=%s err=%s", table_suffix, exc)
        _get_conn.cache_clear()
        return _fallback_lakehouse_rows(table_suffix)


def _dedup_by_subject(rows: list[dict[str, Any]], subject: str) -> list[dict[str, Any]]:
    norm_subject = subject.lower().replace("-", "_")
    aliases = {norm_subject}
    if norm_subject in {"irish", "gaeilge"}:
        aliases.update({"irish", "gaeilge"})
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for r in rows:
        if str(r.get("subject") or "").lower().replace("-", "_") not in aliases:
            continue
        h = str(
            r.get("content_hash")
            or f"{r.get('title', '')}|{r.get('year', '')}|{r.get('level', '')}|{r.get('language', '')}"
        )
        if h in seen:
            continue
        seen.add(h)
        out.append(r)
    return out


def read_syllabus(subject: str) -> list[dict[str, Any]]:
    """Read syllabus rows for `subject` from DuckLake."""
    return _dedup_by_subject(_read_table("syllabus"), subject)


def read_past_papers(subject: str) -> list[dict[str, Any]]:
    """Read past_papers rows for `subject` from DuckLake."""
    return _dedup_by_subject(_read_table("past_papers"), subject)


def read_marking_schemes(subject: str) -> list[dict[str, Any]]:
    """Read marking_schemes rows for `subject` from DuckLake."""
    return _dedup_by_subject(_read_table("marking_schemes"), subject)


def read_examiner_reports(subject: str) -> list[dict[str, Any]]:
    """Read examiner_reports rows for `subject` from DuckLake."""
    return _dedup_by_subject(_read_table("examiner_reports"), subject)


def source_active() -> bool:
    """True if at least one row is readable from DuckLake or the attached lakehouse fallback."""
    try:
        return len(_read_table("syllabus")) > 0
    except Exception:
        return False


def _read_domain_table(
    domain: str,
    nation: str,
    entity: str,
    table: str,
    *,
    where: str | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Read parquet files for `(domain, nation, entity, table)` with DuckLake SQL fallback."""
    base_path = f"{_DUCKLAKE_DATA_PATH}/{domain}.{nation}.{entity}/{table}"
    glob_paths: list[str] = []
    try:
        with _LOCK:
            conn = _get_conn()
            files = conn.execute(f"SELECT file FROM glob('{base_path}/*.parquet')").fetchall()
        for (file_path,) in files:
            if "-delete.parquet" not in file_path:
                glob_paths.append(file_path)
    except Exception:
        glob_paths = []

    limit_val = int(limit) if limit is not None else 10000
    if glob_paths:
        paths_csv = ", ".join(f"'{p}'" for p in glob_paths)
        where_sql = f"WHERE {where}" if where else ""
        try:
            with _LOCK:
                conn = _get_conn()
                result = conn.execute(
                    f"SELECT * FROM read_parquet([{paths_csv}], union_by_name=True) "
                    f"{where_sql} LIMIT {limit_val}"
                ).fetchdf()
            return result.to_dict(orient="records")
        except Exception:
            _get_conn.cache_clear()

    # Fallback to attached `lake.cianfhoghlaim.<nation>_documents`
    if domain == "education":
        try:
            with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as conn:
                tbl = f"lake.cianfhoghlaim.{nation.lower()}_documents"
                where_sql = f"WHERE {where}" if where else ""
                cur = conn.execute(f"SELECT * FROM {tbl} {where_sql} LIMIT {limit_val}")
                cols = [d[0] for d in cur.description]
                return [dict(zip(cols, r, strict=False)) for r in cur.fetchall()]
        except Exception:
            return []
    return []


def read_source_pages(
    domain: str,
    nation: str,
    entity: str,
    table: str = "pages",
    where: str | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Read source pages for `(domain, nation, entity, table)`."""
    return _read_domain_table(
        domain=domain,
        nation=nation,
        entity=entity,
        table=table,
        where=where,
        limit=limit,
    )


def domain_table_active(
    domain: str,
    nation: str,
    entity: str,
    table: str = "pages",
) -> bool:
    """True if at least one row exists for `(domain, nation, entity, table)`."""
    return bool(_read_domain_table(domain=domain, nation=nation, entity=entity, table=table, limit=1))


def compute_topic_frequency(subject: str) -> list[dict[str, Any]]:
    """Cross-reference syllabus + examiner reports to surface frequently cited topics."""
    reports = read_examiner_reports(subject)
    if not reports:
        return []

    keywords_map: dict[str, list[str]] = {
        "mathematics": [
            "algebra", "calculus", "trigonometry", "geometry", "statistics",
            "probability", "functions", "sequences", "series", "complex",
            "integration", "differentiation",
        ],
        "applied_mathematics": [
            "vectors", "mechanics", "kinematics", "projectile", "statics",
            "differential", "network", "dynamic",
        ],
        "chemistry": [
            "stoichiometry", "organic", "equilibrium", "titration", "redox",
            "rates", "thermochemistry", "atomic",
        ],
        "physics": ["mechanics", "waves", "optics", "electricity", "modern", "heat"],
        "biology": [
            "cell", "ecology", "genetics", "photosynthesis", "respiration",
            "enzymes", "dna", "evolution", "microbiology",
        ],
        "geography": ["physical", "regional", "economic", "geoecology", "fieldwork"],
        "irish": [
            "gaeilge", "gramadach", "litríocht", "cluastuiscint",
            "léamhthuiscint", "ceapadóireacht", "filíocht", "prós",
        ],
        "gaeilge": [
            "gaeilge", "gramadach", "litríocht", "cluastuiscint",
            "léamhthuiscint", "ceapadóireacht", "filíocht", "prós",
        ],
        "english": ["poetry", "comparative", "shakespeare", "composition", "comprehension"],
        "french": ["compréhension", "écriture", "grammaire", "vocabulaire", "oral"],
        "history": ["ireland", "europe", "modern", "early modern", "document", "research"],
        "business": ["management", "marketing", "finance", "enterprise", "global"],
        "computer_science": ["python", "algorithm", "complexity", "data", "systems"],
        "construction_studies": ["timber", "concrete", "thermal", "insulation", "roof"],
    }

    norm = subject.lower().replace("-", "_")
    kws = keywords_map.get(norm, [])
    if not kws:
        return []

    counts: dict[str, list[str]] = {kw: [] for kw in kws}
    for report in reports:
        title = str(report.get("title") or "").lower()
        for kw in kws:
            if kw in title:
                counts[kw].append(str(report.get("title", "")))

    out = [
        {"topic": kw, "count": len(examples), "examples": examples[:3]}
        for kw, examples in counts.items()
        if examples
    ]
    out.sort(key=lambda x: x["count"], reverse=True)
    return out


__all__ = [
    "compute_topic_frequency",
    "domain_table_active",
    "read_examiner_reports",
    "read_marking_schemes",
    "read_past_papers",
    "read_source_pages",
    "read_syllabus",
    "source_active",
]
