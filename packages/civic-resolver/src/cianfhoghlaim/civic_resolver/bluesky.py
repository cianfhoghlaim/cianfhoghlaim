"""Bluesky ATProto XRPC handle & actor profile resolver."""

from __future__ import annotations

from typing import Any

import httpx
from pydantic import BaseModel

DEFAULT_BSKY_API = "https://public.api.bsky.app"
DEFAULT_USER_AGENT = "cianfhoghlaim-civic-resolver/0.4.0 (+https://cianfhoghlaim.ie)"
BSKY_HEADERS = {
    "Accept": "application/json",
    "User-Agent": DEFAULT_USER_AGENT,
}


class BlueskyProfile(BaseModel):
    """Normalized Bluesky ATProto identity + public profile."""

    handle: str
    did: str
    display_name: str | None = None
    description: str | None = None
    avatar: str | None = None
    followers_count: int | None = None
    follows_count: int | None = None
    posts_count: int | None = None
    profile_url: str
    cached: bool = False


def normalize_bluesky_handle(handle: str) -> str:
    """Normalize a Bluesky handle (strip leading ``@`` and lowercase)."""
    cleaned = handle.strip().lower()
    if cleaned.startswith("@"):
        cleaned = cleaned[1:]
    if not cleaned or "." not in cleaned or " " in cleaned:
        msg = f"Invalid Bluesky handle: {handle!r} (expected domain-style handle)"
        raise ValueError(msg)
    return cleaned


def _build_profile(
    handle: str,
    did: str,
    profile_payload: dict[str, Any] | None = None,
) -> BlueskyProfile:
    data = profile_payload or {}
    resolved_handle = str(data.get("handle") or handle)
    return BlueskyProfile(
        handle=resolved_handle,
        did=did,
        display_name=data.get("displayName"),
        description=data.get("description"),
        avatar=data.get("avatar"),
        followers_count=data.get("followersCount"),
        follows_count=data.get("followsCount"),
        posts_count=data.get("postsCount"),
        profile_url=f"https://bsky.app/profile/{resolved_handle}",
    )


def resolve_bluesky_handle(
    handle: str,
    *,
    fetch_profile: bool = True,
    base_url: str = DEFAULT_BSKY_API,
    client: httpx.Client | None = None,
    timeout: float = 10.0,
) -> BlueskyProfile:
    """Resolve a Bluesky handle to its DID and optional public profile (sync)."""
    normalized = normalize_bluesky_handle(handle)
    root = base_url.rstrip("/")

    owns_client = client is None
    http = client or httpx.Client(timeout=timeout, follow_redirects=True)
    try:
        resolve_resp = http.get(
            f"{root}/xrpc/com.atproto.identity.resolveHandle",
            params={"handle": normalized},
            headers=BSKY_HEADERS,
        )
        resolve_resp.raise_for_status()
        did = str(resolve_resp.json()["did"])

        profile_payload: dict[str, Any] | None = None
        if fetch_profile:
            prof_resp = http.get(
                f"{root}/xrpc/app.bsky.actor.getProfile",
                params={"actor": did},
                headers=BSKY_HEADERS,
            )
            if prof_resp.is_success:
                profile_payload = prof_resp.json()
    finally:
        if owns_client:
            http.close()

    return _build_profile(normalized, did, profile_payload)


async def aresolve_bluesky_handle(
    handle: str,
    *,
    fetch_profile: bool = True,
    base_url: str = DEFAULT_BSKY_API,
    client: httpx.AsyncClient | None = None,
    timeout: float = 10.0,
) -> BlueskyProfile:
    """Resolve a Bluesky handle to its DID and optional public profile (async)."""
    normalized = normalize_bluesky_handle(handle)
    root = base_url.rstrip("/")

    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=timeout, follow_redirects=True)
    try:
        resolve_resp = await http.get(
            f"{root}/xrpc/com.atproto.identity.resolveHandle",
            params={"handle": normalized},
            headers=BSKY_HEADERS,
        )
        resolve_resp.raise_for_status()
        did = str(resolve_resp.json()["did"])

        profile_payload: dict[str, Any] | None = None
        if fetch_profile:
            prof_resp = await http.get(
                f"{root}/xrpc/app.bsky.actor.getProfile",
                params={"actor": did},
                headers=BSKY_HEADERS,
            )
            if prof_resp.is_success:
                profile_payload = prof_resp.json()
    finally:
        if owns_client:
            await http.aclose()

    return _build_profile(normalized, did, profile_payload)
