"""Gemini Deep Research filesystem DLT source (`.docx`, `.pdf`, `.md`).

Ingests Gemini Deep Research exports from Google Docs (`stedding/deep_research/`),
tracked public reports (`docs/research/deep_research/`), and the read-only
`leabharlann/gemini_deep_research/` archive into 4 normalized DuckLake tables:
  1. `deep_research_documents`  — 1 row per file with taxonomy, intent, temporal anchors & Markdown
  2. `deep_research_sections`   — heading-scoped sections & GFM tables
  3. `deep_research_citations`  — deduplicated hyperlinks + numbered `Works cited` URLs
  4. `deep_research_work_items` — extracted actionable engineering vs context-only items

Also retains backwards-compatible `all_documents`, `pdf_documents`, `word_documents`,
and `extraction_metadata` resources.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import dlt
import structlog

from cianfhoghlaim.dlt_common.project_taxonomy import (
    classify_research_document,
    detect_retired_references,
)

from ._citation_extractor import extract_citations
from ._scanner import (
    PathGrammar,
    extract_content,
    scan_directory,
)

logger = structlog.get_logger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_STEDDING_DEEP_RESEARCH_PATH = Path(
    os.environ.get(
        "CIANFHOGHLAIM_DEEP_RESEARCH_PATH",
        str(REPO_ROOT / "stedding" / "deep_research"),
    )
)

_DOCS_GEMINI_PATH = REPO_ROOT / "docs" / "gemini_deep_research"

DEFAULT_GEMINI_PATH = Path(
    os.environ.get(
        "AUTHOR_ARCHIVE_GEMINI_PATH",
        str(
            _DOCS_GEMINI_PATH
            if _DOCS_GEMINI_PATH.is_dir()
            else (REPO_ROOT.parent / "leabharlann" / "gemini_deep_research")
        ),
    )
)

DEFAULT_LAKEHOUSE_SOURCE_PATHS: tuple[Path, ...] = (
    DEFAULT_GEMINI_PATH,
    DEFAULT_STEDDING_DEEP_RESEARCH_PATH,
)

DEFAULT_DEEP_RESEARCH_DUCKDB = (
    REPO_ROOT / "stedding" / "lakehouse" / "cianfhoghlaim_research.duckdb"
)

GEMINI_DOMAINS: set[str] = {
    "culture",
    "law",
    "medical",
    "politics",
    "technology",
    "other",
    "identity",
    "education",
    "policing_defence",
    "infrastructure",
}

_OFFICIAL_HOST_HINTS = (".gov.uk", ".gov.ie", ".police.uk", ".parliament.uk", ".oireachtas.ie", ".senedd.", ".nisra.gov.uk", ".ico.org.uk", ".europa.eu")
_GAELIC_FADA_CHARS = frozenset("áéíóúÁÉÍÓÚ")


def _gemini_grammar(base_path: Path) -> PathGrammar:
    subject_paths: dict[str, Path] = {}
    if base_path.exists():
        for child in base_path.iterdir():
            if child.is_dir():
                subject_paths[child.name] = child
    return PathGrammar(
        subject_paths=subject_paths,
        course_code_pattern=None,
    )


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:64]


def _extract_sections_from_markdown(
    document_id: str,
    file_name: str,
    markdown: str,
    precomputed_sections: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Produce normalized `deep_research_sections` rows for `.docx` or `.pdf`/`.md`."""
    if precomputed_sections:
        out: list[dict[str, Any]] = []
        for s in precomputed_sections:
            idx = int(s.get("section_index", len(out)))
            out.append(
                {
                    "section_id": f"{document_id}::sec_{idx:03d}",
                    "document_id": document_id,
                    "file_name": file_name,
                    "section_index": idx,
                    "heading_level": int(s.get("heading_level", 1)),
                    "heading_path": str(s.get("heading_path", "")),
                    "section_title": str(s.get("title", "")),
                    "markdown_body": str(s.get("markdown_body", "")),
                    "has_table": bool(s.get("has_table", False)),
                    "char_count": len(str(s.get("markdown_body", ""))),
                }
            )
        return out

    # Split PDF / Markdown text into logical sections by heading or page blocks
    blocks = [b.strip() for b in re.split(r"\n{2,}", markdown) if b.strip()]
    sections: list[dict[str, Any]] = []
    chunk_size = 8
    for i in range(0, len(blocks), chunk_size):
        group = blocks[i : i + chunk_size]
        body = "\n\n".join(group)
        first_line = group[0].splitlines()[0][:140]
        sec_idx = i // chunk_size
        sections.append(
            {
                "section_id": f"{document_id}::sec_{sec_idx:03d}",
                "document_id": document_id,
                "file_name": file_name,
                "section_index": sec_idx,
                "heading_level": 2 if sec_idx > 0 else 1,
                "heading_path": first_line,
                "section_title": first_line,
                "markdown_body": body,
                "has_table": "| --- |" in body,
                "char_count": len(body),
            }
        )
    return sections


