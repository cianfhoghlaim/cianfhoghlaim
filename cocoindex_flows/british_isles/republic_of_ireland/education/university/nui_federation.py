"""National University of Ireland (NUI) Federation — CocoIndex 1.4 App."""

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
    logger.warning("cocoindex_v1_not_available_for_nui_federation: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]

NUI_MEMBERS_DUCKLAKE_TABLE = "cianfhoghlaim.education.ie.nui_members"
LANCEDB_TABLE_NAME = "nui_members"


@dataclass
class NuiMemberChunk:
    __coco_memo_type_id__ = "cianfhoghlaim.tertiary.NuiMemberChunk/v1"

    id: str
    member_id: str
    member_name: str
    member_kind: str
    home_url: str
    wikipedia_title: str
    joined_nui_year: int
    left_nui_year: int
    source_url: str
    scraped_at: str
    embedded_text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_nui_member_chunk(
        row: dict[str, Any],
        id_gen: IdGenerator,  # type: ignore[valid-type]
        table: Any,
    ) -> None:
        embedder = coco.use_context(EMBEDDER)
        member_id = str(row.get("member_id", ""))
        if not member_id:
            return
        member_name = str(row.get("member_name", ""))
        embedded_text = " ".join(
            filter(
                None,
                [
                    member_name,
                    str(row.get("wikipedia_title", "") or ""),
                    str(row.get("kind", "") or ""),
                ],
            )
        )
        if not embedded_text.strip():
            return
        embedding = await embedder.embed(embedded_text, prompt_name="Document")
        table.declare_row(
            row=NuiMemberChunk(
                id=str(await id_gen.next_id(embedded_text)),
                member_id=member_id,
                member_name=member_name,
                member_kind=str(row.get("kind", "") or ""),
                home_url=str(row.get("home_url", "") or ""),
                wikipedia_title=str(row.get("wikipedia_title", "") or ""),
                joined_nui_year=int(row.get("joined_nui_year", 0) or 0),
                left_nui_year=int(row.get("left_nui_year", 0) or 0),
                source_url=str(row.get("source_url", "") or ""),
                scraped_at=str(row.get("scraped_at", "") or ""),
                embedded_text=embedded_text,
                embedding=embedding,
            )
        )

    @coco.fn
    async def nui_federation_app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_TABLE_NAME,
            table_schema=await lancedb.TableSchema.from_class(
                NuiMemberChunk,
                primary_key=["id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="embedded_text")
        rows = read_ducklake_rows((NUI_MEMBERS_DUCKLAKE_TABLE, "nui_federation.nui_members"))
        id_gen = IdGenerator()
        for idx in range(0, len(rows), 100):
            batch = rows[idx : idx + 100]
            await coco.map(process_nui_member_chunk, batch, id_gen, target_table)

    NuiFederationApp = coco.App(
        coco.AppConfig(name="NuiFederationApp"),
        nui_federation_app_main,
    )
    app = NuiFederationApp
else:  # pragma: no cover
    NuiFederationApp = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]

__all__ = [
    "COCOINDEX_AVAILABLE",
    "LANCEDB_TABLE_NAME",
    "NUI_MEMBERS_DUCKLAKE_TABLE",
    "NuiFederationApp",
    "NuiMemberChunk",
    "app",
    "shared_lifespan",
]
