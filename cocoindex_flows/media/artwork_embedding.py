"""Artwork Image Embedding Flow — CocoIndex v1 App.

Embeds album artwork images using the shared ``EMBEDDER`` / CLIP helper,
extracts dominant color palettes, and writes to LanceDB (``artwork_embeddings``)
using CocoIndex v1 ``mount_table_target``.
"""

from __future__ import annotations

import functools
import hashlib
import io
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    LANCEDB_URI,
    coco,
    coco_lancedb,
    shared_lifespan,
)

logger = structlog.get_logger(__name__)

DUCKDB_PATH = os.environ.get("DUCKDB_PATH", "./croilar.duckdb")
LANCEDB_TABLE = "artwork_embeddings"
CLIP_MODEL_NAME = os.environ.get("CLIP_MODEL", "openai/clip-vit-large-patch14")
ARTWORK_DIR = os.environ.get("ARTWORK_DIR", "./artwork_cache")


def _default_vision_model() -> str:
    try:
        from cianfhoghlaim.model_registry import model_for

        return model_for("vision")
    except Exception:
        return os.environ.get("CIANFHOGHLAIM_VISION_MODEL", "gemini-4-neon-aistudio")


VISION_MODEL = os.environ.get("VISION_MODEL", _default_vision_model())


@functools.cache
def get_clip_model() -> tuple[Any, Any]:
    """Load and cache CLIP model and processor."""
    import torch
    from transformers import CLIPModel, CLIPProcessor

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = CLIPModel.from_pretrained(CLIP_MODEL_NAME).to(device)
    processor = CLIPProcessor.from_pretrained(CLIP_MODEL_NAME)
    return model, processor


def embed_query(text: str) -> list[float]:
    """Embed text query using CLIP text encoder."""
    import torch

    model, processor = get_clip_model()
    device = next(model.parameters()).device
    inputs = processor(text=[text], return_tensors="pt", padding=True)
    inputs = {k: v.to(device) for k, v in inputs.items()}
    with torch.no_grad():
        features = model.get_text_features(**inputs)
    return features[0].cpu().tolist()


def extract_color_palette(img_bytes: bytes) -> list[str]:
    """Extract dominant hex colors from an image."""
    try:
        import numpy as np
        from PIL import Image
        from sklearn.cluster import KMeans

        image = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        image.thumbnail((100, 100))
        pixels = np.array(image.getdata())
        kmeans = KMeans(n_clusters=5, n_init=10, random_state=42)
        kmeans.fit(pixels)
        return [
            f"#{int(r):02x}{int(g):02x}{int(b):02x}"
            for r, g, b in kmeans.cluster_centers_
        ]
    except Exception:
        return []


@dataclass
class ArtworkRow:
    """One embedded album artwork record."""

    id: str
    filename: str
    colors: str
    caption: str
    embedding: Annotated[NDArray, EMBEDDER]


if COCOINDEX_AVAILABLE:
    from cocoindex.connectors import localfs
    from cocoindex.resources.file import FileLike, PatternFilePathMatcher

    @coco.fn(memo=True)
    async def process_artwork_file(file: FileLike, table: Any) -> int:
        filename = str(file.file_path.path)
        img_bytes = await file.read()
        colors = extract_color_palette(img_bytes)
        embedder = coco.use_context(EMBEDDER)
        caption = f"Album artwork {Path(filename).stem} palette {' '.join(colors)}".strip()
        vector = await embedder.embed(caption, prompt_name="Document")
        row_id = hashlib.sha256(filename.encode()).hexdigest()
        table.declare_row(
            row=ArtworkRow(
                id=row_id,
                filename=filename,
                colors=",".join(colors),
                caption=caption,
                embedding=vector,
            )
        )
        return 1

    @coco.fn
    async def app_main(artwork_dir: Path = Path(ARTWORK_DIR)) -> None:
        target = await coco_lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_TABLE,
            table_schema=await coco_lancedb.TableSchema.from_class(
                ArtworkRow, primary_key=["id"]
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="caption")
        if not artwork_dir.is_dir():
            return
        files = localfs.walk_dir(
            artwork_dir,
            recursive=True,
            path_matcher=PatternFilePathMatcher(
                included_patterns=["**/*.jpg", "**/*.jpeg", "**/*.png", "**/*.webp"],
            ),
        )
        await coco.mount_each(process_artwork_file, files.items(), target)

    app = coco.App(
        coco.AppConfig(name="ArtworkEmbedding"),
        app_main,
        artwork_dir=Path(ARTWORK_DIR),
    )
    artwork_embedding_app = app
else:  # pragma: no cover
    app = None  # type: ignore[assignment]
    artwork_embedding_app = None  # type: ignore[assignment]


async def search_similar_artwork(
    query: str,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Search for similar artwork by text description."""
    import lancedb

    db = await lancedb.connect_async(os.environ.get("LANCEDB_URI", LANCEDB_URI))
    table = await db.open_table(LANCEDB_TABLE)
    if EMBED_MODEL == "google/embeddinggemma-2":
        from cocoindex_flows._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder

        query_embedding = EmbeddingGemma2Embedder(
            EmbedderConfig(model_id=EMBED_MODEL, dims=EMBED_DIM)
        ).embed(query, role="query")
    else:
        query_embedding = embed_query(query)
    search = await table.search(query_embedding, vector_column_name="embedding")
    return await search.limit(limit).to_list()


__all__ = [
    "ARTWORK_DIR",
    "CLIP_MODEL_NAME",
    "COCOINDEX_AVAILABLE",
    "DUCKDB_PATH",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_TABLE",
    "VISION_MODEL",
    "ArtworkRow",
    "app",
    "artwork_embedding_app",
    "embed_query",
    "extract_color_palette",
    "get_clip_model",
    "search_similar_artwork",
    "shared_lifespan",
]
