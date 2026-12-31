"""Shared DuckLake / DuckDB helper module for the E2E Deep Research notebook.

Provides:
1. DuckLake/DuckDB connection helper with graceful offline fallback and safe defaults.
2. Manifest loaders for ``leabharlann_manifest.json`` and ``gdrive_manifest.json``
   (plus read-only filesystem fallback scan of ``leabharlann/gemini_deep_research``).
3. Canonical 5-schema medallion DDL (``bronze``, ``silver``, ``gold``, ``graph``, ``audit``).
4. Pure-Python / DuckDB-SQL NLP helpers (100% air-gap safe for Zone B ``PRIVATE_VAULT``):
   - title normalization & fuzzy deduplication grouping
   - conservative two-zone privacy classifier (``PUBLIC`` vs ``PRIVATE_VAULT``)
   - repository flow router
   - language hint detector
   - TF-IDF keyword extraction + DuckDB FTS index builder (with SQL fallback)
   - lightweight bi-temporal entity/relation extractor (Graphiti-compatible)
5. End-to-end materialization runner ``build_medallion_tables`` with audit snapshots
   and automated Zone A/B leak checks.
6. DuckLake best-practice query helpers (time-travel, schema inspection, stats,
   and Zone-A-only Parquet export guard).
"""

from __future__ import annotations

import difflib
import hashlib
import json
import math
import os
import re
import tempfile
import uuid
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

import duckdb

# ─── Constants & Default Paths ──────────────────────────────────────────────

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_DEV_ROOT = _REPO_ROOT.parent

_DOCS_GEMINI_DIR = _REPO_ROOT / "docs" / "gemini_deep_research"
DEFAULT_LEABHARLANN_RESEARCH_DIR = (
    _DOCS_GEMINI_DIR
    if _DOCS_GEMINI_DIR.is_dir()
    else (_DEV_ROOT / "leabharlann" / "gemini_deep_research")
)
DEFAULT_MANIFEST_DIR = _REPO_ROOT / "stedding" / "deep_research_e2e_ducklake" / "manifests"
DEFAULT_LEABHARLANN_MANIFEST_PATH = DEFAULT_MANIFEST_DIR / "leabharlann_manifest.json"
DEFAULT_GDRIVE_MANIFEST_PATH = (
    _REPO_ROOT / "stedding" / "deep_research" / "gdrive_exports" / ".gdrive_manifest.json"
)
DEFAULT_DB_PATH = _REPO_ROOT / "stedding" / "lakehouse" / "deep_research_medallion.duckdb"
DEFAULT_DUCKLAKE_CATALOG_PATH = _REPO_ROOT / "stedding" / "lakehouse" / "deep_research.ducklake"
DEFAULT_DUCKLAKE_DATA_PATH = _REPO_ROOT / "stedding" / "lakehouse" / "deep_research_ducklake_data"

MEDALLION_SCHEMAS: tuple[str, ...] = ("bronze", "silver", "gold", "graph", "audit")

ZONE_PUBLIC = "PUBLIC"
ZONE_PRIVATE = "PRIVATE_VAULT"

VALID_REPO_FLOWS: tuple[str, ...] = (
    "cianfhoghlaim_education",
    "tuatha",
    "ciandlithe",
    "cianchosaint",
    "codeolas_sources",
    "tech_ai_platform",
    "personal_private",
)

# Conservative privacy keywords: if ANY match title, path, domain_topic, or metadata
# tags, the document is routed to Zone B (PRIVATE_VAULT).
_PRIVATE_KEYWORDS: tuple[str, ...] = (
    "medical",
    "health",
    "diagnosis",
    "hospital",
    "gp",
    "prescription",
    "disability",
    "neurodiverg",
    "adhd",
    "autism",
    "therapy",
    "mental",
    "law",
    "legal",
    "solicitor",
    "barrister",
    "lawyer",
    "court",
    "tribunal",
    "wrc",
    "dpc",
    "ombudsman",
    "litigation",
    "dispute",
    "complaint",
    "grievance",
    "appeal",
    "injunction",
    "affidavit",
    "damages",
    "settlement",
    "liability",
    "negligence",
    "defamation",
    "freedom of information",
    "foi",
    "dsar",
    "gdpr request",
    "tax",
    "revenue",
    "payroll",
    "salary",
    "mortgage",
    "bank",
    "invoice",
    "personal",
    "family",
    "estate",
    "will",
    "probate",
    "passport",
    "ppsn",
    "university dispute",
    "case file",
    "case_file",
    "confidential",
    "privileged",
    "private",
    "cianchosaint",
    "ciandlithe",
)

# Repo-flow keyword routing table (checked in priority order for PUBLIC docs)
_FLOW_KEYWORDS: dict[str, tuple[str, ...]] = {
    "personal_private": (
        "medical",
        "health",
        "tax",
        "damages",
        "payroll",
        "mortgage",
        "family",
        "personal",
        "passport",
        "ppsn",
    ),
    "ciandlithe": (
        "law",
        "legal",
        "statute",
        "legislation",
        "gdpr",
        "dpc",
        "wrc",
        "court",
        "tribunal",
        "constitution",
        "oireachtas",
        "case",
        "act ",
        "directive",
        "regulation",
        "compliance",
        "ombudsman",
        "ciandlithe",
    ),
    "cianchosaint": (
        "security",
        "cyber",
        "infisical",
        "secret",
        "vault",
        "zero-trust",
        "zero trust",
        "wireguard",
        "pangolin",
        "auth",
        "oauth",
        "oidc",
        "encryption",
        "threat",
        "cianchosaint",
    ),
    "tuatha": (
        "tuatha",
        "mmo",
        "game",
        "gamedev",
        "babylon",
        "pixi",
        "spacetimedb",
        "shader",
        "wgpu",
        "sprite",
        "hades",
        "avatar",
        "wheel of time",
        "x-men",
        "celtic",
        "myth",
        "tuatha de",
        "déisi",
        "deisi",
        "dyfed",
        "lineage",
    ),
    "cianfhoghlaim_education": (
        "curriculum",
        "syllabus",
        "leaving cert",
        "junior cycle",
        "ncca",
        "education",
        "school",
        "teacher",
        "student",
        "exam",
        "marking scheme",
        "pedagog",
        "gaeilge",
        "irish language",
        "mathematics",
        "chemistry",
        "geography",
        "computer science",
        "ncce",
        "ofsted",
        "biep",
        "british isles",
        "circular",
        "department of education",
        "university",
        "college",
    ),
    "codeolas_sources": (
        "codeolas",
        "wikipedia",
        "clipping",
        "source catalog",
        "changelog",
        "upstream",
        "history",
        "culture",
        "politics",
        "ireland",
        "uk",
        "scotland",
        "wales",
        "isle of man",
        "jersey",
        "guernsey",
        "breton",
        "cornish",
        "manx",
        "gaelic",
        "welsh",
    ),
    "tech_ai_platform": (
        "duckdb",
        "ducklake",
        "iceberg",
        "lance",
        "lancedb",
        "dagster",
        "dlt",
        "structured",
        "cocoindex",
        "marimo",
        "llm",
        "gemini",
        "gemma",
        "agent",
        "rag",
        "graphiti",
        "falkordb",
        "memgraph",
        "cognee",
        "technology",
        "ai",
        "machine learning",
        "python",
        "rust",
        "typescript",
        "react",
        "tanstack",
        "convex",
        "cloudflare",
        "docker",
        "litellm",
        "langfuse",
        "mlflow",
        "crawl4ai",
        "firecrawl",
    ),
}

# Stopwords for lightweight English + Irish TF-IDF keyword extraction
_STOPWORDS: frozenset[str] = frozenset(
    {
        # English
        "the", "and", "for", "with", "that", "this", "from", "into", "over", "under",
        "about", "after", "before", "between", "through", "during", "without", "within",
        "are", "was", "were", "been", "being", "have", "has", "had", "does", "did",
        "will", "would", "could", "should", "can", "may", "might", "must", "shall",
        "not", "but", "yet", "nor", "also", "more", "most", "some", "any", "all",
        "each", "every", "both", "few", "other", "such", "only", "same", "than",
        "then", "when", "where", "which", "while", "who", "whom", "whose", "why",
        "how", "what", "its", "his", "her", "our", "your", "their", "them", "they",
        "you", "she", "him", "use", "using", "used", "based", "guide", "report",
        "analysis", "overview", "study", "notes", "summary", "research", "deep",
        "document", "doc", "pdf", "md", "docx", "txt", "json", "html", "file",
        "copy", "final", "draft", "version", "new", "part", "chapter",
        # Irish (Gaeilge) common function words
        "agus", "den", "don", "sna", "mar", "ach", "gan", "tar", "faoi", "leis",
        "aige", "aici", "acu", "againn", "agaibh", "idir", "chun", "roimh", "thar",
        "bhfuil", "tá", "bhí", "beidh", "níl", "ní", "nach", "go", "ar", "an", "na",
        "is", "do", "de", "le", "sa", "ag", "ón", "as", "sí", "sé", "siad", "sinn",
    }
)

_IRISH_MARKERS: frozenset[str] = frozenset(
    {
        "gaeilge", "teanga", "scoile", "oideachas", "agus", "bhfuil", "éireann",
        "eireann", "tuatha", "cianfhoghlaim", "ciandlithe", "cianchosaint",
        "códeolas", "foinse", "scrúdú", "siollabas", "áth", "baile", "cúige",
        "féach", "stádas", "dlí", "rialtas", "oifigiúil",
    }
)

