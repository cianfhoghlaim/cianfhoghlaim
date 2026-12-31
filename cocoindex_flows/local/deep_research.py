"""CocoIndex v1.4 App for Gemini Deep Research exports (`.docx`, `.pdf`, `.md`).

R1-R6 conformant CocoIndex 1.4 flow:
  - R1: imports `shared_lifespan`, `LANCE_DB`, `EMBEDDER` from `.._shared._lifespan`
  - R2: zero extra `ContextKey` declarations
  - R3: module-level `deep_research_flow_app = coco.App(...)`
  - R4: `@coco.fn(memo=True)` chunk processing + `declare_vector_index` + `declare_fts_index`
  - R6: uses `live_walk()` from `.._shared.live` (debounce, debounce_max_wait, rescan_interval)
  - 1.3+: stable `__coco_memo_type_id__` + `update_deep_research_paths(component_selector=...)`

Also exposes `index_deep_research_from_duckdb()` so local CLI/Dagster runs can
hydrate LanceDB (`deep_research_chunks` with BM25 FTS + vector index) directly
from `stedding/lakehouse/cianfhoghlaim_research.duckdb`.
"""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any, Literal

import structlog
from numpy.typing import NDArray

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.ops.text import RecursiveSplitter  # type: ignore[import-not-found]
    from cocoindex.resources.file import (  # type: ignore[import-not-found]
        FileLike,
        PatternFilePathMatcher,
    )

    COCOINDEX_AVAILABLE = True
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    RecursiveSplitter = None  # type: ignore[assignment]
    FileLike = Any  # type: ignore[assignment,misc]
    PatternFilePathMatcher = None  # type: ignore[assignment]

