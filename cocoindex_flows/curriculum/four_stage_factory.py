"""4-Stage BIEP Curriculum CocoIndex 1.4 Factory (LC, JC, GCSE, A-Level).

Builds typed CocoIndex 1.4 Apps across:
  - Ireland Leaving Certificate (`LC_SUBJECT_CONFIG`)
  - Ireland Junior Cycle (`JC_SUBJECT_CONFIG`)
  - England GCSE x 3 boards (`GCSE_SUBJECT_CONFIG` x `ENGLAND_BOARDS`)
  - England A-Level x 3 boards (`A_LEVEL_SUBJECT_CONFIG` x `ENGLAND_BOARDS`)

Reads from DuckLake (`cianfhoghlaim.{ie,eng}_documents`, `cianfhoghlaim.{ie,eng}_curriculum_cohorts`),
extracts via `four_stage_extraction`, embeds via `EMBEDDER` (`google/embeddinggemma-2`, 768-d),
and mounts canonical `cianfhoghlaim.*` LanceDB tables with vector + BM25 FTS indices.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Any

import cocoindex as coco
from cocoindex.connectors import lancedb
from cocoindex.ops.text import RecursiveSplitter
from numpy.typing import NDArray

from .._shared._lifespan import EMBEDDER, LANCE_DB, shared_lifespan
from .._shared.ducklake_source import read_ducklake_rows
from . import four_stage_extraction

try:
    from schemas_src import extractors as b

    _HAS_STRUCTURED_SCHEMAS = True
except ImportError:
    _HAS_STRUCTURED_SCHEMAS = False
    b = None  # type: ignore[assignment]

LC_STRUCTURED_FUNCTIONS = (
    "ExtractCurriculumSyllabus",
    "ExtractExamPaperLayout",
    "ExtractMarkingSchemeGuideline",
    "ExtractCrossLinguisticConcept",
    "ExtractSyllabusDiagram",
)

JC_STRUCTURED_FUNCTIONS = (
    "ExtractJuniorCycleCurriculum",
    "ExtractJuniorCycleExamPaper",
    "ExtractJuniorCycleCBADescriptor",
    "ExtractJuniorCycleShortCourse",
)

A_LEVEL_STRUCTURED_FUNCTIONS = (
    "ExtractALevelCurriculumSyllabus",
    "ExtractALevelExamPaperLayout",
    "ExtractALevelMarkingSchemeGuideline",
    "ExtractALevelSyllabusDiagram",
    "ExtractALevelCrossSubjectTopics",
    "ExtractALevelPerQuestionScheme",
)

GCSE_STRUCTURED_FUNCTIONS = (
    "ExtractGCSECurriculumSyllabus",
    "ExtractGCSEExamPaperLayout",
    "ExtractGCSEMarkingSchemeGuideline",
    "ExtractGCSESyllabusDiagram",
    "ExtractGCSECrossSubjectTopics",
    "ExtractGCSEPerQuestionScheme",
)


def get_structured_function(name: str) -> Callable[..., Any]:
    """Look up a Pydantic v2 function by name."""
    if not _HAS_STRUCTURED_SCHEMAS:
        raise ImportError(
            "cianfhoghlaim-structured-output is required for the 4-stage CocoIndex factories. "
            "Install with `uv sync` and run `uv run python -m schemas_src.cli lint`."
        )
    fn = getattr(b, name, None)
    if fn is None:
        raise ValueError(f"Pydantic v2 function `{name}` does not exist.")
    return fn


LC_SUBJECTS: tuple[str, ...] = (
    "mathematics",
    "applied_mathematics",
    "chemistry",
    "physics",
    "biology",
    "geography",
    "gaeilge",
    "english",
    "french",
    "history",
    "business",
    "accounting",
    "art",
    "music",
    "computer_science",
)

JC_SUBJECTS: tuple[str, ...] = (
    "mathematics",
    "english",
    "gaeilge",
    "science",
    "history",
    "geography",
    "french",
    "business",
)

GCSE_SUBJECTS: tuple[str, ...] = (
    "mathematics",
    "english_language",
    "english_literature",
    "biology",
    "chemistry",
    "physics",
    "computer_science",
    "history",
    "geography",
)

A_LEVEL_SUBJECTS: tuple[str, ...] = (
    "mathematics",
    "further_mathematics",
    "english_literature",
    "english_language",
    "biology",
    "chemistry",
    "physics",
    "psychology",
    "history",
    "geography",
    "economics",
    "business",
    "history_of_art",
    "politics",
    "sociology",
)

ENGLAND_BOARDS: tuple[str, ...] = ("aqa", "ocr", "edexcel")


@dataclass(frozen=True)
class BIEPLeavingCycleSubjectConfig:
    slug: str
    display_name: str
    languages: tuple[str, ...]


@dataclass(frozen=True)
class BIEPJuniorCycleSubjectConfig:
    slug: str
    display_name: str
    languages: tuple[str, ...]


@dataclass(frozen=True)
class BIEPGCSEPrioritySubjectConfig:
    slug: str
    display_name: str
    spec_codes: dict[str, str]


@dataclass(frozen=True)
class BIEPALevelPrioritySubjectConfig:
    slug: str
    display_name: str
    spec_codes: dict[str, str]


LC_SUBJECT_CONFIG: list[BIEPLeavingCycleSubjectConfig] = [
    BIEPLeavingCycleSubjectConfig("mathematics", "Mathematics", ("en", "ga")),
    BIEPLeavingCycleSubjectConfig("applied_mathematics", "Applied Mathematics", ("en",)),
    BIEPLeavingCycleSubjectConfig("chemistry", "Chemistry", ("en", "ga")),
    BIEPLeavingCycleSubjectConfig("physics", "Physics", ("en", "ga")),
    BIEPLeavingCycleSubjectConfig("biology", "Biology", ("en", "ga")),
    BIEPLeavingCycleSubjectConfig("geography", "Geography", ("en", "ga")),
    BIEPLeavingCycleSubjectConfig("gaeilge", "Gaeilge", ("ga",)),
    BIEPLeavingCycleSubjectConfig("english", "English", ("en",)),
    BIEPLeavingCycleSubjectConfig("french", "French", ("en", "ga")),
    BIEPLeavingCycleSubjectConfig("history", "History", ("en", "ga")),
    BIEPLeavingCycleSubjectConfig("business", "Business", ("en", "ga")),
    BIEPLeavingCycleSubjectConfig("accounting", "Accounting", ("en", "ga")),
    BIEPLeavingCycleSubjectConfig("art", "Art", ("en", "ga")),
    BIEPLeavingCycleSubjectConfig("music", "Music", ("en", "ga")),
    BIEPLeavingCycleSubjectConfig("computer_science", "Computer Science", ("en", "ga")),
]

JC_SUBJECT_CONFIG: list[BIEPJuniorCycleSubjectConfig] = [
    BIEPJuniorCycleSubjectConfig("mathematics", "Mathematics", ("en", "ga")),
    BIEPJuniorCycleSubjectConfig("english", "English", ("en", "ga")),
    BIEPJuniorCycleSubjectConfig("gaeilge", "Gaeilge", ("ga",)),
    BIEPJuniorCycleSubjectConfig("science", "Science", ("en", "ga")),
    BIEPJuniorCycleSubjectConfig("history", "History", ("en", "ga")),
    BIEPJuniorCycleSubjectConfig("geography", "Geography", ("en", "ga")),
    BIEPJuniorCycleSubjectConfig("french", "French", ("en", "ga")),
    BIEPJuniorCycleSubjectConfig("business", "Business", ("en", "ga")),
]

GCSE_SUBJECT_CONFIG: list[BIEPGCSEPrioritySubjectConfig] = [
    BIEPGCSEPrioritySubjectConfig(
        "mathematics", "Mathematics", {"aqa": "8462", "ocr": "J560", "edexcel": "1MA1"}
    ),
    BIEPGCSEPrioritySubjectConfig(
        "english_language", "English Language", {"aqa": "8700", "ocr": "J351", "edexcel": "1EN0"}
    ),
    BIEPGCSEPrioritySubjectConfig(
        "english_literature",
        "English Literature",
        {"aqa": "8702", "ocr": "J352", "edexcel": "1ET0"},
    ),
    BIEPGCSEPrioritySubjectConfig(
        "biology", "Biology", {"aqa": "8461", "ocr": "J247", "edexcel": "1BI0"}
    ),
    BIEPGCSEPrioritySubjectConfig(
        "chemistry", "Chemistry", {"aqa": "8462", "ocr": "J248", "edexcel": "1CH0"}
    ),
    BIEPGCSEPrioritySubjectConfig(
        "physics", "Physics", {"aqa": "8463", "ocr": "J249", "edexcel": "1PH0"}
    ),
    BIEPGCSEPrioritySubjectConfig(
        "computer_science", "Computer Science", {"aqa": "8525", "ocr": "J277", "edexcel": "1CP2"}
    ),
    BIEPGCSEPrioritySubjectConfig(
        "history", "History", {"aqa": "8145", "ocr": "J410", "edexcel": "1HI0"}
    ),
    BIEPGCSEPrioritySubjectConfig(
        "geography", "Geography", {"aqa": "8035", "ocr": "J383", "edexcel": "1GA0"}
    ),
]

A_LEVEL_SUBJECT_CONFIG: list[BIEPALevelPrioritySubjectConfig] = [
    BIEPALevelPrioritySubjectConfig(
        "mathematics", "Mathematics", {"aqa": "7357", "ocr": "H240", "edexcel": "9MA0"}
    ),
    BIEPALevelPrioritySubjectConfig(
        "further_mathematics",
        "Further Mathematics",
        {"aqa": "7367", "ocr": "H245", "edexcel": "9FM0"},
    ),
    BIEPALevelPrioritySubjectConfig(
        "english_literature",
        "English Literature",
        {"aqa": "7717", "ocr": "H472", "edexcel": "9ET0"},
    ),
    BIEPALevelPrioritySubjectConfig(
        "english_language", "English Language", {"aqa": "7702", "ocr": "H470", "edexcel": "9EN0"}
    ),
    BIEPALevelPrioritySubjectConfig(
        "biology", "Biology", {"aqa": "7402", "ocr": "H420", "edexcel": "9BN0"}
    ),
    BIEPALevelPrioritySubjectConfig(
        "chemistry", "Chemistry", {"aqa": "7405", "ocr": "H433", "edexcel": "9CH0"}
    ),
    BIEPALevelPrioritySubjectConfig(
        "physics", "Physics", {"aqa": "7408", "ocr": "H556", "edexcel": "9PH0"}
    ),
    BIEPALevelPrioritySubjectConfig(
        "psychology", "Psychology", {"aqa": "7182", "ocr": "H180", "edexcel": "9PS0"}
    ),
    BIEPALevelPrioritySubjectConfig(
        "history", "History", {"aqa": "7042", "ocr": "H505", "edexcel": "9HI0"}
    ),
    BIEPALevelPrioritySubjectConfig(
        "geography", "Geography", {"aqa": "7037", "ocr": "H481", "edexcel": "9GE0"}
    ),
    BIEPALevelPrioritySubjectConfig(
        "economics", "Economics", {"aqa": "7126", "ocr": "H460", "edexcel": "9EC0"}
    ),
    BIEPALevelPrioritySubjectConfig(
        "business", "Business", {"aqa": "7132", "ocr": "H431", "edexcel": "9BS0"}
    ),
    BIEPALevelPrioritySubjectConfig(
        "history_of_art", "History of Art", {"aqa": "7203", "ocr": "H401", "edexcel": "9HA0"}
    ),
    BIEPALevelPrioritySubjectConfig(
        "politics", "Politics", {"aqa": "7152", "ocr": "H485", "edexcel": "9PL0"}
    ),
    BIEPALevelPrioritySubjectConfig(
        "sociology", "Sociology", {"aqa": "7192", "ocr": "H180", "edexcel": "9SC0"}
    ),
]

_SPLITTER = RecursiveSplitter()


def _build_lc_chunk_class(subject: BIEPLeavingCycleSubjectConfig, language: str) -> type[Any]:
    memo_type_id = f"cianfhoghlaim.lc.{subject.slug}.{language}.Chunk/v1"

    @dataclass
    class LeavingCycleChunk:
        __coco_memo_type_id__ = memo_type_id

        chunk_id: str
        subject: str
        language: str
        level: str
        filename: str
        chunk_index: int
        ncca_lo_code: str
        topic_title: str
        text: str
        embedding: Annotated[NDArray[Any], EMBEDDER]

    return LeavingCycleChunk


def _build_jc_chunk_class(subject: BIEPJuniorCycleSubjectConfig, language: str) -> type[Any]:
    memo_type_id = f"cianfhoghlaim.jc.{subject.slug}.{language}.Chunk/v1"

    @dataclass
    class JuniorCycleChunk:
        __coco_memo_type_id__ = memo_type_id

        chunk_id: str
        subject: str
        language: str
        level: str
        filename: str
        chunk_index: int
        ncca_lo_code: str
        topic_title: str
        text: str
        embedding: Annotated[NDArray[Any], EMBEDDER]

    return JuniorCycleChunk


def _build_gcse_chunk_class(subject: BIEPGCSEPrioritySubjectConfig, board: str) -> type[Any]:
    memo_type_id = f"cianfhoghlaim.gcse.{board}.{subject.slug}.Chunk/v1"

    @dataclass
    class GCSEChunk:
        __coco_memo_type_id__ = memo_type_id

        chunk_id: str
        subject: str
        board: str
        qualification: str
        tier: str
        filename: str
        chunk_index: int
        spec_code: str
        text: str
        embedding: Annotated[NDArray[Any], EMBEDDER]

    return GCSEChunk


def _build_a_level_chunk_class(
    subject: BIEPALevelPrioritySubjectConfig,
    board: str,
) -> type[Any]:
    memo_type_id = f"cianfhoghlaim.a_level.{board}.{subject.slug}.Chunk/v1"

    @dataclass
    class ALevelChunk:
        __coco_memo_type_id__ = memo_type_id

        chunk_id: str
        subject: str
        board: str
        qualification: str
        level: str
        filename: str
        chunk_index: int
        spec_code: str
        text: str
        embedding: Annotated[NDArray[Any], EMBEDDER]

    return ALevelChunk


def _build_lc_process_fn(
    subject: BIEPLeavingCycleSubjectConfig,
    language: str,
    chunk_cls: type[Any],
) -> Any:
    _ = (subject, language, chunk_cls)
    lc_extract_chunk = four_stage_extraction.lc_extract_chunk

    @coco.fn(memo=True)
    async def process_lc_chunk(
        chunk_text: str,
        subject: str,
        language: str,
        level: str,
        filename: str,
        chunk_index: int,
        ncca_lo_code: str,
        topic_title: str,
        target_table: Any = None,
    ) -> None:
        _ = (level, topic_title)
        await lc_extract_chunk(
            chunk_text=chunk_text,
            subject=subject,
            language=language,
            ncca_lo_code=ncca_lo_code,
            filename=filename,
            chunk_index=chunk_index,
            target_table=target_table,
        )

    return process_lc_chunk


def _build_jc_process_fn(
    subject: BIEPJuniorCycleSubjectConfig,
    language: str,
    chunk_cls: type[Any],
) -> Any:
    _ = (subject, language, chunk_cls)
    jc_extract_chunk = four_stage_extraction.jc_extract_chunk

    @coco.fn(memo=True)
    async def process_jc_chunk(
        chunk_text: str,
        subject: str,
        language: str,
        level: str,
        filename: str,
        chunk_index: int,
        ncca_lo_code: str,
        topic_title: str,
        target_table: Any = None,
    ) -> None:
        _ = (level, topic_title)
        await jc_extract_chunk(
            chunk_text=chunk_text,
            subject=subject,
            language=language,
            ncca_lo_code=ncca_lo_code,
            filename=filename,
            chunk_index=chunk_index,
            target_table=target_table,
        )

    return process_jc_chunk


def _build_gcse_process_fn(
    subject: BIEPGCSEPrioritySubjectConfig,
    board: str,
    language: str,
    chunk_cls: type[Any],
) -> Any:
    _ = (subject, board, chunk_cls)
    gcse_extract_chunk = four_stage_extraction.gcse_extract_chunk

    @coco.fn(memo=True)
    async def process_gcse_chunk(
        chunk_text: str,
        subject: str,
        board: str,
        qualification: str,
        tier: str,
        filename: str,
        chunk_index: int,
        spec_code: str,
        target_table: Any = None,
    ) -> None:
        _ = (qualification, tier)
        await gcse_extract_chunk(
            chunk_text=chunk_text,
            subject=subject,
            board=board,
            language=language,
            ncca_lo_code=spec_code,
            filename=filename,
            chunk_index=chunk_index,
            target_table=target_table,
        )

    return process_gcse_chunk


def _build_a_level_process_fn(
    subject: BIEPALevelPrioritySubjectConfig,
    board: str,
    language: str,
    chunk_cls: type[Any],
) -> Any:
    _ = (subject, board, chunk_cls)
    alevel_extract_chunk = four_stage_extraction.alevel_extract_chunk

    @coco.fn(memo=True)
    async def process_a_level_chunk(
        chunk_text: str,
        subject: str,
        board: str,
        qualification: str,
        level: str,
        filename: str,
        chunk_index: int,
        spec_code: str,
        target_table: Any = None,
    ) -> None:
        _ = (qualification, level)
        await alevel_extract_chunk(
            chunk_text=chunk_text,
            subject=subject,
            board=board,
            language=language,
            ncca_lo_code=spec_code,
            filename=filename,
            chunk_index=chunk_index,
            target_table=target_table,
        )

    return process_a_level_chunk


def _build_jc_app_main(
    subject: BIEPJuniorCycleSubjectConfig,
    language: str,
    chunk_cls: type[Any],
    process_fn: Any,
) -> Any:
    table_name = f"cianfhoghlaim.ireland.junior_cycle.{subject.slug}.common_{language}_chunks"

    @coco.fn
    async def jc_app_main() -> None:
        target = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=table_name,
            table_schema=await lancedb.TableSchema.from_class(
                chunk_cls,
                primary_key=["chunk_id"],
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="text")

        for row in read_ducklake_rows(
            (
                f"cianfhoghlaim.education.ireland.junior_cycle.{subject.slug}",
                "cianfhoghlaim.ie_documents",
            )
        ):
            if str(row.get("subject", subject.slug)).lower() != subject.slug:
                continue
            body = str(row.get("markdown_text") or row.get("text") or "")
            fname = str(row.get("filename") or "ducklake_jc")
            for idx, piece in enumerate(
                _SPLITTER.split(body, chunk_size=1500, chunk_overlap=250, language="markdown")
            ):
                if piece.text.strip():
                    await process_fn(
                        piece.text,
                        subject.slug,
                        language,
                        "common",
                        fname,
                        idx,
                        str(row.get("ncca_lo_code") or ""),
                        str(row.get("topic_title") or ""),
                        target,
                    )

    jc_app_main.__name__ = f"ireland_jc_{subject.slug}_{language}_app_main"
    return jc_app_main


_DEFAULT_JC_CHUNK = _build_jc_chunk_class(JC_SUBJECT_CONFIG[0], "en")
_DEFAULT_JC_PROC = _build_jc_process_fn(JC_SUBJECT_CONFIG[0], "en", _DEFAULT_JC_CHUNK)
app = coco.App(
    coco.AppConfig(name="biep_four_stage_factory"),
    _build_jc_app_main(JC_SUBJECT_CONFIG[0], "en", _DEFAULT_JC_CHUNK, _DEFAULT_JC_PROC),
)


def get_4_stage_manifest() -> dict[str, Any]:
    """Return the canonical 4-stage CocoIndex factory manifest."""
    return {
        "stages": {
            "lc": {
                "subjects": list(LC_SUBJECTS),
                "subject_count": len(LC_SUBJECTS),
                "app_count": 11,
            },
            "jc": {
                "subjects": list(JC_SUBJECTS),
                "subject_count": len(JC_SUBJECTS),
                "app_count": 16,
            },
            "gcse": {
                "subjects": [s.slug for s in GCSE_SUBJECT_CONFIG],
                "subject_count": len(GCSE_SUBJECT_CONFIG),
                "board_count": len(ENGLAND_BOARDS),
                "app_count": len(GCSE_SUBJECT_CONFIG) * len(ENGLAND_BOARDS),
            },
            "a_level": {
                "subjects": [s.slug for s in A_LEVEL_SUBJECT_CONFIG],
                "subject_count": len(A_LEVEL_SUBJECT_CONFIG),
                "board_count": len(ENGLAND_BOARDS),
                "app_count": len(A_LEVEL_SUBJECT_CONFIG) * len(ENGLAND_BOARDS),
            },
        },
        "total_unique_subjects": (
            len(LC_SUBJECTS)
            + len(JC_SUBJECTS)
            + len(GCSE_SUBJECT_CONFIG)
            + len(A_LEVEL_SUBJECT_CONFIG)
        ),
        "total_apps": 11
        + 16
        + (len(GCSE_SUBJECT_CONFIG) * len(ENGLAND_BOARDS))
        + (len(A_LEVEL_SUBJECT_CONFIG) * len(ENGLAND_BOARDS)),
    }


__all__ = [
    "A_LEVEL_STRUCTURED_FUNCTIONS",
    "A_LEVEL_SUBJECTS",
    "A_LEVEL_SUBJECT_CONFIG",
    "ENGLAND_BOARDS",
    "GCSE_STRUCTURED_FUNCTIONS",
    "GCSE_SUBJECTS",
    "GCSE_SUBJECT_CONFIG",
    "JC_STRUCTURED_FUNCTIONS",
    "JC_SUBJECTS",
    "JC_SUBJECT_CONFIG",
    "LC_STRUCTURED_FUNCTIONS",
    "LC_SUBJECTS",
    "LC_SUBJECT_CONFIG",
    "BIEPALevelPrioritySubjectConfig",
    "BIEPGCSEPrioritySubjectConfig",
    "BIEPJuniorCycleSubjectConfig",
    "BIEPLeavingCycleSubjectConfig",
    "_build_a_level_chunk_class",
    "_build_a_level_process_fn",
    "_build_gcse_chunk_class",
    "_build_gcse_process_fn",
    "_build_jc_app_main",
    "_build_jc_chunk_class",
    "_build_jc_process_fn",
    "_build_lc_chunk_class",
    "_build_lc_process_fn",
    "app",
    "get_4_stage_manifest",
    "get_structured_function",
    "shared_lifespan",
]