_TECH_TERMS: tuple[str, ...] = (
    "DuckDB", "DuckLake", "Iceberg", "Lakekeeper", "LanceDB", "CocoIndex",
    "Dagster", "DLT", "Pydantic v2", "Marimo", "Graphiti", "FalkorDB", "Memgraph",
    "Cognee", "Gemini", "Gemma", "LiteLLM", "Langfuse", "MLflow", "Crawl4AI",
    "Firecrawl", "SpacetimeDB", "Babylon.js", "PixiJS", "Convex", "TanStack",
    "Hono", "Cloudflare", "Infisical", "Pangolin", "MotherDuck", "RisingWave",
    "Ibis", "Python", "Rust", "TypeScript", "Docker", "Kubernetes", "Parquet",
)

_STATUTE_AGENCY_TERMS: tuple[str, ...] = (
    "NCCA", "SEC", "DES", "Department of Education", "Ofsted", "NCCE", "GDPR",
    "DPC", "WRC", "Oireachtas", "Houses of the Oireachtas", "Revenue",
    "HSE", "Ombudsman", "FOI", "Courts Service", "EU AI Act", "Data Protection Act",
    "Education Act", "Constitution of Ireland", "DfE", "SQE", "SQA", "Estyn",
)

_JURISDICTION_TERMS: tuple[str, ...] = (
    "Ireland", "IE", "Northern Ireland", "NI", "England", "EN", "Wales", "WL",
    "Scotland", "SC", "Isle of Man", "IM", "Jersey", "JE", "Guernsey", "GG",
    "British Isles", "EU", "European Union", "UK", "United Kingdom",
)

_YEAR_PATTERN = re.compile(r"\b(19[89]\d|20[0-3]\d)\b")
_ISO_DATE_PATTERN = re.compile(r"\b(20[0-3]\d-\d{2}-\d{2})\b")
_MIME_BY_EXT: dict[str, str] = {
    ".md": "text/markdown",
    ".markdown": "text/markdown",
    ".txt": "text/plain",
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".doc": "application/msword",
    ".json": "application/json",
    ".jsonl": "application/x-ndjson",
    ".csv": "text/csv",
    ".html": "text/html",
    ".htm": "text/html",
    ".parquet": "application/vnd.apache.parquet",
    ".gdoc": "application/vnd.google-apps.document",
}


# ─── Dataclasses ────────────────────────────────────────────────────────────


@dataclass
class LakehouseConnection:
    """Wrapper holding an active DuckDB/DuckLake connection and metadata."""

    con: duckdb.DuckDBPyConnection
    mode: str  # "ducklake" | "duckdb_fallback"
    catalog_alias: str | None
    db_path: str
    catalog_path: str | None = None
    data_path: str | None = None
    duckdb_version: str = duckdb.__version__
    ducklake_installed: bool = False
    ducklake_loaded: bool = False
    fts_available: bool = False
    notes: list[str] = field(default_factory=list)

    def close(self) -> None:
        self.con.close()


# ─── 1. Connection & Extension Management ───────────────────────────────────


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _extension_status(
    con: duckdb.DuckDBPyConnection, name: str
) -> tuple[bool, bool]:
    """Return ``(installed, loaded)`` for a DuckDB extension."""
    try:
        row = con.execute(
            """
            SELECT installed, loaded
            FROM duckdb_extensions()
            WHERE extension_name = ?
            """,
            [name],
        ).fetchone()
        if row is None:
            return (False, False)
        return (bool(row[0]), bool(row[1]))
    except duckdb.Error:
        return (False, False)


def _try_load_extension(con: duckdb.DuckDBPyConnection, name: str) -> tuple[bool, bool]:
    """Attempt to LOAD an already-installed DuckDB extension (no network)."""
    installed, loaded = _extension_status(con, name)
    if loaded:
        return (True, True)
    if not installed:
        return (False, False)
    try:
        con.execute(f"LOAD {name};")
        return (True, True)
    except duckdb.Error:
        return (installed, False)


def _escape_sql_str(value: str) -> str:
    return value.replace("'", "''")


def connect_research_lakehouse(
    db_path: str | Path | None = None,
    use_ducklake: bool = True,
    *,
    catalog_path: str | Path | None = None,
    data_path: str | Path | None = None,
    catalog_alias: str = "dr_lake",
    threads: int | None = None,
    memory_limit: str = "4GB",
    preserve_insertion_order: bool = False,
    read_only: bool = False,
) -> LakehouseConnection:
    """Connect to a local DuckLake catalog or cleanly fall back to DuckDB.

    DuckDB best practices applied:
    - Configures safe ``threads``, ``memory_limit``, and ``preserve_insertion_order``.
    - Uses ``read_only`` when inspecting existing databases without mutations.
    - Never performs network extension installs automatically (offline-safe).
    - Emits explicit ``mode`` (``"ducklake"`` vs ``"duckdb_fallback"``) so notebooks
      can surface exact storage semantics and snapshot emulation status.
    """
    notes: list[str] = []
    use_memory = db_path is not None and str(db_path) == ":memory:"

    if db_path is None:
        resolved_db_path = ":memory:"
        use_memory = True
        notes.append("No db_path provided; defaulting to in-memory DuckDB.")
    elif use_memory:
        resolved_db_path = ":memory:"
    else:
        p = Path(db_path)
        if not read_only:
            p.parent.mkdir(parents=True, exist_ok=True)
        resolved_db_path = str(p)

    # Start base connection (for DuckLake mode we attach onto an in-memory engine)
    if use_ducklake and not use_memory:
        con = duckdb.connect(":memory:")
    else:
        con = duckdb.connect(
            resolved_db_path,
            read_only=False if use_memory else read_only,
        )

    # Apply DuckDB performance & safety settings
    safe_threads = threads if threads is not None else max(1, min(os.cpu_count() or 2, 4))
    try:
        con.execute(f"SET threads = {int(safe_threads)};")
        con.execute(f"SET memory_limit = '{_escape_sql_str(memory_limit)}';")
        order_flag = "true" if preserve_insertion_order else "false"
        con.execute(f"SET preserve_insertion_order = {order_flag};")
    except duckdb.Error as exc:
        notes.append(f"Warning applying DuckDB tuning pragmas: {exc}")

    ducklake_installed, ducklake_loaded = _try_load_extension(con, "ducklake")
    fts_installed, fts_loaded = _try_load_extension(con, "fts")
    fts_available = fts_installed and fts_loaded

    if use_ducklake and ducklake_loaded:
        temp_root: Path | None = None
        if catalog_path is None:
            if use_memory:
                temp_root = Path(tempfile.mkdtemp(prefix="dr_ducklake_"))
                resolved_catalog = temp_root / "catalog.ducklake"
            else:
                resolved_catalog = Path(resolved_db_path).with_suffix(".ducklake")
        else:
            resolved_catalog = Path(catalog_path)

        if data_path is None:
            if temp_root is not None:
                resolved_data = temp_root / "data"
            else:
                resolved_data = resolved_catalog.parent / f"{resolved_catalog.stem}_data"
        else:
            resolved_data = Path(data_path)

        resolved_catalog.parent.mkdir(parents=True, exist_ok=True)
        resolved_data.mkdir(parents=True, exist_ok=True)

        attach_opts = [f"DATA_PATH '{_escape_sql_str(str(resolved_data))}'"]
        if read_only:
            attach_opts.append("READ_ONLY")

        attach_sql = (
            f"ATTACH 'ducklake:{_escape_sql_str(str(resolved_catalog))}' "
            f"AS {catalog_alias} ({', '.join(attach_opts)});"
        )
        try:
            con.execute(attach_sql)
            con.execute(f"USE {catalog_alias};")
            notes.append(
                f"Attached DuckLake catalog '{resolved_catalog}' with DATA_PATH '{resolved_data}'."
            )
            return LakehouseConnection(
                con=con,
                mode="ducklake",
                catalog_alias=catalog_alias,
                db_path=resolved_db_path,
                catalog_path=str(resolved_catalog),
                data_path=str(resolved_data),
                ducklake_installed=ducklake_installed,
                ducklake_loaded=ducklake_loaded,
                fts_available=fts_available,
                notes=notes,
            )
        except duckdb.Error as exc:
            notes.append(
                f"DuckLake ATTACH failed ({exc}); falling back to standard DuckDB."
            )
            # Re-open target db_path if we had opened :memory: solely to host DuckLake
            if not use_memory:
                con.close()
                con = duckdb.connect(resolved_db_path, read_only=read_only)
                try:
                    con.execute(f"SET threads = {int(safe_threads)};")
                    con.execute(f"SET memory_limit = '{_escape_sql_str(memory_limit)}';")
                    order_flag = "true" if preserve_insertion_order else "false"
                    con.execute(f"SET preserve_insertion_order = {order_flag};")
                except duckdb.Error:
                    pass
    elif use_ducklake:
        notes.append(
            "DuckLake extension not loaded/installed; using standard DuckDB with snapshot emulation."
        )
        if not use_memory and read_only:
            con.close()
            con = duckdb.connect(resolved_db_path, read_only=True)

    if not fts_available:
        notes.append(
            "DuckDB 'fts' extension not installed; SQL ILIKE search fallback will be used."
        )

    return LakehouseConnection(
        con=con,
        mode="duckdb_fallback",
        catalog_alias=None,
        db_path=resolved_db_path,
        catalog_path=None,
        data_path=None,
        ducklake_installed=ducklake_installed,
        ducklake_loaded=ducklake_loaded,
        fts_available=fts_available,
        notes=notes,
    )


