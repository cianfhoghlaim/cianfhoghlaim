"""Unified CocoIndex 1.4 British Isles Education Factory (DuckLake + Live Corpus -> LanceDB Hybrid RRF).

Powers all 8 British Isles subnations (`ie`, `eng`, `ni`, `sct`, `wls`, `im`, `je`, `gg`),
Primary & Secondary phases, and BIEP parity flows via `EmbeddingGemma2Embedder` (`768`-d default)
with dual vector (`declare_vector_index`) + BM25 FTS (`declare_fts_index`) indices.
"""

from __future__ import annotations

import os
import pathlib
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated, Any

import cocoindex as coco
from cocoindex.connectors import lancedb
from cocoindex.ops.text import RecursiveSplitter
from cocoindex.resources.file import FileLike, PatternFilePathMatcher
from cocoindex.resources.id import IdGenerator
from numpy.typing import NDArray

from .._shared._lifespan import EMBEDDER, LANCE_DB, shared_lifespan
from .._shared.ducklake_source import read_ducklake_rows, resolve_stedding_dir
from .._shared.live import COMMON_EXCLUDES, live_walk

try:
    from schemas_src import extractors as b
except ImportError:  # pragma: no cover
    b = None  # type: ignore[assignment]

_SPLITTER = RecursiveSplitter()


@dataclass(frozen=True)
class BIEducationFlowSpec:
    app_name: str
    subnation_dir: str
    subnation_slug: str
    phase: str
    language: str
    description: str
    subdir_filter: str | None = None
    table_name_override: str | None = None
    prefilter_fn: Any = None


@dataclass
class BIEducationChunk:
    __coco_memo_type_id__ = "cianfhoghlaim.curriculum.BIEducationChunk/v1"

    chunk_id: str
    subnation_slug: str
    education_phase: str
    language: str
    source_path: str
    text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


def _resolve_bi_downloads_root() -> pathlib.Path:
    env_root = os.getenv("BIEP_DOWNLOADS_ROOT")
    if env_root:
        return pathlib.Path(env_root)
    stedding_bi = resolve_stedding_dir() / "downloads" / "british_isles"
    if stedding_bi.exists():
        return stedding_bi
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    return repo_root / "downloads" / "british_isles"


