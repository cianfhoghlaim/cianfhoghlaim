"""YouTube channel fetcher (``youtube_channel``) — zero MP4 download.

Discovers recent videos via YouTube's public Atom 1.0 feed
(``https://www.youtube.com/feeds/videos.xml?channel_id=<CHANNEL_ID>``) and
optionally extracts English auto-captions via ``yt-dlp --skip-download
--write-auto-sub --sub-format vtt`` with graceful fallback to video
title + description. Never downloads video blobs.

Emits standard :class:`Snapshot` + :class:`Article` rows compatible with
``codeolas.articles`` and per-item Markdown mirroring.
"""

from __future__ import annotations

import hashlib
import html
import os
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import httpx

from ..models import Article, Snapshot, Source
from . import FetchError, now

MAX_TRANSCRIPT_CHARS = 80_000
MAX_DIGEST_CHARS = 160_000
_VTT_TS_RE = re.compile(r"^\d{2}:\d{2}(?::\d{2})?\.\d{3}\s+-->\s+")
_VTT_TAG_RE = re.compile(r"<[^>]+>")


def resolve_feed_url(locator: str) -> str:
    """Resolve a ``UC...`` channel ID or feed URL to its Atom 1.0 feed URL."""
    cleaned = locator.strip()
    if cleaned.startswith("https://"):
        return cleaned
    return f"https://www.youtube.com/feeds/videos.xml?channel_id={cleaned}"


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _child_text(elem: ET.Element, *names: str) -> str | None:
    wanted = {n.lower() for n in names}
    for child in elem:
        if _strip_ns(child.tag) in wanted:
            txt = "".join(child.itertext()).strip()
            if txt:
                return txt
    return None


def _media_description(entry: ET.Element) -> str:
    for child in entry:
        if _strip_ns(child.tag) == "group":
            desc = _child_text(child, "description")
            if desc:
                return desc
    return _child_text(entry, "summary", "content") or ""


def clean_vtt_to_text(vtt_text: str) -> str:
    """Convert WebVTT caption text into deduplicated plain text."""
    lines: list[str] = []
    seen_last = ""
    for raw in vtt_text.splitlines():
        line = raw.strip()
        if not line or line == "WEBVTT" or line.startswith(("Kind:", "Language:", "NOTE")):
            continue
        if _VTT_TS_RE.match(line) or line.isdigit():
            continue
        cleaned = html.unescape(_VTT_TAG_RE.sub("", line)).strip()
        if cleaned and cleaned != seen_last:
            lines.append(cleaned)
            seen_last = cleaned
    return " ".join(lines)[:MAX_TRANSCRIPT_CHARS]


def _extract_transcript_yt_dlp(video_url: str) -> str | None:
    """Extract auto-captions with ``yt-dlp --skip-download``; returns ``None`` if disabled/unavailable."""
    if os.getenv("CODEOLAS_YOUTUBE_TRANSCRIPTS", "false").lower() != "true":
        return None
    if shutil.which("yt-dlp") is None:
        return None

    with tempfile.TemporaryDirectory(prefix="codeolas_yt_") as tmpdir:
        out_tmpl = str(Path(tmpdir) / "%(id)s.%(ext)s")
        cmd = [
            "yt-dlp",
            "--skip-download",
            "--write-auto-sub",
            "--write-sub",
            "--sub-lang",
            "en,en-US,en-GB,ga",
            "--sub-format",
            "vtt",
            "-o",
            out_tmpl,
            video_url,
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=45, check=False)
        except (subprocess.TimeoutExpired, OSError):
            return None
        if proc.returncode != 0:
            return None
        vtt_files = sorted(Path(tmpdir).glob("*.vtt"))
        if not vtt_files:
            return None
        try:
            return clean_vtt_to_text(vtt_files[0].read_text(encoding="utf-8", errors="replace"))
        except OSError:
            return None