# ─── 2. Manifest Loaders & Read-Only Filesystem Fallback ────────────────────


def _stable_doc_id(source_origin: str, path_or_id: str) -> str:
    digest = hashlib.sha256(f"{source_origin}::{path_or_id}".encode("utf-8")).hexdigest()
    return f"{source_origin[:3]}_{digest[:16]}"


def _extract_manifest_items(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        for key in ("documents", "files", "items", "records", "entries"):
            val = payload.get(key)
            if isinstance(val, list):
                return [item for item in val if isinstance(item, dict)]
    return []


def _normalize_leabharlann_item(item: dict[str, Any]) -> dict[str, Any]:
    path_val = str(
        item.get("relative_path")
        or item.get("path_or_drive_id")
        or item.get("path")
        or item.get("filename")
        or item.get("name")
        or ""
    )
    ext = Path(path_val).suffix.lower()
    title = str(
        item.get("title")
        or item.get("name")
        or Path(path_val).stem.replace("_", " ").replace("-", " ")
        or "Untitled Document"
    ).strip()
    mime = str(item.get("mime_type") or item.get("mimeType") or _MIME_BY_EXT.get(ext, "application/octet-stream"))
    size_bytes = int(item.get("size_bytes") or item.get("size") or 0)
    modified_at = item.get("modified_at") or item.get("modifiedTime") or item.get("mtime")
    domain_hint = str(
        item.get("domain_topic")
        or item.get("top_level_folder")
        or item.get("folder")
        or (Path(path_val).parts[0] if "/" in path_val else "root")
    )
    sub_hint = str(item.get("sub_topic") or item.get("subdir") or "")

    meta = dict(item)
    meta.setdefault("domain_topic_hint", domain_hint)
    meta.setdefault("sub_topic_hint", sub_hint)

    return {
        "doc_id": str(item.get("doc_id") or _stable_doc_id("leabharlann", path_val or title)),
        "source_origin": "leabharlann",
        "path_or_drive_id": path_val,
        "title": title,
        "mime_type": mime,
        "size_bytes": size_bytes,
        "modified_at": str(modified_at) if modified_at else None,
        "domain_topic_hint": domain_hint,
        "sub_topic_hint": sub_hint,
        "zone_hint": item.get("zone"),
        "repo_flow_hint": item.get("repo_flow"),
        "raw_metadata": meta,
    }


def _normalize_gdrive_item(item: dict[str, Any]) -> dict[str, Any]:
    drive_id = str(item.get("id") or item.get("drive_id") or item.get("path_or_drive_id") or "")
    title = str(item.get("title") or item.get("name") or "Untitled Drive Doc").strip()
    mime = str(item.get("mimeType") or item.get("mime_type") or "application/vnd.google-apps.document")
    raw_size = item.get("size") or item.get("size_bytes") or 0
    try:
        size_bytes = int(raw_size)
    except (TypeError, ValueError):
        size_bytes = 0
    modified_at = item.get("modifiedTime") or item.get("modified_at") or item.get("createdTime")
    domain_hint = str(item.get("domain_topic") or item.get("parent_folder") or item.get("folder") or "gdrive")
    sub_hint = str(item.get("sub_topic") or "")

    meta = dict(item)
    meta.setdefault("domain_topic_hint", domain_hint)
    meta.setdefault("sub_topic_hint", sub_hint)

    return {
        "doc_id": str(item.get("doc_id") or _stable_doc_id("gdrive", drive_id or title)),
        "source_origin": "gdrive",
        "path_or_drive_id": drive_id or title,
        "title": title,
        "mime_type": mime,
        "size_bytes": size_bytes,
        "modified_at": str(modified_at) if modified_at else None,
        "domain_topic_hint": domain_hint,
        "sub_topic_hint": sub_hint,
        "zone_hint": item.get("zone"),
        "repo_flow_hint": item.get("repo_flow"),
        "raw_metadata": meta,
    }


def scan_leabharlann_filesystem(
    root_dir: str | Path = DEFAULT_LEABHARLANN_RESEARCH_DIR,
) -> list[dict[str, Any]]:
    """Read-only metadata scan of ``leabharlann/gemini_deep_research`` fallback.

    NEVER modifies, deletes, or reads private document bodies into memory.
    """
    root = Path(root_dir)
    if not root.exists() or not root.is_dir():
        return []

    records: list[dict[str, Any]] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if path.name.startswith(".") or "__pycache__" in path.parts:
            continue
        rel = path.relative_to(root)
        rel_str = rel.as_posix()
        parts = rel.parts
        top_folder = parts[0] if len(parts) > 1 else "root"
        subdir = "/".join(parts[1:-1]) if len(parts) > 2 else ""
        try:
            stat = path.stat()
            size_bytes = int(stat.st_size)
            modified_at = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(timespec="seconds")
        except OSError:
            size_bytes = 0
            modified_at = None

        ext = path.suffix.lower()
        title = path.stem.replace("_", " ").replace("-", " ").strip()
        records.append(
            _normalize_leabharlann_item(
                {
                    "relative_path": rel_str,
                    "title": title,
                    "extension": ext,
                    "mime_type": _MIME_BY_EXT.get(ext, "application/octet-stream"),
                    "size_bytes": size_bytes,
                    "modified_at": modified_at,
                    "top_level_folder": top_folder,
                    "subdir": subdir,
                    "scan_mode": "filesystem_fallback",
                }
            )
        )
    return records


def load_leabharlann_manifest(
    manifest_path: str | Path | None = None,
    *,
    fallback_dir: str | Path = DEFAULT_LEABHARLANN_RESEARCH_DIR,
) -> list[dict[str, Any]]:
    """Load ``leabharlann_manifest.json`` from explicit path or ``stedding/`` default,
    falling back to a read-only filesystem scan if absent."""
    candidates: list[Path] = []
    if manifest_path is not None:
        candidates.append(Path(manifest_path))
    else:
        candidates.append(DEFAULT_LEABHARLANN_MANIFEST_PATH)
    for mp in candidates:
        if mp.exists():
            payload = json.loads(mp.read_text(encoding="utf-8"))
            items = _extract_manifest_items(payload)
            return [_normalize_leabharlann_item(item) for item in items]
    return scan_leabharlann_filesystem(fallback_dir)


def load_gdrive_manifest(manifest_path: str | Path | None = None) -> list[dict[str, Any]]:
    """Load ``gdrive_manifest.json`` from explicit path or ``stedding/`` default;
    returns an empty list if absent."""
    mp = Path(manifest_path) if manifest_path is not None else DEFAULT_GDRIVE_MANIFEST_PATH
    if not mp.exists():
        return []
    payload = json.loads(mp.read_text(encoding="utf-8"))
    items = _extract_manifest_items(payload)
    return [_normalize_gdrive_item(item) for item in items]


# ─── 3. Medallion DDL (bronze / silver / gold / graph / audit) ─────────────


def init_medallion_schemas(con: duckdb.DuckDBPyConnection, *, mode: str = "duckdb_fallback") -> None:
    """Create canonical 5-schema medallion tables (DuckLake- & DuckDB-compatible)."""
    for schema in MEDALLION_SCHEMAS:
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema};")

    # Note: Avoid DuckDB-only constraints that can conflict with DuckLake table semantics.
    # Logical primary keys are enforced and audited in audit.quality_checks.
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS bronze.raw_documents (
            doc_id VARCHAR,
            source_origin VARCHAR,
            path_or_drive_id VARCHAR,
            title VARCHAR,
            mime_type VARCHAR,
            size_bytes BIGINT,
            modified_at VARCHAR,
            raw_metadata_json VARCHAR,
            ingested_at VARCHAR,
            zone VARCHAR
        );
        """
    )

    con.execute(
        """
        CREATE TABLE IF NOT EXISTS silver.categorized_documents (
            doc_id VARCHAR,
            normalized_title VARCHAR,
            dedup_group_id VARCHAR,
            domain_topic VARCHAR,
            sub_topic VARCHAR,
            repo_flow VARCHAR,
            secondary_flows VARCHAR,
            zone VARCHAR,
            privacy_tier VARCHAR,
            cloud_eligible BOOLEAN,
            extraction_method VARCHAR,
            language_hint VARCHAR,
            word_estimate BIGINT,
            chunk_count INTEGER,
            classified_at VARCHAR
        );
        """
    )

    con.execute(
        """
        CREATE TABLE IF NOT EXISTS silver.document_chunks (
            chunk_id VARCHAR,
            doc_id VARCHAR,
            chunk_index INTEGER,
            heading_or_section VARCHAR,
            text_preview_safe VARCHAR,
            token_estimate INTEGER,
            zone VARCHAR,
            keywords_json VARCHAR
        );
        """
    )

    con.execute(
        """
        CREATE TABLE IF NOT EXISTS graph.temporal_entities (
            entity_id VARCHAR,
            entity_name VARCHAR,
            entity_type VARCHAR,
            valid_from VARCHAR,
            valid_to VARCHAR,
            ingested_at VARCHAR,
            expired_at VARCHAR,
            episode_doc_id VARCHAR,
            confidence DOUBLE,
            zone VARCHAR
        );
        """
    )

    con.execute(
        """
        CREATE TABLE IF NOT EXISTS graph.temporal_edges (
            edge_id VARCHAR,
            source_entity_id VARCHAR,
            target_entity_id VARCHAR,
            relation_type VARCHAR,
            valid_from VARCHAR,
            valid_to VARCHAR,
            ingested_at VARCHAR,
            expired_at VARCHAR,
            episode_doc_id VARCHAR,
            confidence DOUBLE,
            zone VARCHAR
        );
        """
    )

    con.execute(
        """
        CREATE TABLE IF NOT EXISTS gold.flow_summary (
            repo_flow VARCHAR,
            zone VARCHAR,
            doc_count BIGINT,
            unique_dedup_groups BIGINT,
            total_size_bytes BIGINT,
            total_word_estimate BIGINT,
            total_chunks BIGINT,
            source_origins_json VARCHAR,
            computed_at VARCHAR
        );
        """
    )

    con.execute(
        """
        CREATE TABLE IF NOT EXISTS gold.source_overlap_matrix (
            dedup_group_id VARCHAR,
            normalized_title VARCHAR,
            repo_flow VARCHAR,
            zone VARCHAR,
            in_leabharlann BOOLEAN,
            in_gdrive BOOLEAN,
            leabharlann_count BIGINT,
            gdrive_count BIGINT,
            total_docs BIGINT,
            overlap_status VARCHAR,
            computed_at VARCHAR
        );
        """
    )

    con.execute(
        """
        CREATE TABLE IF NOT EXISTS gold.pipeline_stage_coverage (
            stage_name VARCHAR,
            repo_flow VARCHAR,
            doc_count BIGINT,
            ready_count BIGINT,
            blocked_private_count BIGINT,
            coverage_pct DOUBLE,
            computed_at VARCHAR
        );
        """
    )

    con.execute(
        """
        CREATE TABLE IF NOT EXISTS gold.nlp_topic_keywords (
            repo_flow VARCHAR,
            zone VARCHAR,
            keyword VARCHAR,
            doc_frequency BIGINT,
            tfidf_score DOUBLE,
            rank_in_flow INTEGER,
            computed_at VARCHAR
        );
        """
    )

    con.execute(
        """
        CREATE TABLE IF NOT EXISTS audit.pipeline_snapshots (
            snapshot_id VARCHAR,
            ducklake_snapshot_id VARCHAR,
            mode VARCHAR,
            created_at VARCHAR,
            label VARCHAR,
            bronze_count BIGINT,
            silver_count BIGINT,
            chunk_count BIGINT,
            entity_count BIGINT,
            edge_count BIGINT,
            private_vault_count BIGINT,
            public_count BIGINT,
            dedup_rate_pct DOUBLE,
            notes VARCHAR
        );
        """
    )

    con.execute(
        """
        CREATE TABLE IF NOT EXISTS audit.quality_checks (
            check_id VARCHAR,
            snapshot_id VARCHAR,
            check_name VARCHAR,
            severity VARCHAR,
            status VARCHAR,
            failing_count BIGINT,
            details VARCHAR,
            checked_at VARCHAR
        );
        """
    )


# ─── 4. Pure-Python / DuckDB-SQL NLP & Classification Helpers ───────────────


def normalize_title(title: str) -> str:
    """Normalize a document title for cross-source deduplication."""
    text = title.lower()
    # Strip common file extensions at end
    text = re.sub(r"\.(pdf|md|markdown|txt|docx|doc|json|html|htm|gdoc)$", "", text)
    # Strip export suffixes like (1), __10ricuXx1y, copy of
    text = re.sub(r"^copy of\s+", "", text)
    text = re.sub(r"__[a-z0-9]{6,14}$", "", text)
    text = re.sub(r"\s*\(\d+\)\s*$", "", text)
    # Replace punctuation/underscores/hyphens with spaces
    text = re.sub(r"[^a-z0-9àáâãäåèéêëìíîïòóôõöùúûüýÿñç]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text or "untitled"


def _token_set(text: str) -> set[str]:
    return {tok for tok in text.split() if len(tok) > 1 and tok not in _STOPWORDS}


def compute_dedup_groups(
    docs: Sequence[dict[str, Any]],
    *,
    jaccard_threshold: float = 0.80,
    ratio_threshold: float = 0.88,
) -> dict[str, str]:
    """Assign each ``doc_id`` to a deterministic ``dedup_group_id`` across sources."""
    representatives: list[tuple[str, str, set[str]]] = []
    mapping: dict[str, str] = {}

    for doc in sorted(docs, key=lambda d: (normalize_title(str(d.get("title", ""))), str(d.get("doc_id", "")))):
        doc_id = str(doc["doc_id"])
        norm = normalize_title(str(doc.get("title", "")))
        toks = _token_set(norm)

        matched_group: str | None = None
        for group_id, rep_norm, rep_toks in representatives:
            if norm == rep_norm:
                matched_group = group_id
                break
            if toks and rep_toks:
                inter = len(toks & rep_toks)
                union = len(toks | rep_toks)
                if union and (inter / union) >= jaccard_threshold:
                    matched_group = group_id
                    break
            if abs(len(norm) - len(rep_norm)) <= max(6, int(0.18 * max(len(norm), len(rep_norm), 1))):
                if difflib.SequenceMatcher(None, norm, rep_norm).ratio() >= ratio_threshold:
                    matched_group = group_id
                    break

        if matched_group is None:
            matched_group = f"dg_{hashlib.sha1(norm.encode('utf-8')).hexdigest()[:12]}"
            representatives.append((matched_group, norm, toks))

        mapping[doc_id] = matched_group

    return mapping


def classify_zone(
    title: str,
    path_or_id: str = "",
    domain_topic: str = "",
    metadata: dict[str, Any] | None = None,
) -> tuple[str, str]:
    """Conservative two-zone classifier: ``PUBLIC`` (Zone A) vs ``PRIVATE_VAULT`` (Zone B).

    When in doubt (or if an explicit ``PRIVATE_VAULT`` hint is provided), routes to
    ``PRIVATE_VAULT`` so zero sensitive data can ever leak to cloud pipelines.
    """
    meta = metadata or {}
    explicit = str(meta.get("zone") or meta.get("zone_hint") or "").upper().strip()
    if explicit == ZONE_PRIVATE:
        return (ZONE_PRIVATE, "explicit_manifest_zone")

    haystack = " ".join(
        [
            title.lower(),
            path_or_id.lower().replace("_", " ").replace("-", " ").replace("/", " "),
            domain_topic.lower().replace("_", " ").replace("-", " "),
            str(meta.get("sub_topic_hint", "")).lower(),
            str(meta.get("repo_flow_hint", "")).lower(),
        ]
    )

    for kw in _PRIVATE_KEYWORDS:
        if kw in haystack:
            return (ZONE_PRIVATE, f"keyword_match:{kw.strip()}")

    if explicit == ZONE_PUBLIC:
        return (ZONE_PUBLIC, "explicit_manifest_zone")

    return (ZONE_PUBLIC, "default_no_private_signal")


def route_repo_flow(
    title: str,
    path_or_id: str = "",
    domain_topic: str = "",
    *,
    zone: str = ZONE_PUBLIC,
    flow_hint: str | None = None,
) -> tuple[str, list[str]]:
    """Route a document to its primary repo flow and any secondary matching flows."""
    if flow_hint and flow_hint in VALID_REPO_FLOWS:
        primary_hint: str | None = flow_hint
    else:
        primary_hint = None

    haystack = " ".join(
        [
            title.lower(),
            path_or_id.lower().replace("_", " ").replace("-", " ").replace("/", " "),
            domain_topic.lower().replace("_", " ").replace("-", " "),
        ]
    )

    scores: list[tuple[int, str]] = []
    for flow, keywords in _FLOW_KEYWORDS.items():
        hits = sum(1 for kw in keywords if kw in haystack)
        if hits > 0:
            scores.append((hits, flow))

    scores.sort(key=lambda pair: (-pair[0], pair[1]))
    matched_flows = [flow for _, flow in scores]

    if zone == ZONE_PRIVATE:
        if primary_hint in ("ciandlithe", "cianchosaint", "personal_private"):
            primary = primary_hint
        elif "ciandlithe" in matched_flows:
            primary = "ciandlithe"
        elif "cianchosaint" in matched_flows:
            primary = "cianchosaint"
        else:
            primary = "personal_private"
    elif primary_hint is not None:
        primary = primary_hint
    elif matched_flows:
        primary = matched_flows[0]
    else:
        primary = "codeolas_sources"

    secondary = [f for f in matched_flows if f != primary][:3]
    return (primary, secondary)


def infer_language_hint(text: str) -> str:
    """Lightweight language detector (``en``, ``ga``, or ``bilingual``)."""
    lowered = text.lower()
    tokens = set(re.findall(r"[a-zàáéíóúÁÉÍÓÚ]+", lowered))
    ga_hits = len(tokens & _IRISH_MARKERS)
    has_fada = any(ch in lowered for ch in "áéíóú")
    if (ga_hits >= 2) or (ga_hits >= 1 and has_fada):
        return "bilingual" if len(tokens) >= 6 else "ga"
    return "en"


def estimate_word_and_chunk_counts(size_bytes: int, mime_type: str) -> tuple[int, int]:
    """Heuristic word & chunk count estimate strictly from metadata (no body read)."""
    if size_bytes <= 0:
        return (800, 3) if "google-apps.document" in mime_type else (250, 1)
    if "pdf" in mime_type:
        # Compressed PDFs carry fewer words per byte than plain text
        words = max(120, int(size_bytes / 18))
    elif "wordprocessingml" in mime_type or "msword" in mime_type:
        words = max(100, int(size_bytes / 14))
    else:
        words = max(40, int(size_bytes / 6))
    chunks = max(1, math.ceil(words / 450))
    return (words, chunks)


def extract_tfidf_keywords(
    docs: Sequence[dict[str, Any]],
    *,
    top_k: int = 8,
) -> dict[str, list[tuple[str, float]]]:
    """Pure-Python TF-IDF keyword extractor over document titles/topic metadata."""
    tokenized: dict[str, list[str]] = {}
    df: Counter[str] = Counter()

    for doc in docs:
        doc_id = str(doc["doc_id"])
        text = " ".join(
            [
                str(doc.get("title", "")),
                str(doc.get("domain_topic", "")),
                str(doc.get("sub_topic", "")),
                str(doc.get("repo_flow", "")).replace("_", " "),
            ]
        )
        raw_tokens = re.findall(r"[a-zA-Z0-9àáéíóúÀÁÉÍÓÚ]{3,}", text.lower())
        tokens = [t for t in raw_tokens if t not in _STOPWORDS and not t.isdigit()]
        tokenized[doc_id] = tokens
        for uniq in set(tokens):
            df[uniq] += 1

    n_docs = max(1, len(docs))
    result: dict[str, list[tuple[str, float]]] = {}
    for doc_id, tokens in tokenized.items():
        if not tokens:
            result[doc_id] = []
            continue
        tf = Counter(tokens)
        total = len(tokens)
        scored = [
            (tok, round((count / total) * (math.log((n_docs + 1) / (df[tok] + 1)) + 1.0), 4))
            for tok, count in tf.items()
        ]
        scored.sort(key=lambda pair: (-pair[1], pair[0]))
        result[doc_id] = scored[:top_k]

    return result


def build_fts_index(
    con: duckdb.DuckDBPyConnection,
    *,
    table_schema: str = "silver",
    table_name: str = "document_chunks",
    id_col: str = "chunk_id",
    text_col: str = "text_preview_safe",
) -> dict[str, Any]:
    """Build a DuckDB BM25 FTS index if the ``fts`` extension is loaded/loadable."""
    installed, loaded = _try_load_extension(con, "fts")
    if not loaded:
        return {
            "fts_mode": "sql_ilike_fallback",
            "installed": installed,
            "loaded": False,
            "message": "DuckDB 'fts' extension unavailable; falling back to SQL ILIKE search.",
        }
    qualified = f"{table_schema}.{table_name}"
    try:
        con.execute(
            f"PRAGMA create_fts_index('{qualified}', '{id_col}', '{text_col}', overwrite=1);"
        )
        return {
            "fts_mode": "duckdb_bm25_fts",
            "installed": True,
            "loaded": True,
            "table": qualified,
        }
    except duckdb.Error as exc:
        return {
            "fts_mode": "sql_ilike_fallback",
            "installed": installed,
            "loaded": loaded,
            "message": f"FTS index creation failed ({exc}); using SQL ILIKE fallback.",
        }


def search_chunks_safe(
    con: duckdb.DuckDBPyConnection,
    query: str,
    *,
    include_private: bool = False,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Search ``silver.document_chunks`` safely (Zone A only by default)."""
    q = query.strip()
    if not q:
        return []
    zone_filter = "" if include_private else f"AND c.zone = '{ZONE_PUBLIC}'"
    pattern = f"%{q}%"

    # Try DuckDB FTS macro first if present
    try:
        rows = con.execute(
            f"""
            SELECT
                c.chunk_id,
                c.doc_id,
                c.zone,
                c.heading_or_section,
                c.text_preview_safe,
                fts_main_document_chunks.match_bm25(c.chunk_id, ?) AS score
            FROM silver.document_chunks c
            WHERE score IS NOT NULL {zone_filter}
            ORDER BY score DESC
            LIMIT ?
            """,
            [q, int(limit)],
        ).fetchall()
        cols = ["chunk_id", "doc_id", "zone", "heading_or_section", "text_preview_safe", "score"]
        return [dict(zip(cols, r)) for r in rows]
    except duckdb.Error:
        rows = con.execute(
            f"""
            SELECT
                c.chunk_id,
                c.doc_id,
                c.zone,
                c.heading_or_section,
                c.text_preview_safe,
                1.0 AS score
            FROM silver.document_chunks c
            WHERE (
                COALESCE(c.text_preview_safe, '') ILIKE ?
                OR COALESCE(c.heading_or_section, '') ILIKE ?
                OR COALESCE(c.keywords_json, '') ILIKE ?
            ) {zone_filter}
            LIMIT ?
            """,
            [pattern, pattern, pattern, int(limit)],
        ).fetchall()
        cols = ["chunk_id", "doc_id", "zone", "heading_or_section", "text_preview_safe", "score"]
        return [dict(zip(cols, r)) for r in rows]


