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
import json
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
_YT_VIDEO_ID_RE = re.compile(r"(?:v=|youtu\.be/|/embed/)([A-Za-z0-9_-]{11})")
_PLAYER_RESP_RE = re.compile(r"ytInitialPlayerResponse\s*=\s*(\{.+?\});")


def extract_video_id(locator: str) -> str:
    """Extract an 11-character YouTube video ID from a URL or bare ID."""
    cleaned = locator.strip()
    if len(cleaned) == 11 and re.fullmatch(r"[A-Za-z0-9_-]{11}", cleaned):
        return cleaned
    match = _YT_VIDEO_ID_RE.search(cleaned)
    if match:
        return match.group(1)
    raise FetchError(f"Could not extract YouTube video ID from locator: {locator!r}")


def resolve_video_url(locator: str) -> str:
    """Resolve a bare 11-char ID or short URL to canonical watch URL."""
    vid = extract_video_id(locator)
    return f"https://www.youtube.com/watch?v={vid}"


def _extract_html_transcript(raw_html: str) -> str:
    """Strip scripts/styles/tags from a companion official transcript HTML page."""
    cleaned = re.sub(r"<script[^>]*>.*?</script>", " ", raw_html, flags=re.S | re.I)
    cleaned = re.sub(r"<style[^>]*>.*?</style>", " ", cleaned, flags=re.S | re.I)
    cleaned = html.unescape(re.sub(r"<[^>]+>", "\n", cleaned))
    lines = [line.strip() for line in cleaned.splitlines() if len(line.strip()) > 30]
    return "\n".join(lines)[:MAX_TRANSCRIPT_CHARS]


def _extract_caption_xml_text(xml_text: str) -> str:
    """Extract plain text from YouTube timedtext XML caption payload."""
    parts = [html.unescape(t) for t in re.findall(r"<text[^>]*>(.*?)</text>", xml_text, re.S)]
    joined = " ".join(" ".join(parts).split())
    return joined[:MAX_TRANSCRIPT_CHARS]


def fetch_video(source: Source, client: httpx.Client) -> Snapshot:
    """Fetch metadata, description, chapters, and transcript for a single YouTube video.

    Zero MP4 download. Transcript resolution order:
      1. Companion official transcript page (``source.transcript_url``), if configured.
      2. Watch-page ``ytInitialPlayerResponse`` English caption track XML.
      3. Optional ``yt-dlp --skip-download --write-auto-sub`` when
         ``CODEOLAS_YOUTUBE_TRANSCRIPTS=true``.
    """
    video_id = extract_video_id(source.locator)
    watch_url = resolve_video_url(source.locator)
    taken = now()

    title = source.title
    author = ""
    description = ""
    keywords: list[str] = []
    length_s = 0
    caption_url: str | None = None

    # 1. oEmbed for reliable title/author even when watch page layout shifts.
    try:
        oembed_resp = client.get(
            f"https://www.youtube.com/oembed?url={watch_url}&format=json",
        )
        if oembed_resp.status_code == 200:
            oembed = oembed_resp.json()
            title = str(oembed.get("title") or title).strip()
            author = str(oembed.get("author_name") or author).strip()
    except (httpx.HTTPError, ValueError):
        pass

    # 2. Watch page ytInitialPlayerResponse for description, duration, keywords & captions.
    try:
        page_resp = client.get(
            watch_url,
            headers={"Accept-Language": "en-US,en;q=0.9"},
        )
        if page_resp.status_code == 200:
            match = _PLAYER_RESP_RE.search(page_resp.text)
            if match:
                player = json.loads(match.group(1))
                vd = player.get("videoDetails") or {}
                title = str(vd.get("title") or title).strip()
                author = str(vd.get("author") or author).strip()
                description = str(vd.get("shortDescription") or "").strip()
                keywords = [str(k) for k in (vd.get("keywords") or [])]
                try:
                    length_s = int(vd.get("lengthSeconds") or 0)
                except (TypeError, ValueError):
                    length_s = 0
                tracks = (
                    ((player.get("captions") or {}).get("playerCaptionsTracklistRenderer") or {}).get(
                        "captionTracks"
                    )
                    or []
                )
                for preferred_lang in ("en", "en-US", "en-GB", "ga"):
                    found = next(
                        (
                            t
                            for t in tracks
                            if isinstance(t, dict)
                            and t.get("languageCode") == preferred_lang
                            and t.get("baseUrl")
                        ),
                        None,
                    )
                    if found:
                        caption_url = str(found["baseUrl"])
                        break
    except (httpx.HTTPError, ValueError):
        pass

    # 3. Transcript cascade: companion transcript_url -> caption XML -> yt-dlp.
    transcript = ""
    transcript_source = "none"
    if source.transcript_url:
        try:
            tr_resp = client.get(source.transcript_url)
            if tr_resp.status_code == 200:
                extracted = _extract_html_transcript(tr_resp.text)
                if extracted:
                    transcript = extracted
                    transcript_source = "companion_url"
        except httpx.HTTPError:
            pass

    if not transcript and caption_url:
        try:
            cap_resp = client.get(caption_url)
            if cap_resp.status_code == 200:
                extracted = _extract_caption_xml_text(cap_resp.text)
                if extracted:
                    transcript = extracted
                    transcript_source = "youtube_captions"
        except httpx.HTTPError:
            pass

    if not transcript:
        yt_dlp_tr = _extract_transcript_yt_dlp(watch_url)
        if yt_dlp_tr:
            transcript = yt_dlp_tr
            transcript_source = "yt_dlp"

    sections = [
        f"# {title}",
        "",
        f"- Video ID: `{video_id}`",
        f"- URL: {watch_url}",
    ]
    if author:
        sections.append(f"- Channel: {author}")
    if length_s:
        sections.append(f"- Duration: {length_s}s")
    if source.transcript_url:
        sections.append(f"- Companion transcript: {source.transcript_url}")
    sections.append(f"- Transcript source: `{transcript_source}`")
    if description:
        sections.extend(["", "## Description & Chapters", "", description])
    if transcript:
        sections.extend(["", "## Transcript", "", transcript])

    full_body = "\n".join(sections).strip()
    digest_text = full_body[:MAX_DIGEST_CHARS]
    body_sha = hashlib.sha256(full_body.encode("utf-8", errors="replace")).hexdigest()[:24]
    fp = f"sha256:{body_sha}"
    aid = hashlib.sha256(f"{source.id}\x00{watch_url}".encode()).hexdigest()[:24]

    article = Article(
        article_id=aid,
        source_id=source.id,
        domain=source.domain,
        sruth_vertical=source.sruth_vertical,
        title=title[:280],
        url=watch_url,
        published_at=None,
        author=author or None,
        summary=(description or title)[:500],
        content=full_body[:MAX_TRANSCRIPT_CHARS],
        content_sha256=body_sha,
        fetched_at=taken,
    )

    return Snapshot(
        source_id=source.id,
        taken_at=taken,
        fingerprint=fp,
        version_label=f"{video_id}:{transcript_source}",
        url=watch_url,
        summary={
            "video_id": video_id,
            "author": author,
            "length_s": length_s,
            "transcript_source": transcript_source,
            "transcript_chars": len(transcript),
            "keywords": keywords[:15],
            "article_count": 1,
            "sruth_vertical": source.sruth_vertical,
        },
        content=digest_text,
        full_text=full_body,
        articles=[article],
    )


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
