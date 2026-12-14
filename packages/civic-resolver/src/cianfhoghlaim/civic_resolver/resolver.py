"""Unified cache-first sync + async CivicResolver for official-media-fediverse."""

from __future__ import annotations

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import httpx
from pydantic import BaseModel, Field

from cianfhoghlaim.civic_resolver.bluesky import (
    DEFAULT_BSKY_API,
    BlueskyProfile,
    aresolve_bluesky_handle,
    normalize_bluesky_handle,
    resolve_bluesky_handle,
)
from cianfhoghlaim.civic_resolver.corporate import (
    CompanyLookupResult,
    CorporateJurisdiction,
    alookup_company,
    lookup_company,
)
from cianfhoghlaim.civic_resolver.webfinger import (
    WebFingerResult,
    aresolve_webfinger,
    parse_fediverse_handle,
    resolve_webfinger,
)
from cianfhoghlaim.civic_resolver.wikipedia import (
    WikipediaLang,
    WikipediaSearchResult,
    asearch_wikipedia,
    search_wikipedia,
)

LookupKind = Literal["webfinger", "bluesky", "wikipedia", "corporate"]


class CivicResolutionEnvelope(BaseModel):
    """Unified envelope returned by ``CivicResolver.resolve`` / ``aresolve``."""

    kind: LookupKind
    query: str
    cached: bool = False
    resolved_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    result: WebFingerResult | BlueskyProfile | WikipediaSearchResult | CompanyLookupResult


class _CacheEntry:
    __slots__ = ("expires_at", "payload")

    def __init__(self, payload: dict[str, Any], expires_at: float) -> None:
        self.payload = payload
        self.expires_at = expires_at


