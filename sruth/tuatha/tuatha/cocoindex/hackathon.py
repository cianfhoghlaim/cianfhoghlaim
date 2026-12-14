"""tuatha.cocoindex.hackathon — CocoIndex v1 App for hackathon."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any

from cocoindex.connectors import lancedb
from numpy.typing import NDArray

import cocoindex as coco

from .anam._shared import EMBEDDER, LANCE_DB, shared_lifespan  # noqa: F401

TABLE_NAME = "hackathon_lance"


@dataclass
class HackathonRecord:
    __coco_memo_type_id__ = "tuatha.HackathonRecord/v1"
    record_id: str
    work: str
    source_url: str
    source_timestamp: str
    vector: Annotated[NDArray[Any], EMBEDDER]


@coco.fn(memo=True)
def hackathon_index(record: HackathonRecord, table: lancedb.TableTarget) -> None:
    table.declare_row(row=record)


@coco.fn
async def app_main() -> None:
    table = await lancedb.mount_table_target(
        LANCE_DB,
        table_name=TABLE_NAME,
        table_schema=await lancedb.TableSchema.from_class(
            HackathonRecord, primary_key=["record_id"]
        ),
    )
    table.declare_vector_index(column="vector")


hackathon_app = coco.App(
    coco.AppConfig(name="hackathon"),
    app_main,
)


__all__ = [
    "TABLE_NAME",
    "HackathonRecord",
    "app_main",
    "hackathon_app",
    "hackathon_index",
]
