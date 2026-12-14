"""tuatha.cocoindex.per_subject — CocoIndex v1 App for per subject."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any

from cocoindex.connectors import lancedb
from numpy.typing import NDArray

import cocoindex as coco

from .anam._shared import EMBEDDER, LANCE_DB, shared_lifespan  # noqa: F401

TABLE_NAME = "per_subject_lance"


@dataclass
class PerSubjectRecord:
    __coco_memo_type_id__ = "tuatha.PerSubjectRecord/v1"
    record_id: str
    work: str
    source_url: str
    source_timestamp: str
    vector: Annotated[NDArray[Any], EMBEDDER]


@coco.fn(memo=True)
def per_subject_index(record: PerSubjectRecord, table: lancedb.TableTarget) -> None:
    table.declare_row(row=record)


@coco.fn
async def app_main() -> None:
    table = await lancedb.mount_table_target(
        LANCE_DB,
        table_name=TABLE_NAME,
        table_schema=await lancedb.TableSchema.from_class(
            PerSubjectRecord, primary_key=["record_id"]
        ),
    )
    table.declare_vector_index(column="vector")


per_subject_app = coco.App(
    coco.AppConfig(name="per_subject"),
    app_main,
)


__all__ = [
    "TABLE_NAME",
    "PerSubjectRecord",
    "app_main",
    "per_subject_app",
    "per_subject_index",
]
