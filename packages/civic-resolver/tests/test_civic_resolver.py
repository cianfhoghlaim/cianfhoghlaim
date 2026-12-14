"""Offline unit tests for cianfhoghlaim-civic-resolver (sync, async, and cache-first)."""

from __future__ import annotations

import asyncio
from pathlib import Path

import httpx
import pytest

from cianfhoghlaim.civic_resolver import (
    WIKIPEDIA_LANGS,
    CivicResolver,
    lookup_company,
    parse_fediverse_handle,
    resolve_bluesky_handle,
    resolve_webfinger,
    search_wikipedia,
)


def _make_mock_handler(call_log: list[str]) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        call_log.append(f"{request.method} {request.url}")
        host = request.url.host
        path = request.url.path

        # 1. Mastodon WebFinger
        if path == "/.well-known/webfinger":
            resource = request.url.params.get("resource", "")
            return httpx.Response(
                200,
                json={
                    "subject": resource,
                    "aliases": [
                        f"https://{host}/@rte",
                        f"https://{host}/users/rte",
                    ],
                    "links": [
                        {
                            "rel": "http://webfinger.net/rel/profile-page",
                            "type": "text/html",
                            "href": f"https://{host}/@rte",
                        },
                        {
                            "rel": "self",
                            "type": "application/activity+json",
                            "href": f"https://{host}/users/rte",
                        },
                        {
                            "rel": "http://webfinger.net/rel/avatar",
                            "type": "image/png",
                            "href": f"https://{host}/avatars/rte.png",
                        },
                    ],
                },
            )

        # 2. Bluesky ATProto XRPC
        if path == "/xrpc/com.atproto.identity.resolveHandle":
            return httpx.Response(200, json={"did": "did:plc:oireachtas12345"})

        if path == "/xrpc/app.bsky.actor.getProfile":
            return httpx.Response(
                200,
                json={
                    "did": "did:plc:oireachtas12345",
                    "handle": "oireachtas.ie",
                    "displayName": "Houses of the Oireachtas",
                    "description": "Official parliament of Ireland account.",
                    "avatar": "https://cdn.bsky.app/avatar/oireachtas.jpg",
                    "followersCount": 14200,
                    "followsCount": 85,
                    "postsCount": 910,
                },
            )

        # 3. Wikipedia Action + REST summary
        if host.endswith(".wikipedia.org") and path == "/w/api.php":
            lang = host.split(".")[0]
            titles = {
                "en": "Oireachtas",
                "ga": "An tOireachtas",
                "cy": "Senedd Cymru",
                "gd": "Pàrlamaid na h-Alba",
            }
            title = titles.get(lang, "Oireachtas")
            return httpx.Response(
                200,
                json={
                    "query": {
                        "searchinfo": {"totalhits": 42},
                        "search": [
                            {
                                "title": title,
                                "pageid": 1001,
                                "snippet": f"<span class='searchmatch'>{title}</span> national legislature",
                            }
                        ],
                    }
                },
            )

        if host.endswith(".wikipedia.org") and path.startswith("/api/rest_v1/page/summary/"):
            lang = host.split(".")[0]
            return httpx.Response(
                200,
                json={
                    "extract": f"Summary extract ({lang}) for civic legislature.",
                    "wikibase_item": "Q129821",
                    "content_urls": {
                        "desktop": {"page": f"https://{lang}.wikipedia.org/wiki/Oireachtas"}
                    },
                },
            )

        # 4a. UK Companies House
        if host == "api.company-information.service.gov.uk" and path == "/search/companies":
            return httpx.Response(
                200,
                json={
                    "total_results": 1,
                    "items": [
                        {
                            "company_number": "00002065",
                            "title": "BRITISH BROADCASTING CORPORATION",
                            "company_status": "active",
                            "company_type": "royal-charter",
                            "date_of_creation": "1927-01-01",
                            "address_snippet": "Broadcasting House, Portland Place, London",
                        }
                    ],
                },
            )

        # 4b. Irish CRO
        if host == "services.cro.ie" and path == "/cws/companies":
            return httpx.Response(
                200,
                json=[
                    {
                        "company_num": "543210",
                        "company_name": "CIANFHOGHLAIM TEORANTA",
                        "company_status_desc": "Normal",
                        "comp_type_desc": "LTD - Private Company Limited by Shares",
                        "company_reg_date": "2024-03-17",
                        "company_addr_1": "Galway",
                        "company_addr_2": "Ireland",
                    }
                ],
            )

        return httpx.Response(404, json={"error": f"Unhandled mock URL: {request.url}"})

    return httpx.MockTransport(handler)


