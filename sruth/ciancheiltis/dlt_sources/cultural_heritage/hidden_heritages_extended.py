"""ciancheiltis.dlt_sources.cultural_heritage.hidden_heritages_extended — Hidden Heritages extended corpus.

Extends `hidden_heritages.py` (`https://hiddenheritages.ai/{lang}/s`) with oral histories,
place-name chants, folk songs, and famine narratives, supporting `USE_LOCAL_SCRAPES=true`
offline seed fixtures.

Landing schema: `ciancheiltis.language.hidden_heritages_extended`
- oral_histories: (history_id, county, decade, summary, audio_url, transcript_url, search_url)
- place_name_chants: (chant_id, location, lat, lon, transcript_ga, transcript_en, search_url)
- folk_songs: (song_id, title_ga, region, audio_url, lyrics_ga, lyrics_en, search_url)
- famine_narratives: (narrative_id, county, year, family_name, transcript, language, search_url)
"""
from __future__ import annotations

import os
from collections.abc import Iterator
from typing import Any

import dlt
import structlog
from dlt.sources import DltResource

from ._helpers import get_http_client

logger = structlog.get_logger(__name__)

HIDDEN_HERITAGES_SEARCH_URL = "https://hiddenheritages.ai/{lang}/s"

_SEED_ORAL_HISTORIES: tuple[dict[str, Any], ...] = (
    {
        "history_id": "hh_oral_0001",
        "county": "Dún na nGall",
        "decade": "1930s",
        "summary": "Cuimhní cinn ar iascaireacht scadán amach ó chósta Ghaoth Dobhair.",
        "audio_url": "https://hiddenheritages.ai/ga/s?category=oral_histories&id=hh_oral_0001",
        "transcript_url": "https://hiddenheritages.ai/ga/s?category=oral_histories&id=hh_oral_0001",
    },
)

_SEED_PLACE_NAME_CHANTS: tuple[dict[str, Any], ...] = (
    {
        "chant_id": "hh_chant_0001",
        "location": "Baile an Fheirtéaraigh, Co. Chiarraí",
        "lat": 52.1647,
        "lon": -10.4052,
        "transcript_ga": "Ó Dhún Chaoin go Ceann Sibéal, is aoibhinn radharc namara.",
        "transcript_en": "From Dunquin to Sybil Head, fair is the view of the sea.",
    },
)

_SEED_FOLK_SONGS: tuple[dict[str, Any], ...] = (
    {
        "song_id": "hh_song_0001",
        "title_ga": "Róisín Dubh",
        "region": "Connachta / Ulaidh",
        "audio_url": "https://hiddenheritages.ai/ga/s?category=folk_songs&id=hh_song_0001",
        "lyrics_ga": "A Róisín ná bíodh brón ort fána bhfuair tú féin.",
        "lyrics_en": "O Little Dark Rose, do not sorrow for all that befell you.",
    },
)

_SEED_FAMINE_NARRATIVES: tuple[dict[str, Any], ...] = (
    {
        "narrative_id": "hh_famine_0001",
        "county": "Maigh Eo",
        "year": 1847,
        "family_name": "Ó Máille",
        "transcript": "Tháinig an dubh ar na prátaí i bhfómhar na bliana sin i gCuan Mó.",
        "language": "gle",
    },
)


def _is_offline_mode() -> bool:
    return os.environ.get("USE_LOCAL_SCRAPES", "").strip().lower() in {"1", "true", "yes"}


def _fetch_category(search_url: str, category: str, limit: int) -> list[dict[str, Any]]:
    """Query `https://hiddenheritages.ai/{lang}/s` for a specific category when online."""
    if _is_offline_mode():
        return []
    client = get_http_client()
    try:
        resp = client.get(
            search_url,
            params={"category": category, "limit": limit, "format": "json"},
        )
        resp.raise_for_status()
        if "json" in resp.headers.get("content-type", "").lower():
            payload = resp.json()
            rows = payload.get(category) or payload.get("results") or []
            if isinstance(rows, list):
                return rows
    except Exception as exc:
        logger.warning(
            "hidden_heritages_extended.fetch_failed_using_seed",
            url=search_url,
            category=category,
            error=str(exc),
        )
    return []


@dlt.source(name="hidden_heritages_extended")
def hidden_heritages_extended_source(
    language: str = "ga",
) -> tuple[DltResource, DltResource, DltResource, DltResource]:
    """Hidden Heritages extended corpus loader (`https://hiddenheritages.ai/{lang}/s`)."""
    norm_lang = "gd" if language.strip().lower() in {"gd", "gla"} else ("en" if language.strip().lower() in {"en", "eng"} else "ga")
    search_url = HIDDEN_HERITAGES_SEARCH_URL.format(lang=norm_lang)

    @dlt.resource(
        name="oral_histories",
        write_disposition="merge",
        primary_key=["history_id"],
    )
    def oral_histories() -> Iterator[dict[str, Any]]:
        rows = _fetch_category(search_url, "oral_histories", 500) or list(_SEED_ORAL_HISTORIES)
        for h in rows:
            yield {
                "history_id": h.get("history_id") or h.get("id", ""),
                "county": h.get("county", ""),
                "decade": h.get("decade", ""),
                "summary": h.get("summary", ""),
                "audio_url": h.get("audio_url", ""),
                "transcript_url": h.get("transcript_url", ""),
                "search_url": search_url,
            }

    @dlt.resource(
        name="place_name_chants",
        write_disposition="merge",
        primary_key=["chant_id"],
    )
    def place_name_chants() -> Iterator[dict[str, Any]]:
        rows = _fetch_category(search_url, "place_name_chants", 1000) or list(_SEED_PLACE_NAME_CHANTS)
        for c in rows:
            yield {
                "chant_id": c.get("chant_id") or c.get("id", ""),
                "location": c.get("location", ""),
                "lat": float(c.get("lat", 0.0)),
                "lon": float(c.get("lon", 0.0)),
                "transcript_ga": c.get("transcript_ga", ""),
                "transcript_en": c.get("transcript_en", ""),
                "search_url": search_url,
            }

    @dlt.resource(
        name="folk_songs",
        write_disposition="merge",
        primary_key=["song_id"],
    )
    def folk_songs() -> Iterator[dict[str, Any]]:
        rows = _fetch_category(search_url, "folk_songs", 500) or list(_SEED_FOLK_SONGS)
        for s in rows:
            yield {
                "song_id": s.get("song_id") or s.get("id", ""),
                "title_ga": s.get("title_ga", ""),
                "region": s.get("region", ""),
                "audio_url": s.get("audio_url", ""),
                "lyrics_ga": s.get("lyrics_ga", ""),
                "lyrics_en": s.get("lyrics_en", ""),
                "search_url": search_url,
            }

    @dlt.resource(
        name="famine_narratives",
        write_disposition="merge",
        primary_key=["narrative_id"],
    )
    def famine_narratives() -> Iterator[dict[str, Any]]:
        rows = _fetch_category(search_url, "famine_narratives", 200) or list(_SEED_FAMINE_NARRATIVES)
        for n in rows:
            yield {
                "narrative_id": n.get("narrative_id") or n.get("id", ""),
                "county": n.get("county", ""),
                "year": int(n.get("year", 0)),
                "family_name": n.get("family_name", ""),
                "transcript": n.get("transcript", ""),
                "language": n.get("language", "gle"),
                "search_url": search_url,
            }

    return oral_histories(), place_name_chants(), folk_songs(), famine_narratives()


__all__ = ["HIDDEN_HERITAGES_SEARCH_URL", "hidden_heritages_extended_source"]
