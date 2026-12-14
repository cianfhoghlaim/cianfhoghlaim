"""Wikipedia Action + REST summary search for British Isles languages (en/ga/cy/gd)."""

from __future__ import annotations

import re
from typing import Any, Literal
from urllib.parse import quote

import httpx
from pydantic import BaseModel, Field

WIKIPEDIA_LANGS: tuple[str, ...] = ("en", "ga", "cy", "gd")
WikipediaLang = Literal["en", "ga", "cy", "gd"]

DEFAULT_USER_AGENT = "cianfhoghlaim-civic-resolver/0.4.0 (+https://cianfhoghlaim.ie)"
WIKI_HEADERS = {
    "Accept": "application/json",
    "User-Agent": DEFAULT_USER_AGENT,
}
_HTML_TAG_RE = re.compile(r"<[^>]+>")


class WikipediaArticle(BaseModel):
    """A single Wikipedia search hit (optionally enriched with REST summary)."""

    title: str
    page_id: int
    lang: WikipediaLang
    snippet: str = ""
    extract: str | None = None
    url: str
    wikidata_id: str | None = None


class WikipediaSearchResult(BaseModel):
    """Collection of Wikipedia search hits for a query + language."""

    query: str
    lang: WikipediaLang
    total_hits: int = 0
    articles: list[WikipediaArticle] = Field(default_factory=list)
    cached: bool = False


def _validate_lang(lang: str) -> WikipediaLang:
    normalized = lang.strip().lower()
    if normalized not in WIKIPEDIA_LANGS:
        msg = f"Unsupported Wikipedia language: {lang!r} (expected one of {WIKIPEDIA_LANGS})"
        raise ValueError(msg)
    return normalized  # type: ignore[return-value]


def _clean_snippet(raw: str) -> str:
    return _HTML_TAG_RE.sub("", raw).strip()


def _parse_search_response(
    query: str,
    lang: WikipediaLang,
    payload: dict[str, Any],
    top_summary: dict[str, Any] | None = None,
) -> WikipediaSearchResult:
    query_block = payload.get("query") or {}
    search_info = query_block.get("searchinfo") or {}
    hits = query_block.get("search") or []

    articles: list[WikipediaArticle] = []
    for idx, hit in enumerate(hits):
        if not isinstance(hit, dict):
            continue
        title = str(hit.get("title") or "")
        page_id = int(hit.get("pageid") or 0)
        slug = quote(title.replace(" ", "_"), safe="")
        url = f"https://{lang}.wikipedia.org/wiki/{slug}"
        extract: str | None = None
        wikidata_id: str | None = None

        if idx == 0 and top_summary:
            extract = top_summary.get("extract")
            wikidata_id = top_summary.get("wikibase_item")
            content_urls = top_summary.get("content_urls") or {}
            desktop = content_urls.get("desktop") or {}
            if desktop.get("page"):
                url = str(desktop["page"])

        articles.append(
            WikipediaArticle(
                title=title,
                page_id=page_id,
                lang=lang,
                snippet=_clean_snippet(str(hit.get("snippet") or "")),
                extract=extract,
                url=url,
                wikidata_id=wikidata_id,
            )
        )

    return WikipediaSearchResult(
        query=query,
        lang=lang,
        total_hits=int(search_info.get("totalhits") or len(articles)),
        articles=articles,
    )


def search_wikipedia(
    query: str,
    lang: WikipediaLang = "en",
    *,
    limit: int = 5,
    fetch_summary: bool = True,
    client: httpx.Client | None = None,
    timeout: float = 10.0,
) -> WikipediaSearchResult:
    """Search Wikipedia in ``en``, ``ga``, ``cy``, or ``gd`` (sync)."""
    cleaned_query = query.strip()
    if not cleaned_query:
        msg = "Wikipedia search query must not be empty"
        raise ValueError(msg)
    valid_lang = _validate_lang(lang)
    clamped_limit = max(1, min(limit, 20))

    api_url = f"https://{valid_lang}.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "list": "search",
        "srsearch": cleaned_query,
        "srlimit": str(clamped_limit),
        "format": "json",
        "utf8": "1",
    }

    owns_client = client is None
    http = client or httpx.Client(timeout=timeout, follow_redirects=True)
    try:
        resp = http.get(api_url, params=params, headers=WIKI_HEADERS)
        resp.raise_for_status()
        payload = resp.json()

        top_summary: dict[str, Any] | None = None
        hits = (payload.get("query") or {}).get("search") or []
        if fetch_summary and hits and isinstance(hits[0], dict) and hits[0].get("title"):
            slug = quote(str(hits[0]["title"]).replace(" ", "_"), safe="")
            summary_url = f"https://{valid_lang}.wikipedia.org/api/rest_v1/page/summary/{slug}"
            summary_resp = http.get(summary_url, headers=WIKI_HEADERS)
            if summary_resp.is_success:
                top_summary = summary_resp.json()
    finally:
        if owns_client:
            http.close()

    return _parse_search_response(cleaned_query, valid_lang, payload, top_summary)


async def asearch_wikipedia(
    query: str,
    lang: WikipediaLang = "en",
    *,
    limit: int = 5,
    fetch_summary: bool = True,
    client: httpx.AsyncClient | None = None,
    timeout: float = 10.0,
) -> WikipediaSearchResult:
    """Search Wikipedia in ``en``, ``ga``, ``cy``, or ``gd`` (async)."""
    cleaned_query = query.strip()
    if not cleaned_query:
        msg = "Wikipedia search query must not be empty"
        raise ValueError(msg)
    valid_lang = _validate_lang(lang)
    clamped_limit = max(1, min(limit, 20))

    api_url = f"https://{valid_lang}.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "list": "search",
        "srsearch": cleaned_query,
        "srlimit": str(clamped_limit),
        "format": "json",
        "utf8": "1",
    }

    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=timeout, follow_redirects=True)
    try:
        resp = await http.get(api_url, params=params, headers=WIKI_HEADERS)
        resp.raise_for_status()
        payload = resp.json()

        top_summary: dict[str, Any] | None = None
        hits = (payload.get("query") or {}).get("search") or []
        if fetch_summary and hits and isinstance(hits[0], dict) and hits[0].get("title"):
            slug = quote(str(hits[0]["title"]).replace(" ", "_"), safe="")
            summary_url = f"https://{valid_lang}.wikipedia.org/api/rest_v1/page/summary/{slug}"
            summary_resp = await http.get(summary_url, headers=WIKI_HEADERS)
            if summary_resp.is_success:
                top_summary = summary_resp.json()
    finally:
        if owns_client:
            await http.aclose()

    return _parse_search_response(cleaned_query, valid_lang, payload, top_summary)
