"""CocoIndex 1.4 App: media.image_generation — generated 2D educational & Tuatha spirit asset index."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]

LANCEDB_TABLE = "cianfhoghlaim.media.image_gen_chunks"
PRIMARY_KEY_COLUMNS: tuple[str] = ("asset_id",)

ASSETS_OUTPUT_DIR = Path(
    os.getenv(
        "IMAGE_GEN_OUTPUT_DIR",
        "/tmp/cianfhoghlaim/assets/image_gen",
    )
)


def _record_id_from_url(asset_url: str) -> str:
    return hashlib.sha256(asset_url.encode()).hexdigest()[:16]


def _validate_inspiration_provenance(metadata: dict[str, Any] | None) -> None:
    if not metadata:
        return
    if "thumb_blob" in metadata:
        raise ValueError("image_generation_flow: forbidden 'thumb_blob' in asset metadata")
    prov = metadata.get("media_intel_provenance") or metadata.get("provenance")
    if isinstance(prov, dict) and "shippable" in prov and prov.get("shippable") is not False:
        raise ValueError(
            "image_generation_flow: media-intel provenance must have shippable === False "
            f"(got {prov.get('shippable')!r})"
        )


async def register_generated_asset(
    asset_url: str,
    asset_kind: str = "image_2d",
    metadata: dict[str, Any] | None = None,
) -> str:
    """Register a generated image asset in the image_generation CocoIndex flow."""
    _validate_inspiration_provenance(metadata)
    record_id = _record_id_from_url(asset_url)
    if not COCOINDEX_AVAILABLE or image_generation_flow_app is None:
        return record_id

    logger.info(
        "image_gen_asset_registered",
        asset_url=asset_url,
        asset_kind=asset_kind,
        record_id=record_id,
        metadata=metadata,
    )
    return record_id


@dataclass(frozen=True)
class ImageGenAsset:
    """One generated 2D educational asset (primary key: `asset_id`)."""

    __coco_memo_type_id__ = "cianfhoghlaim.media.ImageGenAsset/v1"

    asset_id: str
    asset_url: str
    asset_kind: str
    model: str
    role: str
    prompt: str
    style: str | None
    subject: str | None
    language: str | None
    width: int
    height: int
    sha256: str
    size_bytes: int
    created_at: str
    metadata: str | None
    media_intel_shippable: bool
    embedding: Annotated[NDArray[Any], EMBEDDER]

    def __post_init__(self) -> None:
        if self.media_intel_shippable is not False:
            raise ValueError("ImageGenAsset.media_intel_shippable must be strictly False")


def _make_app() -> Any:
    if not COCOINDEX_AVAILABLE or coco is None or lancedb is None:
        return None

    @coco.fn(memo=True)
    async def process_generated_asset(
        asset_url: str,
        asset_kind: str,
        model: str,
        role: str,
        prompt: str,
        style: str | None,
        subject: str | None,
        language: str | None,
        width: int,
        height: int,
        sha256: str,
        size_bytes: int,
        created_at: str,
        metadata: str | None,
        target_table: Any,
    ) -> None:
        if metadata:
            try:
                parsed = json.loads(metadata)
                if isinstance(parsed, dict):
                    _validate_inspiration_provenance(parsed)
            except json.JSONDecodeError:
                pass

        asset_id = sha256[:16] if sha256 else _record_id_from_url(asset_url)
        embedder = coco.use_context(EMBEDDER)  # type: ignore[arg-type]
        vec = await embedder.embed(
            f"{prompt}\n\n{subject or ''}\n\n{metadata or ''}",
            prompt_name="Document",
        )
        row = ImageGenAsset(
            asset_id=asset_id,
            asset_url=asset_url,
            asset_kind=asset_kind,
            model=model,
            role=role,
            prompt=prompt,
            style=style,
            subject=subject,
            language=language,
            width=width,
            height=height,
            sha256=sha256,
            size_bytes=size_bytes,
            created_at=created_at,
            metadata=metadata,
            media_intel_shippable=False,
            embedding=vec,
        )
        target_table.declare_row(row=row)

    @coco.fn
    async def image_generation_flow_app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,  # type: ignore[arg-type]
            table_name=LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                ImageGenAsset,
                primary_key=list(PRIMARY_KEY_COLUMNS),
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="prompt")

        if not ASSETS_OUTPUT_DIR.exists():
            return

        for manifest_path in sorted(ASSETS_OUTPUT_DIR.glob("*.json")):
            try:
                manifest_raw = manifest_path.read_text(encoding="utf-8")
                manifest = json.loads(manifest_raw)
                if isinstance(manifest, dict):
                    _validate_inspiration_provenance(manifest)
                asset_id = manifest.get("asset_id")
                if not asset_id:
                    continue
                png_path = manifest_path.with_suffix(".png")
                if not png_path.exists():
                    continue
                sha256 = hashlib.sha256(png_path.read_bytes()).hexdigest()
                await process_generated_asset(
                    asset_url=f"/assets/image_gen/{asset_id}.png",
                    asset_kind="image_2d",
                    model=manifest.get("model", "unknown"),
                    role=manifest.get("role", "default"),
                    prompt=manifest.get("prompt", ""),
                    style=manifest.get("style"),
                    subject=manifest.get("subject"),
                    language=manifest.get("language"),
                    width=int(manifest.get("width", 1024)),
                    height=int(manifest.get("height", 1024)),
                    sha256=sha256,
                    size_bytes=png_path.stat().st_size,
                    created_at=manifest.get("generated_at", ""),
                    metadata=manifest_raw,
                    target_table=target_table,
                )
            except Exception as exc:
                logger.warning(
                    "image_gen_register_failed",
                    file=str(manifest_path),
                    error=str(exc),
                )

    return coco.App(
        coco.AppConfig(name="ImageGenAssetFlow"),
        image_generation_flow_app_main,
    )


image_generation_flow_app = _make_app()
app = image_generation_flow_app

__all__ = [
    "ASSETS_OUTPUT_DIR",
    "COCOINDEX_AVAILABLE",
    "LANCEDB_TABLE",
    "PRIMARY_KEY_COLUMNS",
    "ImageGenAsset",
    "app",
    "image_generation_flow_app",
    "register_generated_asset",
    "shared_lifespan",
]
