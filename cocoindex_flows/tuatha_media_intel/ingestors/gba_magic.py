"""Golden Sun (GBA) magic extractor — CocoIndex v1 App.

Watches s3://cianfhoghlaim-tuatha-raw/gba/<run_id>/frame-*.png
emitted by tuatha-gba-shim (the mGBA headless controller). Extracts
GbaMagicSystem via BAML, embeds the sprite description, writes the row.

shippable=false invariant: the frame blobs are from the user's own save
states; they stay in the private Pangolin volume. The Lance fat table
holds only a small thumb + the BAML-extracted structured description.
"""
from __future__ import annotations

import datetime
import os
import pathlib
from dataclasses import dataclass
from typing import Annotated, Any

import cocoindex as coco
from cocoindex.connectors import amazon_s3, lancedb
from cocoindex.resources.file import FileLike, PatternFilePathMatcher
from numpy.typing import NDArray

from cocoindex_flows._shared.live import COMMON_EXCLUDES, live_walk

from .._shared import EMBEDDER, LANCE_DB, shared_lifespan  # noqa: F401

TABLE_NAME = "cianfhoghlaim.tuatha.gba.magic"
RAW_BUCKET = os.environ.get(
    "TUATHA_RAW_GBA_BUCKET", "s3://cianfhoghlaim-tuatha-raw/gba"
)


@dataclass
class GbaMagicRow:
    __coco_memo_type_id__ = "cianfhoghlaim.tuatha_media_intel.GbaMagicRow/v1"

    psynergy_name: str
    game: str
    room_id: str
    djinn_name: str | None
    element: str
    effect_text: str
    color_hex: str
    sprite_description: str
    run_id: str
    frame_index: int
    captured_at: str
    embedding: Annotated[NDArray[Any], EMBEDDER]
    thumb_blob: bytes


def _parse_s3_uri(uri: str) -> tuple[str, str]:
    stripped = uri[len("s3://") :]
    bucket, _, prefix = stripped.partition("/")
    return bucket, prefix


async def _downscale(raw: bytes, max_side: int = 480) -> bytes:
    from io import BytesIO

    from PIL import Image

    img = Image.open(BytesIO(raw))
    img.thumbnail((max_side, max_side))
    buf = BytesIO()
    # GBA frames are 240x160 — keep them recognizable at 480px max.
    img.convert("RGB").save(buf, "PNG", optimize=True)
    return buf.getvalue()


async def _baml_extract_gba_magic(frame: bytes) -> dict[str, Any]:
    from baml_client.sync_client import b  # type: ignore[import-not-found]

    result = b.ExtractGbaMagic(frame=frame)
    return {
        "psynergy_name": result.psynergy_name,
        "game": (
            result.game.value
            if hasattr(result.game, "value")
            else str(result.game)
        ),
        "room_id": result.room_id,
        "djinn_name": result.djinn_name,
        "element": (
            result.element.value
            if hasattr(result.element, "value")
            else str(result.element)
        ),
        "effect_text": result.effect_text,
        "color_hex": result.color_hex,
        "sprite_description": result.sprite_description,
        "run_id": result.run_id,
        "frame_index": result.frame_index,
        "captured_at": result.captured_at,
    }


@coco.fn(memo=True)
async def process_gba_frame(
    file: FileLike, table: lancedb.TableTarget[GbaMagicRow]
) -> None:
    raw = await file.read()
    thumb = await _downscale(raw)
    with coco.timeout(datetime.timedelta(minutes=5)):
        magic = await _baml_extract_gba_magic(thumb)
    desc = f"{magic['element']} {magic['psynergy_name']} {magic['sprite_description']}"
    _embedder = coco.use_context(EMBEDDER)
    vec = await _embedder.embed(desc)
    table.declare_row(
        row=GbaMagicRow(
            psynergy_name=magic["psynergy_name"],
            game=magic["game"],
            room_id=magic["room_id"],
            djinn_name=magic.get("djinn_name"),
            element=magic["element"],
            effect_text=magic["effect_text"],
            color_hex=magic["color_hex"],
            sprite_description=magic["sprite_description"],
            run_id=magic["run_id"],
            frame_index=magic["frame_index"],
            captured_at=magic["captured_at"],
            embedding=vec,
            thumb_blob=thumb,
        )
    )


@coco.fn
async def app_main() -> None:
    table = await lancedb.mount_table_target(
        LANCE_DB,
        TABLE_NAME,
        await lancedb.TableSchema.from_class(
            GbaMagicRow, primary_key=["psynergy_name"]
        ),
    )
    table.declare_vector_index(column="embedding")
    table.declare_fts_index(
        column="sprite_description", language="English", with_position=True
    )
    matcher = PatternFilePathMatcher(
        included_patterns=["**/frame-*.png"],
        excluded_patterns=list(COMMON_EXCLUDES),
    )
    if RAW_BUCKET.startswith("s3://"):
        import aiobotocore.session  # type: ignore[import-not-found]

        bucket, prefix = _parse_s3_uri(RAW_BUCKET)
        session = aiobotocore.session.get_session()
        async with session.create_client("s3") as client:
            walker = amazon_s3.list_objects(
                client,
                bucket,
                prefix=prefix,
                path_matcher=matcher,
            )
            items = [pair async for pair in walker.items()]
            await coco.mount_each(process_gba_frame, items, table)
    else:
        files = live_walk(pathlib.Path(RAW_BUCKET), path_matcher=matcher)
        await coco.mount_each(process_gba_frame, files.items(), table)


gba_magic_app = coco.App(
    coco.AppConfig(name="tuatha_gba_magic"),
    app_main,
)


if __name__ == "__main__":
    import cocoindex as _ci

    _ci.init()
    gba_magic_app.update()
