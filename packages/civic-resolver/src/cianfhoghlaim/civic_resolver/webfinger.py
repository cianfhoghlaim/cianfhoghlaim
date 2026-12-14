"""Mastodon / ActivityPub WebFinger (RFC 7033) resolver."""

from __future__ import annotations

from typing import Any

import httpx
from pydantic import BaseModel, Field

DEFAULT_USER_AGENT = "cianfhoghlaim-civic-resolver/0.4.0 (+https://cianfhoghlaim.ie)"
WEBFINGER_HEADERS = {
    "Accept": "application/jrd+json, application/json;q=0.9",
    "User-Agent": DEFAULT_USER_AGENT,
}


class WebFingerLink(BaseModel):
    """A single JRD link entry from a WebFinger response."""

    rel: str
    type: str | None = None
    href: str | None = None
    template: str | None = None


class WebFingerResult(BaseModel):
    """Normalized result of a Mastodon / ActivityPub WebFinger lookup."""

    handle: str
    username: str
    domain: str
    subject: str
    aliases: list[str] = Field(default_factory=list)
    links: list[WebFingerLink] = Field(default_factory=list)
    profile_url: str | None = None
    activitypub_url: str | None = None
    avatar_url: str | None = None
    cached: bool = False


def parse_fediverse_handle(handle: str) -> tuple[str, str]:
    """Parse ``@user@domain``, ``user@domain``, or ``acct:user@domain``."""
    cleaned = handle.strip()
    if cleaned.startswith("acct:"):
        cleaned = cleaned[5:]
    if cleaned.startswith("@"):
        cleaned = cleaned[1:]

    parts = cleaned.split("@")
    if len(parts) != 2 or not parts[0] or not parts[1] or "." not in parts[1]:
        msg = f"Invalid Fediverse handle: {handle!r} (expected user@domain)"
        raise ValueError(msg)

    username, domain = parts[0].strip(), parts[1].strip().lower()
    return username, domain


def _webfinger_url(username: str, domain: str) -> tuple[str, dict[str, str]]:
    url = f"https://{domain}/.well-known/webfinger"
    params = {"resource": f"acct:{username}@{domain}"}
    return url, params


def _parse_jrd(username: str, domain: str, payload: dict[str, Any]) -> WebFingerResult:
    raw_links = payload.get("links") or []
    links = [
        WebFingerLink(
            rel=str(item.get("rel", "")),
            type=item.get("type"),
            href=item.get("href"),
            template=item.get("template"),
        )
        for item in raw_links
        if isinstance(item, dict) and item.get("rel")
    ]

    profile_url: str | None = None
    activitypub_url: str | None = None
    avatar_url: str | None = None

    for link in links:
        if link.rel == "http://webfinger.net/rel/profile-page" and link.href and not profile_url:
            profile_url = link.href
        elif (
            link.rel == "self"
            and link.href
            and (link.type or "").startswith("application/activity+json")
            and not activitypub_url
        ):
            activitypub_url = link.href
        elif link.rel == "http://webfinger.net/rel/avatar" and link.href and not avatar_url:
            avatar_url = link.href

    return WebFingerResult(
        handle=f"@{username}@{domain}",
        username=username,
        domain=domain,
        subject=str(payload.get("subject") or f"acct:{username}@{domain}"),
        aliases=[str(alias) for alias in (payload.get("aliases") or [])],
        links=links,
        profile_url=profile_url,
        activitypub_url=activitypub_url,
        avatar_url=avatar_url,
    )


def resolve_webfinger(
    handle: str,
    *,
    client: httpx.Client | None = None,
    timeout: float = 10.0,
) -> WebFingerResult:
    """Resolve a Fediverse handle via HTTPS WebFinger (sync)."""
    username, domain = parse_fediverse_handle(handle)
    url, params = _webfinger_url(username, domain)

    owns_client = client is None
    http = client or httpx.Client(timeout=timeout, follow_redirects=True)
    try:
        response = http.get(url, params=params, headers=WEBFINGER_HEADERS)
        response.raise_for_status()
        payload = response.json()
    finally:
        if owns_client:
            http.close()

    return _parse_jrd(username, domain, payload)


async def aresolve_webfinger(
    handle: str,
    *,
    client: httpx.AsyncClient | None = None,
    timeout: float = 10.0,
) -> WebFingerResult:
    """Resolve a Fediverse handle via HTTPS WebFinger (async)."""
    username, domain = parse_fediverse_handle(handle)
    url, params = _webfinger_url(username, domain)

    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=timeout, follow_redirects=True)
    try:
        response = await http.get(url, params=params, headers=WEBFINGER_HEADERS)
        response.raise_for_status()
        payload = response.json()
    finally:
        if owns_client:
            await http.aclose()

    return _parse_jrd(username, domain, payload)
