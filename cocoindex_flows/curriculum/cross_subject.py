"""Cross-Subject Competencies, Voted DuckLake Consumer & Curriculum Hydration — CocoIndex 1.4 Apps."""

from __future__ import annotations

import asyncio
import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from .._shared.ducklake_source import read_ducklake_rows
from .._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]

NCCA_SUBJECTS = (
    "mathematics",
    "applied_mathematics",
    "chemistry",
    "geography",
    "history",
    "english",
    "gaeilge",
    "computer_science",
)

NCCA_KEY_COMPETENCIES = (
    "information-processing",
    "communicating",
    "working-with-others",
    "personal-effectiveness",
    "critical-creative-thinking",
)

NCCA_LEVELS = ("hl", "ol", "fl", "jc")
LANGUAGES = ("en", "ga")

TOTAL_COMPETENCY_VECTORS = (
    len(NCCA_SUBJECTS) * len(NCCA_KEY_COMPETENCIES) * len(NCCA_LEVELS) * len(LANGUAGES)
)

LANCEDB_TABLE = "cianfhoghlaim.lc.cross_subject.competencies"
HYDRATION_LANCEDB_TABLE = "cianfhoghlaim.lc.curriculum_hydration_chunks"
HYDRATION_DUCKLAKE_TABLES: tuple[str, ...] = (
    "cianfhoghlaim.lc.geography.topics",
    "cianfhoghlaim.lc.gaeilge.poems_higher",
    "cianfhoghlaim.lc.english.poets_higher",
    "cianfhoghlaim.education.ie.policies",
)


@dataclass
class CrossSubjectCompetency:
    """One cross-subject mastery vector for `cianfhoghlaim.lc.cross_subject.competencies`."""

    __coco_memo_type_id__ = "cianfhoghlaim.curriculum.CrossSubjectCompetency/v1"

    id: str
    subject: str
    competency: str
    level: str
    language: str
    tri_de_dana: str
    text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


