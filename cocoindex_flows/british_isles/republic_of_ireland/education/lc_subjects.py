"""Ireland NCCA Leaving Certificate Subject Factory & Parameterised Flows — CocoIndex 1.4 Apps.

Unifies `biep_parity/ireland_lc_factory.py` (15 LC subjects x bilingual Apps + `search_<subject>`
closures) and `subjects/lc_subject_embedding.py` (parameterised `lc_subject_embedding` + `query_lc_subject`).
Mounts `cianfhoghlaim.ireland.leaving_cycle.<subject>.untiered_<lang>_chunks` and
`cianfhoghlaim.lc.<subject>.<level>_<lang>` with dual vector + BM25 FTS (`declare_fts_index`) indices.
"""

from __future__ import annotations

import io
import os
import pathlib
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated, Any

import structlog
import yaml  # type: ignore[import-untyped]
from numpy.typing import NDArray

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows._shared.cocoindex_query_api import async_hybrid_search_lance_table, get_search
from cocoindex_flows._shared.ducklake_source import read_ducklake_rows, resolve_stedding_dir
from cocoindex_flows._shared.live import COMMON_EXCLUDES, live_walk

try:
    from schemas_src import extractors as b
except ImportError:  # pragma: no cover
    b = None  # type: ignore[assignment]

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.ops.text import RecursiveSplitter  # type: ignore[import-not-found]
    from cocoindex.resources.file import (  # type: ignore[import-not-found]
        FileLike,
        PatternFilePathMatcher,
    )
    from cocoindex.resources.id import IdGenerator  # type: ignore[import-not-found]
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    RecursiveSplitter = None  # type: ignore[assignment]
    FileLike = None  # type: ignore[assignment]
    PatternFilePathMatcher = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]


@dataclass(frozen=True)
class LCSubjectConfig:
    """One NCCA Leaving Certificate subject row."""

    slug: str
    display_name: str
    languages: tuple[str, ...]


LC_SUBJECT_CONFIG: list[LCSubjectConfig] = [
    LCSubjectConfig("mathematics", "Mathematics", ("en", "ga")),
    LCSubjectConfig("chemistry", "Chemistry", ("en", "ga")),
    LCSubjectConfig("computer_science", "Computer Science", ("en", "ga")),
    LCSubjectConfig("gaeilge", "Gaeilge", ("ga",)),
    LCSubjectConfig("english", "English", ("en", "ga")),
    LCSubjectConfig("geography", "Geography", ("en", "ga")),
    LCSubjectConfig("accounting", "Accounting", ("en", "ga")),
    LCSubjectConfig("business", "Business", ("en", "ga")),
    LCSubjectConfig("french", "French", ("fr", "ga")),
    LCSubjectConfig("history", "History", ("en", "ga")),
    LCSubjectConfig("art", "Art", ("en", "ga")),
    LCSubjectConfig("music", "Music", ("en", "ga")),
    LCSubjectConfig("applied_mathematics", "Applied Mathematics", ("en", "ga")),
    LCSubjectConfig("physics", "Physics", ("en", "ga")),
    LCSubjectConfig("ukrainian", "Ukrainian", ("uk", "en", "ga")),
]

_DEFAULT_ROOT = pathlib.Path(
    os.getenv(
        "TUATHA_CORPUS_ROOT",
        str(
            pathlib.Path(__file__).resolve().parents[3]
            / "downloads"
            / "british_isles"
            / "republic_of_ireland"
            / "leaving_certificate"
        ),
    )
)

_CONFIG_PATH = pathlib.Path(
    os.getenv(
        "CIANFHOGHLAIM_LC_SUBJECT_CONFIG",
        str(pathlib.Path(__file__).resolve().parents[2] / "subjects" / "lc_subject_config.yaml"),
    )
)


