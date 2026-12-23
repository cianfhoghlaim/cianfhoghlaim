"""University of Galway Personal Archive (Artefacts, Questions, Topics, Lecture Notes) — 4 CocoIndex 1.4 Apps."""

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
from cocoindex_flows._shared.ducklake_source import read_ducklake_rows

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.resources.id import IdGenerator  # type: ignore[import-not-found]
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available_for_uog_personal_archive: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]

ARTEFACTS_DUCKLAKE_TABLE = "cianfhoghlaim.education.ie.personal_archive_artefacts"
QUESTIONS_DUCKLAKE_TABLE = "cianfhoghlaim.education.ie.personal_archive_questions"
TOPICS_DUCKLAKE_TABLE = "cianfhoghlaim.education.ie.personal_archive_topics"

ARTEFACTS_LANCEDB_TABLE = "personal_archive_artefacts"
QUESTIONS_LANCEDB_TABLE = "personal_archive_questions"
TOPICS_LANCEDB_TABLE = "personal_archive_topics"
LECTURE_NOTES_LANCEDB_TABLE = "personal_archive_lecture_notes"


@dataclass
class PersonalArchiveArtefactChunk:
    __coco_memo_type_id__ = "cianfhoghlaim.tertiary.PersonalArchiveArtefactChunk/v1"

    id: str
    artefact_id: str
    artefact_title: str
    artefact_kind: str
    artefact_provenance: str
    module_code: str
    academic_year: int
    key_topics: str
    embedded_text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


@dataclass
class PersonalArchiveQuestionChunk:
    __coco_memo_type_id__ = "cianfhoghlaim.tertiary.PersonalArchiveQuestionChunk/v1"

    id: str
    question_id: str
    artefact_id: str
    module_code: str
    question_text: str
    my_answer_text: str
    expected_topic: str
    bloom_level: str
    marks_available: int
    source_kind: str
    embedded_text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


@dataclass
class PersonalArchiveTopicChunk:
    __coco_memo_type_id__ = "cianfhoghlaim.tertiary.PersonalArchiveTopicChunk/v1"

    id: str
    topic_id: str
    topic_name: str
    topic_category: str
    module_code: str
    topic_description: str
    source_kind: str
    embedded_text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


