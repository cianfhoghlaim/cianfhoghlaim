"""University of Galway Exam Papers (Question-Level) — CocoIndex 1.4 App."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows._shared.cocoindex_query_api import async_hybrid_search_lance_table
from cocoindex_flows._shared.ducklake_source import read_ducklake_rows

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.resources.id import IdGenerator  # type: ignore[import-not-found]
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available_for_uog_exam_embedding: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]

UOG_EXAM_DUCKLAKE_TABLE = "cianfhoghlaim.education.ie.uog_exam_papers"
LANCEDB_TABLE_NAME = "uog_exam_papers"


@dataclass
class UoGExamQuestionChunk:
    __coco_memo_type_id__ = "cianfhoghlaim.tertiary.UoGExamQuestionChunk/v1"

    id: str
    module_code: str
    module_title: str
    academic_year: int
    sitting: str
    question_number: str
    question_text: str
    topic: str
    marks: int
    bloom_level: str
    programme_codes: str
    source_url: str
    embedded_text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_exam_question_chunk(
        row: dict[str, Any],
        id_gen: IdGenerator,  # type: ignore[valid-type]
        table: Any,
    ) -> None:
        embedder = coco.use_context(EMBEDDER)
        module_code = str(row.get("module_code", ""))
        module_title = str(row.get("module_title", "") or row.get("title", ""))
        academic_year = int(row.get("academic_year", 0) or 0)
        sitting = str(row.get("sitting", "AUTUMN"))
        source_url = str(row.get("source_url", ""))
        programme_codes = str(row.get("programme_codes", "") or "")

        for question in row.get("questions") or []:
            if not isinstance(question, dict):
                continue
            question_text = str(question.get("text", "") or "")
            if not question_text.strip():
                continue
            embedded_text = " ".join(
                filter(
                    None,
                    [module_title, module_code, question_text, str(question.get("topic", ""))],
                )
            )
            embedding = await embedder.embed(embedded_text, prompt_name="Document")
            table.declare_row(
                row=UoGExamQuestionChunk(
                    id=str(
                        await id_gen.next_id(
                            f"{module_code}-{academic_year}-{sitting}-{question.get('number', '')}"
                        )
                    ),
                    module_code=module_code,
                    module_title=module_title,
                    academic_year=academic_year,
                    sitting=sitting,
                    question_number=str(question.get("number", "")),
                    question_text=question_text,
                    topic=str(question.get("topic", "")),
                    marks=int(question.get("marks", 0) or 0),
                    bloom_level=str(question.get("bloom_level", "UNKNOWN") or "UNKNOWN"),
                    programme_codes=programme_codes,
                    source_url=source_url,
                    embedded_text=embedded_text,
                    embedding=embedding,
                )
            )

    @coco.fn
    async def uog_exam_papers_app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_TABLE_NAME,
            table_schema=await lancedb.TableSchema.from_class(
                UoGExamQuestionChunk,
                primary_key=["id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="embedded_text")
        rows = read_ducklake_rows((UOG_EXAM_DUCKLAKE_TABLE, "uog_exam_papers.exam_papers"))
        id_gen = IdGenerator()
        for idx in range(0, len(rows), 100):
            batch = rows[idx : idx + 100]
            await coco.map(process_exam_question_chunk, batch, id_gen, target_table)

    UoGExamPapersApp = coco.App(
        coco.AppConfig(name="UoGExamPapersApp"),
        uog_exam_papers_app_main,
    )
    app = UoGExamPapersApp
else:  # pragma: no cover
    UoGExamPapersApp = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]


async def search_uog_exam_papers(query: str, *, limit: int = 10) -> list[dict[str, Any]]:
    """Hybrid vector + BM25 RRF search over `uog_exam_papers`."""
    return await async_hybrid_search_lance_table(LANCEDB_TABLE_NAME, query, top_k=limit)


__all__ = [
    "COCOINDEX_AVAILABLE",
    "LANCEDB_TABLE_NAME",
    "UOG_EXAM_DUCKLAKE_TABLE",
    "UoGExamPapersApp",
    "UoGExamQuestionChunk",
    "app",
    "search_uog_exam_papers",
    "shared_lifespan",
]