def _load_subject_config() -> list[dict[str, str]]:
    fallback = [
        {"subject": "mathematics", "dagster_asset_key": "lc_mathematics_embedding"},
        {"subject": "chemistry", "dagster_asset_key": "lc_chemistry_embedding"},
        {"subject": "geography", "dagster_asset_key": "lc_geography_embedding"},
        {"subject": "english", "dagster_asset_key": "lc_english_embedding"},
        {"subject": "gaeilge", "dagster_asset_key": "lc_gaeilge_embedding"},
        {"subject": "computer_science", "dagster_asset_key": "lc_computer_science_embedding"},
    ]
    if not _CONFIG_PATH.exists():
        return fallback
    try:
        cfg = yaml.safe_load(_CONFIG_PATH.read_text(encoding="utf-8"))
        if not cfg or "subjects" not in cfg:
            return fallback
        return list(cfg["subjects"])
    except Exception:
        return fallback


SUBJECTS_CONFIG: list[dict[str, str]] = _load_subject_config()


def _subject_root(subject: str) -> pathlib.Path:
    stedding_cand = (
        resolve_stedding_dir()
        / "downloads"
        / "british_isles"
        / "republic_of_ireland"
        / "leaving_certificate"
        / subject
    )
    default_dir = stedding_cand if stedding_cand.is_dir() else (_DEFAULT_ROOT / subject)
    return pathlib.Path(os.getenv(f"CIANFHOGHLAIM_{subject.upper()}_ROOT", str(default_dir)))


@dataclass
class SubjectChunk:
    """One chunked + embedded paragraph from any LC subject PDF."""

    __coco_memo_type_id__ = "cianfhoghlaim.curriculum.SubjectChunk/v1"

    chunk_id: str
    subject: str
    level: str
    language: str
    filename: str
    chunk_index: int
    text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


def _extract_bytes_text(raw_bytes: bytes, suffix: str) -> str:
    if suffix.lower() == ".pdf":
        try:
            import fitz

            doc = fitz.open(stream=io.BytesIO(raw_bytes), filetype="pdf")
            try:
                return "\n".join(page.get_text() for page in doc)
            finally:
                doc.close()
        except Exception:
            return ""
    return raw_bytes.decode("utf-8", errors="replace")


_SUBJECT_CLASS_PREFIX = {
    "mathematics": "Math",
    "chemistry": "Chem",
    "computer_science": "Comp",
    "gaeilge": "Gael",
    "english": "Engl",
    "geography": "Geog",
    "accounting": "Acct",
    "business": "Bus",
    "french": "Fren",
    "history": "Hist",
    "art": "Art",
    "music": "Mus",
    "applied_mathematics": "AppMath",
    "physics": "Phys",
    "ukrainian": "Ukr",
}

__all__ = [
    "COCOINDEX_AVAILABLE",
    "LC_SUBJECT_CONFIG",
    "SUBJECTS_CONFIG",
    "LCSubjectConfig",
    "SubjectChunk",
    "app",
    "lc_subject_app_main",
    "lc_subject_embedding_app",
    "process_lc_subject_pdf",
    "query_lc_subject",
    "shared_lifespan",
]