def parse_youtube_atom(xml_text: str) -> list[dict[str, str]]:
    """Parse YouTube Atom 1.0 XML feed into normalized video dicts."""
    try:
        root = ET.fromstring(xml_text.lstrip("\ufeff").strip())
    except ET.ParseError as exc:
        raise FetchError(f"Invalid YouTube Atom XML: {exc}") from exc

    videos: list[dict[str, str]] = []
    for entry in root:
        if _strip_ns(entry.tag) != "entry":
            continue
        vid = _child_text(entry, "videoId") or ""
        title = html.unescape(_child_text(entry, "title") or vid or "Untitled").strip()
        published = _child_text(entry, "published", "updated") or ""
        author = ""
        for child in entry:
            if _strip_ns(child.tag) == "author":
                author = _child_text(child, "name") or ""
                break
        link = ""
        for child in entry:
            if _strip_ns(child.tag) == "link" and child.attrib.get("href"):
                link = child.attrib["href"]
                break
        if not link and vid:
            link = f"https://www.youtube.com/watch?v={vid}"
        if not link:
            continue
        videos.append(
            {
                "video_id": vid,
                "title": title,
                "url": link,
                "published_at": published,
                "author": author,
                "description": _media_description(entry),
            }
        )
    return videos


def fetch(source: Source, client: httpx.Client) -> Snapshot:
    """Fetch recent videos (and optional transcripts) for a YouTube channel."""
    feed_url = resolve_feed_url(source.locator)
    resp = client.get(feed_url)
    if resp.status_code >= 400:
        raise FetchError(f"HTTP {resp.status_code} for {feed_url}")

    entries = parse_youtube_atom(resp.text)[: max(1, source.max_posts)]
    taken = now()
    articles: list[Article] = []
    digest_lines: list[str] = [f"# {source.title}", f"Feed URL: {feed_url}", ""]

    for item in entries:
        transcript = _extract_transcript_yt_dlp(item["url"])
        description = item["description"].strip()
        body = (
            f"# {item['title']}\n\n{description}\n\n## Transcript\n\n{transcript}".strip()
            if transcript
            else f"# {item['title']}\n\n{description}".strip()
        )
        aid = hashlib.sha256(f"{source.id}\x00{item['url']}".encode()).hexdigest()[:24]
        body_sha = hashlib.sha256(body.encode("utf-8", errors="replace")).hexdigest()[:24]
        art = Article(
            article_id=aid,
            source_id=source.id,
            domain=source.domain,
            sruth_vertical=source.sruth_vertical,
            title=item["title"][:280],
            url=item["url"],
            published_at=item["published_at"] or None,
            author=item["author"] or None,
            summary=(description or item["title"])[:500],
            content=body[:MAX_TRANSCRIPT_CHARS],
            content_sha256=body_sha,
            fetched_at=taken,
        )
        articles.append(art)
        date_tag = f" ({art.published_at})" if art.published_at else ""
        digest_lines.append(f"## {art.title}{date_tag}")
        digest_lines.append(f"- URL: {art.url}")
        if art.summary:
            digest_lines.append(f"- Summary: {art.summary[:240]}")
        digest_lines.append("")

    digest_text = "\n".join(digest_lines).strip()[:MAX_DIGEST_CHARS]
    fp_src = "\n".join(f"{a.url}|{a.content_sha256}" for a in articles) or digest_text
    fp = f"sha256:{hashlib.sha256(fp_src.encode('utf-8')).hexdigest()[:24]}"
    latest_label = articles[0].published_at or articles[0].title[:64] if articles else None

    return Snapshot(
        source_id=source.id,
        taken_at=taken,
        fingerprint=fp,
        version_label=latest_label,
        url=feed_url,
        summary={
            "article_count": len(articles),
            "sruth_vertical": source.sruth_vertical,
            "latest_titles": [a.title for a in articles[:5]],
            "latest_urls": [a.url for a in articles[:5]],
        },
        content=digest_text,
        full_text=digest_text,
        articles=articles,
    )