# R1: shared lifespan + canonical ContextKeys
from .._shared._lifespan import (  # noqa: E402
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from .._shared.live import COMMON_EXCLUDES, live_walk  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DEEP_RESEARCH_ROOT = Path(
    os.getenv("CIANFHOGHLAIM_DEEP_RESEARCH_PATH", str(REPO_ROOT / "stedding" / "deep_research"))
)
TABLE_NAME = "deep_research_chunks"
EXCLUDED_PATTERNS: tuple[str, ...] = (
    *COMMON_EXCLUDES,
    "**/compiled_plans",
    "**/compiled_plans/**",
    "**/.gdrive_manifest.json",
)


def _strip_yaml_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Parse optional YAML frontmatter emitted by `gdrive_sync.py`."""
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


def _read_research_file_with_meta(file_path: Path) -> tuple[str, dict[str, str]]:
    """Read `.docx`, `.pdf`, or `.md` cleanly into `(markdown_body, frontmatter_meta)`."""
    suffix = file_path.suffix.lower()
    if suffix == ".docx":
        from meaisinfhoghlaim.document_factory.converters.docx_converter import (
            DocxConverter,
        )

        res = DocxConverter().extract_sync(file_path)
        return (res.content_text if res.success else ""), {}
    if suffix == ".pdf":
        import pymupdf

        doc = pymupdf.open(str(file_path))
        text = "\n\n".join(page.get_text() for page in doc)
        doc.close()
        return text, {}
    raw = file_path.read_text(encoding="utf-8", errors="replace")
    meta, body = _strip_yaml_frontmatter(raw)
    return body, meta


def _read_research_file_markdown(file_path: Path) -> str:
    """Read `.docx`, `.pdf`, or `.md` cleanly into Markdown (never raw ZIP bytes)."""
    body, _ = _read_research_file_with_meta(file_path)
    return body


if COCOINDEX_AVAILABLE:

    @dataclass
    class DeepResearchChunk:
        """One embedded section chunk shared by CocoIndex 1.4 live_walk & DuckDB batch upsert."""

        __coco_memo_type_id__ = "cianfhoghlaim.corpus.DeepResearchChunk/v2"

        chunk_id: str
        document_id: str
        file_name: str
        gdrive_doc_id: str
        heading_path: str
        section_title: str
        primary_quadrant: str
        research_intent: str
        reconciled_epic_id: str
        chunk_index: int
        text: str
        embedding: Annotated[NDArray, EMBEDDER]
        indexed_at: str

    @coco.fn(memo=True)
    async def process_deep_research_chunk(
        chunk_text: str,
        document_id: str,
        file_name: str,
        primary_quadrant: str,
        research_intent: str,
        reconciled_epic_id: str,
        chunk_index: int,
        target_table: lancedb.TableTarget[DeepResearchChunk],  # type: ignore[type-var]
        gdrive_doc_id: str = "",
        heading_path: str = "",
        section_title: str = "",
    ) -> None:
        embedder = coco.use_context(EMBEDDER)  # type: ignore[arg-type]
        vec = await embedder.embed(chunk_text)  # type: ignore[attr-defined]
        cid = hashlib.sha256(f"{document_id}:{chunk_index}:{chunk_text[:64]}".encode()).hexdigest()[:24]
        target_table.declare_row(
            row=DeepResearchChunk(
                chunk_id=cid,
                document_id=document_id,
                file_name=file_name,
                gdrive_doc_id=gdrive_doc_id,
                heading_path=heading_path,
                section_title=section_title,
                primary_quadrant=primary_quadrant,
                research_intent=research_intent,
                reconciled_epic_id=reconciled_epic_id,
                chunk_index=chunk_index,
                text=chunk_text,
                embedding=vec,
                indexed_at=datetime.now(UTC).isoformat(),
            )
        )

    @coco.fn
    async def process_deep_research_doc(
        file_path_str: str,
        target_table: lancedb.TableTarget[DeepResearchChunk],  # type: ignore[type-var]
    ) -> None:
        from cianfhoghlaim.dlt_common.project_taxonomy import classify_research_document

        file_path = Path(file_path_str)
        text, frontmatter = _read_research_file_with_meta(file_path)
        if not text.strip():
            return
        file_hash = hashlib.sha256(file_path.read_bytes()).hexdigest()
        document_id = f"dr_{file_hash[:16]}"
        title = frontmatter.get("gdrive_title") or file_path.stem
        gdrive_doc_id = frontmatter.get("gdrive_doc_id", "")
        cls = classify_research_document(
            title=title, text=text, file_name=file_path.name
        )
        splitter = RecursiveSplitter()  # type: ignore[call-arg]
        chunks = splitter.split(  # type: ignore[union-attr]
            text, chunk_size=1500, chunk_overlap=250, language="markdown"
        )
        for idx, chunk in enumerate(chunks):
            chunk_text = chunk.text if hasattr(chunk, "text") else str(chunk)
            first_line = chunk_text.strip().splitlines()[0].lstrip("# ").strip()[:140] if chunk_text.strip() else title
            await process_deep_research_chunk(
                chunk_text,
                document_id,
                file_path.name,
                cls.primary_quadrant.value,
                cls.research_intent.value,
                cls.reconciled_epic_id,
                idx,
                target_table,
                gdrive_doc_id=gdrive_doc_id,
                heading_path=first_line,
                section_title=first_line,
            )

    @coco.fn(memo=True)
    async def process_walked_research_file(
        file: FileLike,  # type: ignore[valid-type]
        source_root: Path,
        target_table: lancedb.TableTarget[DeepResearchChunk],  # type: ignore[type-var]
    ) -> None:
        raw_fp = file.file_path.path if hasattr(file.file_path, "path") else Path(str(file.file_path))
        file_path = raw_fp if raw_fp.is_absolute() else (source_root / raw_fp)
        if file_path.is_file():
            await process_deep_research_doc(str(file_path), target_table)

    @coco.fn
    async def deep_research_flow_app_main(source_root: Path) -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,  # type: ignore[arg-type]
            table_name=TABLE_NAME,
            table_schema=await lancedb.TableSchema.from_class(
                DeepResearchChunk, primary_key=["chunk_id"]
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="text")

        if not source_root.exists():
            logger.warning("deep_research_root_missing", path=str(source_root))
            return

        files = live_walk(
            source_root,
            recursive=True,
            path_matcher=PatternFilePathMatcher(
                included_patterns=["**/*.docx", "**/*.pdf", "**/*.md"],
                excluded_patterns=list(EXCLUDED_PATTERNS),
            ),
            live=True,
        )
        await coco.mount_each(
            process_walked_research_file,
            files.items(),
            source_root,
            target_table,
        )

    deep_research_flow_app = coco.App(
        coco.AppConfig(name="DeepResearchFlow"),
        deep_research_flow_app_main,
        source_root=DEFAULT_DEEP_RESEARCH_ROOT,
    )
else:  # pragma: no cover
    deep_research_flow_app = None  # type: ignore[assignment]


async def update_deep_research_paths(
    changed_paths: list[Path],
    *,
    source_root: Path = DEFAULT_DEEP_RESEARCH_ROOT,
    preview: bool = False,
) -> dict[str, Any]:
    """Run a targeted CocoIndex 1.3+ partial update for newly synced Drive exports."""
    if not COCOINDEX_AVAILABLE or deep_research_flow_app is None:
        return {"status": "skipped", "reason": "cocoindex_unavailable", "paths": []}

    selectors = []
    rel_keys: list[str] = []
    for raw in changed_paths:
        p = Path(raw)
        try:
            rel = p.relative_to(source_root).as_posix()
        except ValueError:
            rel = p.name
        rel_keys.append(rel)
        selectors.append(
            coco.ROOT_PATH / coco.Symbol("process_deep_research_doc") / rel
        )

    if not selectors:
        return {"status": "noop", "paths": []}

    result = await deep_research_flow_app.update(
        component_selector=selectors,
        preview=preview,
    )
    return {
        "status": "preview" if preview else "updated",
        "paths": rel_keys,
        "result": str(result),
    }


UNIFIED_CHUNK_BASE_FIELDS: tuple[str, ...] = (
    "chunk_id",
    "document_id",
    "file_name",
    "gdrive_doc_id",
    "heading_path",
    "section_title",
    "primary_quadrant",
    "research_intent",
    "reconciled_epic_id",
    "chunk_index",
    "text",
    "indexed_at",
)


def index_deep_research_from_duckdb(
    *,
    duckdb_path: Path,
    lance_dir: Path | None = None,
    dataset_name: str = "deep_research",
    lance_table: str = TABLE_NAME,
    use_embeddings: bool = False,
    write_mode: Literal["upsert", "overwrite"] = "upsert",
    zone_filter: Literal["all", "PUBLIC"] = "all",
) -> dict[str, Any]:
    """Index `deep_research_sections` from DuckDB into LanceDB with unified DeepResearchChunk/v2 schema.

    Uses non-destructive `merge_insert` upsert by default so incrementally indexed
    CocoIndex 1.4 rows are preserved across batch DuckDB runs.
    """
    import duckdb
    import lancedb as ldb

    target_dir = lance_dir or (REPO_ROOT / "stedding" / "lakehouse" / "lancedb")
    target_dir.mkdir(parents=True, exist_ok=True)

    with duckdb.connect(str(duckdb_path), read_only=True) as con:
        doc_cols = {
            r[0]
            for r in con.execute(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = ? AND table_name = 'deep_research_documents'",
                [dataset_name],
            ).fetchall()
        }
        gdrive_expr = "d.gdrive_doc_id" if "gdrive_doc_id" in doc_cols else "'' AS gdrive_doc_id"
        zone_expr = "d.clearance_zone" if "clearance_zone" in doc_cols else "'PRIVATE_VAULT' AS clearance_zone"
        cat_expr = "d.category_folder" if "category_folder" in doc_cols else "'other' AS category_folder"
        where_clause = ""
        if zone_filter == "PUBLIC" and "clearance_zone" in doc_cols:
            where_clause = "WHERE d.clearance_zone = 'PUBLIC'"
        rows = con.execute(
            f"""
            SELECT s.section_id, s.document_id, s.file_name, {gdrive_expr},
                   s.heading_path, s.section_title, s.section_index,
                   s.markdown_body,
                   d.primary_quadrant, d.research_intent, d.reconciled_epic_id,
                   {zone_expr}, {cat_expr}
            FROM {dataset_name}.deep_research_sections s
            JOIN {dataset_name}.deep_research_documents d
              ON s.document_id = d.document_id
            {where_clause}
            ORDER BY s.document_id, s.section_index
            """
        ).fetchall()

    now = datetime.now(UTC).isoformat()
    records: list[dict[str, Any]] = []
    for (
        section_id,
        document_id,
        file_name,
        gdrive_doc_id,
        heading_path,
        section_title,
        section_index,
        body,
        quadrant,
        intent,
        epic_id,
        clearance_zone,
        category_folder,
    ) in rows:
        if not (body or "").strip():
            continue
        records.append(
            {
                "chunk_id": str(section_id),
                "document_id": str(document_id),
                "file_name": str(file_name),
                "gdrive_doc_id": str(gdrive_doc_id or ""),
                "heading_path": str(heading_path or ""),
                "section_title": str(section_title or ""),
                "primary_quadrant": str(quadrant or ""),
                "research_intent": str(intent or ""),
                "reconciled_epic_id": str(epic_id or ""),
                "chunk_index": int(section_index or 0),
                "text": str(body)[:4000],
                "indexed_at": now,
                "clearance_zone": str(clearance_zone or "PRIVATE_VAULT"),
                "category": str(category_folder or "other"),
            }
        )

    if not records:
        return {
            "chunks_indexed": 0,
            "lance_table": lance_table,
            "write_mode": write_mode,
            "vector_column": "embedding",
        }

    if use_embeddings:
        from cocoindex_flows._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder

        embedder = EmbeddingGemma2Embedder(EmbedderConfig())
        vectors = embedder.embed_batch([r["text"] for r in records], role="document")
        for rec, vec in zip(records, vectors, strict=True):
            rec["embedding"] = vec

    db = ldb.connect(str(target_dir))
    table_names = set(db.table_names())
    if write_mode == "overwrite" or lance_table not in table_names:
        tbl = db.create_table(lance_table, data=records, mode="overwrite")
        effective_mode = "overwrite"
    else:
        tbl = db.open_table(lance_table)
        existing_cols = set(tbl.schema.names)
        required_cols = set(UNIFIED_CHUNK_BASE_FIELDS) | ({"embedding"} if use_embeddings else set())
        if "vector" in existing_cols or not required_cols.issubset(existing_cols):
            missing = sorted(required_cols - existing_cols)
            logger.warning(
                "deep_research_lancedb_schema_migration_needed",
                table=lance_table,
                existing_cols=sorted(existing_cols),
                missing_cols=missing,
            )
            raise RuntimeError(
                f"LanceDB table '{lance_table}' uses a legacy schema (missing={missing}, "
                f"has_legacy_vector={'vector' in existing_cols}). Re-run with --rebuild-lance "
                "(write_mode='overwrite') to migrate to DeepResearchChunk/v2."
            )
        (
            tbl.merge_insert("chunk_id")
            .when_matched_update_all()
            .when_not_matched_insert_all()
            .execute(records)
        )
        effective_mode = "upsert"

    tbl.create_fts_index("text", replace=True)
    return {
        "chunks_indexed": len(records),
        "lance_dir": str(target_dir),
        "lance_table": lance_table,
        "write_mode": effective_mode,
        "fts_indexed": True,
        "vector_indexed": use_embeddings,
        "vector_column": "embedding",
        "schema_version": "DeepResearchChunk/v2",
    }


__all__ = [
    "COCOINDEX_AVAILABLE",
    "DEFAULT_DEEP_RESEARCH_ROOT",
    "EXCLUDED_PATTERNS",
    "TABLE_NAME",
    "UNIFIED_CHUNK_BASE_FIELDS",
    "DeepResearchChunk",
    "_read_research_file_markdown",
    "_read_research_file_with_meta",
    "_strip_yaml_frontmatter",
    "deep_research_flow_app",
    "index_deep_research_from_duckdb",
    "shared_lifespan",
    "update_deep_research_paths",
]