@dataclass
class PersonalArchiveLectureNoteChunk:
    __coco_memo_type_id__ = "cianfhoghlaim.tertiary.PersonalArchiveLectureNoteChunk/v1"

    id: str
    artefact_id: str
    artefact_title: str
    module_code: str
    lecturer_name: str
    lecture_week: int
    embedded_text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_artefact_chunk(
        row: dict[str, Any],
        id_gen: IdGenerator,  # type: ignore[valid-type]
        table: Any,
    ) -> None:
        embedder = coco.use_context(EMBEDDER)
        artefact_id = str(row.get("artefact_id", "") or "")
        if not artefact_id:
            return
        title = str(row.get("artefact_title", "") or "")
        embedded_text = str(row.get("embedded_text", "") or "")[:8000]
        key_topics = row.get("key_topics") or []
        topics_str = (
            ", ".join(t for t in key_topics if isinstance(t, str))
            if isinstance(key_topics, list)
            else str(key_topics)
        )
        text_blob = " ".join(filter(None, [title, embedded_text, topics_str]))
        if not text_blob.strip():
            return
        embedding = await embedder.embed(text_blob, prompt_name="Document")
        table.declare_row(
            row=PersonalArchiveArtefactChunk(
                id=str(await id_gen.next_id(f"pa-artefact-{artefact_id}")),
                artefact_id=artefact_id,
                artefact_title=title,
                artefact_kind=str(row.get("artefact_kind", "OTHER") or "OTHER"),
                artefact_provenance=str(
                    row.get("artefact_provenance", "PERSONAL_SUBMISSION") or "PERSONAL_SUBMISSION"
                ),
                module_code=str(row.get("module_code", "") or ""),
                academic_year=int(row.get("academic_year", 0) or 0),
                key_topics=topics_str,
                embedded_text=text_blob,
                embedding=embedding,
            )
        )

    @coco.fn
    async def uog_personal_archive_artefacts_app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=ARTEFACTS_LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                PersonalArchiveArtefactChunk,
                primary_key=["id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="embedded_text")
        rows = read_ducklake_rows(ARTEFACTS_DUCKLAKE_TABLE)
        id_gen = IdGenerator()
        for idx in range(0, len(rows), 100):
            await coco.map(process_artefact_chunk, rows[idx : idx + 100], id_gen, target_table)

    UoGPersonalArchiveArtefactsApp = coco.App(
        coco.AppConfig(name="UoGPersonalArchiveArtefactsApp"),
        uog_personal_archive_artefacts_app_main,
    )

    @coco.fn(memo=True)
    async def process_question_chunk(
        row: dict[str, Any],
        id_gen: IdGenerator,  # type: ignore[valid-type]
        table: Any,
    ) -> None:
        embedder = coco.use_context(EMBEDDER)
        question_id = str(row.get("question_id", "") or "")
        if not question_id:
            return
        question_text = str(row.get("question_text", "") or "")
        my_answer_text = str(row.get("my_answer_text", "") or "")[:4000]
        expected_topic = str(row.get("expected_topic", "") or "")
        text_blob = " ".join(filter(None, [question_text, my_answer_text, expected_topic]))
        if not text_blob.strip():
            return
        embedding = await embedder.embed(text_blob, prompt_name="Document")
        table.declare_row(
            row=PersonalArchiveQuestionChunk(
                id=str(await id_gen.next_id(f"pa-q-{question_id}")),
                question_id=question_id,
                artefact_id=str(row.get("artefact_id", "") or ""),
                module_code=str(row.get("module_code", "") or ""),
                question_text=question_text,
                my_answer_text=my_answer_text,
                expected_topic=expected_topic,
                bloom_level=str(row.get("bloom_level", "UNKNOWN") or "UNKNOWN"),
                marks_available=int(row.get("marks_available", 0) or 0),
                source_kind=str(
                    row.get("source_kind", "PERSONAL_SUBMISSION") or "PERSONAL_SUBMISSION"
                ),
                embedded_text=text_blob,
                embedding=embedding,
            )
        )

    @coco.fn
    async def uog_personal_archive_questions_app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=QUESTIONS_LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                PersonalArchiveQuestionChunk,
                primary_key=["id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="embedded_text")
        rows = read_ducklake_rows(QUESTIONS_DUCKLAKE_TABLE)
        id_gen = IdGenerator()
        for idx in range(0, len(rows), 100):
            await coco.map(process_question_chunk, rows[idx : idx + 100], id_gen, target_table)

    UoGPersonalArchiveQuestionsApp = coco.App(
        coco.AppConfig(name="UoGPersonalArchiveQuestionsApp"),
        uog_personal_archive_questions_app_main,
    )

    @coco.fn(memo=True)
    async def process_topic_chunk(
        row: dict[str, Any],
        id_gen: IdGenerator,  # type: ignore[valid-type]
        table: Any,
    ) -> None:
        embedder = coco.use_context(EMBEDDER)
        topic_id = str(row.get("topic_id", "") or "")
        if not topic_id:
            return
        topic_name = str(row.get("topic_name", "") or "")
        topic_category = str(row.get("topic_category", "") or "")
        text_blob = " ".join(filter(None, [topic_name, topic_category]))
        if not text_blob.strip():
            return
        embedding = await embedder.embed(text_blob, prompt_name="Document")
        table.declare_row(
            row=PersonalArchiveTopicChunk(
                id=str(await id_gen.next_id(f"pa-topic-{topic_id}")),
                topic_id=topic_id,
                topic_name=topic_name,
                topic_category=topic_category,
                module_code=str(row.get("module_code", "") or ""),
                topic_description=str(row.get("topic_description", "") or ""),
                source_kind=str(
                    row.get("source_kind", "PERSONAL_SUBMISSION") or "PERSONAL_SUBMISSION"
                ),
                embedded_text=text_blob,
                embedding=embedding,
            )
        )

    @coco.fn
    async def uog_personal_archive_topics_app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=TOPICS_LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                PersonalArchiveTopicChunk,
                primary_key=["id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="embedded_text")
        rows = read_ducklake_rows(TOPICS_DUCKLAKE_TABLE)
        id_gen = IdGenerator()
        for idx in range(0, len(rows), 100):
            await coco.map(process_topic_chunk, rows[idx : idx + 100], id_gen, target_table)

    UoGPersonalArchiveTopicsApp = coco.App(
        coco.AppConfig(name="UoGPersonalArchiveTopicsApp"),
        uog_personal_archive_topics_app_main,
    )

    @coco.fn(memo=True)
    async def process_lecture_note_chunk(
        row: dict[str, Any],
        id_gen: IdGenerator,  # type: ignore[valid-type]
        table: Any,
    ) -> None:
        if str(row.get("artefact_kind", "")) != "LECTURE_NOTES":
            return
        embedder = coco.use_context(EMBEDDER)
        artefact_id = str(row.get("artefact_id", "") or "")
        if not artefact_id:
            return
        title = str(row.get("artefact_title", "") or "")
        embedded_text = str(row.get("embedded_text", "") or "")[:8000]
        text_blob = " ".join(filter(None, [title, embedded_text]))
        if not text_blob.strip():
            return
        embedding = await embedder.embed(text_blob, prompt_name="Document")
        table.declare_row(
            row=PersonalArchiveLectureNoteChunk(
                id=str(await id_gen.next_id(f"pa-lecture-{artefact_id}")),
                artefact_id=artefact_id,
                artefact_title=title,
                module_code=str(row.get("module_code", "") or ""),
                lecturer_name=str(row.get("lecturer_name", "") or ""),
                lecture_week=int(row.get("lecture_week", 0) or 0),
                embedded_text=text_blob,
                embedding=embedding,
            )
        )

    @coco.fn
    async def uog_personal_archive_lecture_notes_app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=LECTURE_NOTES_LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                PersonalArchiveLectureNoteChunk,
                primary_key=["id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="embedded_text")
        rows = read_ducklake_rows(ARTEFACTS_DUCKLAKE_TABLE)
        id_gen = IdGenerator()
        for idx in range(0, len(rows), 100):
            await coco.map(
                process_lecture_note_chunk,
                rows[idx : idx + 100],
                id_gen,
                target_table,
            )

    UoGPersonalArchiveLectureNotesApp = coco.App(
        coco.AppConfig(name="UoGPersonalArchiveLectureNotesApp"),
        uog_personal_archive_lecture_notes_app_main,
    )
    app = UoGPersonalArchiveArtefactsApp
else:  # pragma: no cover
    UoGPersonalArchiveArtefactsApp = None  # type: ignore[assignment]
    UoGPersonalArchiveQuestionsApp = None  # type: ignore[assignment]
    UoGPersonalArchiveTopicsApp = None  # type: ignore[assignment]
    UoGPersonalArchiveLectureNotesApp = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]

__all__ = [
    "ARTEFACTS_DUCKLAKE_TABLE",
    "ARTEFACTS_LANCEDB_TABLE",
    "COCOINDEX_AVAILABLE",
    "LECTURE_NOTES_LANCEDB_TABLE",
    "QUESTIONS_DUCKLAKE_TABLE",
    "QUESTIONS_LANCEDB_TABLE",
    "TOPICS_DUCKLAKE_TABLE",
    "TOPICS_LANCEDB_TABLE",
    "PersonalArchiveArtefactChunk",
    "PersonalArchiveLectureNoteChunk",
    "PersonalArchiveQuestionChunk",
    "PersonalArchiveTopicChunk",
    "UoGPersonalArchiveArtefactsApp",
    "UoGPersonalArchiveLectureNotesApp",
    "UoGPersonalArchiveQuestionsApp",
    "UoGPersonalArchiveTopicsApp",
    "app",
    "shared_lifespan",
]
