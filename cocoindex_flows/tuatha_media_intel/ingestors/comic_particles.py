"""Comic particle extractor — CocoIndex v1 App.

Watches s3://cianfhoghlaim-tuatha-raw/comic/<issue_id>/page-*.jpg
emitted by tuatha-comic-ingest. Extracts ComicParticleFrame via BAML,
embeds the motion description, writes the multimodal fat row.

shippable=false invariant: the row stores the description + thumb only;
the panel pixel and the issue URL are kept in private Pangolin volume.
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

TABLE_NAME = "cianfhoghlaim.tuatha.comic.particles"
RAW_BUCKET = os.environ.get(
    "TUATHA_RAW_COMIC_BUCKET", "s3://cianfhoghlaim-tuatha-raw/comic"
)


@dataclass
class ComicParticleRow:
    __coco_memo_type_id__ = "cianfhoghlaim.tuatha_media_intel.ComicParticleRow/v1"

    panel_id: str
    issue_id: str
    page_number: int
    particle_form: str
    color_hex: str
    motion_description: str
    character_attribution: str
    source_page_url: str | None
    run_id: str
    frame_index: int
    captured_at: str
    embedding: Annotated[NDArray[Any], EMBEDDER]
    thumb_blob: bytes


def _parse_s3_uri(uri: str) -> tuple[str, str]:
    stripped = uri[len("s3://") :]
    bucket, _, prefix = stripped.partition("/")
    return bucket, prefix


async def _downscale(raw: bytes, max_side: int = 768) -> bytes:
    from io import BytesIO

    from PIL import Image

    img = Image.open(BytesIO(raw))
    img.thumbnail((max_side, max_side))
    buf = BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=80)
    return buf.getvalue()


async def _baml_extract_comic_particle(
    thumb: bytes, issue_id: str, page_number: int
) -> dict[str, Any]:
    from baml_client.sync_client import b  # type: ignore[import-not-found]

    issue_context = f"Issue {issue_id}, page {page_number}"
    result = b.ExtractComicParticle(
        image=thumb, issue_context=issue_context
    )
    return {
        "panel_id": result.panel_id,
        "issue_id": result.issue_id,
        "page_number": result.page_number,
        "particle_form": (
            result.particle_form.value
            if hasattr(result.particle_form, "value")
            else str(result.particle_form)
        ),
        "color_hex": result.color_hex,
        "motion_description": result.motion_description,
        "character_attribution": result.character_attribution,
        "source_page_url": result.source_page_url,
        "run_id": result.run_id,
        "frame_index": result.frame_index,
        "captured_at": result.captured_at,
    }


def _panel_id_from_path(file_path: pathlib.PurePath) -> tuple[str, int]:
    """Derive issue_id + page_number from the file path."""
    # Convention: s3://.../comic/<issue_id>/page-<N>.jpg
    parts = file_path.parts
    issue_id = parts[-2]
    page_str = parts[-1].replace("page-", "").split(".")[0]
    return issue_id, int(page_str)


@coco.fn(memo=True)
async def process_comic_page(
    file: FileLike, table: lancedb.TableTarget[ComicParticleRow]
) -> None:
    raw = await file.read()
    raw_path = getattr(
        file.file_path, "path", getattr(file.file_path, "object_key", str(file.file_path))
    )
    issue_id, page_number = _panel_id_from_path(pathlib.PurePosixPath(str(raw_path)))
    thumb = await _downscale(raw)
    with coco.timeout(datetime.timedelta(minutes=5)):
        frame = await _baml_extract_comic_particle(thumb, issue_id, page_number)
    desc = f"{frame['particle_form']} {frame['motion_description']} {frame['character_attribution']}"
    _embedder = coco.use_context(EMBEDDER)
    vec = await _embedder.embed(desc)
    table.declare_row(
        row=ComicParticleRow(
            panel_id=frame["panel_id"],
            issue_id=frame["issue_id"],
            page_number=frame["page_number"],
            particle_form=frame["particle_form"],
            color_hex=frame["color_hex"],
            motion_description=frame["motion_description"],
            character_attribution=frame["character_attribution"],
            source_page_url=frame.get("source_page_url"),
            run_id=frame["run_id"],
            frame_index=frame["frame_index"],
            captured_at=frame["captured_at"],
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
            ComicParticleRow, primary_key=["panel_id"]
        ),
    )
    table.declare_vector_index(column="embedding")
    table.declare_fts_index(
        column="motion_description", language="English", with_position=True
    )
    matcher = PatternFilePathMatcher(
        included_patterns=["**/page-*.jpg"],
        excluded_patterns=["**/thumbs", *COMMON_EXCLUDES],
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
            await coco.mount_each(process_comic_page, items, table)
    else:
        files = live_walk(pathlib.Path(RAW_BUCKET), path_matcher=matcher)
        await coco.mount_each(process_comic_page, files.items(), table)


comic_particles_app = coco.App(
    coco.AppConfig(name="tuatha_comic_particles"),
    app_main,
)


if __name__ == "__main__":
    import cocoindex as _ci

    _ci.init()
    comic_particles_app.update()
