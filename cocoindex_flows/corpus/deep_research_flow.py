"""CocoIndex v1 App for Gemini Deep Research exports (`.docx`, `.pdf`, `.md`).

R1–R4 conformant CocoIndex v1 flow:
  - R1: imports `shared_lifespan`, `LANCE_DB`, `EMBEDDER` from `.._shared._lifespan`
  - R2: zero extra `ContextKey` declarations
  - R3: module-level `deep_research_flow_app = coco.App(...)`
  - R4: `@coco.fn(memo=True)` chunk processing + `declare_vector_index(column="embedding")`

Also exposes `index_deep_research_from_duckdb()` so local CLI/Dagster runs can
hydrate LanceDB (`deep_research_chunks` with BM25 FTS + vector index) directly
from `stedding/lakehouse/deep_research.duckdb`.
"""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.connectors import localfs  # type: ignore[import-not-found]
    from cocoindex.ops.text import RecursiveSplitter  # type: ignore[import-not-found]
    from cocoindex.resources.file import PatternFilePathMatcher  # type: ignore[import-not-found]

    COCOINDEX_AVAILABLE = True
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    localfs = None  # type: ignore[assignment]
    RecursiveSplitter = None  # type: ignore[assignment]
    PatternFilePathMatcher = None  # type: ignore[assignment]