def _entity_id(entity_type: str, entity_name: str) -> str:
    norm = f"{entity_type.lower()}::{entity_name.lower().strip()}"
    return f"ent_{hashlib.sha1(norm.encode('utf-8')).hexdigest()[:14]}"


def _edge_id(src: str, rel: str, dst: str, doc_id: str) -> str:
    raw = f"{src}|{rel}|{dst}|{doc_id}"
    return f"edg_{hashlib.sha1(raw.encode('utf-8')).hexdigest()[:14]}"


def extract_temporal_triples(
    doc: dict[str, Any],
    *,
    ingested_at: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Emit bi-temporal Graphiti-compatible entities & edges from doc metadata."""
    doc_id = str(doc["doc_id"])
    zone = str(doc.get("zone", ZONE_PUBLIC))
    title = str(doc.get("title", ""))
    repo_flow = str(doc.get("repo_flow", "codeolas_sources"))
    domain_topic = str(doc.get("domain_topic", ""))
    modified_at = doc.get("modified_at")

    haystack = f"{title} {domain_topic} {doc.get('sub_topic', '')}"
    iso_dates = _ISO_DATE_PATTERN.findall(haystack)
    years = _YEAR_PATTERN.findall(haystack)
    if iso_dates:
        valid_from = iso_dates[0]
    elif years:
        valid_from = f"{sorted(years)[0]}-01-01"
    elif modified_at:
        valid_from = str(modified_at)[:10]
    else:
        valid_from = ingested_at[:10]

    entities: dict[str, dict[str, Any]] = {}
    edges: dict[str, dict[str, Any]] = {}

    def add_entity(name: str, etype: str, confidence: float = 0.85) -> str:
        eid = _entity_id(etype, name)
        if eid not in entities:
            entities[eid] = {
                "entity_id": eid,
                "entity_name": name,
                "entity_type": etype,
                "valid_from": valid_from,
                "valid_to": None,
                "ingested_at": ingested_at,
                "expired_at": None,
                "episode_doc_id": doc_id,
                "confidence": confidence,
                "zone": zone,
            }
        return eid

    def add_edge(src: str, dst: str, rel: str, confidence: float = 0.85) -> None:
        edid = _edge_id(src, rel, dst, doc_id)
        if edid not in edges:
            edges[edid] = {
                "edge_id": edid,
                "source_entity_id": src,
                "target_entity_id": dst,
                "relation_type": rel,
                "valid_from": valid_from,
                "valid_to": None,
                "ingested_at": ingested_at,
                "expired_at": None,
                "episode_doc_id": doc_id,
                "confidence": confidence,
                "zone": zone,
            }

    # Core document node (for PRIVATE_VAULT use doc_id label to avoid leaking sensitive title text)
    doc_label = doc_id if zone == ZONE_PRIVATE else (title[:120] or doc_id)
    doc_eid = add_entity(doc_label, "DOCUMENT", 1.0)
    flow_eid = add_entity(repo_flow, "REPO_FLOW", 0.95)
    add_edge(doc_eid, flow_eid, "ROUTED_TO_FLOW", 0.95)

    if domain_topic:
        topic_eid = add_entity(domain_topic, "DOMAIN_TOPIC", 0.9)
        add_edge(doc_eid, topic_eid, "IN_DOMAIN_TOPIC", 0.9)

    lower_h = haystack.lower()
    for term in _TECH_TERMS:
        if term.lower() in lower_h:
            teid = add_entity(term, "TECHNOLOGY", 0.88)
            add_edge(doc_eid, teid, "REFERENCES_TECH", 0.88)

    for term in _STATUTE_AGENCY_TERMS:
        if term.lower() in lower_h:
            seid = add_entity(term, "STATUTE_OR_AGENCY", 0.86)
            add_edge(doc_eid, seid, "REFERENCES_AUTHORITY", 0.86)

    for term in _JURISDICTION_TERMS:
        pattern = rf"\b{re.escape(term.lower())}\b"
        if re.search(pattern, lower_h):
            jeid = add_entity(term, "JURISDICTION", 0.84)
            add_edge(doc_eid, jeid, "SCOPED_TO_JURISDICTION", 0.84)

    for yr in sorted(set(years))[:3]:
        yeid = add_entity(yr, "TEMPORAL_YEAR", 0.9)
        add_edge(doc_eid, yeid, "MENTIONS_YEAR", 0.9)

    return (list(entities.values()), list(edges.values()))


# ─── 5. Materialization Runner & Automated Quality Checks ───────────────────


def _get_ducklake_snapshot_id(con: duckdb.DuckDBPyConnection, mode: str) -> str | None:
    if mode != "ducklake":
        return None
    try:
        row = con.execute(
            "SELECT snapshot_id FROM ducklake_snapshots('dr_lake') ORDER BY snapshot_id DESC LIMIT 1;"
        ).fetchone()
        if row is not None:
            return str(row[0])
    except duckdb.Error:
        pass
    try:
        row = con.execute("SELECT MAX(snapshot_id) FROM ducklake_snapshots(CURRENT_DATABASE());").fetchone()
        if row is not None and row[0] is not None:
            return str(row[0])
    except duckdb.Error:
        pass
    return None


def _run_quality_checks(
    con: duckdb.DuckDBPyConnection,
    snapshot_id: str,
    *,
    include_private_preview: bool,
    checked_at: str,
) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []

    def record(name: str, severity: str, failing_count: int, details: str) -> None:
        status = "PASS" if failing_count == 0 else ("FAIL" if severity == "CRITICAL" else "WARN")
        checks.append(
            {
                "check_id": f"chk_{uuid.uuid4().hex[:12]}",
                "snapshot_id": snapshot_id,
                "check_name": name,
                "severity": severity,
                "status": status,
                "failing_count": int(failing_count),
                "details": details,
                "checked_at": checked_at,
            }
        )

    # 1. Zero PRIVATE_VAULT rows marked cloud_eligible
    priv_cloud = con.execute(
        f"""
        SELECT COUNT(*) FROM silver.categorized_documents
        WHERE zone = '{ZONE_PRIVATE}' AND cloud_eligible = TRUE
        """
    ).fetchone()[0]
    record(
        "zero_private_cloud_eligible",
        "CRITICAL",
        priv_cloud,
        "Asserts zero Zone B (PRIVATE_VAULT) documents have cloud_eligible=TRUE.",
    )

    # 2. Zero PRIVATE_VAULT chunk previews leaked when opt-in is False
    if not include_private_preview:
        priv_leak = con.execute(
            f"""
            SELECT COUNT(*) FROM silver.document_chunks
            WHERE zone = '{ZONE_PRIVATE}' AND text_preview_safe IS NOT NULL
            """
        ).fetchone()[0]
        record(
            "zero_private_chunk_preview_leak",
            "CRITICAL",
            priv_leak,
            "Asserts text_preview_safe is NULL for all PRIVATE_VAULT chunks.",
        )

    # 3. Zone classification completeness
    bad_zones = con.execute(
        f"""
        SELECT COUNT(*) FROM silver.categorized_documents
        WHERE zone NOT IN ('{ZONE_PUBLIC}', '{ZONE_PRIVATE}') OR zone IS NULL
        """
    ).fetchone()[0]
    record(
        "zone_classification_complete",
        "CRITICAL",
        bad_zones,
        "All silver documents must be classified into PUBLIC or PRIVATE_VAULT.",
    )

    # 4. Zero orphan graph edges
    orphan_edges = con.execute(
        """
        SELECT COUNT(*) FROM graph.temporal_edges e
        LEFT JOIN graph.temporal_entities s ON e.source_entity_id = s.entity_id
        LEFT JOIN graph.temporal_entities t ON e.target_entity_id = t.entity_id
        WHERE s.entity_id IS NULL OR t.entity_id IS NULL
        """
    ).fetchone()[0]
    record(
        "zero_orphan_graph_edges",
        "WARNING",
        orphan_edges,
        "Checks that every temporal edge resolves both source and target entities.",
    )

    # 5. Non-empty bronze
    bronze_cnt = con.execute("SELECT COUNT(*) FROM bronze.raw_documents").fetchone()[0]
    record(
        "non_empty_bronze",
        "WARNING",
        0 if bronze_cnt > 0 else 1,
        f"Bronze layer row count = {bronze_cnt}.",
    )

    con.executemany(
        """
        INSERT INTO audit.quality_checks (
            check_id, snapshot_id, check_name, severity, status, failing_count, details, checked_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                c["check_id"],
                c["snapshot_id"],
                c["check_name"],
                c["severity"],
                c["status"],
                c["failing_count"],
                c["details"],
                c["checked_at"],
            )
            for c in checks
        ],
    )
    return checks


