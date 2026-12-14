"""Documentation sites: llms.txt / changelog / any page, fingerprinted by normalised text."""

from __future__ import annotations

import hashlib
import html
import re

import httpx

from ..models import Snapshot, Source
from . import FetchError, now

MAX_CONTENT_CHARS = 200_000
_SCRIPT = re.compile(r"<(script|style|noscript)\b.*?</\1>", re.S | re.I)
_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"[ \t\r\f\v]+")
_BLANKS = re.compile(r"\n\s*\n+")


def html_to_text(body: str) -> str:
    text = _SCRIPT.sub(" ", body)
    text = _TAG.sub("\n", text)
    text = html.unescape(text)
    text = _WS.sub(" ", text)
    return _BLANKS.sub("\n", text).strip()


def normalise(body: str, content_type: str) -> str:
    if "html" in content_type.lower() or body.lstrip()[:15].lower().startswith(
        ("<!doctype", "<html")
    ):
        return html_to_text(body)
    return _BLANKS.sub("\n", body.replace("\r\n", "\n")).strip()


def fetch(source: Source, client: httpx.Client) -> Snapshot:
    resp = client.get(source.locator)
    if resp.status_code >= 400:
        raise FetchError(f"HTTP {resp.status_code} for {source.locator}")
    text = normalise(resp.text, resp.headers.get("content-type", ""))
    digest = hashlib.sha256(text.encode()).hexdigest()
    return Snapshot(
        source_id=source.id,
        taken_at=now(),
        fingerprint=f"sha256:{digest[:24]}",
        version_label=resp.headers.get("last-modified"),
        url=str(resp.url),
        summary={
            "chars": len(text),
            "content_type": resp.headers.get("content-type"),
            "last_modified": resp.headers.get("last-modified"),
            "etag": resp.headers.get("etag"),
        },
        content=text if len(text) <= MAX_CONTENT_CHARS else None,
        full_text=text,
    )
