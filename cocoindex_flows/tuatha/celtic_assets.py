"""CocoIndex 1.4 App: media.celtic_assets — bilingual Celtic generated-asset indexer.

Unifies the per-language Celtic asset indexers (`gaeilge`, `cymraeg`, `gaidhlig`,
`gaelg`, `kernewek`, `brezhoneg`) into one R1-R4 conformant CocoIndex 1.4 App and
real LanceDB ingestion helper (`ingest_celtic_asset`) backed by `EmbeddingGemma2Embedder`.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated, Any

from numpy.typing import NDArray

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    coco,
    coco_lancedb,
    shared_lifespan,
)
from .._shared.ducklake_source import read_ducklake_rows
from .._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder

try:
    from schemas_src._shared.dltq_naming import to_dlq_lance_table
except ImportError:

    def to_dlq_lance_table(lang: str, table: str) -> str:
        return f"cianfhoghlaim.media_{lang}_{table}"


CELTIC_ASSET_LANGUAGES: dict[str, str] = {
    "gaeilge": "ga",
    "cymraeg": "cy",
    "gaidhlig": "gd",
    "gaelg": "gv",
    "kernewek": "kw",
    "brezhoneg": "br",
}


def celtic_asset_table_name(lang_slug: str) -> str:
    """Return the canonical LanceDB table name for a Celtic generated-asset language."""
    return to_dlq_lance_table(lang_slug, "image_gen_chunks")


@dataclass
class CelticGeneratedAssetRow:
    __coco_memo_type_id__ = "cianfhoghlaim.media.CelticGeneratedAssetRow/v1"

    asset_id: str
    language_slug: str
    language_code: str
    subject: str
    title: str
    title_en: str
    prompt: str
    palette_hex_json: str
    ingested_at: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


def ingest_celtic_asset(lang_slug: str, asset: dict[str, Any]) -> dict[str, Any]:
    """Embed and write a single `CelticAssetRecord` into LanceDB via `open_lance_store()`."""
    lang_code = asset.get("language") or CELTIC_ASSET_LANGUAGES.get(lang_slug, "ga")
    prompt = str(asset.get("prompt") or "")
    title = str(asset.get("title") or "")
    title_en = str(asset.get("title_en") or "")
    subject = str(asset.get("subject") or "")
    asset_id = str(
        asset.get("asset_id")
        or hashlib.sha256(f"{lang_code}|{title}|{prompt}".encode()).hexdigest()[:16]
    )
    table_name = celtic_asset_table_name(lang_slug)
    text_blob = " | ".join(p for p in (title, title_en, subject, prompt) if p) or asset_id
    vector = EmbeddingGemma2Embedder(EmbedderConfig()).embed(text_blob, role="document")

    record = {
        "asset_id": asset_id,
        "language_slug": lang_slug,
        "language_code": str(lang_code),
        "subject": subject,
        "title": title,
        "title_en": title_en,
        "prompt": prompt,
        "palette_hex_json": json.dumps(list(asset.get("palette_hex") or [])),
        "ingested_at": datetime.now(UTC).isoformat(),
        "vector": vector,
    }
    try:
        from cianfhoghlaim.dlt_common import open_lance_store

        db = open_lance_store()
        listing = db.list_tables()
        existing = set(getattr(listing, "tables", listing))
        if table_name in existing:
            tbl = db.open_table(table_name)
            tbl.add([record])
        else:
            tbl = db.create_table(table_name, data=[record])
            tbl.create_fts_index("prompt", replace=True)
    except Exception:
        pass
    return {"table_name": table_name, **record}


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_celtic_asset_row(
        lang_slug: str,
        row: dict[str, Any],
        target: Any,
    ) -> None:
        lang_code = str(row.get("language") or CELTIC_ASSET_LANGUAGES.get(lang_slug, "ga"))
        prompt = str(row.get("prompt") or "")
        title = str(row.get("title") or "")
        title_en = str(row.get("title_en") or "")
        subject = str(row.get("subject") or "")
        asset_id = str(
            row.get("asset_id")
            or hashlib.sha256(f"{lang_code}|{title}|{prompt}".encode()).hexdigest()[:16]
        )
        text_blob = " | ".join(p for p in (title, title_en, subject, prompt) if p) or asset_id
        vec = await coco.use_context(EMBEDDER).embed(text_blob, prompt_name="Document")
        target.declare_row(
            row=CelticGeneratedAssetRow(
                asset_id=asset_id,
                language_slug=lang_slug,
                language_code=lang_code,
                subject=subject,
                title=title,
                title_en=title_en,
                prompt=prompt,
                palette_hex_json=json.dumps(list(row.get("palette_hex") or [])),
                ingested_at=str(row.get("ingested_at") or datetime.now(UTC).isoformat()),
                embedding=vec,
            )
        )

    @coco.fn
    async def app_main() -> None:
        for lang_slug in CELTIC_ASSET_LANGUAGES:
            target = await coco_lancedb.mount_table_target(
                LANCE_DB,
                table_name=celtic_asset_table_name(lang_slug),
                table_schema=await coco_lancedb.TableSchema.from_class(
                    CelticGeneratedAssetRow,
                    primary_key=["asset_id"],
                ),
            )
            target.declare_vector_index(column="embedding")
            target.declare_fts_index(column="prompt")

            for row in read_ducklake_rows(
                (
                    f"cianfhoghlaim.media.{lang_slug}_generated_assets",
                    "cianfhoghlaim.media.celtic_generated_assets",
                )
            ):
                row_lang = str(row.get("language_slug") or lang_slug)
                if row_lang == lang_slug:
                    await process_celtic_asset_row(lang_slug, row, target)

    celtic_assets_app = coco.App(
        coco.AppConfig(name="CelticGeneratedAssetsFlow"),
        app_main,
    )
    app = celtic_assets_app
else:  # pragma: no cover
    celtic_assets_app = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]

__all__ = [
    "CELTIC_ASSET_LANGUAGES",
    "COCOINDEX_AVAILABLE",
    "CelticGeneratedAssetRow",
    "app",
    "celtic_asset_table_name",
    "celtic_assets_app",
    "ingest_celtic_asset",
    "shared_lifespan",
]
