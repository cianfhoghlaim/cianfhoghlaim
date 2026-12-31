"""Unified CocoIndex 1.4 factory for Celtic and British Isles vernacular language embeddings.

Builds live incremental CocoIndex 1.4 Apps across all 10 Celtic and insular vernaculars:
  - `ni_irish` (`ga` - Northern Ireland Gaeloideachas)
  - `scottish_gaelic` (`gd` - Alba Gaidhlig)
  - `scots` (`sco` - Lallans / Doric)
  - `ulster_scots` (`uls` - Ullans)
  - `welsh` (`cy` - Cymraeg)
  - `manx` (`gv` - Gaelg)
  - `cornish` (`kw` - Kernewek)
  - `jersey_french` (`nrf` - Jerriais)
  - `guernsey_french` (`nrf` - Guernesiais)
  - `breton` (`br` - Brezhoneg, CLARIN / sister-repo vernacular companion)

Reads from DuckLake (`clarin_uk.clarin_uk_corpus_metadata`, `cianfhoghlaim.<subnation>_documents`,
`cianfhoghlaim.vernacular.<slug>`) and `live_walk` local corpus directories, optionally invokes
the configured Pydantic v2 `Extract*` function when live LLM extraction is enabled, embeds via
`EMBEDDER` (`google/embeddinggemma-2`, 768-d default), and mounts
`cianfhoghlaim.british_isles.<jurisdiction>.<slug>.chunks` with vector + BM25 FTS indices.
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
from .._shared.cocoindex_query_api import async_hybrid_search_lance_table
from .._shared.ducklake_source import read_ducklake_rows, resolve_stedding_dir
from .._shared.live import COMMON_EXCLUDES, live_walk

try:
    from schemas_src import extractors as b  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    b = None  # type: ignore[assignment]


@dataclass(frozen=True)
class VernacularConfig:
    """Configuration for one Celtic / insular vernacular CocoIndex 1.4 App."""

    slug: str
    display_name: str
    language_code: str
    structured_function: str
    jurisdiction: str
    nation_dir: str


# Active 9 British Isles vernaculars (tested by `test_bi_curriculum_and_data_plane.py`)
VERNACULAR_CONFIG: list[VernacularConfig] = [
    VernacularConfig(
        slug="ni_irish",
        display_name="Northern Ireland Irish-Medium (Gaeloideachas)",
        language_code="ga",
        structured_function="ExtractNIGaeloideachasCurriculum",
        jurisdiction="NI",
        nation_dir="northern_ireland",
    ),
    VernacularConfig(
        slug="scottish_gaelic",
        display_name="Scottish Gaelic (Gàidhlig)",
        language_code="gd",
        structured_function="ExtractScotlandGMECurriculum",
        jurisdiction="SCT",
        nation_dir="scotland",
    ),
    VernacularConfig(
        slug="scots",
        display_name="Scots Language (Lallans / Doric)",
        language_code="sco",
        structured_function="ExtractScotlandScotsLanguageSpec",
        jurisdiction="SCT",
        nation_dir="scotland",
    ),
    VernacularConfig(
        slug="ulster_scots",
        display_name="Ulster-Scots (Ullans)",
        language_code="uls",
        structured_function="ExtractNIUlsterScotsResource",
        jurisdiction="NI",
        nation_dir="northern_ireland",
    ),
    VernacularConfig(
        slug="welsh",
        display_name="Welsh (Cymraeg)",
        language_code="cy",
        structured_function="ExtractWalesCfWSpec",
        jurisdiction="WLS",
        nation_dir="wales",
    ),
    VernacularConfig(
        slug="manx",
        display_name="Manx (Gaelg)",
        language_code="gv",
        structured_function="ExtractManxSubjectSpec",
        jurisdiction="IM",
        nation_dir="isle_of_man",
    ),
    VernacularConfig(
        slug="cornish",
        display_name="Cornish (Kernewek)",
        language_code="kw",
        structured_function="ExtractCornishSubjectSpec",
        jurisdiction="ENG",
        nation_dir="england",
    ),
    VernacularConfig(
        slug="jersey_french",
        display_name="Jèrriais",
        language_code="nrf",
        structured_function="ExtractJerseyFrenchSubjectSpec",
        jurisdiction="JE",
        nation_dir="jersey",
    ),
    VernacularConfig(
        slug="guernsey_french",
        display_name="Guernésiais",
        language_code="nrf",
        structured_function="ExtractGuernseyFrenchSubjectSpec",
        jurisdiction="GG",
        nation_dir="guernsey",
    ),
]

BRETON_CONFIG = VernacularConfig(
    slug="breton",
    display_name="Breton (Brezhoneg)",
    language_code="br",
    structured_function="ExtractBretonSubjectSpec",
    jurisdiction="BR",
    nation_dir="breton",
)

ALL_VERNACULAR_CONFIG: list[VernacularConfig] = [*VERNACULAR_CONFIG, BRETON_CONFIG]
VERNACULAR_BY_SLUG: dict[str, VernacularConfig] = {cfg.slug: cfg for cfg in ALL_VERNACULAR_CONFIG}

_SPLITTER = RecursiveSplitter()


def vernacular_table_name(vernacular: VernacularConfig) -> str:
    """Return canonical LanceDB table name for `vernacular`."""
    return (
        f"cianfhoghlaim.british_isles.{vernacular.jurisdiction.lower()}"
        f".{vernacular.slug}.chunks"
    )


def _resolve_vernacular_source_dir(vernacular: VernacularConfig) -> pathlib.Path:
    stedding_candidate = (
        resolve_stedding_dir()
        / "downloads"
        / "british_isles"
        / vernacular.nation_dir
        / f"{vernacular.slug}_vernacular"
    )
    if stedding_candidate.is_dir():
        return stedding_candidate
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    return repo_root / "downloads" / "british_isles" / vernacular.nation_dir


def _infer_metadata_from_structured_or_path(
    vernacular: VernacularConfig,
    chunk_text: str,
    source_url: str,
) -> tuple[str, str]:
    """Infer `(subject_slug, stage)` from optional live Pydantic v2 call or deterministic path cues."""
    if os.getenv("CIANFHOGHLAIM_ENABLE_LIVE_EXTRACTION_IN_COCOINDEX") == "1" and b is not None:
        fn = getattr(b, vernacular.structured_function, None)
        if callable(fn):
            try:
                extracted = fn(chunk_text)
                subj = getattr(extracted, "subject_slug", None) or getattr(
                    extracted, "subject", None
                )
                stg = getattr(extracted, "stage", None) or getattr(extracted, "phase", None)
                if subj or stg:
                    return str(subj or vernacular.slug), str(stg or "secondary")
            except Exception:
                pass
    lowered = source_url.lower()
    stage = (
        "primary"
        if any(k in lowered for k in ("primary", "ks1", "ks2", "bge", "eyfs"))
        else "secondary"
    )
    subject_slug = vernacular.slug
    for cand in ("mathematics", "history", "geography", "literature", "language", "science"):
        if cand in lowered:
            subject_slug = cand
            break
    return subject_slug, stage


def build_vernacular_app(vernacular: VernacularConfig) -> tuple[coco.App, type[Any]]:
    """Construct `(app, ChunkClass)` for one `VernacularConfig`."""
    memo_type_id = f"cianfhoghlaim.vernacular.{vernacular.slug}.Chunk/v1"

    @dataclass
    class VernacularChunk:
        __coco_memo_type_id__ = memo_type_id

        chunk_id: str
        vernacular: str
        jurisdiction: str
        subject_slug: str
        stage: str
        language: str
        text: str
        embedding: Annotated[NDArray[Any], EMBEDDER]
        source_url: str
        document_type: str
        extracted_at: str

    class_title = "".join(part.capitalize() for part in vernacular.slug.split("_")) + "Chunk"
    VernacularChunk.__name__ = class_title
    VernacularChunk.__qualname__ = class_title

    table_name = vernacular_table_name(vernacular)

    @coco.fn(memo=True)
    async def _process_text(
        source_url: str,
        raw_text: str,
        table: lancedb.TableTarget[Any],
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
        now_iso = datetime.now(UTC).isoformat()
        subj, stg = _infer_metadata_from_structured_or_path(vernacular, chunks[0].text, source_url)
        for chunk in chunks:
            if not chunk.text.strip():
                continue
            vec = await embedder.embed(chunk.text, prompt_name="Document")
            cid = str(await id_gen.next_id(f"{vernacular.slug}:{source_url}:{chunk.text[:64]}"))
            table.declare_row(
                row=VernacularChunk(
                    chunk_id=cid,
                    vernacular=vernacular.slug,
                    jurisdiction=vernacular.jurisdiction,
                    subject_slug=subj,
                    stage=stg,
                    language=vernacular.language_code,
                    text=chunk.text,
                    embedding=vec,
                    source_url=source_url,
                    document_type=f"vernacular_{vernacular.slug}",
                    extracted_at=now_iso,
                )
            )

    @coco.fn(memo=True)
    async def _process_file(file: FileLike, table: lancedb.TableTarget[Any]) -> None:
        text = await file.read_text()
        if text.strip():
            await _process_text(str(file.file_path), text, table)

    _process_file.__name__ = f"process_vernacular_{vernacular.slug}_file"
    _process_file.__qualname__ = _process_file.__name__

    @coco.fn
    async def _main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=table_name,
            table_schema=await lancedb.TableSchema.from_class(
                VernacularChunk,
                primary_key=["chunk_id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="text")

        j_lower = vernacular.jurisdiction.lower()
        ducklake_candidates = (
            f"cianfhoghlaim.vernacular.{vernacular.slug}",
            f"{vernacular.slug}_vernacular.{vernacular.slug}_vernacular_pages",
            f"{vernacular.slug}_vernacular.{vernacular.slug}_vernacular_specs",
            f"cianfhoghlaim.{vernacular.slug}_vernacular_pages",
            f"cianfhoghlaim.{vernacular.slug}_vernacular_specs",
            f"cianfhoghlaim.{j_lower}_documents",
            "clarin_uk.clarin_uk_corpus_metadata",
        )
        for row in read_ducklake_rows(ducklake_candidates):
            row_lang = str(row.get("language") or row.get("language_code") or "").lower()
            if row_lang and row_lang not in {vernacular.language_code, vernacular.slug}:
                continue
            body = str(
                row.get("markdown_text")
                or row.get("content_text")
                or row.get("description")
                or row.get("text")
                or ""
            )
            src_url = str(
                row.get("source_url") or row.get("url") or row.get("filename") or "ducklake"
            )
            if body.strip():
                await _process_text(src_url, body, target_table)

        source_dir = _resolve_vernacular_source_dir(vernacular)
        if source_dir.is_dir():
            files = live_walk(
                source_dir,
                path_matcher=PatternFilePathMatcher(
                    included_patterns=["**/*.md", "**/*.txt", "**/*.json"],
                    excluded_patterns=list(COMMON_EXCLUDES),
                ),
            )
            await coco.mount_each(_process_file, files.items(), target_table)

    _main.__name__ = f"vernacular_{vernacular.slug}_app_main"
    built = coco.App(
        coco.AppConfig(name=f"vernacular_{vernacular.slug}_embedding"),
        _main,
    )
    return built, VernacularChunk


async def search_vernacular(
    slug: str,
    query: str,
    *,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Hybrid RRF vector + BM25 search across a vernacular LanceDB table."""
    cfg = VERNACULAR_BY_SLUG[slug]
    return await async_hybrid_search_lance_table(
        vernacular_table_name(cfg),
        query,
        limit=limit,
        text_column="text",
    )


VERNACULAR_APPS: dict[str, coco.App] = {}
__all__ = [
    "ALL_VERNACULAR_CONFIG",
    "BRETON_CONFIG",
    "VERNACULAR_APPS",
    "VERNACULAR_BY_SLUG",
    "VERNACULAR_CONFIG",
    "VernacularConfig",
    "app",
    "build_vernacular_app",
    "search_vernacular",
    "shared_lifespan",
    "vernacular_table_name",
]

for _cfg in ALL_VERNACULAR_CONFIG:
    _built_app, _built_chunk = build_vernacular_app(_cfg)
    _var_name = f"vernacular_{_cfg.slug}_embedding"
    VERNACULAR_APPS[_cfg.slug] = _built_app
    globals()[_var_name] = _built_app
    globals()[_built_chunk.__name__] = _built_chunk
    __all__.extend((_var_name, _built_chunk.__name__))

# R3 module-level canonical `app` handle (points to Welsh primary vernacular app)
app = VERNACULAR_APPS["welsh"]
