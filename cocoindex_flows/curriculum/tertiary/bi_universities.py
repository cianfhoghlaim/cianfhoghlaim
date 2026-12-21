"""British Isles Tertiary Universities Factory — CocoIndex 1.4 App."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from ..._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from ..._shared.ducklake_source import read_ducklake_rows

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.resources.id import IdGenerator  # type: ignore[import-not-found]
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available_for_bitertiary: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]


@dataclass
class BITertiaryAppConfig:
    university_id: str
    institution_name: str
    base_url: str
    nation: str


@dataclass
class BITertiaryDocPage:
    __coco_memo_type_id__ = "cianfhoghlaim.tertiary.BITertiaryDocPage/v1"

    id: str
    url: str
    title: str
    resource_kind: str
    university_id: str
    embedded_text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


def bitertiary_universities_app_factory(config: BITertiaryAppConfig) -> Any:
    """Build one CocoIndex 1.4 App per `BITertiaryAppConfig`."""
    if not COCOINDEX_AVAILABLE:
        return None

    safe_univ = config.university_id.replace("-", "_")
    table_name = f"bitertiary_universities_{safe_univ}"

    @coco.fn(memo=True)
    async def process_bitertiary_page(
        row: dict[str, Any],
        id_gen: IdGenerator,  # type: ignore[valid-type]
        table: Any,
    ) -> None:
        embedder = coco.use_context(EMBEDDER)
        url = str(row.get("url", ""))
        title = str(row.get("title", "") or "")
        resource_kind = str(row.get("resource_kind", "OTHER") or "OTHER")
        embedded_text = " ".join(filter(None, [title, url, resource_kind]))
        if not embedded_text.strip():
            return
        embedding = await embedder.embed(embedded_text, prompt_name="Document")
        table.declare_row(
            row=BITertiaryDocPage(
                id=str(await id_gen.next_id(embedded_text)),
                url=url,
                title=title,
                resource_kind=resource_kind,
                university_id=config.university_id,
                embedded_text=embedded_text,
                embedding=embedding,
            )
        )

    @coco.fn
    async def bitertiary_app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=table_name,
            table_schema=await lancedb.TableSchema.from_class(
                BITertiaryDocPage,
                primary_key=["id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="embedded_text")

        rows = read_ducklake_rows(
            (
                f"bitertiary_{safe_univ}.pages",
                "cianfhoghlaim.education.ie.uog_official_documents",
            ),
            where_sql="university_id = ?",
            params=[config.university_id],
        )
        id_gen = IdGenerator()
        for idx in range(0, len(rows), 100):
            batch = rows[idx : idx + 100]
            await coco.map(process_bitertiary_page, batch, id_gen, target_table)

    return coco.App(
        coco.AppConfig(name=f"BITertiaryApp_{config.university_id}"),
        bitertiary_app_main,
    )


app = bitertiary_universities_app_factory(
    BITertiaryAppConfig(
        university_id="university_of_galway",
        institution_name="University of Galway",
        base_url="https://www.universityofgalway.ie",
        nation="ie",
    )
)

__all__ = [
    "COCOINDEX_AVAILABLE",
    "BITertiaryAppConfig",
    "BITertiaryDocPage",
    "app",
    "bitertiary_universities_app_factory",
    "shared_lifespan",
]