def build_bi_education_app(spec: BIEducationFlowSpec) -> coco.App:
    """Build a CocoIndex 1.4 App reading from DuckLake (`<subnation>_documents` / `<subnation>_curriculum_cohorts`) and local `live_walk`."""
    table_name = (
        spec.table_name_override
        or f"cianfhoghlaim.{spec.subnation_slug}.education.{spec.phase}_{spec.language}_chunks"
    )
    corpus_dir = _resolve_bi_downloads_root() / spec.subnation_dir
    if spec.subdir_filter and (corpus_dir / spec.subdir_filter).exists():
        corpus_dir = corpus_dir / spec.subdir_filter

    @coco.fn(memo=True)
    async def _process_text(
        source_path: str,
        raw_text: str,
        table: lancedb.TableTarget[BIEducationChunk],
    ) -> None:
        chunks = _SPLITTER.split(
            raw_text,
            chunk_size=1800,
            chunk_overlap=300,
            language="markdown",
        )
        if not chunks:
            return
        id_gen = IdGenerator()
        embedder = coco.use_context(EMBEDDER)
        for chunk in chunks:
            if not chunk.text.strip():
                continue
            if spec.prefilter_fn is not None and not bool(spec.prefilter_fn(chunk.text)):
                continue
            vec = await embedder.embed(chunk.text, prompt_name="Document")
            cid = str(
                await id_gen.next_id(f"{spec.app_name}:{source_path}:{chunk.text[:64]}")
            )
            table.declare_row(
                row=BIEducationChunk(
                    chunk_id=cid,
                    subnation_slug=spec.subnation_slug,
                    education_phase=spec.phase,
                    language=spec.language,
                    source_path=source_path,
                    text=chunk.text,
                    embedding=vec,
                )
            )

    @coco.fn(memo=True)
    async def _process_file(
        file: FileLike,
        table: lancedb.TableTarget[BIEducationChunk],
    ) -> None:
        text = await file.read_text()
        if text.strip():
            await _process_text(str(file.file_path), text, table)

    _process_file.__name__ = f"process_{spec.app_name}_file"

    @coco.fn
    async def _app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=table_name,
            table_schema=await lancedb.TableSchema.from_class(
                BIEducationChunk,
                primary_key=["chunk_id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="text")

        ducklake_candidates = (
            "cianfhoghlaim.extracted_documents",
            f"cianfhoghlaim.{spec.subnation_slug}_documents",
            f"cianfhoghlaim.{spec.subnation_slug}_curriculum_cohorts",
            f"{spec.subnation_slug}_education.{spec.subnation_slug}_curriculum_subjects",
            f"cianfhoghlaim.{spec.subnation_slug}_curriculum_subjects",
        )
        for row in read_ducklake_rows(ducklake_candidates):
            row_sub = str(row.get("subnation_slug") or row.get("subnation") or "").lower()
            if row_sub and row_sub not in {spec.subnation_slug.lower(), spec.subnation_dir.lower()}:
                continue
            body = str(
                row.get("markdown_text")
                or row.get("content_text")
                or row.get("description")
                or row.get("text")
                or ""
            )
            src = str(
                row.get("source_url") or row.get("local_path") or row.get("s3_uri") or row.get("filename") or "ducklake"
            )
            if body.strip():
                await _process_text(src, body, target_table)

        if corpus_dir.is_dir():
            files = live_walk(
                corpus_dir,
                path_matcher=PatternFilePathMatcher(
                    included_patterns=["**/*.md", "**/*.txt", "**/*.json"],
                    excluded_patterns=list(COMMON_EXCLUDES),
                ),
            )
            await coco.mount_each(_process_file, files.items(), target_table)

    _app_main.__name__ = f"{spec.app_name}_main"

    return coco.App(
        coco.AppConfig(name=spec.app_name),
        _app_main,
    )


@dataclass(frozen=True)
class BIJurisdictionConfig:
    """One British Isles parity jurisdiction row."""

    slug: str
    iso3: str
    display_name: str
    iso3_long: str
    subnation_dir: str = ""
    subnation_slug: str = ""


JURISDICTION_CONFIG: list[BIJurisdictionConfig] = [
    BIJurisdictionConfig("ga", "ga", "Gaeilge (Ireland)", "ga", "republic_of_ireland", "ie"),
    BIJurisdictionConfig("en", "eng", "England", "eng", "england", "eng"),
    BIJurisdictionConfig("ni", "nir", "Northern Ireland", "ni", "northern_ireland", "ni"),
    BIJurisdictionConfig("sct", "sct", "Scotland", "sct", "scotland", "sct"),
    BIJurisdictionConfig("wls", "wls", "Wales", "wls", "wales", "wls"),
    BIJurisdictionConfig("isle_of_man", "iom", "Isle of Man", "iom", "isle_of_man", "im"),
    BIJurisdictionConfig("jersey", "jey", "Jersey", "jey", "jersey", "je"),
    BIJurisdictionConfig("guernsey", "ggy", "Guernsey", "ggy", "guernsey", "gg"),
]

_CHUNK_CLASS_NAMES = {
    "ga": "GaeilgeEducationChunk",
    "en": "EnglandEducationChunk",
    "ni": "NorthernIrelandEducationChunk",
    "sct": "ScotlandEducationChunk",
    "wls": "WalesEducationChunk",
    "isle_of_man": "IsleOfManEducationChunk",
    "jersey": "JerseyEducationChunk",
    "guernsey": "GuernseyEducationChunk",
}


def _build_parity_app(
    jurisdiction: BIJurisdictionConfig,
    *,
    prefilter_fn: Any = None,
) -> tuple[coco.App, type[Any]]:
    class_name = _CHUNK_CLASS_NAMES[jurisdiction.slug]
    memo_type_id = f"cianfhoghlaim.biep.{jurisdiction.slug}.Chunk/v1"

    @dataclass
    class _Chunk:
        __coco_memo_type_id__ = memo_type_id

        chunk_id: str
        jurisdiction: str
        text: str
        embedding: Annotated[NDArray[Any], EMBEDDER]
        source_url: str
        document_type: str
        extracted_at: str

    _Chunk.__name__ = class_name
    _Chunk.__qualname__ = class_name

    table_name = f"cianfhoghlaim.biep.{jurisdiction.slug}.education_chunks"
    sub_dir = jurisdiction.subnation_dir or jurisdiction.slug
    sub_slug = jurisdiction.subnation_slug or jurisdiction.slug

    @coco.fn(memo=True)
    async def _process_text(source_url: str, text: str, table: lancedb.TableTarget[Any]) -> None:
        chunks = _SPLITTER.split(
            text,
            chunk_size=1800,
            chunk_overlap=300,
            language="markdown",
        )
        if not chunks:
            return
        id_gen = IdGenerator()
        embedder = coco.use_context(EMBEDDER)
        now_iso = datetime.now(UTC).isoformat()
        for chunk in chunks:
            if not chunk.text.strip():
                continue
            if prefilter_fn is not None and not bool(prefilter_fn(chunk.text)):
                continue
            vec = await embedder.embed(chunk.text, prompt_name="Document")
            table.declare_row(
                row=_Chunk(
                    chunk_id=str(await id_gen.next_id(f"{source_url}:{chunk.text[:64]}")),
                    jurisdiction=jurisdiction.iso3,
                    text=chunk.text,
                    embedding=vec,
                    source_url=source_url,
                    document_type=f"{jurisdiction.iso3}_education",
                    extracted_at=now_iso,
                )
            )

    @coco.fn(memo=True)
    async def _process_file(file: FileLike, table: lancedb.TableTarget[Any]) -> None:
        text = await file.read_text()
        if text.strip():
            await _process_text(str(file.file_path), text, table)

    _process_file.__name__ = f"process_{jurisdiction.slug}_education_file"

    @coco.fn
    async def _main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=table_name,
            table_schema=await lancedb.TableSchema.from_class(
                _Chunk,
                primary_key=["chunk_id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="text")

        for row in read_ducklake_rows(
            (
                f"cianfhoghlaim.{sub_slug}_documents",
                f"cianfhoghlaim.{sub_slug}_curriculum_cohorts",
            )
        ):
            body = str(
                row.get("markdown_text")
                or row.get("content_text")
                or row.get("description")
                or row.get("text")
                or ""
            )
            src = str(row.get("source_url") or row.get("filename") or "ducklake")
            if body.strip():
                await _process_text(src, body, target_table)

        source_dir = _resolve_bi_downloads_root() / sub_dir
        if source_dir.is_dir():
            files = live_walk(
                source_dir,
                path_matcher=PatternFilePathMatcher(
                    included_patterns=["**/*.md", "**/*.txt", "**/*.json"],
                    excluded_patterns=list(COMMON_EXCLUDES),
                ),
            )
            await coco.mount_each(_process_file, files.items(), target_table)

    _main.__name__ = f"{jurisdiction.slug}_education_app_main"
    app_obj = coco.App(
        coco.AppConfig(name=f"biep_parity_{jurisdiction.slug}_education_embedding"),
        _main,
    )
    return app_obj, _Chunk


__all__ = [
    "JURISDICTION_CONFIG",
    "BIEducationChunk",
    "BIEducationFlowSpec",
    "BIJurisdictionConfig",
    "build_bi_education_app",
    "shared_lifespan",
]

for _jur in JURISDICTION_CONFIG:
    _p_app, _p_chunk = _build_parity_app(_jur)
    _p_name = f"{_jur.slug}_education_embedding"
    globals()[_p_name] = _p_app
    globals()[_p_chunk.__name__] = _p_chunk
    __all__.extend((_p_name, _p_chunk.__name__))

app = globals()["en_education_embedding"]
__all__.append("app")