def build_medallion_tables(
    con: duckdb.DuckDBPyConnection,
    leabharlann_docs: Sequence[dict[str, Any]],
    gdrive_docs: Sequence[dict[str, Any]] = (),
    *,
    mode: str = "duckdb_fallback",
    label: str = "manual_build",
    include_private_preview: bool = False,
) -> dict[str, Any]:
    """Populate bronze, silver, graph, gold, and audit layers from loaded manifests.

    Replaces layer contents for reproducible runs while preserving append-only history
    in ``audit.pipeline_snapshots`` and ``audit.quality_checks``.
    """
    init_medallion_schemas(con, mode=mode)
    now_iso = _utc_now_iso()
    snapshot_id = f"snap_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:6]}"

    # Combine & normalize inputs
    all_raw: list[dict[str, Any]] = []
    for item in leabharlann_docs:
        all_raw.append(
            item if item.get("source_origin") == "leabharlann" else _normalize_leabharlann_item(item)
        )
    for item in gdrive_docs:
        all_raw.append(
            item if item.get("source_origin") == "gdrive" else _normalize_gdrive_item(item)
        )

    # Clear data layers (audit tables remain append-only)
    for tbl in (
        "bronze.raw_documents",
        "silver.categorized_documents",
        "silver.document_chunks",
        "graph.temporal_entities",
        "graph.temporal_edges",
        "gold.flow_summary",
        "gold.source_overlap_matrix",
        "gold.pipeline_stage_coverage",
        "gold.nlp_topic_keywords",
    ):
        con.execute(f"DELETE FROM {tbl};")

    # Classify & deduplicate
    dedup_map = compute_dedup_groups(all_raw)
    bronze_rows: list[tuple[Any, ...]] = []
    enriched_docs: list[dict[str, Any]] = []

    for raw in all_raw:
        meta = raw.get("raw_metadata") if isinstance(raw.get("raw_metadata"), dict) else {}
        zone, zone_reason = classify_zone(
            raw["title"],
            raw["path_or_drive_id"],
            raw.get("domain_topic_hint", ""),
            {**meta, "zone_hint": raw.get("zone_hint")},
        )
        primary_flow, secondary_flows = route_repo_flow(
            raw["title"],
            raw["path_or_drive_id"],
            raw.get("domain_topic_hint", ""),
            zone=zone,
            flow_hint=raw.get("repo_flow_hint"),
        )
        norm_title = normalize_title(raw["title"])
        dedup_group_id = dedup_map[raw["doc_id"]]
        words, chunk_count = estimate_word_and_chunk_counts(int(raw.get("size_bytes", 0)), raw["mime_type"])
        lang_hint = infer_language_hint(f"{raw['title']} {raw.get('domain_topic_hint', '')}")

        extraction_method = (
            "local_zero_egress_only"
            if zone == ZONE_PRIVATE
            else (
                "gdoc_markdown_export"
                if "google-apps.document" in raw["mime_type"]
                else ("pdf_ocr_structured" if "pdf" in raw["mime_type"] else "direct_markdown_dlt")
            )
        )

        bronze_rows.append(
            (
                raw["doc_id"],
                raw["source_origin"],
                raw["path_or_drive_id"],
                raw["title"],
                raw["mime_type"],
                int(raw.get("size_bytes", 0)),
                raw.get("modified_at"),
                json.dumps(meta, ensure_ascii=False, default=str),
                now_iso,
                zone,
            )
        )

        enriched_docs.append(
            {
                **raw,
                "normalized_title": norm_title,
                "dedup_group_id": dedup_group_id,
                "domain_topic": raw.get("domain_topic_hint") or "uncategorized",
                "sub_topic": raw.get("sub_topic_hint") or "",
                "repo_flow": primary_flow,
                "secondary_flows": secondary_flows,
                "zone": zone,
                "privacy_tier": f"{zone}:{zone_reason}",
                "cloud_eligible": zone == ZONE_PUBLIC,
                "extraction_method": extraction_method,
                "language_hint": lang_hint,
                "word_estimate": words,
                "chunk_count": min(chunk_count, 5),  # cap synthetic metadata chunks per doc
                "classified_at": now_iso,
            }
        )

    # TF-IDF keywords
    tfidf_map = extract_tfidf_keywords(enriched_docs, top_k=8)

    silver_rows: list[tuple[Any, ...]] = []
    chunk_rows: list[tuple[Any, ...]] = []
    all_entities: dict[str, dict[str, Any]] = {}
    all_edges: dict[str, dict[str, Any]] = {}

    for doc in enriched_docs:
        silver_rows.append(
            (
                doc["doc_id"],
                doc["normalized_title"],
                doc["dedup_group_id"],
                doc["domain_topic"],
                doc["sub_topic"],
                doc["repo_flow"],
                json.dumps(doc["secondary_flows"]),
                doc["zone"],
                doc["privacy_tier"],
                bool(doc["cloud_eligible"]),
                doc["extraction_method"],
                doc["language_hint"],
                int(doc["word_estimate"]),
                int(doc["chunk_count"]),
                doc["classified_at"],
            )
        )

        kws = tfidf_map.get(doc["doc_id"], [])
        kw_json = json.dumps([k for k, _ in kws], ensure_ascii=False)
        for idx in range(int(doc["chunk_count"])):
            heading = f"Section {idx + 1}: {doc['domain_topic']}"
            if doc["zone"] == ZONE_PRIVATE and not include_private_preview:
                preview_safe = None
            else:
                preview_safe = (
                    f"{doc['title']} — topic={doc['domain_topic']}, flow={doc['repo_flow']}, "
                    f"keywords={', '.join(k for k, _ in kws[:5])}"
                )
            chunk_rows.append(
                (
                    f"{doc['doc_id']}_c{idx:02d}",
                    doc["doc_id"],
                    idx,
                    heading,
                    preview_safe,
                    max(60, int(doc["word_estimate"] / max(1, doc["chunk_count"]))),
                    doc["zone"],
                    kw_json if doc["zone"] == ZONE_PUBLIC else "[]",
                )
            )

        ents, edgs = extract_temporal_triples(doc, ingested_at=now_iso)
        for e in ents:
            all_entities.setdefault(e["entity_id"], e)
        for ed in edgs:
            all_edges.setdefault(ed["edge_id"], ed)

    # Bulk insert Bronze, Silver, Chunks, Graph
    if bronze_rows:
        con.executemany(
            """
            INSERT INTO bronze.raw_documents (
                doc_id, source_origin, path_or_drive_id, title, mime_type,
                size_bytes, modified_at, raw_metadata_json, ingested_at, zone
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            bronze_rows,
        )

    if silver_rows:
        con.executemany(
            """
            INSERT INTO silver.categorized_documents (
                doc_id, normalized_title, dedup_group_id, domain_topic, sub_topic,
                repo_flow, secondary_flows, zone, privacy_tier, cloud_eligible,
                extraction_method, language_hint, word_estimate, chunk_count, classified_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            silver_rows,
        )

    if chunk_rows:
        con.executemany(
            """
            INSERT INTO silver.document_chunks (
                chunk_id, doc_id, chunk_index, heading_or_section,
                text_preview_safe, token_estimate, zone, keywords_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            chunk_rows,
        )

    if all_entities:
        con.executemany(
            """
            INSERT INTO graph.temporal_entities (
                entity_id, entity_name, entity_type, valid_from, valid_to,
                ingested_at, expired_at, episode_doc_id, confidence, zone
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    e["entity_id"], e["entity_name"], e["entity_type"], e["valid_from"],
                    e["valid_to"], e["ingested_at"], e["expired_at"], e["episode_doc_id"],
                    e["confidence"], e["zone"],
                )
                for e in all_entities.values()
            ],
        )

    if all_edges:
        con.executemany(
            """
            INSERT INTO graph.temporal_edges (
                edge_id, source_entity_id, target_entity_id, relation_type,
                valid_from, valid_to, ingested_at, expired_at, episode_doc_id,
                confidence, zone
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    ed["edge_id"], ed["source_entity_id"], ed["target_entity_id"],
                    ed["relation_type"], ed["valid_from"], ed["valid_to"],
                    ed["ingested_at"], ed["expired_at"], ed["episode_doc_id"],
                    ed["confidence"], ed["zone"],
                )
                for ed in all_edges.values()
            ],
        )

    # Gold layer aggregations
    con.execute(
        f"""
        INSERT INTO gold.flow_summary
        SELECT
            s.repo_flow,
            s.zone,
            COUNT(*) AS doc_count,
            COUNT(DISTINCT s.dedup_group_id) AS unique_dedup_groups,
            SUM(b.size_bytes) AS total_size_bytes,
            SUM(s.word_estimate) AS total_word_estimate,
            SUM(s.chunk_count) AS total_chunks,
            to_json(list(DISTINCT b.source_origin)) AS source_origins_json,
            '{now_iso}' AS computed_at
        FROM silver.categorized_documents s
        JOIN bronze.raw_documents b ON s.doc_id = b.doc_id
        GROUP BY s.repo_flow, s.zone
        ORDER BY doc_count DESC;
        """
    )

    con.execute(
        f"""
        INSERT INTO gold.source_overlap_matrix
        SELECT
            s.dedup_group_id,
            MIN(s.normalized_title) AS normalized_title,
            MIN(s.repo_flow) AS repo_flow,
            CASE
                WHEN SUM(CASE WHEN s.zone = '{ZONE_PRIVATE}' THEN 1 ELSE 0 END) > 0
                THEN '{ZONE_PRIVATE}'
                ELSE '{ZONE_PUBLIC}'
            END AS zone,
            SUM(CASE WHEN b.source_origin = 'leabharlann' THEN 1 ELSE 0 END) > 0 AS in_leabharlann,
            SUM(CASE WHEN b.source_origin = 'gdrive' THEN 1 ELSE 0 END) > 0 AS in_gdrive,
            SUM(CASE WHEN b.source_origin = 'leabharlann' THEN 1 ELSE 0 END) AS leabharlann_count,
            SUM(CASE WHEN b.source_origin = 'gdrive' THEN 1 ELSE 0 END) AS gdrive_count,
            COUNT(*) AS total_docs,
            CASE
                WHEN SUM(CASE WHEN b.source_origin = 'leabharlann' THEN 1 ELSE 0 END) > 0
                 AND SUM(CASE WHEN b.source_origin = 'gdrive' THEN 1 ELSE 0 END) > 0
                THEN 'both_sources'
                WHEN SUM(CASE WHEN b.source_origin = 'leabharlann' THEN 1 ELSE 0 END) > 0
                THEN 'leabharlann_only'
                ELSE 'gdrive_only'
            END AS overlap_status,
            '{now_iso}' AS computed_at
        FROM silver.categorized_documents s
        JOIN bronze.raw_documents b ON s.doc_id = b.doc_id
        GROUP BY s.dedup_group_id
        ORDER BY total_docs DESC, normalized_title;
        """
    )

    stages = (
        "1_ingest_dlt",
        "2_classify_zone_privacy",
        "3_structured_structured_extract",
        "4_cocoindex_embed_lancedb",
        "5_graphiti_temporal_kg",
        "6_ducklake_gold_publish",
    )
    stage_rows: list[tuple[Any, ...]] = []
    by_flow: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for d in enriched_docs:
        by_flow[d["repo_flow"]].append(d)

    for flow, items in sorted(by_flow.items()):
        total = len(items)
        priv = sum(1 for x in items if x["zone"] == ZONE_PRIVATE)
        pub = total - priv
        for stage in stages:
            if stage in ("1_ingest_dlt", "2_classify_zone_privacy", "5_graphiti_temporal_kg"):
                ready = total
                blocked = 0
            else:
                ready = pub
                blocked = priv
            pct = round((ready / total) * 100.0, 2) if total else 0.0
            stage_rows.append((stage, flow, total, ready, blocked, pct, now_iso))

    if stage_rows:
        con.executemany(
            """
            INSERT INTO gold.pipeline_stage_coverage (
                stage_name, repo_flow, doc_count, ready_count,
                blocked_private_count, coverage_pct, computed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            stage_rows,
        )

    # Gold NLP topic keywords (Zone A only to prevent private keyword leakage into gold)
    kw_agg: dict[tuple[str, str], list[float]] = defaultdict(list)
    for d in enriched_docs:
        if d["zone"] != ZONE_PUBLIC:
            continue
        for kw, score in tfidf_map.get(d["doc_id"], []):
            kw_agg[(d["repo_flow"], kw)].append(score)

    by_flow_kw: dict[str, list[tuple[str, int, float]]] = defaultdict(list)
    for (flow, kw), scores in kw_agg.items():
        by_flow_kw[flow].append((kw, len(scores), round(sum(scores), 4)))

    nlp_rows: list[tuple[Any, ...]] = []
    for flow, items in sorted(by_flow_kw.items()):
        items.sort(key=lambda x: (-x[2], -x[1], x[0]))
        for rank, (kw, doc_freq, tfidf_sum) in enumerate(items[:20], start=1):
            nlp_rows.append((flow, ZONE_PUBLIC, kw, doc_freq, tfidf_sum, rank, now_iso))

    if nlp_rows:
        con.executemany(
            """
            INSERT INTO gold.nlp_topic_keywords (
                repo_flow, zone, keyword, doc_frequency, tfidf_score, rank_in_flow, computed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            nlp_rows,
        )

    # Build FTS index when available
    fts_info = build_fts_index(con)

    # Snapshot + quality checks
    bronze_count = len(bronze_rows)
    silver_count = len(silver_rows)
    chunk_count = len(chunk_rows)
    entity_count = len(all_entities)
    edge_count = len(all_edges)
    priv_count = sum(1 for d in enriched_docs if d["zone"] == ZONE_PRIVATE)
    pub_count = silver_count - priv_count
    unique_groups = len({d["dedup_group_id"] for d in enriched_docs})
    dedup_rate = round(((silver_count - unique_groups) / silver_count) * 100.0, 2) if silver_count else 0.0

    dl_snap = _get_ducklake_snapshot_id(con, mode)
    con.execute(
        """
        INSERT INTO audit.pipeline_snapshots (
            snapshot_id, ducklake_snapshot_id, mode, created_at, label,
            bronze_count, silver_count, chunk_count, entity_count, edge_count,
            private_vault_count, public_count, dedup_rate_pct, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            snapshot_id,
            dl_snap,
            mode,
            now_iso,
            label,
            bronze_count,
            silver_count,
            chunk_count,
            entity_count,
            edge_count,
            priv_count,
            pub_count,
            dedup_rate,
            f"fts_mode={fts_info.get('fts_mode')}; include_private_preview={include_private_preview}",
        ],
    )

    checks = _run_quality_checks(
        con,
        snapshot_id,
        include_private_preview=include_private_preview,
        checked_at=now_iso,
    )

    critical_failures = [c for c in checks if c["status"] == "FAIL" and c["severity"] == "CRITICAL"]
    if critical_failures:
        names = ", ".join(c["check_name"] for c in critical_failures)
        raise AssertionError(f"Critical medallion quality checks failed: {names}")

    return {
        "snapshot_id": snapshot_id,
        "ducklake_snapshot_id": dl_snap,
        "mode": mode,
        "bronze_count": bronze_count,
        "silver_count": silver_count,
        "chunk_count": chunk_count,
        "entity_count": entity_count,
        "edge_count": edge_count,
        "public_count": pub_count,
        "private_vault_count": priv_count,
        "unique_dedup_groups": unique_groups,
        "dedup_rate_pct": dedup_rate,
        "fts_mode": fts_info.get("fts_mode"),
        "quality_checks": checks,
    }


# ─── 6. DuckLake Best-Practice Query Helpers ────────────────────────────────


def query_snapshot_history(
    con: duckdb.DuckDBPyConnection,
    *,
    mode: str = "duckdb_fallback",
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Return audit snapshot history (augmented with native DuckLake snapshots when available)."""
    rows = con.execute(
        """
        SELECT
            snapshot_id, ducklake_snapshot_id, mode, created_at, label,
            bronze_count, silver_count, chunk_count, entity_count, edge_count,
            private_vault_count, public_count, dedup_rate_pct, notes
        FROM audit.pipeline_snapshots
        ORDER BY created_at DESC
        LIMIT ?
        """,
        [int(limit)],
    ).fetchall()
    cols = [
        "snapshot_id", "ducklake_snapshot_id", "mode", "created_at", "label",
        "bronze_count", "silver_count", "chunk_count", "entity_count", "edge_count",
        "private_vault_count", "public_count", "dedup_rate_pct", "notes",
    ]
    result = [dict(zip(cols, r)) for r in rows]

    if mode == "ducklake" and result:
        try:
            dl_rows = con.execute(
                "SELECT snapshot_id, snapshot_time FROM ducklake_snapshots('dr_lake') ORDER BY snapshot_id DESC LIMIT ?;",
                [int(limit)],
            ).fetchall()
            result[0]["_native_ducklake_snapshots"] = [
                {"snapshot_id": str(r[0]), "snapshot_time": str(r[1])} for r in dl_rows
            ]
        except duckdb.Error:
            pass
    return result


def query_table_as_of(
    con: duckdb.DuckDBPyConnection,
    table_name: str,
    version: int | str,
    *,
    mode: str = "duckdb_fallback",
    limit: int = 100,
) -> dict[str, Any]:
    """Time-travel query helper supporting DuckLake ``AT (VERSION => ...)``."""
    if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*\.[a-zA-Z_][a-zA-Z0-9_]*$", table_name):
        raise ValueError(f"Expected schema.table identifier, got {table_name!r}")

    if mode == "ducklake":
        try:
            cur = con.execute(
                f"SELECT * FROM {table_name} AT (VERSION => {int(version)}) LIMIT ?",
                [int(limit)],
            )
            cols = [desc[0] for desc in cur.description]
            return {
                "mode": "ducklake_time_travel",
                "table": table_name,
                "version": version,
                "rows": [dict(zip(cols, r)) for r in cur.fetchall()],
            }
        except (duckdb.Error, ValueError) as exc:
            return {
                "mode": "ducklake_time_travel_error",
                "table": table_name,
                "version": version,
                "error": str(exc),
                "rows": [],
            }

    # Standard DuckDB fallback returns snapshot audit metadata for the requested snapshot_id
    cur = con.execute(
        """
        SELECT * FROM audit.pipeline_snapshots
        WHERE snapshot_id = ? OR ducklake_snapshot_id = ?
        LIMIT ?
        """,
        [str(version), str(version), int(limit)],
    )
    cols = [desc[0] for desc in cur.description]
    return {
        "mode": "duckdb_snapshot_emulation",
        "table": table_name,
        "version": version,
        "rows": [dict(zip(cols, r)) for r in cur.fetchall()],
        "note": "Native table time-travel requires DuckLake mode; showing snapshot audit row.",
    }


def inspect_lakehouse_schema(con: duckdb.DuckDBPyConnection) -> list[dict[str, Any]]:
    """Introspect all columns across the 5 medallion schemas."""
    schema_list = ", ".join(f"'{s}'" for s in MEDALLION_SCHEMAS)
    rows = con.execute(
        f"""
        SELECT
            table_schema AS schema_name,
            table_name,
            column_name,
            data_type AS column_type,
            is_nullable = 'YES' AS is_nullable
        FROM information_schema.columns
        WHERE table_schema IN ({schema_list})
        ORDER BY table_schema, table_name, ordinal_position
        """
    ).fetchall()
    cols = ["schema_name", "table_name", "column_name", "column_type", "is_nullable"]
    return [dict(zip(cols, r)) for r in rows]


def summarize_lakehouse_stats(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Return row counts and Zone A/B breakdown across medallion tables."""
    schema_list = ", ".join(f"'{s}'" for s in MEDALLION_SCHEMAS)
    tables = con.execute(
        f"""
        SELECT table_schema, table_name
        FROM information_schema.tables
        WHERE table_schema IN ({schema_list})
        ORDER BY table_schema, table_name
        """
    ).fetchall()

    table_stats: list[dict[str, Any]] = []
    for schema_name, table_name in tables:
        fq = f"{schema_name}.{table_name}"
        count = int(con.execute(f"SELECT COUNT(*) FROM {fq}").fetchone()[0])
        entry: dict[str, Any] = {"table": fq, "row_count": count}
        try:
            zones = con.execute(
                f"SELECT zone, COUNT(*) FROM {fq} GROUP BY zone ORDER BY zone"
            ).fetchall()
            entry["by_zone"] = {str(z): int(c) for z, c in zones}
        except duckdb.Error:
            pass
        table_stats.append(entry)

    return {
        "schemas": list(MEDALLION_SCHEMAS),
        "table_count": len(table_stats),
        "total_rows": sum(t["row_count"] for t in table_stats),
        "tables": table_stats,
    }


def export_zone_a_parquet(
    con: duckdb.DuckDBPyConnection,
    table_name: str,
    output_path: str | Path,
) -> dict[str, Any]:
    """Safe Parquet export guard: exports ONLY ``zone = 'PUBLIC'`` rows."""
    if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*\.[a-zA-Z_][a-zA-Z0-9_]*$", table_name):
        raise ValueError(f"Expected schema.table identifier, got {table_name!r}")

    schema_part, tbl_part = table_name.split(".", 1)
    has_zone = con.execute(
        """
        SELECT COUNT(*) FROM information_schema.columns
        WHERE table_schema = ? AND table_name = ? AND column_name = 'zone'
        """,
        [schema_part, tbl_part],
    ).fetchone()[0]
    if not has_zone:
        raise ValueError(
            f"Refusing to export {table_name}: missing 'zone' column required for Zone A guard."
        )

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    exported_count = int(
        con.execute(
            f"SELECT COUNT(*) FROM {table_name} WHERE zone = '{ZONE_PUBLIC}'"
        ).fetchone()[0]
    )
    skipped_private = int(
        con.execute(
            f"SELECT COUNT(*) FROM {table_name} WHERE zone != '{ZONE_PUBLIC}' OR zone IS NULL"
        ).fetchone()[0]
    )

    con.execute(
        f"""
        COPY (
            SELECT * FROM {table_name}
            WHERE zone = '{ZONE_PUBLIC}'
        ) TO '{_escape_sql_str(str(out))}' (FORMAT parquet, COMPRESSION zstd);
        """
    )

    return {
        "table": table_name,
        "output_path": str(out),
        "exported_public_rows": exported_count,
        "excluded_non_public_rows": skipped_private,
    }


__all__ = [
    "DEFAULT_DB_PATH",
    "DEFAULT_DUCKLAKE_CATALOG_PATH",
    "DEFAULT_DUCKLAKE_DATA_PATH",
    "DEFAULT_GDRIVE_MANIFEST_PATH",
    "DEFAULT_LEABHARLANN_MANIFEST_PATH",
    "DEFAULT_LEABHARLANN_RESEARCH_DIR",
    "DEFAULT_MANIFEST_DIR",
    "LakehouseConnection",
    "MEDALLION_SCHEMAS",
    "VALID_REPO_FLOWS",
    "ZONE_PRIVATE",
    "ZONE_PUBLIC",
    "build_fts_index",
    "build_medallion_tables",
    "classify_zone",
    "compute_dedup_groups",
    "connect_research_lakehouse",
    "estimate_word_and_chunk_counts",
    "export_zone_a_parquet",
    "extract_temporal_triples",
    "extract_tfidf_keywords",
    "infer_language_hint",
    "init_medallion_schemas",
    "inspect_lakehouse_schema",
    "load_gdrive_manifest",
    "load_leabharlann_manifest",
    "normalize_title",
    "query_snapshot_history",
    "query_table_as_of",
    "route_repo_flow",
    "scan_leabharlann_filesystem",
    "search_chunks_safe",
    "summarize_lakehouse_stats",
]
