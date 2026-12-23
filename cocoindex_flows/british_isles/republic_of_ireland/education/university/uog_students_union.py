"""University of Galway Students' Union Documents — CocoIndex 1.4 App."""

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
    logger.warning("cocoindex_v1_not_available_for_uog_students_union: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]

UOG_SU_DUCKLAKE_TABLE = "cianfhoghlaim.education.ie.uog_students_union_documents"
LANCEDB_TABLE_NAME = "uog_students_union_documents"


@dataclass
class UoGStudentsUnionPage:
    __coco_memo_type_id__ = "cianfhoghlaim.tertiary.UoGStudentsUnionPage/v1"

    id: str
    document_id: str
    title: str
    body: str
    resource_kind: str
    is_constitution: bool
    elected_officer: str
    officer_role: str
    tags: str
    source_url: str
    scraped_at: str
    embedded_text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_uog_su_page(
        row: dict[str, Any],
        id_gen: IdGenerator,  # type: ignore[valid-type]
        table: Any,
    ) -> None:
        embedder = coco.use_context(EMBEDDER)
        document_id = str(row.get("document_id", ""))
        if not document_id:
            return
        title = str(row.get("title", ""))
        body = str(row.get("body", "") or "")[:8000]
        tags = row.get("tags") or []
        tags_str = ", ".join(t for t in tags if isinstance(t, str))
        embedded_text = " ".join(
            filter(None, [title, body, tags_str, str(row.get("resource_kind", "") or "")])
        )
        if not embedded_text.strip():
            return
        embedding = await embedder.embed(embedded_text, prompt_name="Document")
        table.declare_row(
            row=UoGStudentsUnionPage(
                id=str(await id_gen.next_id(embedded_text)),
                document_id=document_id,
                title=title,
                body=body[:1000],
                resource_kind=str(row.get("resource_kind", "OTHER") or "OTHER"),
                is_constitution=bool(row.get("is_constitution", False)),
                elected_officer=str(row.get("elected_officer", "") or ""),
                officer_role=str(row.get("officer_role", "") or ""),
                tags=tags_str,
                source_url=str(row.get("source_url", "") or ""),
                scraped_at=str(row.get("scraped_at", "") or ""),
                embedded_text=embedded_text,
                embedding=embedding,
            )
        )

    @coco.fn
    async def uog_students_union_app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_TABLE_NAME,
            table_schema=await lancedb.TableSchema.from_class(
                UoGStudentsUnionPage,
                primary_key=["id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="embedded_text")
        rows = read_ducklake_rows(UOG_SU_DUCKLAKE_TABLE)
        id_gen = IdGenerator()
        for idx in range(0, len(rows), 100):
            batch = rows[idx : idx + 100]
            await coco.map(process_uog_su_page, batch, id_gen, target_table)

    UoGStudentsUnionApp = coco.App(
        coco.AppConfig(name="UoGStudentsUnionApp"),
        uog_students_union_app_main,
    )
    app = UoGStudentsUnionApp
else:  # pragma: no cover
    UoGStudentsUnionApp = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]

__all__ = [
    "COCOINDEX_AVAILABLE",
    "LANCEDB_TABLE_NAME",
    "UOG_SU_DUCKLAKE_TABLE",
    "UoGStudentsUnionApp",
    "UoGStudentsUnionPage",
    "app",
    "shared_lifespan",
]