@dataclass
class CurriculumHydrationRow:
    """One hydrated DuckLake curriculum row embedded into LanceDB."""

    __coco_memo_type_id__ = "cianfhoghlaim.curriculum.CurriculumHydrationRow/v1"

    chunk_id: str
    source_table: str
    title: str
    text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_competency_row(
        subject: str,
        competency: str,
        level: str,
        language: str,
        target_table: lancedb.TableTarget[CrossSubjectCompetency],
    ) -> None:
        embedder = coco.use_context(EMBEDDER)
        tri_de_dana = ""
        if competency == "communicating":
            tri_de_dana = "Brigid (poetry + healing)"
        elif competency == "personal-effectiveness":
            tri_de_dana = "Dian Cecht (medicine)"
        elif competency == "information-processing":
            tri_de_dana = "Ogma (eloquence + learning)"

        text = (
            f"NCCA Key Competency '{competency}' for subject '{subject}' "
            f"at level '{level}' (language: {language}). "
            f"Cross-subject mastery vector. {tri_de_dana}"
        )
        vec = await embedder.embed(text, prompt_name="Document")
        chunk_id = f"{subject}__{competency}__{level}__{language}"
        target_table.declare_row(
            row=CrossSubjectCompetency(
                id=chunk_id,
                subject=subject,
                competency=competency,
                level=level,
                language=language,
                tri_de_dana=tri_de_dana,
                text=text,
                embedding=vec,
            )
        )

    @coco.fn
    async def cross_subject_competency_app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                CrossSubjectCompetency,
                primary_key=["id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="text")

        for subject in NCCA_SUBJECTS:
            for competency in NCCA_KEY_COMPETENCIES:
                for level in NCCA_LEVELS:
                    for language in LANGUAGES:
                        await process_competency_row(
                            subject,
                            competency,
                            level,
                            language,
                            target_table,
                        )

    cross_subject_competency_app = coco.App(
        coco.AppConfig(name="CrossSubjectCompetencyEmbedding"),
        cross_subject_competency_app_main,
    )

    @coco.fn(memo=True)
    async def process_hydration_row(
        source_table: str,
        row: dict[str, Any],
        target_table: lancedb.TableTarget[CurriculumHydrationRow],
    ) -> None:
        title = str(row.get("title") or row.get("topic") or row.get("poet") or row.get("poem") or "")
        body = " ".join(
            str(v) for k, v in row.items() if v is not None and k != "embedding"
        ).strip()
        if not body:
            return
        cid = hashlib.sha256(f"{source_table}:{title}:{body[:64]}".encode()).hexdigest()[:24]
        vec = await coco.use_context(EMBEDDER).embed(body[:4000], prompt_name="Document")
        target_table.declare_row(
            row=CurriculumHydrationRow(
                chunk_id=cid,
                source_table=source_table,
                title=title,
                text=body[:4000],
                embedding=vec,
            )
        )

    @coco.fn
    async def curriculum_hydration_app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=HYDRATION_LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                CurriculumHydrationRow,
                primary_key=["chunk_id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="text")

        for tbl in HYDRATION_DUCKLAKE_TABLES:
            for row in read_ducklake_rows(tbl):
                await process_hydration_row(tbl, row, target_table)

    curriculum_hydration_app = coco.App(
        coco.AppConfig(name="curriculum_hydration"),
        curriculum_hydration_app_main,
    )
    app = cross_subject_competency_app
else:  # pragma: no cover
    cross_subject_competency_app = None
    curriculum_hydration_app = None
    app = None


def consume_voted_ducklake_to_lance(
    jurisdiction: str = "ireland",
    stage: str = "leaving_certificate",
    subject_slug: str = "mathematics",
    lance_table_name: str | None = None,
) -> dict[str, Any]:
    """Read voted-canonical rows from DuckLake, embed via EmbeddingGemma 2, and write to LanceDB."""
    canonical_table = f"cianfhoghlaim.education.{jurisdiction}.{stage}.{subject_slug}"
    lance_table = lance_table_name or f"cianfhoghlaim.{jurisdiction}.{stage}.{subject_slug}_chunks"
    rows = read_ducklake_rows(
        (
            f"{canonical_table}.voted_canonical",
            canonical_table,
        )
    )
    if not rows:
        return {"rows_read": 0, "rows_written": 0, "lance_table": lance_table}

    texts = [
        " ".join(str(v) for v in r.values() if v is not None)[:4000]
        for r in rows
    ]
    embedder = EmbeddingGemma2Embedder(EmbedderConfig())
    vectors = embedder.embed_batch(texts, role="document")
    now_iso = datetime.now(UTC).isoformat()
    payload = [
        {
            "chunk_id": hashlib.sha256(f"{lance_table}:{idx}:{txt[:64]}".encode()).hexdigest()[:24],
            "jurisdiction": jurisdiction,
            "stage": stage,
            "subject": subject_slug,
            "text": txt,
            "indexed_at": now_iso,
            "vector": vec,
        }
        for idx, (txt, vec) in enumerate(zip(texts, vectors, strict=True))
        if txt.strip()
    ]
    try:
        from cianfhoghlaim.dlt_common import open_lance_store

        db = open_lance_store()
        tbl = db.create_table(lance_table, data=payload, mode="overwrite")
        tbl.create_fts_index("text", replace=True)
    except Exception as exc:
        return {
            "rows_read": len(rows),
            "rows_written": 0,
            "lance_table": lance_table,
            "error": str(exc),
        }
    return {"rows_read": len(rows), "rows_written": len(payload), "lance_table": lance_table}


async def update_cross_subject_competencies_async() -> None:
    if not COCOINDEX_AVAILABLE or cross_subject_competency_app is None:
        return
    handle = cross_subject_competency_app.update()
    if hasattr(handle, "result"):
        await handle.result()
    elif asyncio.iscoroutine(handle):
        await handle


def update_cross_subject_competencies() -> None:
    asyncio.run(update_cross_subject_competencies_async())


__all__ = [
    "COCOINDEX_AVAILABLE",
    "HYDRATION_DUCKLAKE_TABLES",
    "HYDRATION_LANCEDB_TABLE",
    "LANCEDB_TABLE",
    "LANGUAGES",
    "NCCA_KEY_COMPETENCIES",
    "NCCA_LEVELS",
    "NCCA_SUBJECTS",
    "TOTAL_COMPETENCY_VECTORS",
    "CrossSubjectCompetency",
    "CurriculumHydrationRow",
    "app",
    "consume_voted_ducklake_to_lance",
    "cross_subject_competency_app",
    "curriculum_hydration_app",
    "shared_lifespan",
    "update_cross_subject_competencies",
    "update_cross_subject_competencies_async",
]