def _extract_work_items(
    *,
    document_id: str,
    file_name: str,
    classification: dict[str, Any],
    sections: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Derive structured work items from roadmap/architecture headings & taxonomy."""
    requires_code = bool(classification["requires_code_change"])
    epic_id = str(classification["reconciled_epic_id"])
    quadrant = str(classification["primary_quadrant"])
    items: list[dict[str, Any]] = []

    action_keywords = (
        "stage",
        "phase",
        "pipeline",
        "stack",
        "architecture",
        "implementation",
        "playbook",
        "schema",
        "re-architecting",
        "migration",
        "deployment",
        "integration",
        "forensics",
        "ontology",
    )

    for sec in sections:
        title = sec.get("section_title", "").strip()
        if not title or title.lower() == "works cited":
            continue
        if any(kw in title.lower() for kw in action_keywords) or not requires_code:
            wid = hashlib.sha256(f"{document_id}:{title}".encode()).hexdigest()[:16]
            layer = _infer_component_layer(f"{title}\n{sec.get('markdown_body', '')[:500]}")
            items.append(
                {
                    "work_item_id": wid,
                    "document_id": document_id,
                    "file_name": file_name,
                    "title": title[:180],
                    "requires_code_change": requires_code and layer != "policy_or_context_only",
                    "component_layer": layer,
                    "primary_quadrant": quadrant,
                    "reconciled_epic_id": epic_id,
                    "plan_status": "draft_ready" if requires_code else "context_only",
                    "rationale": sec.get("markdown_body", "")[:320].replace("\n", " "),
                }
            )
            if len(items) >= 8:
                break

    if not items:
        wid = hashlib.sha256(f"{document_id}:overview".encode()).hexdigest()[:16]
        items.append(
            {
                "work_item_id": wid,
                "document_id": document_id,
                "file_name": file_name,
                "title": f"Synthesize & index {file_name}",
                "requires_code_change": requires_code,
                "component_layer": "dlt_source" if requires_code else "policy_or_context_only",
                "primary_quadrant": quadrant,
                "reconciled_epic_id": epic_id,
                "plan_status": "draft_ready" if requires_code else "context_only",
                "rationale": f"Primary quadrant: {quadrant} ({classification['research_intent']}).",
            }
        )
    return items


def _infer_component_layer(text: str) -> str:
    low = text.lower()
    if any(k in low for k in ("bonneagar", "compose.yaml", "navidrome", "pangolin", "browser")):
        return "bonneagar_stack"
    if any(k in low for k in ("structured", "schema", "ontology")):
        return "structured_schema"
    if any(k in low for k in ("cocoindex", "lancedb", "vector", "embedding")):
        return "cocoindex_flow"
    if any(k in low for k in ("dagster", "orchestration", "sensor")):
        return "dagster_asset"
    if any(k in low for k in ("adk", "antigravity", "agent", "mcp")):
        return "agent_adk_or_antigravity"
    if any(k in low for k in ("tanstack", "convex", "web/", "marimo", "reader")):
        return "web_surface"
    if any(k in low for k in ("dlt", "ducklake", "duckdb", "pipeline", "ingest")):
        return "dlt_source"
    return "policy_or_context_only"


def _parse_markdown_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Extract simple YAML frontmatter key/value pairs from `gdrive_sync.py` Markdown."""
    if not text.startswith("---\n"):
        return {}, text
    end_idx = text.find("\n---\n", 4)
    if end_idx == -1:
        return {}, text
    meta: dict[str, str] = {}
    for line in text[4:end_idx].splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        key = k.strip()
        if key:
            meta[key] = v.strip().strip('"').strip("'")
    return meta, text[end_idx + 5 :]


def _is_excluded_research_path(path: Path) -> bool:
    """Skip generated artifacts like `compiled_plans/` and `.gdrive_manifest.json`."""
    if path.name == ".gdrive_manifest.json":
        return True
    return "compiled_plans" in path.parts


def _load_gdrive_manifest_index(base_path: Path) -> dict[str, dict[str, str]]:
    """Index `.gdrive_manifest.json` entries by resolved path, filename, and sha256.

    Used to backfill `gdrive_doc_id`, `gdrive_title`, `gdrive_modified_time`, and
    `gdrive_url` for `.docx`-fallback exports that cannot carry YAML frontmatter.
    """
    candidates = [
        base_path / "gdrive_exports" / ".gdrive_manifest.json",
        base_path / ".gdrive_manifest.json",
    ]
    index: dict[str, dict[str, str]] = {}
    for manifest_path in candidates:
        if not manifest_path.is_file():
            continue
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("gdrive_manifest_read_failed", path=str(manifest_path), error=str(exc))
            continue
        docs = data.get("docs") if isinstance(data, dict) else None
        if not isinstance(docs, dict):
            continue
        for doc_id, meta in docs.items():
            if not isinstance(meta, dict):
                continue
            entry = {
                "gdrive_doc_id": str(meta.get("doc_id") or doc_id),
                "gdrive_title": str(meta.get("title") or ""),
                "gdrive_modified_time": str(meta.get("modified_time") or ""),
                "gdrive_url": str(meta.get("web_view_link") or ""),
            }
            local_path_raw = str(meta.get("local_path") or "").strip()
            if local_path_raw:
                lp = Path(local_path_raw)
                index[f"path:{lp.resolve()}"] = entry
                index[f"name:{lp.name}"] = entry
            sha = str(meta.get("sha256") or "").strip().lower()
            if sha:
                index[f"sha:{sha}"] = entry
    return index


def _lookup_manifest_entry(
    path: Path,
    file_hash: str,
    manifest_index: dict[str, dict[str, str]] | None,
) -> dict[str, str]:
    """Return matching manifest metadata for a Drive-exported file, or `{}`."""
    if not manifest_index:
        return {}
    return (
        manifest_index.get(f"path:{path.resolve()}")
        or manifest_index.get(f"sha:{file_hash.lower()}")
        or manifest_index.get(f"name:{path.name}")
        or {}
    )


def _build_document_bundle(
    row: dict[str, Any],
    base_path: Path,
    grammar: PathGrammar,
    *,
    origin_surface: str,
    manifest_index: dict[str, dict[str, str]] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Extract Markdown, citations, taxonomy, sections, and work items for one export."""
    path = Path(row["file_path"])
    file_hash = str(row["file_hash"])
    enriched = extract_content(row, base_path, grammar)
    extraction = enriched.get("extraction") or {}
    raw_markdown = str(extraction.get("full_text") or "")
    frontmatter: dict[str, str] = {}
    if path.suffix.lower() == ".md":
        frontmatter, markdown = _parse_markdown_frontmatter(raw_markdown)
    else:
        markdown = raw_markdown
    manifest_meta = _lookup_manifest_entry(path, file_hash, manifest_index)
    gdrive_doc_id = frontmatter.get("gdrive_doc_id") or manifest_meta.get("gdrive_doc_id", "")
    gdrive_title = frontmatter.get("gdrive_title") or manifest_meta.get("gdrive_title", "")
    gdrive_url = frontmatter.get("gdrive_url") or manifest_meta.get("gdrive_url", "")
    gdrive_modified_time = frontmatter.get("gdrive_modified_time") or manifest_meta.get(
        "gdrive_modified_time", ""
    )
    cites = extract_citations(path)
    cited_urls = cites.get("cited_urls", [])
    heading = (
        gdrive_title
        or cites.get("first_page_heading")
        or path.stem
    )
    effective_origin = frontmatter.get("origin_surface") or origin_surface

    classification = classify_research_document(
        title=heading, text=markdown, file_name=path.name
    ).to_dict()
    retired = [r.to_dict() for r in detect_retired_references(markdown)]

    doc_id = f"dr_{file_hash[:16]}"
    privacy_tier = "zero_egress_stedding" if "stedding" in path.parts else "public_tracked"
    from cianfhoghlaim.dlt_common.modality_substrate import classify_clearance_and_domains

    clearance_zone_enum, _clearance_reason, _domains = classify_clearance_and_domains(
        path, title=heading, text_sample=markdown[:2500]
    )
    category_folder = (
        path.parent.name
        if path.parent.name in GEMINI_DOMAINS
        else (
            next((p for p in path.parts if p in GEMINI_DOMAINS), "other")
        )
    )
    now = datetime.now(UTC).isoformat()

    sections = _extract_sections_from_markdown(
        doc_id,
        path.name,
        markdown,
        precomputed_sections=extraction.get("sections"),
    )
    work_items = _extract_work_items(
        document_id=doc_id,
        file_name=path.name,
        classification=classification,
        sections=sections,
    )

    citation_rows: list[dict[str, Any]] = []
    for c in cited_urls:
        url = c.url
        host = (urlparse(url).hostname or "").lower()
        cid = hashlib.sha256(f"{doc_id}:{url}".encode()).hexdigest()[:20]
        citation_rows.append(
            {
                "citation_id": cid,
                "document_id": doc_id,
                "file_name": path.name,
                "citation_number": c.citation_number,
                "url": url,
                "domain_host": host,
                "title_or_anchor": c.anchor_text,
                "extraction_method": c.source,
                "section_heading": c.section_heading,
                "is_github_self_ref": "github.com/cianfhoghlaim" in url.lower(),
                "is_official_gov_or_statute": any(h in host for h in _OFFICIAL_HOST_HINTS),
            }
        )

    doc_row = {
        "document_id": doc_id,
        "file_hash": file_hash,
        "slug": _slugify(path.stem),
        "file_name": path.name,
        "file_path": str(path),
        "source_format": path.suffix.lower().lstrip("."),
        "file_size_bytes": int(row.get("file_size", 0)),
        "origin_surface": effective_origin,
        "gdrive_doc_id": gdrive_doc_id,
        "gdrive_url": gdrive_url,
        "gdrive_modified_time": gdrive_modified_time,
        "privacy_tier": privacy_tier,
        "clearance_zone": clearance_zone_enum.value,
        "category_folder": category_folder,
        "title": heading[:240],
        "research_intent": classification["research_intent"],
        "secondary_intents_json": json.dumps(classification["secondary_intents"]),
        "primary_quadrant": classification["primary_quadrant"],
        "secondary_quadrants_json": json.dumps(classification["secondary_quadrants"]),
        "assigned_teams_json": json.dumps(classification["assigned_teams"]),
        "jurisdictions_json": json.dumps(classification["jurisdictions"]),
        "taxonomy_tags_json": json.dumps(classification["taxonomy_tags"]),
        "reconciled_epic_id": classification["reconciled_epic_id"],
        "requires_code_change": classification["requires_code_change"],
        "temporal_anchors_json": json.dumps(classification["temporal_anchors"]),
        "stale_refs_json": json.dumps(retired),
        "stale_ref_count": len(retired),
        "char_count": len(markdown),
        "table_count": int(extraction.get("table_count", 0)),
        "section_count": len(sections),
        "citation_count": len(citation_rows),
        "media_count": int(extraction.get("media_count", 0)),
        "fada_count": sum(1 for ch in markdown if ch in _GAELIC_FADA_CHARS),
        "modified_at": row.get("modified_at"),
        "ingested_at": now,
        "markdown_text": markdown,
    }
    return doc_row, sections, citation_rows, work_items


@dlt.source(name="deep_research_lakehouse")
def deep_research_lakehouse_source(
    base_path: str | Path = DEFAULT_STEDDING_DEEP_RESEARCH_PATH,
    *,
    base_paths: list[str | Path] | tuple[str | Path, ...] | None = None,
    origin_surface: str = "gemini_web_google_docs_export",
    max_files: int | None = None,
    skip_hashes: set[str] | None = None,
):
    """Canonical 4-table DLT source for `.docx`, `.pdf`, and `.md` Deep Research exports.

    Supports single-root (`base_path=...`) or multi-root (`base_paths=[...]`)
    SHA-256 deduplicated ingestion with incremental `skip_hashes`.
    """
    roots = [Path(p) for p in base_paths] if base_paths is not None else [Path(base_path)]
    seen_hashes: set[str] = set(skip_hashes or ())
    bundles: list[tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]] = []

    for root in roots:
        if not root.exists():
            continue
        grammar = _gemini_grammar(root)
        manifest_index = _load_gdrive_manifest_index(root)
        root_origin = (
            "docs_gemini_deep_research"
            if ("docs" in root.parts and "gemini_deep_research" in root.parts)
            else origin_surface
        )
        for raw_row in scan_directory(
            base_path=root,
            grammar=grammar,
            account="gemini_deep_research",
            file_types=["word", "pdf", "text"],
            max_files=max_files,
        ):
            file_path = Path(raw_row["file_path"])
            if _is_excluded_research_path(file_path) or file_path.name.lower() == "readme.md":
                continue
            fhash = str(raw_row.get("file_hash") or "")
            if fhash and fhash in seen_hashes:
                continue
            if fhash:
                seen_hashes.add(fhash)
            bundles.append(
                _build_document_bundle(
                    raw_row,
                    root,
                    grammar,
                    origin_surface=root_origin,
                    manifest_index=manifest_index,
                )
            )

    @dlt.resource(
        name="deep_research_documents",
        write_disposition="merge",
        primary_key=["file_hash"],
    )
    def deep_research_documents() -> Iterator[dict[str, Any]]:
        for doc_row, _, _, _ in bundles:
            yield doc_row

    @dlt.resource(
        name="deep_research_sections",
        write_disposition="merge",
        primary_key=["section_id"],
    )
    def deep_research_sections() -> Iterator[dict[str, Any]]:
        for _, secs, _, _ in bundles:
            yield from secs

    @dlt.resource(
        name="deep_research_citations",
        write_disposition="merge",
        primary_key=["citation_id"],
    )
    def deep_research_citations() -> Iterator[dict[str, Any]]:
        for _, _, cites, _ in bundles:
            yield from cites

    @dlt.resource(
        name="deep_research_work_items",
        write_disposition="merge",
        primary_key=["work_item_id"],
    )
    def deep_research_work_items() -> Iterator[dict[str, Any]]:
        for _, _, _, items in bundles:
            yield from items

    return (
        deep_research_documents,
        deep_research_sections,
        deep_research_citations,
        deep_research_work_items,
    )


# ============================================================================
# Backwards-compatible `author_archive_gemini` source (supports .docx + .pdf)
# ============================================================================


@dlt.source(name="author_archive_gemini")
def gemini_deep_research_source(
    base_path: str | Path = DEFAULT_GEMINI_PATH,
    max_files: int | None = None,
    include_extraction: bool = False,
    include_citations: bool = True,
    run_structured_extraction: bool = False,
):
    """Legacy-compatible DLT source upgraded to support both `.pdf` and `.docx`."""
    base_path = Path(base_path)
    grammar = _gemini_grammar(base_path)

    def _yield_with_citations(rows: Iterator[dict[str, Any]]) -> Iterator[dict[str, Any]]:
        for row in rows:
            if include_citations and row.get("file_type") in {"pdf", "word", "text"}:
                try:
                    citation = extract_citations(Path(row["file_path"]))
                    row["gemini_citations"] = [
                        {
                            "url": c.url,
                            "anchor_text": c.anchor_text,
                            "source": c.source,
                        }
                        for c in citation.get("cited_urls", [])
                    ]
                    row["gemini_citation_count"] = citation.get("citation_count", 0)
                    row["gemini_first_page_heading"] = citation.get("first_page_heading", "")
                except (OSError, ValueError, RuntimeError) as exc:
                    logger.debug("gemini_citation_extract_failed", path=row.get("file_path"), error=str(exc))
                    row["gemini_citations"] = []
                    row["gemini_citation_count"] = 0
                    row["gemini_first_page_heading"] = ""
            else:
                row.setdefault("gemini_citations", [])
                row.setdefault("gemini_citation_count", 0)
                row.setdefault("gemini_first_page_heading", "")
            yield row

    @dlt.resource(
        name="all_documents",
        write_disposition="merge",
        primary_key=["file_hash"],
    )
    def all_documents() -> Iterator[dict[str, Any]]:
        yield from _yield_with_citations(
            scan_directory(
                base_path=base_path,
                grammar=grammar,
                account="gemini_deep_research",
                max_files=max_files,
            )
        )

    @dlt.resource(
        name="pdf_documents",
        write_disposition="merge",
        primary_key=["file_hash"],
    )
    def pdf_documents() -> Iterator[dict[str, Any]]:
        for row in _yield_with_citations(
            scan_directory(
                base_path=base_path,
                grammar=grammar,
                account="gemini_deep_research",
                file_types=["pdf"],
                max_files=max_files,
            )
        ):
            if include_extraction:
                row = extract_content(row, base_path, grammar)
            yield row

    @dlt.resource(
        name="word_documents",
        write_disposition="merge",
        primary_key=["file_hash"],
    )
    def word_documents() -> Iterator[dict[str, Any]]:
        for row in _yield_with_citations(
            scan_directory(
                base_path=base_path,
                grammar=grammar,
                account="gemini_deep_research",
                file_types=["word"],
                max_files=max_files,
            )
        ):
            if include_extraction:
                row = extract_content(row, base_path, grammar)
            yield row

    return (all_documents, pdf_documents, word_documents)


def run_deep_research_ingestion(
    *,
    base_path: str | Path = DEFAULT_STEDDING_DEEP_RESEARCH_PATH,
    base_paths: list[str | Path] | tuple[str | Path, ...] | None = None,
    duckdb_path: str | Path = DEFAULT_DEEP_RESEARCH_DUCKDB,
    dataset_name: str = "deep_research",
    max_files: int | None = None,
    incremental_skip: bool = True,
) -> dict[str, Any]:
    """Run the 4-table Deep Research ingestion into DuckDB / DuckLake.

    Intentionally targets a local DuckDB path (read back immediately below with
    ``duckdb.connect(..., read_only=True)`` and isolated from remote vaults).
    Override the default path with ``DEEP_RESEARCH_DUCKDB_PATH``.
    """
    import duckdb

    env_override = os.environ.get("DEEP_RESEARCH_DUCKDB_PATH")
    resolved_path = env_override if (env_override and Path(duckdb_path) == Path(DEFAULT_DEEP_RESEARCH_DUCKDB)) else duckdb_path
    db_path = Path(resolved_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    skip_hashes: set[str] = set()
    if incremental_skip and db_path.is_file():
        try:
            with duckdb.connect(str(db_path), read_only=True) as con:
                has_tbl = con.execute(
                    "SELECT COUNT(*) FROM information_schema.tables "
                    "WHERE table_schema = ? AND table_name = 'deep_research_documents'",
                    [dataset_name],
                ).fetchone()[0]
                if has_tbl:
                    skip_hashes = {
                        str(r[0])
                        for r in con.execute(
                            f"SELECT file_hash FROM {dataset_name}.deep_research_documents"
                        ).fetchall()
                        if r[0]
                    }
        except Exception as exc:
            logger.debug("deep_research_skip_hash_load_failed", error=str(exc))

    pipeline = dlt.pipeline(
        pipeline_name="cianfhoghlaim_deep_research",
        pipelines_dir=str(db_path.parent / ".dlt_pipelines"),
        destination=dlt.destinations.duckdb(str(db_path)),
        dataset_name=dataset_name,
    )
    load_info = pipeline.run(
        deep_research_lakehouse_source(
            base_path=base_path,
            base_paths=base_paths,
            max_files=max_files,
            skip_hashes=skip_hashes if incremental_skip else None,
        )
    )

    with duckdb.connect(str(db_path), read_only=True) as con:
        counts = {
            tbl: con.execute(f"SELECT COUNT(*) FROM {dataset_name}.{tbl}").fetchone()[0]
            for tbl in (
                "deep_research_documents",
                "deep_research_sections",
                "deep_research_citations",
                "deep_research_work_items",
            )
        }
    return {
        "duckdb_path": str(db_path),
        "dataset_name": dataset_name,
        "skipped_existing_hashes": len(skip_hashes),
        "counts": counts,
        "load_info": str(load_info),
    }


def create_gemini_pipeline(
    destination: str = "duckdb",
    dataset_name: str = "author_archive_gemini",
) -> dlt.Pipeline:
    """Create a DLT pipeline for the legacy Gemini Deep Research source."""
    return dlt.pipeline(
        pipeline_name="author_archive_gemini_pipeline",
        destination=destination,
        dataset_name=dataset_name,
    )


def run_gemini_ingestion(
    destination: str = "duckdb",
    max_files: int | None = None,
) -> Any:
    """Run legacy Gemini Deep Research ingestion against the default destination."""
    pipeline = create_gemini_pipeline(destination=destination)
    return pipeline.run(gemini_deep_research_source(max_files=max_files))


def build_two_zone_deep_research_catalog(
    *,
    leabharlann_root: Path = DEFAULT_GEMINI_PATH,
    stedding_root: Path = DEFAULT_STEDDING_DEEP_RESEARCH_PATH,
    duckdb_path: Path = DEFAULT_DEEP_RESEARCH_DUCKDB,
    extract_public_excerpts: bool = True,
) -> dict[str, Any]:
    """Unify read-only `leabharlann/gemini_deep_research/` + `stedding/deep_research/` into Two-Zone catalog.

    - Zone A (`PUBLIC`): Explicitly allowlisted general thematic reports (culture, politics,
      statutory/clinical policy, education/EdTech) with zero PII/personal markers.
    - Zone B (`PRIVATE_VAULT`): All `stedding/` exports (Google Docs Drive sync, local `.docx`/`.pdf`)
      and all personal legal/medical/disability/lineage reports — fail-closed, never exported publicly.
    """
    import duckdb
    import pymupdf as fitz

    from cianfhoghlaim.dlt_common.modality_substrate import (
        ClearanceZone,
        classify_clearance_and_domains,
        compute_sha256,
    )

    discovered: list[tuple[Path, str]] = []
    if leabharlann_root.exists():
        for p in sorted(leabharlann_root.rglob("*")):
            if p.is_file() and p.suffix.lower() in {".pdf", ".md", ".docx"} and p.name != "README.md":
                discovered.append((p, "leabharlann_corpus"))

    if stedding_root.exists():
        for p in sorted(stedding_root.rglob("*")):
            if not p.is_file():
                continue
            if "compiled_plans" in p.parts or p.name.startswith("."):
                continue
            if p.suffix.lower() in {".pdf", ".md", ".docx"}:
                origin = "gdrive_gdoc_export" if "gdrive_exports" in p.parts else "stedding_local"
                discovered.append((p, origin))

    public_items: list[dict[str, Any]] = []
    private_items: list[dict[str, Any]] = []
    now_iso = datetime.now(UTC).isoformat()

    for path, origin in discovered:
        title = path.stem.replace("_", " ").strip()
        sample_text = ""
        page_count = 1
        # Only read brief excerpt from PUBLIC candidates or lightweight .md frontmatter
        if path.suffix.lower() == ".md":
            try:
                sample_text = path.read_text(encoding="utf-8", errors="replace")[:2500]
            except OSError:
                sample_text = ""

        zone, reason, domains = classify_clearance_and_domains(path, title=title, text_sample=sample_text)

        # If candidate passed allowlist for PUBLIC and is a PDF, verify body sample & grab executive excerpt
        if zone == ClearanceZone.PUBLIC and path.suffix.lower() == ".pdf" and extract_public_excerpts:
            try:
                doc = fitz.open(str(path))
                try:
                    page_count = len(doc)
                    sample_text = "\n".join(doc[i].get_text("text") for i in range(min(2, page_count)))[:2500]
                finally:
                    doc.close()
                # Re-run fail-closed check with body sample!
                zone, reason, domains = classify_clearance_and_domains(path, title=title, text_sample=sample_text)
            except Exception:
                sample_text = ""

        sha = compute_sha256(path)
        doc_id = f"dr_{sha[:14]}"
        domain_values = [d.value for d in domains]
        excerpt = re.sub(r"\s+", " ", sample_text[:360]).strip() if zone == ClearanceZone.PUBLIC else ""
        rec = {
            "document_id": doc_id,
            "sha256": sha,
            "title": title,
            "file_name": path.name,
            "source_origin": origin,
            "folder_topic": path.parent.name,
            "clearance_zone": zone.value,
            "clearance_reason": reason,
            "domains": domain_values,
            "primary_domain": domain_values[0] if domain_values else "legal_statutory",
            "page_count": page_count,
            "file_size_bytes": path.stat().st_size,
            "public_excerpt": excerpt,
            "indexed_at_utc": now_iso,
            # Store source_path ONLY on private items (strip before public export)
            "source_path": str(path) if zone == ClearanceZone.PRIVATE_VAULT else "",
        }
        if zone == ClearanceZone.PUBLIC:
            public_items.append(rec)
        else:
            private_items.append(rec)

    duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(duckdb_path))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS deep_research")
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS deep_research.two_zone_catalog (
                document_id VARCHAR PRIMARY KEY,
                sha256 VARCHAR NOT NULL,
                title VARCHAR NOT NULL,
                file_name VARCHAR NOT NULL,
                source_origin VARCHAR NOT NULL,
                folder_topic VARCHAR NOT NULL,
                clearance_zone VARCHAR NOT NULL,
                clearance_reason VARCHAR NOT NULL,
                domains_json VARCHAR NOT NULL,
                primary_domain VARCHAR NOT NULL,
                page_count INTEGER NOT NULL,
                file_size_bytes BIGINT NOT NULL,
                public_excerpt VARCHAR NOT NULL,
                source_path VARCHAR NOT NULL,
                indexed_at_utc VARCHAR NOT NULL
            )
            """
        )
        for item in (*public_items, *private_items):
            con.execute(
                "INSERT OR REPLACE INTO deep_research.two_zone_catalog VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    item["document_id"],
                    item["sha256"],
                    item["title"],
                    item["file_name"],
                    item["source_origin"],
                    item["folder_topic"],
                    item["clearance_zone"],
                    item["clearance_reason"],
                    json.dumps(item["domains"]),
                    item["primary_domain"],
                    int(item["page_count"]),
                    int(item["file_size_bytes"]),
                    item["public_excerpt"],
                    item["source_path"],
                    item["indexed_at_utc"],
                ],
            )
    finally:
        con.close()

    by_domain_public: dict[str, int] = {}
    for item in public_items:
        d = item["primary_domain"]
        by_domain_public[d] = by_domain_public.get(d, 0) + 1

    return {
        "ok": True,
        "duckdb_path": str(duckdb_path),
        "total_documents": len(public_items) + len(private_items),
        "public_count": len(public_items),
        "private_vault_count": len(private_items),
        "public_by_domain": by_domain_public,
        "public_items": [
            {k: v for k, v in item.items() if k != "source_path"} for item in public_items
        ],
    }


__all__ = [
    "DEFAULT_DEEP_RESEARCH_DUCKDB",
    "DEFAULT_GEMINI_PATH",
    "DEFAULT_LAKEHOUSE_SOURCE_PATHS",
    "DEFAULT_STEDDING_DEEP_RESEARCH_PATH",
    "GEMINI_DOMAINS",
    "build_two_zone_deep_research_catalog",
    "create_gemini_pipeline",
    "deep_research_lakehouse_source",
    "gemini_deep_research_source",
    "run_deep_research_ingestion",
    "run_gemini_ingestion",
]
