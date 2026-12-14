"""Wikipedia pages via the MediaWiki Action API (en/ga/cy/gd/…; CC-BY-SA-4.0).

Also compares the latest revision with the user's saved clipping (front-matter
``created:``/``published:``) and lists edits made since the page was clipped.
"""

from __future__ import annotations

import re
from datetime import UTC, date, datetime
from pathlib import Path
from urllib.parse import quote

import httpx
import yaml

from ..models import Snapshot, Source
from ..paths import repo_root
from . import FetchError, now

_FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)


def api_url(lang: str) -> str:
    return f"https://{lang}.wikipedia.org/w/api.php"


def page_url(lang: str, title: str) -> str:
    return f"https://{lang}.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}"


def clipping_date(path: Path) -> datetime | None:
    """When the clipping was saved (``created`` preferred, then ``published``)."""
    m = _FRONT_MATTER.match(path.read_text(encoding="utf-8"))
    if not m:
        return None
    meta = yaml.safe_load(m.group(1)) or {}
    for key in ("created", "published"):
        val = meta.get(key)
        if isinstance(val, datetime):
            return val if val.tzinfo else val.replace(tzinfo=UTC)
        if isinstance(val, date):
            return datetime(val.year, val.month, val.day, tzinfo=UTC)
        if isinstance(val, str) and val:
            try:
                d = datetime.fromisoformat(val)
            except ValueError:
                continue
            return d if d.tzinfo else d.replace(tzinfo=UTC)
    return None


def _revisions_since(
    client: httpx.Client, lang: str, title: str, since: datetime, limit: int = 50
) -> list[dict[str, object]]:
    resp = client.get(
        api_url(lang),
        params={
            "action": "query",
            "format": "json",
            "formatversion": "2",
            "prop": "revisions",
            "titles": title,
            "redirects": "1",
            "rvprop": "ids|timestamp|user|comment|size",
            "rvlimit": str(limit),
            "rvend": since.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
    )
    resp.raise_for_status()
    pages = resp.json().get("query", {}).get("pages", [])
    revs = pages[0].get("revisions", []) if pages else []
    return [
        {
            "revid": r.get("revid"),
            "timestamp": r.get("timestamp"),
            "user": r.get("user"),
            "comment": (r.get("comment") or "")[:200],
        }
        for r in revs
    ]


def fetch(source: Source, client: httpx.Client) -> Snapshot:
    lang, title = source.wiki_lang_title
    resp = client.get(
        api_url(lang),
        params={
            "action": "query",
            "format": "json",
            "formatversion": "2",
            "prop": "revisions|extracts|info",
            "titles": title,
            "redirects": "1",
            "rvprop": "ids|timestamp|user|comment|size",
            "explaintext": "1",
            "inprop": "url",
        },
    )
    resp.raise_for_status()
    pages = resp.json().get("query", {}).get("pages", [])
    if not pages or pages[0].get("missing"):
        raise FetchError(f"wikipedia page not found: {source.locator}")
    page = pages[0]
    rev = (page.get("revisions") or [{}])[0]
    revid = rev.get("revid")
    canonical_title = page.get("title", title)
    summary: dict[str, object] = {
        "lang": lang,
        "title": canonical_title,
        "revid": revid,
        "rev_timestamp": rev.get("timestamp"),
        "rev_user": rev.get("user"),
        "rev_comment": (rev.get("comment") or "")[:200],
        "size": rev.get("size"),
        "licence": "CC-BY-SA-4.0",
    }

    if source.clipping is not None:
        clip_path = repo_root() / source.clipping
        if clip_path.is_file():
            clipped = clipping_date(clip_path)
            summary["clipping"] = str(source.clipping)
            summary["clipped_at"] = clipped.isoformat() if clipped else None
            if clipped and rev.get("timestamp"):
                latest = datetime.fromisoformat(rev["timestamp"].replace("Z", "+00:00"))
                edited = latest > clipped
                summary["edited_since_clipped"] = edited
                summary["edits_since_clipped"] = (
                    _revisions_since(client, lang, canonical_title, clipped) if edited else []
                )
        else:
            summary["clipping_missing"] = str(source.clipping)

    return Snapshot(
        source_id=source.id,
        taken_at=now(),
        fingerprint=f"rev:{revid}",
        version_label=str(revid) if revid else None,
        url=page.get("fullurl") or page_url(lang, canonical_title),
        summary=summary,
        content=page.get("extract"),
    )