if COCOINDEX_AVAILABLE:
    _SPLITTER = RecursiveSplitter()

    @coco.fn(memo=True)
    async def process_lc_subject_pdf(
        file_path: pathlib.PurePath,
        text: str,
        subject: str,
        level: str,
        language: str,
        target_table: lancedb.TableTarget[SubjectChunk],
    ) -> None:
        embedder = coco.use_context(EMBEDDER)
        filename = file_path.name
        chunks = _SPLITTER.split(text, chunk_size=1200, chunk_overlap=200, language="markdown")
        for idx, chunk in enumerate(chunks):
            if not chunk.text.strip():
                continue
            vec = await embedder.embed(chunk.text, prompt_name="Document")
            target_table.declare_row(
                row=SubjectChunk(
                    chunk_id=f"{file_path}#{idx}",
                    subject=subject,
                    level=level,
                    language=language,
                    filename=filename,
                    chunk_index=idx,
                    text=chunk.text,
                    embedding=vec,
                )
            )

    @coco.fn(memo=True)
    async def _process_lc_file(
        file: FileLike,
        subject: str,
        level: str,
        language: str,
        target_table: lancedb.TableTarget[SubjectChunk],
    ) -> None:
        raw_bytes = await file.read()
        p = pathlib.PurePath(str(file.file_path))
        text = _extract_bytes_text(raw_bytes, p.suffix)
        if text.strip():
            await process_lc_subject_pdf(p, text, subject, level, language, target_table)

    @coco.fn
    async def lc_subject_app_main(
        subject: str,
        sourcedir: pathlib.Path,
        level: str,
        language: str,
    ) -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=f"cianfhoghlaim.lc.{subject}.{level}_{language}",
            table_schema=await lancedb.TableSchema.from_class(
                SubjectChunk,
                primary_key=["chunk_id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="text")

        for row in read_ducklake_rows(
            (
                f"{subject}_lc.{subject}_documents",
                "leaving_cert_lc6.lc5_documents",
                "cianfhoghlaim.bronze.ireland_leaving_cert.lc5_documents",
                "cianfhoghlaim.ie_documents",
            )
        ):
            if str(row.get("subject") or "").lower() != subject:
                continue
            body = str(row.get("markdown_text") or row.get("text") or "")
            fname = str(row.get("filename") or f"{subject}.md")
            if body.strip():
                await process_lc_subject_pdf(
                    pathlib.PurePath(fname),
                    body,
                    subject,
                    level,
                    language,
                    target_table,
                )

        if sourcedir.is_dir():
            files = live_walk(
                sourcedir,
                path_matcher=PatternFilePathMatcher(
                    included_patterns=["**/*.pdf", "**/*.md", "**/*.txt"],
                    excluded_patterns=list(COMMON_EXCLUDES),
                ),
            )
            await coco.mount_each(
                _process_lc_file,
                files.items(),
                subject,
                level,
                language,
                target_table,
            )

    @coco.fn
    async def lc_subject_embedding_app(
        subject: str,
        level: str = "hl",
        language: str = "en",
    ) -> None:
        await lc_subject_app_main(subject, _subject_root(subject), level, language)

    app = coco.App(
        coco.AppConfig(name="lc_subject_embedding"),
        lc_subject_embedding_app,
        subject="mathematics",
        level="hl",
        language="en",
    )

    def _build_untiered_lc_app(subject: LCSubjectConfig, language: str) -> tuple[coco.App, type[Any]]:
        prefix = _SUBJECT_CLASS_PREFIX.get(subject.slug, subject.slug.title().replace("_", ""))
        cls_name = f"{prefix}{language.title()}Chunk"
        memo_type_id = f"cianfhoghlaim.lc.untiered.{subject.slug}.{language}/v1"

        @dataclass
        class _UntieredChunk:
            __coco_memo_type_id__ = memo_type_id

            chunk_id: str
            subject: str
            language: str
            text: str
            embedding: Annotated[NDArray[Any], EMBEDDER]
            source_url: str
            document_type: str
            coursework_track: str = "written_exam"
            extracted_at: str = ""

        _UntieredChunk.__name__ = cls_name
        _UntieredChunk.__qualname__ = cls_name

        table_name = f"cianfhoghlaim.ireland.leaving_cycle.{subject.slug}.untiered_{language}_chunks"

        @coco.fn(memo=True)
        async def _proc_text(src_url: str, raw: str, table: lancedb.TableTarget[Any]) -> None:
            chunks = _SPLITTER.split(raw, chunk_size=1800, chunk_overlap=300, language="markdown")
            if not chunks:
                return
            id_gen = IdGenerator()
            embedder = coco.use_context(EMBEDDER)
            now_iso = datetime.now(UTC).isoformat()
            for chunk in chunks:
                if not chunk.text.strip():
                    continue
                vec = await embedder.embed(chunk.text, prompt_name="Document")
                table.declare_row(
                    row=_UntieredChunk(
                        chunk_id=str(await id_gen.next_id(f"{src_url}:{chunk.text[:64]}")),
                        subject=subject.slug,
                        language=language,
                        text=chunk.text,
                        embedding=vec,
                        source_url=src_url,
                        document_type=f"ireland_lc_{subject.slug}",
                        extracted_at=now_iso,
                    )
                )

        @coco.fn(memo=True)
        async def _proc_file(file: FileLike, table: lancedb.TableTarget[Any]) -> None:
            txt = await file.read_text()
            if txt.strip():
                await _proc_text(str(file.file_path), txt, table)

        _proc_file.__name__ = f"process_ireland_lc_{subject.slug}_{language}_file"

        @coco.fn
        async def _main() -> None:
            target = await lancedb.mount_table_target(
                LANCE_DB,
                table_name=table_name,
                table_schema=await lancedb.TableSchema.from_class(
                    _UntieredChunk,
                    primary_key=["chunk_id"],
                ),
            )
            target.declare_vector_index(column="embedding")
            target.declare_fts_index(column="text")

            for row in read_ducklake_rows(
                (
                    "cianfhoghlaim.bronze.ireland_leaving_cert.lc5_documents",
                    "cianfhoghlaim.ie_documents",
                )
            ):
                if str(row.get("subject") or "").lower() != subject.slug:
                    continue
                body = str(row.get("markdown_text") or row.get("text") or "")
                src = str(row.get("source_url") or row.get("filename") or "ducklake")
                if body.strip():
                    await _proc_text(src, body, target)

            sdir = _subject_root(subject.slug)
            if sdir.is_dir():
                files = live_walk(
                    sdir,
                    path_matcher=PatternFilePathMatcher(
                        included_patterns=["**/*.md", "**/*.txt", "**/*.json"],
                        excluded_patterns=list(COMMON_EXCLUDES),
                    ),
                )
                await coco.mount_each(_proc_file, files.items(), target)

        _main.__name__ = f"ireland_lc_{subject.slug}_{language}_app_main"
        app_name = f"ireland_lc_{subject.slug}_untiered_{language}_embedding"
        return coco.App(coco.AppConfig(name=app_name), _main), _UntieredChunk

    for _subj in LC_SUBJECT_CONFIG:
        _search_fn_name = f"search_{_subj.slug}"
        globals()[_search_fn_name] = get_search(f"ireland_lc_{_subj.slug}_embedding")
        __all__.append(_search_fn_name)
        for _lang in _subj.languages:
            _u_app, _u_chunk = _build_untiered_lc_app(_subj, _lang)
            _u_name = f"ireland_lc_{_subj.slug}_untiered_{_lang}_embedding"
            globals()[_u_name] = _u_app
            globals()[_u_chunk.__name__] = _u_chunk
            __all__.extend((_u_name, _u_chunk.__name__))
else:  # pragma: no cover
    app = None  # type: ignore[assignment]
    lc_subject_embedding_app = None  # type: ignore[assignment]
    lc_subject_app_main = None  # type: ignore[assignment]
    process_lc_subject_pdf = None  # type: ignore[assignment]
    for _subj in LC_SUBJECT_CONFIG:
        _search_fn_name = f"search_{_subj.slug}"
        globals()[_search_fn_name] = get_search(f"ireland_lc_{_subj.slug}_embedding")
        __all__.append(_search_fn_name)


async def query_lc_subject(
    subject: str,
    query: str,
    level: str = "hl",
    language: str = "en",
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Hybrid vector + BM25 RRF search over `cianfhoghlaim.lc.<subject>.<level>_<language>`."""
    return await async_hybrid_search_lance_table(
        f"cianfhoghlaim.lc.{subject}.{level}_{language}",
        query,
        top_k=top_k,
    )
