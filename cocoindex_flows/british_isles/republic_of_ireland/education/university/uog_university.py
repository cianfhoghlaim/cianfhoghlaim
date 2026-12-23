"""University of Galway Deep Courses & Modules — CocoIndex 1.4 Apps."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    LANCEDB_URI,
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
    logger.warning("cocoindex_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]

UNIVERSITY_DUCKLAKE_TABLES = {
    "courses": (
        "cianfhoghlaim.education.ie.university_courses",
        "ie_university_of_galway_deep.university_courses",
    ),
    "modules": (
        "cianfhoghlaim.education.ie.university_modules",
        "ie_university_of_galway_deep.university_modules",
    ),
    "programmes": (
        "cianfhoghlaim.education.ie.university_programmes",
        "ie_university_of_galway_deep.university_programmes",
    ),
}


@dataclass
class UniversityCourseChunk:
    __coco_memo_type_id__ = "cianfhoghlaim.tertiary.UniversityCourseChunk/v1"

    id: str
    course_code: str
    course_title: str
    nfq_level: str
    stage: str
    school: str
    ects: int
    semester: str
    programme_codes: str
    lecturers: str
    source_url: str
    embedded_text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


@dataclass
class UniversityModuleChunk:
    __coco_memo_type_id__ = "cianfhoghlaim.tertiary.UniversityModuleChunk/v1"

    id: str
    module_code: str
    module_title: str
    nfq_level: str
    stage: str
    school: str
    ects: int
    semester: str
    programme_codes: str
    source_url: str
    embedded_text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_course_chunk(
        row: dict[str, Any],
        id_gen: IdGenerator,  # type: ignore[valid-type]
        table: Any,
    ) -> None:
        embedder = coco.use_context(EMBEDDER)
        embedded_text = " ".join(
            filter(
                None,
                [
                    str(row.get("course_title", "")),
                    str(row.get("description", "")),
                    " ".join(row.get("learning_outcomes", []) or []),
                ],
            )
        )
        if not embedded_text.strip():
            return
        embedding = await embedder.embed(embedded_text, prompt_name="Document")
        table.declare_row(
            row=UniversityCourseChunk(
                id=str(await id_gen.next_id(embedded_text)),
                course_code=str(row.get("course_code", "")),
                course_title=str(row.get("course_title", "")),
                nfq_level=str(row.get("nfq_level", "")),
                stage=str(row.get("stage", "")),
                school=str(row.get("school", "")),
                ects=int(row.get("ects", 0) or 0),
                semester=str(row.get("semester", "")),
                programme_codes=str(row.get("programme_codes", "") or ""),
                lecturers=str(row.get("lecturers", "") or ""),
                source_url=str(row.get("source_url", "")),
                embedded_text=embedded_text,
                embedding=embedding,
            )
        )

    @coco.fn
    async def university_courses_app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name="university_courses",
            table_schema=await lancedb.TableSchema.from_class(
                UniversityCourseChunk,
                primary_key=["id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="embedded_text")
        rows = read_ducklake_rows(UNIVERSITY_DUCKLAKE_TABLES["courses"])
        id_gen = IdGenerator()
        for idx in range(0, len(rows), 100):
            batch = rows[idx : idx + 100]
            await coco.map(process_course_chunk, batch, id_gen, target_table)

    UniversityCoursesApp = coco.App(
        coco.AppConfig(name="UniversityCoursesApp"),
        university_courses_app_main,
    )

    @coco.fn(memo=True)
    async def process_module_chunk(
        row: dict[str, Any],
        id_gen: IdGenerator,  # type: ignore[valid-type]
        table: Any,
    ) -> None:
        embedder = coco.use_context(EMBEDDER)
        embedded_text = " ".join(
            filter(
                None,
                [
                    str(row.get("module_title", "")),
                    str(row.get("module_description", "") or row.get("description", "")),
                    " ".join(row.get("learning_outcomes", []) or []),
                ],
            )
        )
        if not embedded_text.strip():
            return
        embedding = await embedder.embed(embedded_text, prompt_name="Document")
        table.declare_row(
            row=UniversityModuleChunk(
                id=str(await id_gen.next_id(embedded_text)),
                module_code=str(row.get("module_code", "")),
                module_title=str(row.get("module_title", "")),
                nfq_level=str(row.get("nfq_level", "")),
                stage=str(row.get("stage", "")),
                school=str(row.get("school", "")),
                ects=int(row.get("ects", 0) or 0),
                semester=str(row.get("semester", "")),
                programme_codes=str(row.get("programme_codes", "") or ""),
                source_url=str(row.get("source_url", "")),
                embedded_text=embedded_text,
                embedding=embedding,
            )
        )

    @coco.fn
    async def university_modules_app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name="university_modules",
            table_schema=await lancedb.TableSchema.from_class(
                UniversityModuleChunk,
                primary_key=["id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="embedded_text")
        rows = read_ducklake_rows(UNIVERSITY_DUCKLAKE_TABLES["modules"])
        id_gen = IdGenerator()
        for idx in range(0, len(rows), 100):
            batch = rows[idx : idx + 100]
            await coco.map(process_module_chunk, batch, id_gen, target_table)

    UniversityModulesApp = coco.App(
        coco.AppConfig(name="UniversityModulesApp"),
        university_modules_app_main,
    )
    app = UniversityCoursesApp
else:  # pragma: no cover
    UniversityCoursesApp = None  # type: ignore[assignment]
    UniversityModulesApp = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]


async def search_university_courses(query: str, *, limit: int = 10) -> list[dict[str, Any]]:
    """Hybrid vector + BM25 RRF search over `university_courses`."""
    return await async_hybrid_search_lance_table("university_courses", query, top_k=limit)


async def search_university_modules(query: str, *, limit: int = 10) -> list[dict[str, Any]]:
    """Hybrid vector + BM25 RRF search over `university_modules`."""
    return await async_hybrid_search_lance_table("university_modules", query, top_k=limit)


__all__ = [
    "COCOINDEX_AVAILABLE",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_URI",
    "UNIVERSITY_DUCKLAKE_TABLES",
    "UniversityCourseChunk",
    "UniversityCoursesApp",
    "UniversityModuleChunk",
    "UniversityModulesApp",
    "app",
    "search_university_courses",
    "search_university_modules",
    "shared_lifespan",
]