# R1: shared lifespan + canonical ContextKeys
from .._shared._lifespan import (  # noqa: E402
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DEEP_RESEARCH_ROOT = Path(
    os.getenv("CIANFHOGHLAIM_DEEP_RESEARCH_PATH", str(REPO_ROOT / "stedding" / "deep_research"))
)
TABLE_NAME = "deep_research_chunks"


def _read_research_file_markdown(file_path: Path) -> str:
    """Read `.docx`, `.pdf`, or `.md` cleanly into Markdown (never raw ZIP bytes)."""
    suffix = file_path.suffix.lower()
    if suffix == ".docx":
        from meaisinfhoghlaim.document_factory.converters.docx_converter import (
            DocxConverter,
        )

        res = DocxConverter().extract_sync(file_path)
        return res.content_text if res.success else ""
    if suffix == ".pdf":
        import pymupdf

        doc = pymupdf.open(str(file_path))
        text = "\n\n".join(page.get_text() for page in doc)
        doc.close()
        return text
    return file_path.read_text(encoding="utf-8", errors="replace")


if COCOINDEX_AVAILABLE:

    @dataclass
    class DeepResearchChunk:
        """One embedded section chunk from a Gemini Deep Research export."""

        chunk_id: str
        file_name: str
        primary_quadrant: str
        research_intent: str
        chunk_index: int
        text: str
        embedding: Annotated[NDArray, EMBEDDER]

    @coco.fn(memo=True)
    async def process_deep_research_chunk(
        chunk_text: str,
        file_name: str,
        primary_quadrant: str,
        research_intent: str,
        chunk_index: int,
        target_table: lancedb.TableTarget[DeepResearchChunk],  # type: ignore[type-var]
    ) -> None:
        embedder = coco.use_context(EMBEDDER)  # type: ignore[arg-type]
        vec = await embedder.embed(chunk_text)  # type: ignore[attr-defined]
        cid = hashlib.sha256(f"{file_name}:{chunk_index}:{chunk_text[:64]}".encode()).hexdigest()[:24]
        target_table.declare_row(
            row=DeepResearchChunk(
                chunk_id=cid,
                file_name=file_name,
                primary_quadrant=primary_quadrant,
                research_intent=research_intent,
                chunk_index=chunk_index,
                text=chunk_text,
                embedding=vec,
            )
        )

    @coco.fn
    async def deep_research_flow_app_main(source_root: Path) -> None:
        from cianfhoghlaim.dlt_common.project_taxonomy import classify_research_document

        target_table = await lancedb.mount_table_target(
            LANCE_DB,  # type: ignore[arg-type]
            table_name=TABLE_NAME,
            table_schema=await lancedb.TableSchema.from_class(
                DeepResearchChunk, primary_key=["chunk_id"]
            ),
        )
        target_table.declare_vector_index(column="embedding")

        if not source_root.exists():
            logger.warning("deep_research_root_missing", path=str(source_root))
            return

        files = localfs.walk_dir(  # type: ignore[union-attr]
            source_root,
            recursive=True,
            path_matcher=PatternFilePathMatcher(included_patterns=["*.docx", "*.pdf", "*.md"]),
            live=True,
        )
        splitter = RecursiveSplitter()  # type: ignore[call-arg]
        async for record in files.items():
            file_path = Path(record["path"])
            text = _read_research_file_markdown(file_path)
            if not text.strip():
                continue
            cls = classify_research_document(
                title=file_path.stem, text=text, file_name=file_path.name
            )
            chunks = splitter.split(  # type: ignore[union-attr]
                text, chunk_size=1500, chunk_overlap=250, language="markdown"
            )
            for idx, chunk in enumerate(chunks):
                chunk_text = chunk.text if hasattr(chunk, "text") else str(chunk)
                await process_deep_research_chunk(
                    chunk_text,
                    file_path.name,
                    cls.primary_quadrant.value,
                    cls.research_intent.value,
                    idx,
                    target_table,
                )

    deep_research_flow_app = coco.App(
        coco.AppConfig(name="DeepResearchFlow"),
        deep_research_flow_app_main,
        source_root=DEFAULT_DEEP_RESEARCH_ROOT,
    )
else:  # pragma: no cover
    deep_research_flow_app = None  # type: ignore[assignment]


def index_deep_research_from_duckdb(
    *,
    duckdb_path: Path,
    lance_dir: Path | None = None,
    dataset_name: str = "deep_research",
    lance_table: str = TABLE_NAME,
    use_embeddings: bool = False,
) -> dict[str, Any]:
    """Index `deep_research_sections` from DuckDB into LanceDB with BM25 FTS (+ optional vectors)."""
    import duckdb
    import lancedb as ldb

    target_dir = lance_dir or (REPO_ROOT / "stedding" / "lakehouse" / "lancedb")
    target_dir.mkdir(parents=True, exist_ok=True)

    with duckdb.connect(str(duckdb_path), read_only=True) as con:
        rows = con.execute(
            f"""
            SELECT s.section_id, s.document_id, s.file_name, s.heading_path,
                   s.section_title, s.markdown_body,
                   d.primary_quadrant, d.research_intent, d.reconciled_epic_id
            FROM {dataset_name}.deep_research_sections s
            JOIN {dataset_name}.deep_research_documents d
              ON s.document_id = d.document_id
            ORDER BY s.document_id, s.section_index
            """
        ).fetchall()

    now = datetime.now(UTC).isoformat()
    records: list[dict[str, Any]] = []
    for (
        section_id,
        document_id,
        file_name,
        heading_path,
        section_title,
        body,
        quadrant,
        intent,
        epic_id,
    ) in rows:
        if not (body or "").strip():
            continue
        records.append(
            {
                "chunk_id": str(section_id),
                "document_id": str(document_id),
                "file_name": str(file_name),
                "heading_path": str(heading_path or ""),
                "section_title": str(section_title or ""),
                "primary_quadrant": str(quadrant or ""),
                "research_intent": str(intent or ""),
                "reconciled_epic_id": str(epic_id or ""),
                "text": str(body)[:4000],
                "indexed_at": now,
            }
        )

    if not records:
        return {"chunks_indexed": 0, "lance_table": lance_table}

    if use_embeddings:
        from cocoindex_flows._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder

        embedder = EmbeddingGemma2Embedder(EmbedderConfig())
        vectors = embedder.embed_batch([r["text"] for r in records], role="document")
        for rec, vec in zip(records, vectors, strict=True):
            rec["vector"] = vec

    db = ldb.connect(str(target_dir))
    tbl = db.create_table(lance_table, data=records, mode="overwrite")
    tbl.create_fts_index("text", replace=True)
    return {
        "chunks_indexed": len(records),
        "lance_dir": str(target_dir),
        "lance_table": lance_table,
        "fts_indexed": True,
        "vector_indexed": use_embeddings,
    }


__all__ = [
    "DEFAULT_DEEP_RESEARCH_ROOT",
    "TABLE_NAME",
    "deep_research_flow_app",
    "index_deep_research_from_duckdb",
    "shared_lifespan",
]
