"""Offline unit tests for Códeolas single-video YouTube ingestion (`youtube_video`)."""

from __future__ import annotations

import json

import httpx
import pytest
from pydantic import ValidationError

from cianfhoghlaim.codeolas.fetchers.youtube import (
    _extract_caption_xml_text,
    _extract_html_transcript,
    extract_video_id,
    fetch_video,
    resolve_video_url,
)
from cianfhoghlaim.codeolas.models import Source, SourceKind


def test_extract_and_resolve_video_id() -> None:
    assert extract_video_id("8nPhhhzd_pA") == "8nPhhhzd_pA"
    assert extract_video_id("https://www.youtube.com/watch?v=8nPhhhzd_pA") == "8nPhhhzd_pA"
    assert extract_video_id("https://youtu.be/8nPhhhzd_pA?t=12") == "8nPhhhzd_pA"
    assert resolve_video_url("8nPhhhzd_pA") == "https://www.youtube.com/watch?v=8nPhhhzd_pA"


def test_source_validation_for_youtube_video() -> None:
    src = Source(
        id="youtube.video.tanstack-connect-2026",
        kind=SourceKind.YOUTUBE_VIDEO,
        domain="software_stack",
        title="TanStack Connect 2026",
        locator="https://www.youtube.com/watch?v=8nPhhhzd_pA",
        transcript_url="https://www.cloudflare.com/connect/2026/session/tanstack-start-and-the-rest-of-the-tanstack-ecosystem",
    )
    assert src.is_network is True
    with pytest.raises(ValidationError):
        Source(
            id="youtube.video.bad",
            kind=SourceKind.YOUTUBE_VIDEO,
            domain="software_stack",
            title="Bad",
            locator="https://example.com/not-youtube",
        )
    with pytest.raises(ValidationError):
        Source(
            id="youtube.video.private-nope",
            kind=SourceKind.YOUTUBE_VIDEO,
            domain="software_stack",
            title="Private",
            locator="8nPhhhzd_pA",
            private=True,
        )


def test_fetch_video_uses_companion_transcript_offline() -> None:
    src = Source(
        id="youtube.video.tanstack-connect-2026",
        kind=SourceKind.YOUTUBE_VIDEO,
        domain="software_stack",
        sruth_vertical="cianfhoghlaim",
        title="TanStack Start (Connect 2026)",
        locator="https://www.youtube.com/watch?v=8nPhhhzd_pA",
        transcript_url="https://www.cloudflare.com/connect/2026/session/tanstack-start",
    )

    player_payload = {
        "videoDetails": {
            "title": "TanStack Start, and the rest of the TanStack ecosystem (Connect 2026)",
            "author": "Cloudflare Developers",
            "shortDescription": "Chapters:\n00:00 Intro\n18:07 TanStack Intent and agent skills",
            "lengthSeconds": "1170",
            "keywords": ["tanstack", "cloudflare"],
        },
        "captions": {"playerCaptionsTracklistRenderer": {"captionTracks": []}},
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if "oembed" in str(request.url):
            return httpx.Response(
                200,
                json={"title": player_payload["videoDetails"]["title"], "author_name": "Cloudflare Developers"},
            )
        if "youtube.com/watch" in str(request.url):
            html_body = f"<script>var ytInitialPlayerResponse = {json.dumps(player_payload)};</script>"
            return httpx.Response(200, text=html_body)
        if "cloudflare.com/connect" in str(request.url):
            return httpx.Response(
                200,
                text="<html><body><p>TanStack Intent lets npm packages ship versioned Agent Skills directly to coding agents.</p></body></html>",
            )
        return httpx.Response(404)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        snap = fetch_video(src, client)

    assert snap.summary["video_id"] == "8nPhhhzd_pA"
    assert snap.summary["transcript_source"] == "companion_url"
    assert "TanStack Intent lets npm packages ship versioned Agent Skills" in (snap.full_text or "")
    assert len(snap.articles) == 1
    assert snap.articles[0].sruth_vertical == "cianfhoghlaim"


def test_caption_and_html_extractors() -> None:
    xml = '<transcript><text start="0" dur="2">Hello &amp; welcome to TanStack Start.</text></transcript>'
    assert _extract_caption_xml_text(xml) == "Hello & welcome to TanStack Start."
    raw_html = "<script>ignored()</script><p>Short</p><p>This is a full transcript sentence about TanStack DB and Query.</p>"
    assert _extract_html_transcript(raw_html) == "This is a full transcript sentence about TanStack DB and Query."
