"""tuatha.cocoindex.media_intel — CocoIndex v1 App for media intel."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any

from cocoindex.connectors import lancedb
from numpy.typing import NDArray

import cocoindex as coco

from .anam._shared import EMBEDDER, LANCE_DB, shared_lifespan  # noqa: F401

TABLE_NAME = "media_intel_lance"


@dataclass
class MediaIntelRecord:
    __coco_memo_type_id__ = "tuatha.MediaIntelRecord/v1"
    record_id: str
    work: str
    source_url: str
    source_timestamp: str
    vector: Annotated[NDArray[Any], EMBEDDER]


@coco.fn(memo=True)
def media_intel_index(record: MediaIntelRecord, table: lancedb.TableTarget) -> None:
    table.declare_row(row=record)


@coco.fn
async def app_main() -> None:
    table = await lancedb.mount_table_target(
        LANCE_DB,
        table_name=TABLE_NAME,
        table_schema=await lancedb.TableSchema.from_class(
            MediaIntelRecord, primary_key=["record_id"]
        ),
    )
    table.declare_vector_index(column="vector")


media_intel_app = coco.App(
    coco.AppConfig(name="media_intel"),
    app_main,
)


__all__ = [
    "TABLE_NAME",
    "MediaIntelRecord",
    "app_main",
    "media_intel_app",
    "media_intel_index",
]