class CivicResolver:
    """Cache-first sync + async resolver across WebFinger, Bluesky, Wikipedia, and UK/IE corporate registries."""

    def __init__(
        self,
        *,
        client: httpx.Client | None = None,
        async_client: httpx.AsyncClient | None = None,
        cache_ttl_seconds: float = 3600.0,
        cache_dir: Path | None = None,
        timeout: float = 10.0,
        bsky_base_url: str = DEFAULT_BSKY_API,
        uk_api_key: str | None = None,
        ie_api_key: str | None = None,
    ) -> None:
        self._client = client
        self._async_client = async_client
        self._owns_client = False
        self._owns_async_client = False
        self.cache_ttl_seconds = cache_ttl_seconds
        self.cache_dir = cache_dir
        self.timeout = timeout
        self.bsky_base_url = bsky_base_url
        self.uk_api_key = uk_api_key
        self.ie_api_key = ie_api_key
        self._memory_cache: dict[str, _CacheEntry] = {}
        self._hits = 0
        self._misses = 0

    def _get_sync_client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=self.timeout, follow_redirects=True)
            self._owns_client = True
        return self._client

    def _get_async_client(self) -> httpx.AsyncClient:
        if self._async_client is None:
            self._async_client = httpx.AsyncClient(timeout=self.timeout, follow_redirects=True)
            self._owns_async_client = True
        return self._async_client

    def close(self) -> None:
        if self._owns_client and self._client is not None:
            self._client.close()
            self._client = None
            self._owns_client = False

    async def aclose(self) -> None:
        if self._owns_async_client and self._async_client is not None:
            await self._async_client.aclose()
            self._async_client = None
            self._owns_async_client = False

    def __enter__(self) -> CivicResolver:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    async def __aenter__(self) -> CivicResolver:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.aclose()

    def _cache_key(self, namespace: str, *parts: object) -> str:
        raw = json.dumps([namespace, *parts], sort_keys=True, default=str)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _cache_read(self, key: str) -> dict[str, Any] | None:
        now = time.monotonic()
        entry = self._memory_cache.get(key)
        if entry is not None:
            if entry.expires_at > now:
                self._hits += 1
                return entry.payload
            self._memory_cache.pop(key, None)

        if self.cache_dir is not None:
            path = self.cache_dir / f"{key}.json"
            if path.is_file():
                try:
                    raw = json.loads(path.read_text(encoding="utf-8"))
                    if float(raw.get("expires_epoch", 0.0)) > time.time():
                        payload = raw["payload"]
                        self._memory_cache[key] = _CacheEntry(
                            payload, now + self.cache_ttl_seconds
                        )
                        self._hits += 1
                        return payload
                except (OSError, ValueError, KeyError):
                    pass

        self._misses += 1
        return None

    def _cache_write(self, key: str, model: BaseModel) -> None:
        if self.cache_ttl_seconds <= 0:
            return
        payload = model.model_dump(mode="json")
        self._memory_cache[key] = _CacheEntry(payload, time.monotonic() + self.cache_ttl_seconds)

        if self.cache_dir is not None:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            path = self.cache_dir / f"{key}.json"
            envelope = {
                "expires_epoch": time.time() + self.cache_ttl_seconds,
                "payload": payload,
            }
            path.write_text(json.dumps(envelope, sort_keys=True), encoding="utf-8")

    def clear_cache(self) -> None:
        """Clear in-memory cache (and reset hit/miss counters)."""
        self._memory_cache.clear()
        self._hits = 0
        self._misses = 0

    def cache_stats(self) -> dict[str, int]:
        """Return cache hit/miss/entry counts."""
        return {
            "entries": len(self._memory_cache),
            "hits": self._hits,
            "misses": self._misses,
        }

    # ── 1. Mastodon WebFinger ────────────────────────────────────────────────

    def resolve_webfinger(self, handle: str, *, use_cache: bool = True) -> WebFingerResult:
        username, domain = parse_fediverse_handle(handle)
        key = self._cache_key("webfinger", username, domain)
        if use_cache:
            cached = self._cache_read(key)
            if cached is not None:
                return WebFingerResult.model_validate({**cached, "cached": True})

        result = resolve_webfinger(
            handle,
            client=self._get_sync_client(),
            timeout=self.timeout,
        )
        self._cache_write(key, result)
        return result

    async def aresolve_webfinger(self, handle: str, *, use_cache: bool = True) -> WebFingerResult:
        username, domain = parse_fediverse_handle(handle)
        key = self._cache_key("webfinger", username, domain)
        if use_cache:
            cached = self._cache_read(key)
            if cached is not None:
                return WebFingerResult.model_validate({**cached, "cached": True})

        result = await aresolve_webfinger(
            handle,
            client=self._get_async_client(),
            timeout=self.timeout,
        )
        self._cache_write(key, result)
        return result

    # ── 2. Bluesky ATProto XRPC ──────────────────────────────────────────────

    def resolve_bluesky_handle(
        self,
        handle: str,
        *,
        fetch_profile: bool = True,
        use_cache: bool = True,
    ) -> BlueskyProfile:
        normalized = normalize_bluesky_handle(handle)
        key = self._cache_key("bluesky", normalized, fetch_profile)
        if use_cache:
            cached = self._cache_read(key)
            if cached is not None:
                return BlueskyProfile.model_validate({**cached, "cached": True})

        result = resolve_bluesky_handle(
            normalized,
            fetch_profile=fetch_profile,
            base_url=self.bsky_base_url,
            client=self._get_sync_client(),
            timeout=self.timeout,
        )
        self._cache_write(key, result)
        return result

    async def aresolve_bluesky_handle(
        self,
        handle: str,
        *,
        fetch_profile: bool = True,
        use_cache: bool = True,
    ) -> BlueskyProfile:
        normalized = normalize_bluesky_handle(handle)
        key = self._cache_key("bluesky", normalized, fetch_profile)
        if use_cache:
            cached = self._cache_read(key)
            if cached is not None:
                return BlueskyProfile.model_validate({**cached, "cached": True})

        result = await aresolve_bluesky_handle(
            normalized,
            fetch_profile=fetch_profile,
            base_url=self.bsky_base_url,
            client=self._get_async_client(),
            timeout=self.timeout,
        )
        self._cache_write(key, result)
        return result

    # ── 3. Wikipedia (en / ga / cy / gd) ─────────────────────────────────────

    def search_wikipedia(
        self,
        query: str,
        lang: WikipediaLang = "en",
        *,
        limit: int = 5,
        fetch_summary: bool = True,
        use_cache: bool = True,
    ) -> WikipediaSearchResult:
        key = self._cache_key("wikipedia", query.strip().lower(), lang, limit, fetch_summary)
        if use_cache:
            cached = self._cache_read(key)
            if cached is not None:
                return WikipediaSearchResult.model_validate({**cached, "cached": True})

        result = search_wikipedia(
            query,
            lang=lang,
            limit=limit,
            fetch_summary=fetch_summary,
            client=self._get_sync_client(),
            timeout=self.timeout,
        )
        self._cache_write(key, result)
        return result

    async def asearch_wikipedia(
        self,
        query: str,
        lang: WikipediaLang = "en",
        *,
        limit: int = 5,
        fetch_summary: bool = True,
        use_cache: bool = True,
    ) -> WikipediaSearchResult:
        key = self._cache_key("wikipedia", query.strip().lower(), lang, limit, fetch_summary)
        if use_cache:
            cached = self._cache_read(key)
            if cached is not None:
                return WikipediaSearchResult.model_validate({**cached, "cached": True})

        result = await asearch_wikipedia(
            query,
            lang=lang,
            limit=limit,
            fetch_summary=fetch_summary,
            client=self._get_async_client(),
            timeout=self.timeout,
        )
        self._cache_write(key, result)
        return result

    # ── 4. UK Companies House + Irish CRO ────────────────────────────────────

    def lookup_company(
        self,
        name: str,
        jurisdiction: CorporateJurisdiction = "ie",
        *,
        limit: int = 5,
        use_cache: bool = True,
    ) -> CompanyLookupResult:
        key = self._cache_key("corporate", name.strip().lower(), jurisdiction, limit)
        if use_cache:
            cached = self._cache_read(key)
            if cached is not None:
                return CompanyLookupResult.model_validate({**cached, "cached": True})

        api_key = self.uk_api_key if jurisdiction == "uk" else self.ie_api_key
        result = lookup_company(
            name,
            jurisdiction=jurisdiction,
            limit=limit,
            api_key=api_key,
            client=self._get_sync_client(),
            timeout=self.timeout,
        )
        self._cache_write(key, result)
        return result

    async def alookup_company(
        self,
        name: str,
        jurisdiction: CorporateJurisdiction = "ie",
        *,
        limit: int = 5,
        use_cache: bool = True,
    ) -> CompanyLookupResult:
        key = self._cache_key("corporate", name.strip().lower(), jurisdiction, limit)
        if use_cache:
            cached = self._cache_read(key)
            if cached is not None:
                return CompanyLookupResult.model_validate({**cached, "cached": True})

        api_key = self.uk_api_key if jurisdiction == "uk" else self.ie_api_key
        result = await alookup_company(
            name,
            jurisdiction=jurisdiction,
            limit=limit,
            api_key=api_key,
            client=self._get_async_client(),
            timeout=self.timeout,
        )
        self._cache_write(key, result)
        return result

    # ── Unified dispatch ─────────────────────────────────────────────────────

    def resolve(
        self,
        kind: LookupKind,
        query: str,
        *,
        lang: WikipediaLang = "en",
        jurisdiction: CorporateJurisdiction = "ie",
        limit: int = 5,
        use_cache: bool = True,
    ) -> CivicResolutionEnvelope:
        """Unified sync dispatch across all 4 lookup kinds."""
        result: WebFingerResult | BlueskyProfile | WikipediaSearchResult | CompanyLookupResult
        if kind == "webfinger":
            result = self.resolve_webfinger(query, use_cache=use_cache)
        elif kind == "bluesky":
            result = self.resolve_bluesky_handle(query, use_cache=use_cache)
        elif kind == "wikipedia":
            result = self.search_wikipedia(query, lang=lang, limit=limit, use_cache=use_cache)
        elif kind == "corporate":
            result = self.lookup_company(
                query, jurisdiction=jurisdiction, limit=limit, use_cache=use_cache
            )
        else:
            msg = f"Unknown lookup kind: {kind!r}"
            raise ValueError(msg)

        return CivicResolutionEnvelope(
            kind=kind,
            query=query,
            cached=result.cached,
            result=result,
        )

    async def aresolve(
        self,
        kind: LookupKind,
        query: str,
        *,
        lang: WikipediaLang = "en",
        jurisdiction: CorporateJurisdiction = "ie",
        limit: int = 5,
        use_cache: bool = True,
    ) -> CivicResolutionEnvelope:
        """Unified async dispatch across all 4 lookup kinds."""
        result: WebFingerResult | BlueskyProfile | WikipediaSearchResult | CompanyLookupResult
        if kind == "webfinger":
            result = await self.aresolve_webfinger(query, use_cache=use_cache)
        elif kind == "bluesky":
            result = await self.aresolve_bluesky_handle(query, use_cache=use_cache)
        elif kind == "wikipedia":
            result = await self.asearch_wikipedia(
                query, lang=lang, limit=limit, use_cache=use_cache
            )
        elif kind == "corporate":
            result = await self.alookup_company(
                query, jurisdiction=jurisdiction, limit=limit, use_cache=use_cache
            )
        else:
            msg = f"Unknown lookup kind: {kind!r}"
            raise ValueError(msg)

        return CivicResolutionEnvelope(
            kind=kind,
            query=query,
            cached=result.cached,
            result=result,
        )
