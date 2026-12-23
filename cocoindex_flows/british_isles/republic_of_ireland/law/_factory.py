"""Shared parameterized CocoIndex 1.4 factory for Republic of Ireland Legal & Civic flows."""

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
from cocoindex_flows._shared.cocoindex_query_api import async_hybrid_search_lance_table
from cocoindex_flows._shared.ducklake_source import read_ducklake_rows

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.resources.id import IdGenerator  # type: ignore[import-not-found]
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]


def build_ie_law_app(
    *,
    app_name: str,
    chunk_class_name: str,
    lance_table_name: str,
    ducklake_tables: dict[str, str],
    default_source: str,
) -> tuple[Any, type[Any], Any]:
    """Construct `(app, ChunkClass, async_search_fn)` for an Irish legal CocoIndex 1.4 flow."""

    @dataclass
    class _LawChunk:
        __coco_memo_type_id__ = f"cianfhoghlaim.law_ie.{chunk_class_name}/v1"

        chunk_id: str
        source: str
        entity_type: str
        url: str
        title: str
        text: str
        extra: str
        embedded_text: str
        embedding: Annotated[NDArray[Any], EMBEDDER]

    _LawChunk.__name__ = chunk_class_name
    _LawChunk.__qualname__ = chunk_class_name

    def _row_text(row: dict[str, Any]) -> str:
        parts: list[str] = []
        for _k, val in row.items():
            if isinstance(val, str) and val.strip():
                parts.append(val.strip())
            elif isinstance(val, list):
                parts.append(" | ".join(str(x) for x in val if x))
        return " ".join(parts)[:4096]

    if COCOINDEX_AVAILABLE:

        @coco.fn(memo=True)
        async def _process_item(
            item: dict[str, Any],
            id_gen: IdGenerator,  # type: ignore[valid-type]
            table: Any,
        ) -> None:
            text = str(item.get("text") or "").strip()
            if not text:
                return
            embedding = await coco.use_context(EMBEDDER).embed(text, prompt_name="Document")
            row = item["row"]
            url = str(
                row.get("url")
                or row.get("source_url")
                or row.get("downloadable_url")
                or ""
            )
            title = str(
                row.get("title")
                or row.get("form_title")
                or row.get("case_name")
                or row.get("neutral_citation")
                or row.get("rule_number")
                or row.get("fee_description")
                or ""
            )
            table.declare_row(
                row=_LawChunk(
                    chunk_id=str(await id_gen.next_id(text)),
                    source=str(item["source"]),
                    entity_type=str(item["entity_type"]),
                    url=url,
                    title=title,
                    text=text,
                    extra=str(row)[:4000],
                    embedded_text=text,
                    embedding=embedding,
                )
            )

        @coco.fn
        async def _main() -> None:
            target = await lancedb.mount_table_target(
                LANCE_DB,
                table_name=lance_table_name,
                table_schema=await lancedb.TableSchema.from_class(
                    _LawChunk,
                    primary_key=["chunk_id"],
                ),
            )
            target.declare_vector_index(column="embedding")
            target.declare_fts_index(column="embedded_text")

            items: list[dict[str, Any]] = []
            for key, tbl_name in ducklake_tables.items():
                for row in read_ducklake_rows(tbl_name):
                    txt = _row_text(row)
                    if txt:
                        items.append(
                            {
                                "source": default_source,
                                "entity_type": key,
                                "row": row,
                                "text": txt,
                            }
                        )
            id_gen = IdGenerator()
            for idx in range(0, len(items), 100):
                await coco.map(_process_item, items[idx : idx + 100], id_gen, target)

        _main.__name__ = f"{app_name}_main"
        app_obj: Any = coco.App(coco.AppConfig(name=app_name), _main)
    else:  # pragma: no cover
        app_obj = None

    async def _search(
        query: str,
        *,
        source: str | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        where = f"source = '{source}'" if source else None
        return await async_hybrid_search_lance_table(
            lance_table_name,
            query,
            top_k=limit,
            where=where,
        )

    return app_obj, _LawChunk, _search


__all__ = ["COCOINDEX_AVAILABLE", "EMBEDDER", "LANCE_DB", "build_ie_law_app", "shared_lifespan"]
