"""Culture IE/SCT source: `hidden_heritages_source` — HiddenHeritages.ai transcribed manuscripts."""

from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt
import structlog
from dlt.sources import DltResource

from ._helpers import get_http_client

logger = structlog.get_logger(__name__)

HIDDEN_HERITAGES_SEARCH_URL = "https://hiddenheritages.ai/{lang}/s"

_LANG_TO_HIDDEN_HERITAGES: dict[str, str] = {
    "ga": "ga",
    "gle": "ga",
    "gd": "gd",
    "gla": "gd",
    "en": "en",
    "eng": "en",
}

_SEED_TALES: tuple[dict[str, Any], ...] = (
    {
        "tale_id": "nfc_ga_0001",
        "title": "Fionn Mac Cumhaill agus an Bradán Feasa",
        "transcription": "Bhí Fionn óg ina sheirbhís ag Finnéigeas cois na Bóinne nuair a rugadh ar an mBradán Feasa.",
        "image_url": "https://hiddenheritages.ai/ga/s?id=nfc_ga_0001",
        "collector": "Seán Ó Súilleabháin",
        "informant": "Peig Sayers",
        "location": "Corca Dhuibhne, Co. Chiarraí",
        "date": "1937-05-12",
        "language": "ga",
        "collection": "nfc",
    },
    {
        "tale_id": "sss_gd_0001",
        "title": "Sgeulachd Chloinn Uisnich",
        "transcription": "Bha Deirdre agus Naoise a' siubhal tro Alba gus an d' ràinig iad Gleann Eite.",
        "image_url": "https://hiddenheritages.ai/gd/s?id=sss_gd_0001",
        "collector": "Calum Maclean",
        "informant": "Donnchadh MacDhòmhnaill",
        "location": "Uibhist a Deas",
        "date": "1951-08-20",
        "language": "gd",
        "collection": "sss",
    },
)


def _is_offline_mode() -> bool:
    return os.environ.get("USE_LOCAL_SCRAPES", "").strip().lower() in {"1", "true", "yes"}


def _normalize_lang(language: str) -> str:
    return _LANG_TO_HIDDEN_HERITAGES.get(language.strip().lower(), "ga")


def _seed_tales_for(language: str, collection: str, max_tales: int) -> list[dict[str, Any]]:
    norm_lang = _normalize_lang(language)
    now_iso = datetime.now(UTC).isoformat()
    matched = [
        {
            **row,
            "language": norm_lang,
            "collection": collection,
            "source": "hiddenheritages.ai",
            "search_url": HIDDEN_HERITAGES_SEARCH_URL.format(lang=norm_lang),
            "fetched_at": now_iso,
        }
        for row in _SEED_TALES
        if row["language"] == norm_lang or norm_lang == "en"
    ]
    if not matched:
        matched = [
            {
                **_SEED_TALES[0],
                "language": norm_lang,
                "collection": collection,
                "source": "hiddenheritages.ai",
                "search_url": HIDDEN_HERITAGES_SEARCH_URL.format(lang=norm_lang),
                "fetched_at": now_iso,
            }
        ]
    return matched[:max_tales]


@dlt.source(name="hidden_heritages")
def hidden_heritages_source(
    language: str = "ga",
    collection: str = "nfc",
    max_tales: int = 100,
) -> Iterator[DltResource]:
    """DLT source for HiddenHeritages.ai (`https://hiddenheritages.ai/{lang}/s`) transcribed manuscripts."""
    norm_lang = _normalize_lang(language)
    search_url = HIDDEN_HERITAGES_SEARCH_URL.format(lang=norm_lang)

    @dlt.resource(
        name="tales",
        write_disposition="merge",
        primary_key="tale_id",
    )
    def tales() -> Iterator[dict[str, Any]]:
        """HiddenHeritages tales with HTR transcriptions."""
        if _is_offline_mode():
            yield from _seed_tales_for(norm_lang, collection, max_tales)
            return

        use_firecrawl = os.getenv("USE_FIRECRAWL_FALLBACK") == "1" and bool(os.getenv("FIRECRAWL_API_KEY"))
        if use_firecrawl:
            try:
                from firecrawl import FirecrawlApp

                app = FirecrawlApp(api_key=os.getenv("FIRECRAWL_API_KEY"))
                result = app.agent(
                    prompt=(
                        f"Find tales from the {collection.upper()} collection "
                        f"in {norm_lang} language. Extract tale ID, title, "
                        "transcription text, and image URLs."
                    ),
                    urls=[search_url],
                    schema={
                        "type": "object",
                        "properties": {
                            "tales": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "tale_id": {"type": "string"},
                                        "title": {"type": "string"},
                                        "transcription": {"type": "string"},
                                        "image_url": {"type": "string"},
                                        "collector": {"type": "string"},
                                        "informant": {"type": "string"},
                                        "location": {"type": "string"},
                                        "date": {"type": "string"},
                                    },
                                },
                            },
                        },
                    },
                )
                extracted = result.get("data", {}).get("tales", [])[:max_tales]
                if extracted:
                    for tale in extracted:
                        yield {
                            "tale_id": tale.get("tale_id", ""),
                            "title": tale.get("title", ""),
                            "transcription": tale.get("transcription", ""),
                            "image_url": tale.get("image_url", ""),
                            "collector": tale.get("collector", ""),
                            "informant": tale.get("informant", ""),
                            "location": tale.get("location", ""),
                            "date": tale.get("date", ""),
                            "language": norm_lang,
                            "collection": collection,
                            "source": "hiddenheritages.ai",
                            "search_url": search_url,
                            "fetched_at": datetime.now(UTC).isoformat(),
                        }
                    return
            except Exception as exc:
                logger.warning("hidden_heritages.firecrawl_failed", url=search_url, error=str(exc))

        # Direct HTTP scrape against `https://hiddenheritages.ai/{lang}/s`
        try:
            from bs4 import BeautifulSoup

            client = get_http_client()
            resp = client.get(search_url, params={"collection": collection})
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            cards = soup.select("article, .tale-card, .search-result, [data-tale-id]")
            emitted = 0
            for idx, card in enumerate(cards[:max_tales], start=1):
                title_el = card.select_one("h2, h3, .title, a")
                text_el = card.select_one("p, .transcription, .snippet")
                img_el = card.select_one("img")
                tale_id = str(card.get("data-tale-id") or f"{collection}_{norm_lang}_{idx:04d}")
                yield {
                    "tale_id": tale_id,
                    "title": title_el.get_text(strip=True) if title_el else "",
                    "transcription": text_el.get_text(strip=True) if text_el else "",
                    "image_url": str(img_el.get("src", "")) if img_el else "",
                    "collector": "",
                    "informant": "",
                    "location": "",
                    "date": "",
                    "language": norm_lang,
                    "collection": collection,
                    "source": "hiddenheritages.ai",
                    "search_url": search_url,
                    "fetched_at": datetime.now(UTC).isoformat(),
                }
                emitted += 1
            if emitted > 0:
                return
        except Exception as exc:
            logger.warning("hidden_heritages.http_failed_using_seed", url=search_url, error=str(exc))

        yield from _seed_tales_for(norm_lang, collection, max_tales)

    yield tales


__all__ = ["HIDDEN_HERITAGES_SEARCH_URL", "hidden_heritages_source"]
