"""The shared CocoIndex lifespan + LanceDB connection for the ANAM ingestors.

Conformance per the cocoindex-v1 R1-R4 contract:

- R1: exports ``shared_lifespan``, which every child module imports
- R2: owns the canonical ContextKeys
- R3: module-scope ``coco.App`` in every child module
- R4: at least one ``@coco.fn`` decorator in every child module

The connection targets the shared Lance namespace. The ANAM Apps write
only ``cianfhoghlaim.tuatha.*``; see ``tuatha/corpus/CONTRACT.md``.
"""

from __future__ import annotations

import os
import pathlib
from collections.abc import AsyncIterator
from typing import Any

import lancedb
from cocoindex.connectors import amazon_s3, localfs
from cocoindex.ops.sentence_transformers import SentenceTransformerEmbedder
from cocoindex.resources.file import FileLike, PatternFilePathMatcher
from lancedb import AsyncConnection

import cocoindex as coco

# Canonical embedder: BAAI/bge-m3 (1024-d, multilingual). This must match
# the model the education corpus was embedded with, or ANAM vectors and
# corpus vectors will not be comparable.
EMBED_MODEL = "BAAI/bge-m3"

#: Local fallback when TUATHA_LANCE_URI is unset, for first-run dev.
DEFAULT_LANCE_URI = "./data/tuatha_lance"

# The ContextKeys shared by the four ANAM Apps.
LANCE_DB = coco.ContextKey[AsyncConnection]("tuatha.anam.lance_db", detect_change=True)
EMBEDDER = coco.ContextKey[SentenceTransformerEmbedder](
    "tuatha.anam.embedder", detect_change=True
)
S3_LANCE_URI = coco.ContextKey[str]("tuatha.anam.s3_lance_uri", detect_change=True)
S3_CLIENT = coco.ContextKey[Any]("tuatha.anam.s3_client")


def parse_s3_uri(uri: str) -> tuple[str, str]:
    """Parse an ``s3://bucket/prefix`` URI into ``(bucket, prefix)``."""
    without_scheme = uri.removeprefix("s3://")
    bucket, _, prefix = without_scheme.partition("/")
    return bucket, prefix


async def walk_raw_source(
    uri: str,
    *,
    path_matcher: PatternFilePathMatcher | None = None,
    live: bool = True,
) -> list[tuple[Any, FileLike]] | Any:
    """Walk either an ``s3://`` prefix (via ``amazon_s3.list_objects``) or a local directory."""
    if uri.startswith("s3://"):
        bucket, prefix = parse_s3_uri(uri)
        client = coco.use_context(S3_CLIENT)
        walker = amazon_s3.list_objects(
            client,
            bucket,
            prefix=prefix,
            path_matcher=path_matcher,
        )
        return [(key, entry) async for key, entry in walker.items()]
    return localfs.walk_dir(
        pathlib.Path(uri),
        recursive=True,
        path_matcher=path_matcher,
        live=live,
    ).items()


@coco.lifespan
async def shared_lifespan(builder: coco.EnvironmentBuilder) -> AsyncIterator[None]:
    """Open the Lance connection and load the embedder exactly once.

    The URI comes from ``TUATHA_LANCE_URI`` (hydrated from Infisical via
    the Locket sidecar in deployment), falling back to a local directory.
    """
    lance_uri = os.environ.get("TUATHA_LANCE_URI", DEFAULT_LANCE_URI)
    lance = await lancedb.connect_async(lance_uri)
    builder.provide(S3_LANCE_URI, lance_uri)
    builder.provide(LANCE_DB, lance)
    builder.provide(
        EMBEDDER,
        SentenceTransformerEmbedder(
            EMBED_MODEL,
            # M-series native; falls back to cpu transparently.
            device=os.environ.get("TUATHA_EMBED_DEVICE", "mps"),
        ),
    )
    try:
        import aiobotocore.session  # type: ignore[import-untyped]
    except ImportError:
        builder.provide(S3_CLIENT, None)
        yield
        return

    session = aiobotocore.session.get_session()
    endpoint_url = os.environ.get("TUATHA_S3_ENDPOINT_URL")
    async with session.create_client("s3", endpoint_url=endpoint_url) as s3_client:
        builder.provide(S3_CLIENT, s3_client)
        yield
