"""Per-kind fetchers. Each returns a :class:`Snapshot` or raises :class:`FetchError`."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

import httpx

from ..models import Snapshot, Source, SourceKind

USER_AGENT = "codeolas/0.4 (https://github.com/cianfhoghlaim/cianfhoghlaim; source tracker)"


class FetchError(RuntimeError):
    """A source could not be fetched."""


def now() -> datetime:
    return datetime.now(UTC)


def make_client(timeout: float = 30.0) -> httpx.Client:
    return httpx.Client(timeout=timeout, follow_redirects=True, headers={"User-Agent": USER_AGENT})


def fetch(source: Source, client: httpx.Client) -> Snapshot:
    from . import blog, docs, github, local, media, wikipedia, youtube

    table: dict[SourceKind, Callable[[Source, httpx.Client], Snapshot]] = {
        SourceKind.GITHUB_REPO: github.fetch,
        SourceKind.DOCS_SITE: docs.fetch,
        SourceKind.BLOG_FEED: blog.fetch,
        SourceKind.WIKIPEDIA_PAGE: wikipedia.fetch,
        SourceKind.YOUTUBE_CHANNEL: youtube.fetch,
        SourceKind.YOUTUBE_VIDEO: youtube.fetch_video,
        SourceKind.LOCAL_PATH: local.fetch,
        SourceKind.MEDIA_DIR: media.fetch,
    }
    try:
        return table[source.kind](source, client)
    except FetchError:
        raise
    except httpx.HTTPError as exc:
        raise FetchError(f"{type(exc).__name__}: {exc}") from exc
    except OSError as exc:
        raise FetchError(f"{type(exc).__name__}: {exc}") from exc