def test_parse_fediverse_handle_variants() -> None:
    assert parse_fediverse_handle("@rte@mastodon.ie") == ("rte", "mastodon.ie")
    assert parse_fediverse_handle("rte@mastodon.ie") == ("rte", "mastodon.ie")
    assert parse_fediverse_handle("acct:rte@MASTODON.IE") == ("rte", "mastodon.ie")
    with pytest.raises(ValueError, match="Invalid Fediverse handle"):
        parse_fediverse_handle("not-a-handle")


def test_standalone_sync_lookups() -> None:
    calls: list[str] = []
    client = httpx.Client(transport=_make_mock_handler(calls))

    wf = resolve_webfinger("@rte@mastodon.ie", client=client)
    assert wf.handle == "@rte@mastodon.ie"
    assert wf.profile_url == "https://mastodon.ie/@rte"
    assert wf.activitypub_url == "https://mastodon.ie/users/rte"
    assert wf.avatar_url == "https://mastodon.ie/avatars/rte.png"

    bsky = resolve_bluesky_handle("@oireachtas.ie", client=client)
    assert bsky.did == "did:plc:oireachtas12345"
    assert bsky.display_name == "Houses of the Oireachtas"
    assert bsky.followers_count == 14200

    for lang in WIKIPEDIA_LANGS:
        wiki = search_wikipedia("parliament", lang=lang, client=client)  # type: ignore[arg-type]
        assert wiki.lang == lang
        assert wiki.total_hits == 42
        assert len(wiki.articles) == 1
        assert "<span" not in wiki.articles[0].snippet
        assert wiki.articles[0].wikidata_id == "Q129821"

    uk = lookup_company("BBC", jurisdiction="uk", client=client)
    assert uk.jurisdiction == "uk"
    assert uk.companies[0].company_number == "00002065"
    assert "company-information.service.gov.uk" in uk.companies[0].source_url

    ie = lookup_company("Cianfhoghlaim", jurisdiction="ie", client=client)
    assert ie.jurisdiction == "ie"
    assert ie.companies[0].company_number == "543210"
    assert ie.companies[0].address == "Galway, Ireland"


def test_civic_resolver_cache_first_and_disk_cache(tmp_path: Path) -> None:
    calls: list[str] = []
    client = httpx.Client(transport=_make_mock_handler(calls))

    resolver = CivicResolver(client=client, cache_dir=tmp_path)

    first = resolver.resolve("webfinger", "@rte@mastodon.ie")
    assert first.cached is False
    assert len(calls) == 1

    # Second call hits memory cache (no additional HTTP call)
    second = resolver.resolve("webfinger", "rte@mastodon.ie")
    assert second.cached is True
    assert len(calls) == 1
    assert resolver.cache_stats()["hits"] == 1

    # New resolver instance pointing at same disk cache hits disk without HTTP
    resolver2 = CivicResolver(client=client, cache_dir=tmp_path)
    third = resolver2.resolve("webfinger", "acct:rte@mastodon.ie")
    assert third.cached is True
    assert len(calls) == 1


def test_civic_resolver_async_all_four_kinds() -> None:
    calls: list[str] = []

    async def _run() -> None:
        async_client = httpx.AsyncClient(transport=_make_mock_handler(calls))
        async with CivicResolver(async_client=async_client) as resolver:
            wf = await resolver.aresolve("webfinger", "@rte@mastodon.ie")
            bsky = await resolver.aresolve("bluesky", "oireachtas.ie")
            wiki = await resolver.aresolve("wikipedia", "Oireachtas", lang="ga")
            corp_uk = await resolver.aresolve("corporate", "BBC", jurisdiction="uk")
            corp_ie = await resolver.aresolve("corporate", "Cianfhoghlaim", jurisdiction="ie")

            assert wf.cached is False
            assert bsky.cached is False
            assert wiki.cached is False
            assert corp_uk.cached is False
            assert corp_ie.cached is False

            # Cached repeat for async bluesky
            before = len(calls)
            bsky_cached = await resolver.aresolve("bluesky", "@oireachtas.ie")
            assert bsky_cached.cached is True
            assert len(calls) == before
        await async_client.aclose()

    asyncio.run(_run())


def test_validation_errors() -> None:
    with pytest.raises(ValueError, match="Unsupported Wikipedia language"):
        search_wikipedia("Dublin", lang="xx")  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="Unsupported corporate jurisdiction"):
        lookup_company("Acme", jurisdiction="us")  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="Invalid Bluesky handle"):
        resolve_bluesky_handle("no-dot-here")
