"""cocoindex_flows.ireland.lc_subject_embedding — slim shim for the gemini-hackathon.

Lifted from `cianfhoghlaim/cocoindex_flows/biep_parity/ireland_lc_factory.py:170`
(the canonical 11-App LC factory — generates 6 subjects × 2 langs = 11 Apps).

Slimmed for the 4-day All Things Agentic Hackathon scope:
  - 8 NCCA LC subjects × 2 languages = 16 CocoIndex Apps (was 11)
  - Uses the canonical `cocoindex_flows/_shared/_lifespan.py` (Phase 1.1 lift)
  - Drops the bge-m3 hard-embedder dep (uses SentenceTransformer from the shared lifespan)
  - Drops the multi-stage factory pattern (just the LC stage for the hackathon)

Lifted tables land in:
  - `gemini_hackathon.ireland.scoil_sinsearach.<slug>.untiered_<lang>_chunks`
    (LanceDB table naming convention matching the cianfhoghlaim v1 pattern)

Reference: cianfhoghlaim/cocoindex_flows/biep_parity/ireland_lc_factory.py:1-170
"""

from __future__ import annotations

import asyncio
import logging
import pathlib
from dataclasses import dataclass
from typing import Annotated, Any

from numpy.typing import NDArray

logger = logging.getLogger(__name__)

# CocoIndex is optional — degrade gracefully if not installed.
try:
    from cocoindex.connectors import lancedb as coco_lancedb  # type: ignore[import-not-found]
    from cocoindex.connectors import localfs  # type: ignore[import-not-found]
    from cocoindex.ops.text import RecursiveSplitter  # type: ignore[import-not-found]
    from cocoindex.resources.file import (  # type: ignore[import-not-found]
        FileLike,
        PatternFilePathMatcher,
    )
    from cocoindex.resources.id import IdGenerator  # type: ignore[import-not-found]

    import cocoindex as coco  # type: ignore[import-not-found]

    COCOINDEX_AVAILABLE = True
except ImportError:
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    coco_lancedb = None  # type: ignore[assignment]
    localfs = None  # type: ignore[assignment]
    RecursiveSplitter = None  # type: ignore[assignment,misc]
    FileLike = Any  # type: ignore[assignment,misc]
    PatternFilePathMatcher = None  # type: ignore[assignment,misc]
    IdGenerator = None  # type: ignore[assignment,misc]


# The 8 NCCA LC subjects × 2 languages = 16 CocoIndex Apps for the gemini-hackathon
LC_SUBJECT_APPS: tuple[str, ...] = (
    "lc_mathematics_en",
    "lc_mathematics_ga",
    "lc_english_en",
    "lc_english_ga",
    "lc_gaeilge_en",
    "lc_gaeilge_ga",
    "lc_chemistry_en",
    "lc_chemistry_ga",
    "lc_physics_en",
    "lc_physics_ga",
    "lc_biology_en",
    "lc_biology_ga",
    "lc_geography_en",
    "lc_geography_ga",
    "lc_computer_science_en",
    "lc_computer_science_ga",
)


@dataclass(frozen=True)
class LCAppConfig:
    """The config for one LC CocoIndex App."""

    subject_slug: str
    language: str
    table_name: str
    source_dir: str


def build_lc_app_configs() -> list[LCAppConfig]:
    """Build the 16 LC CocoIndex App configs (8 subjects × 2 langs)."""
    configs: list[LCAppConfig] = []
    for subject in (
        "mathematics",
        "english",
        "gaeilge",
        "chemistry",
        "physics",
        "biology",
        "geography",
        "computer_science",
    ):
        for lang in ("en", "ga"):
            configs.append(
                LCAppConfig(
                    subject_slug=subject,
                    language=lang,
                    table_name=f"gemini_hackathon.ireland.scoil_sinsearach.{subject}.untiered_{lang}_chunks",
                    source_dir=f"data/ireland/scoil_sinsearach/{subject}/{lang}",
                )
            )
    return configs


if COCOINDEX_AVAILABLE:
    from .._shared._lifespan import EMBEDDER, LANCE_DB, shared_lifespan

    _SPLITTER = RecursiveSplitter()

    @dataclass
    class LCSubjectChunk:
        __coco_memo_type_id__ = "gemini_hackathon.ireland.LCSubjectChunk/v1"
        chunk_id: int
        subject_slug: str
        language: str
        source_path: str
        text: str
        embedding: Annotated[NDArray[Any], EMBEDDER]

    def build_lc_app(cfg: LCAppConfig) -> coco.App:
        """Build a CocoIndex 1.4 App for one (subject, language) pair."""

        @coco.fn(memo=True)
        async def _process_file(
            file: FileLike,
            table: coco_lancedb.TableTarget,
        ) -> None:
            text = await file.read_text()
            chunks = _SPLITTER.split(text, chunk_size=1800, chunk_overlap=300, language="markdown")
            embedder = coco.use_context(EMBEDDER)
            vecs = await asyncio.gather(*(embedder.embed(c.text) for c in chunks))
            id_gen = IdGenerator()
            for chunk, vec in zip(chunks, vecs, strict=True):
                table.declare_row(
                    row=LCSubjectChunk(
                        chunk_id=await id_gen.next_id(
                            f"{cfg.subject_slug}:{cfg.language}:{file.file_path}:{chunk.text[:64]}"
                        ),
                        subject_slug=cfg.subject_slug,
                        language=cfg.language,
                        source_path=str(file.file_path),
                        text=chunk.text,
                        embedding=vec,
                    )
                )

        @coco.fn
        async def _app_main() -> None:
            if LANCE_DB is None:
                logger.warning("lc_subject_embedding: LANCE_DB unavailable; skipping %s", cfg.table_name)
                return
            table = await coco_lancedb.mount_table_target(
                LANCE_DB,
                table_name=cfg.table_name,
                table_schema=await coco_lancedb.TableSchema.from_class(
                    LCSubjectChunk, primary_key=["chunk_id"]
                ),
            )
            table.declare_vector_index(column="embedding")
            table.declare_fts_index(column="text")
            root = pathlib.Path(cfg.source_dir)
            if not root.exists():
                return
            files = localfs.walk_dir(
                root,
                recursive=True,
                path_matcher=PatternFilePathMatcher(
                    included_patterns=["**/*.md", "**/*.txt", "**/*.json"],
                ),
                live=True,
            )
            await coco.mount_each(_process_file, files.items(), table)

        return coco.App(
            coco.AppConfig(name=f"lc_{cfg.subject_slug}_{cfg.language}"),
            _app_main,
        )

    @coco.fn
    async def _factory_main() -> None:
        for cfg in build_lc_app_configs():
            root = pathlib.Path(cfg.source_dir)
            if not root.exists() or LANCE_DB is None:
                continue
            table = await coco_lancedb.mount_table_target(
                LANCE_DB,
                table_name=cfg.table_name,
                table_schema=await coco_lancedb.TableSchema.from_class(
                    LCSubjectChunk, primary_key=["chunk_id"]
                ),
            )
            table.declare_vector_index(column="embedding")
            table.declare_fts_index(column="text")

    app: coco.App | None = coco.App(
        coco.AppConfig(name="gemini_hackathon_lc_factory"),
        _factory_main,
    )
else:
    app = None


__all__ = [
    "COCOINDEX_AVAILABLE",
    "LC_SUBJECT_APPS",
    "LCAppConfig",
    "app",
    "build_lc_app_configs",
]
