"""Pydantic models for the Códeolas catalog and its snapshots."""

from __future__ import annotations

import hashlib
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Domain = Literal[
    "software_stack",
    "tuatha_history",
    "tuatha_media",
    "lineage",
    "education",
    "deep_research",
    "politics",
    "celtic_research",
    "policing_security",
    "government_politics",
]

NETWORK_KINDS: frozenset[str] = frozenset(
    {"github_repo", "docs_site", "blog_feed", "wikipedia_page", "youtube_channel", "youtube_video"}
)
LOCAL_KINDS: frozenset[str] = frozenset({"local_path", "media_dir"})


class SourceKind(StrEnum):
    GITHUB_REPO = "github_repo"
    DOCS_SITE = "docs_site"
    BLOG_FEED = "blog_feed"
    WIKIPEDIA_PAGE = "wikipedia_page"
    YOUTUBE_CHANNEL = "youtube_channel"
    YOUTUBE_VIDEO = "youtube_video"
    LOCAL_PATH = "local_path"
    MEDIA_DIR = "media_dir"


class Source(BaseModel):
    """One catalog entry."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]*$")
    kind: SourceKind
    domain: Domain
    title: str
    locator: str
    """URL (docs), ``owner/repo`` (github), ``lang:Title`` (wikipedia) or path (local/media)."""
    tags: list[str] = Field(default_factory=list)
    track: list[str] = Field(default_factory=list)
    """github: subset of releases/commits/tags. Ignored for other kinds."""
    licence: str | None = None
    private: bool = False
    """Local-only: content never leaves the machine (stedding rule)."""
    clipping: Path | None = None
    """Repo-relative path of a saved clipping of this (wikipedia) page."""
    clone: bool = False
    """If true (github_repo only), shallow-clone into stedding/codeolas/repos/ for code indexing."""
    max_posts: int = 12
    """blog_feed only: maximum number of recent articles fetched per sync."""
    url_prefix: str | None = None
    """blog_feed only: optional URL substring/prefix filter for sitemap or HTML link discovery."""
    transcript_url: str | None = None
    """youtube_video only: optional companion official transcript page URL (e.g. Cloudflare Connect)."""
    sruth_vertical: str | None = None
    """Optional consumer vertical (e.g. cianfhoghlaim, sruth/ciancheiltis, sruth/cianchosaint, sruth/ciandlithe)."""
    notes: str | None = None

    @field_validator("track")
    @classmethod
    def _track_values(cls, v: list[str]) -> list[str]:
        bad = set(v) - {"releases", "commits", "tags"}
        if bad:
            raise ValueError(f"unknown track values: {sorted(bad)}")
        return v

    @model_validator(mode="after")
    def _kind_rules(self) -> Source:
        if self.kind == SourceKind.GITHUB_REPO and self.locator.count("/") != 1:
            raise ValueError(f"{self.id}: github locator must be 'owner/repo'")
        if self.kind == SourceKind.WIKIPEDIA_PAGE and ":" not in self.locator:
            raise ValueError(f"{self.id}: wikipedia locator must be 'lang:Title'")
        if self.kind in {SourceKind.DOCS_SITE, SourceKind.BLOG_FEED} and not self.locator.startswith("https://"):
            raise ValueError(f"{self.id}: {self.kind.value} locator must be an https URL")
        if self.kind == SourceKind.YOUTUBE_CHANNEL and not (
            self.locator.startswith("UC") or self.locator.startswith("https://")
        ):
            raise ValueError(f"{self.id}: youtube_channel locator must be a 'UC...' channel ID or https URL")
        if self.kind == SourceKind.YOUTUBE_VIDEO and not (
            self.locator.startswith("https://www.youtube.com/watch?v=")
            or self.locator.startswith("https://youtu.be/")
            or (len(self.locator) == 11 and self.locator.replace("-", "").replace("_", "").isalnum())
        ):
            raise ValueError(
                f"{self.id}: youtube_video locator must be a watch/youtu.be URL or 11-char video ID"
            )
        if self.transcript_url is not None and not self.transcript_url.startswith("https://"):
            raise ValueError(f"{self.id}: transcript_url must be an https URL")
        if self.private and self.kind.value in NETWORK_KINDS:
            raise ValueError(f"{self.id}: private=true is only valid for local_path/media_dir")
        if self.clipping is not None and self.kind != SourceKind.WIKIPEDIA_PAGE:
            raise ValueError(f"{self.id}: clipping is only valid for wikipedia_page")
        if self.clone and self.kind != SourceKind.GITHUB_REPO:
            raise ValueError(f"{self.id}: clone=true is only valid for github_repo")
        return self

    @property
    def is_network(self) -> bool:
        return self.kind.value in NETWORK_KINDS

    @property
    def wiki_lang_title(self) -> tuple[str, str]:
        lang, _, title = self.locator.partition(":")
        return lang, title


class Article(BaseModel):
    """One scraped blog post, news item, or official publication from a ``blog_feed`` source."""

    article_id: str
    source_id: str
    domain: str
    sruth_vertical: str | None = None
    title: str
    url: str
    published_at: str | None = None
    author: str | None = None
    summary: str | None = None
    content: str | None = None
    content_sha256: str
    fetched_at: datetime


class Snapshot(BaseModel):
    """The observed state of one source at one point in time."""

    source_id: str
    taken_at: datetime
    fingerprint: str
    """Stable identity of the observed state (revision id, release|sha, content hash)."""
    version_label: str | None = None
    url: str | None = None
    summary: dict[str, Any] = Field(default_factory=dict)
    content: str | None = None
    """Text stored in DuckDB for diffs (wikipedia extract, docs text <=200k, file manifest)."""
    full_text: str | None = Field(default=None, exclude=True)
    """Uncapped text written to the on-disk mirror for CocoIndex indexing (never stored in DuckDB)."""
    articles: list[Article] = Field(default_factory=list, exclude=True)
    """Individual scraped articles for ``blog_feed`` sources (loaded to ``codeolas.articles``)."""

    @property
    def snapshot_id(self) -> str:
        return hashlib.sha256(f"{self.source_id}\x00{self.fingerprint}".encode()).hexdigest()[:32]


class ChangeKind(StrEnum):
    NEW = "new"
    UPDATED = "updated"
    ERROR = "error"


class Change(BaseModel):
    source_id: str
    domain: str
    detected_at: datetime
    kind: ChangeKind
    previous_fingerprint: str | None = None
    new_fingerprint: str | None = None
    headline: str
    diff: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)

    @property
    def change_id(self) -> str:
        raw = f"{self.source_id}\x00{self.kind}\x00{self.new_fingerprint}\x00{self.detected_at.isoformat()}"
        return hashlib.sha256(raw.encode()).hexdigest()[:32]
