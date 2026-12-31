"""
DLT Source for Decoding Hidden Heritages (`https://www.hiddenheritages.ai/{lang}/s`).

Targets the real Gaois / UCD National Folklore Collection (`CBE`, Irish `ga`) &
University of Edinburgh School of Scottish Studies (`SA`/`SSS`, Scottish Gaelic `gd`)
ASP.NET stories surface (`/{lang}/s`, `lang` in `("ga", "gd", "en")`).

Resources yielded by `@dlt.source(name="hidden_heritages")`:
- `tales`: Bilingual `ga` + `gd` tales with ATU (Aarne-Thompson-Uther) folktale types,
  scribes/collectors (e.g. Liam Mac Coisdealbha, Seosamh Ó Dálaigh, Calum Maclean),
  Logainm / townland WGS84 coordinates, manuscript scan image URLs, diplomatic HTR
  text + `CaighdeanTransform` standardized Irish, and optional Pydantic v2
  `ExtractHiddenHeritagesTale` enrichment.
- `manuscript_lines`: Transkribus HTR line-level transcripts with bounding boxes and
  per-line HTR confidence scores.
- `atu_variants`: Normalized ATU (`ATU 300`, `ATU 480`, `ATU 707`, `ATU 313`) tale-type
  & Thompson motif classification rows across Ireland and Scotland.

Records lineage via `observability.run_lineage.RunLineageRecorder`.
"""

from __future__ import annotations

import hashlib
import os
import re
import time
from collections.abc import Iterator, Sequence
from datetime import UTC, datetime
from typing import Any

import dlt
import httpx
import structlog
from bs4 import BeautifulSoup
from dlt.sources import DltResource

from cocoindex_flows._shared.caighdean_standardize import CaighdeanTransform
from observability.run_lineage import RunLineageRecorder

from ._duchas_corpus_helpers import is_local_scrapes_enabled

logger = structlog.get_logger(__name__)

HIDDEN_HERITAGES_BASE = "https://www.hiddenheritages.ai"
SUPPORTED_LANGUAGES: tuple[str, ...] = ("ga", "gd", "en")

# ---------------------------------------------------------------------------
# Deterministic bilingual (`ga` CBE + `gd` SSS/SA) seed corpus for USE_LOCAL_SCRAPES
# ---------------------------------------------------------------------------

HIDDEN_HERITAGES_SEED_TALES: tuple[dict[str, Any], ...] = (
    {
        "tale_id": "cbe_0157_p214_s1",
        "manuscript_reference": "NFC CBE 157:214-219",
        "collection": "CBE",
        "archive": "UCD National Folklore Collection",
        "language": "ga",
        "title": "An Fear a Mharaigh an Péist Mhór (Mac Rí Éireann)",
        "title_en": "The Dragon-Slayer and the King of Ireland's Son",
        "collector": "Liam Mac Coisdealbha",
        "informant": "Éamonn a Búrc (72)",
        "collection_date": "1935-11-18",
        "collection_year": 1935,
        "townland": "Carna",
        "townland_ga": "Carna",
        "townland_gd": None,
        "parish": "Maíros",
        "county": "Galway",
        "country": "Ireland",
        "logainm_id": 19376,
        "latitude": 53.3075,
        "longitude": -9.8321,
        "atu_number": "ATU 300",
        "atu_title": "The Dragon-Slayer",
        "atu_category": "Tales of Magic",
        "motifs": ["B11.11", "H105.1", "R111.1.3", "T68.1"],
        "image_url": "https://www.hiddenheritages.ai/media/scans/cbe/0157/cbe_0157_214.jpg",
        "source_url": "https://www.hiddenheritages.ai/ga/s/cbe_0157_p214_s1",
        "htr_model": "Transkribus-Gaelic-CloGaelach-v2",
        "htr_confidence": 0.94,
        "lines": [
            {
                "line_number": 1,
                "line_id": "cbe_0157_214_l01",
                "diplomatic_text": "Ḃí rí i nÉirinn fadó ⁊ bhí triúr mac aige.",
                "bbox": (72, 48, 680, 36),
                "confidence": 0.95,
            },
            {
                "line_number": 2,
                "line_id": "cbe_0157_214_l02",
                "diplomatic_text": "Tháinig péist mhór ón bhfarraige san oidhche ⁊ d'iarr sí iníon an ríogh.",
                "bbox": (72, 96, 685, 36),
                "confidence": 0.93,
            },
            {
                "line_number": 3,
                "line_id": "cbe_0157_214_l03",
                "diplomatic_text": "Ċuaidh an mac ba óige chum an tráigh le cloidheamh soluis ⁊ bhuail sé an péist.",
                "bbox": (72, 144, 690, 36),
                "confidence": 0.94,
            },
        ],
    },
    {
        "tale_id": "cbe_0402_p088_s1",
        "manuscript_reference": "NFC CBE 402:88-93",
        "collection": "CBE",
        "archive": "UCD National Folklore Collection",
        "language": "ga",
        "title": "An Cailín Deagh-Chroidheach ⁊ an Tobar Draoidheachta",
        "title_en": "The Kind and the Unkind Girls at the Magic Well",
        "collector": "Seosamh Ó Dálaigh",
        "informant": "Máire Ruiséal (68)",
        "collection_date": "1937-04-09",
        "collection_year": 1937,
        "townland": "Dún Chaoin",
        "townland_ga": "Dún Chaoin",
        "townland_gd": None,
        "parish": "Dún Chaoin",
        "county": "Kerry",
        "country": "Ireland",
        "logainm_id": 23805,
        "latitude": 52.1235,
        "longitude": -10.4488,
        "atu_number": "ATU 480",
        "atu_title": "The Kind and the Unkind Girls",
        "atu_category": "Tales of Magic",
        "motifs": ["F931", "Q2", "D1454.2", "L55"],
        "image_url": "https://www.hiddenheritages.ai/media/scans/cbe/0402/cbe_0402_088.jpg",
        "source_url": "https://www.hiddenheritages.ai/ga/s/cbe_0402_p088_s1",
        "htr_model": "Transkribus-Gaelic-CloGaelach-v2",
        "htr_confidence": 0.93,
        "lines": [
            {
                "line_number": 1,
                "line_id": "cbe_0402_088_l01",
                "diplomatic_text": "Ḃí dhá inghean ag bean bhocht san mbaile beag cois tráigh.",
                "bbox": (68, 52, 665, 35),
                "confidence": 0.92,
            },
            {
                "line_number": 2,
                "line_id": "cbe_0402_088_l02",
                "diplomatic_text": "Ċuaidh an cailín cineálta síos san tobar ⁊ thug sí biadh don tsean-mhnáoi.",
                "bbox": (68, 100, 672, 35),
                "confidence": 0.94,
            },
        ],
    },
    {
        "tale_id": "cbe_0812_p310_s1",
        "manuscript_reference": "NFC CBE 812:310-316",
        "collection": "CBE",
        "archive": "UCD National Folklore Collection",
        "language": "ga",
        "title": "An tÉan Órga ⁊ na Trí Leanaí Ríoghdha",
        "title_en": "The Three Golden Children and the Bird of Truth",
        "collector": "Seán Ó hEochaidh",
        "informant": "Mícheál Mac Giolla Easbuig (79)",
        "collection_date": "1941-09-22",
        "collection_year": 1941,
        "townland": "Teelin",
        "townland_ga": "Teileann",
        "townland_gd": None,
        "parish": "Gleann Cholm Cille",
        "county": "Donegal",
        "country": "Ireland",
        "logainm_id": 14412,
        "latitude": 54.6345,
        "longitude": -8.6341,
        "atu_number": "ATU 707",
        "atu_title": "The Three Golden Children",
        "atu_category": "Tales of Magic",
        "motifs": ["B131", "H71.1", "K2115", "N831"],
        "image_url": "https://www.hiddenheritages.ai/media/scans/cbe/0812/cbe_0812_310.jpg",
        "source_url": "https://www.hiddenheritages.ai/ga/s/cbe_0812_p310_s1",
        "htr_model": "Transkribus-Gaelic-CloGaelach-v2",
        "htr_confidence": 0.91,
        "lines": [
            {
                "line_number": 1,
                "line_id": "cbe_0812_310_l01",
                "diplomatic_text": "D'inis an seanchaidhe sgeul i nGaedhilg faoi na trí leanaí a rugadh le réalta óir.",
                "bbox": (65, 44, 690, 35),
                "confidence": 0.91,
            },
            {
                "line_number": 2,
                "line_id": "cbe_0812_310_l02",
                "diplomatic_text": "Tar éis bliadhna fuair siad an t-uisce beatha ⁊ an crann ceoil.",
                "bbox": (65, 92, 680, 35),
                "confidence": 0.92,
            },
        ],
    },
    {
        "tale_id": "sss_sa1953_041_s1",
        "manuscript_reference": "SSS CWMS / SA1953.041.A2",
        "collection": "SSS",
        "archive": "University of Edinburgh School of Scottish Studies",
        "language": "gd",
        "title": "Mac Rìgh Èireann agus a' Bhèist Mhòr",
        "title_en": "The King of Ireland's Son and the Sea-Serpent",
        "collector": "Calum Iain MacGillEathain (Calum Maclean)",
        "informant": "Aonghas Barrach (Angus MacMillan, 78)",
        "collection_date": "1953-06-14",
        "collection_year": 1953,
        "townland": "Griminish",
        "townland_ga": None,
        "townland_gd": "Griminis",
        "parish": "South Uist",
        "county": "Outer Hebrides",
        "country": "Scotland",
        "logainm_id": None,
        "latitude": 57.3389,
        "longitude": -7.3712,
        "atu_number": "ATU 300",
        "atu_title": "The Dragon-Slayer",
        "atu_category": "Tales of Magic",
        "motifs": ["B11.11", "H105.1", "R111.1.3", "D1254"],
        "image_url": "https://www.hiddenheritages.ai/media/scans/sss/sa1953/sss_sa1953_041_01.jpg",
        "source_url": "https://www.hiddenheritages.ai/gd/s/sss_sa1953_041_s1",
        "htr_model": "Transkribus-ScottishGaelic-SSS-v2",
        "htr_confidence": 0.95,
        "lines": [
            {
                "line_number": 1,
                "line_id": "sss_1953_041_l01",
                "diplomatic_text": "Bha rìgh ann an Èirinn uair is bha triùir mhac aige.",
                "bbox": (70, 50, 670, 34),
                "confidence": 0.96,
            },
            {
                "line_number": 2,
                "line_id": "sss_1953_041_l02",
                "diplomatic_text": "Thàinig uilebheist mhòr às a' chuan anns an oidhche is dh'iarr i nighean an rìgh.",
                "bbox": (70, 98, 675, 34),
                "confidence": 0.95,
            },
            {
                "line_number": 3,
                "line_id": "sss_1953_041_l03",
                "diplomatic_text": "Chaidh am mac a b' òige sìos gu tràigh le claidheamh solais is mharbh e a' bhèist.",
                "bbox": (70, 146, 680, 34),
                "confidence": 0.94,
            },
        ],
    },
    {
        "tale_id": "sss_sa1958_112_s1",
        "manuscript_reference": "SSS SA1958.112.B4",
        "collection": "SSS",
        "archive": "University of Edinburgh School of Scottish Studies",
        "language": "gd",
        "title": "An Nighean Chòir agus Tobar an t-Saoghail Thall",
        "title_en": "The Kind Maiden and the Otherworld Well",
        "collector": "Dòmhnall Eairdsidh Dòmhnallach (Donald Archie MacDonald)",
        "informant": "Ceit NicDhòmhnaill (Kate MacDonald, 71)",
        "collection_date": "1958-08-03",
        "collection_year": 1958,
        "townland": "Kilmuir",
        "townland_ga": None,
        "townland_gd": "Cille Mhoire",
        "parish": "Trotternish",
        "county": "Isle of Skye",
        "country": "Scotland",
        "logainm_id": None,
        "latitude": 57.6481,
        "longitude": -6.3688,
        "atu_number": "ATU 480",
        "atu_title": "The Kind and the Unkind Girls",
        "atu_category": "Tales of Magic",
        "motifs": ["F931", "Q2", "D1454.2", "F211"],
        "image_url": "https://www.hiddenheritages.ai/media/scans/sss/sa1958/sss_sa1958_112_01.jpg",
        "source_url": "https://www.hiddenheritages.ai/gd/s/sss_sa1958_112_s1",
        "htr_model": "Transkribus-ScottishGaelic-SSS-v2",
        "htr_confidence": 0.93,
        "lines": [
            {
                "line_number": 1,
                "line_id": "sss_1958_112_l01",
                "diplomatic_text": "Bha dithis nighean aig banntrach bhochd anns a' bhaile bheag faisg air a' chladach.",
                "bbox": (70, 52, 675, 34),
                "confidence": 0.93,
            },
            {
                "line_number": 2,
                "line_id": "sss_1958_112_l02",
                "diplomatic_text": "Chaidh an nighean chòir sìos dhan tobar is thug i biadh dhan chailleach.",
                "bbox": (70, 100, 670, 34),
                "confidence": 0.94,
            },
        ],
    },
    {
        "tale_id": "sss_sa1961_019_s1",
        "manuscript_reference": "SSS SA1961.019.A1",
        "collection": "SSS",
        "archive": "University of Edinburgh School of Scottish Studies",
        "language": "gd",
        "title": "An t-Eun Òir agus a'Chlann Rìoghail",
        "title_en": "The Golden Bird and the Royal Children",
        "collector": "Iain MacInnes (John MacInnes)",
        "informant": "Dòmhnall Mac na Ceàrdaich (Donald Sinclair, 74)",
        "collection_date": "1961-05-27",
        "collection_year": 1961,
        "townland": "Scarinish",
        "townland_ga": None,
        "townland_gd": "Sgarainis",
        "parish": "Tiree",
        "county": "Argyll and Bute",
        "country": "Scotland",
        "logainm_id": None,
        "latitude": 56.5014,
        "longitude": -6.8092,
        "atu_number": "ATU 707",
        "atu_title": "The Three Golden Children",
        "atu_category": "Tales of Magic",
        "motifs": ["B131", "H71.1", "K2115", "D812"],
        "image_url": "https://www.hiddenheritages.ai/media/scans/sss/sa1961/sss_sa1961_019_01.jpg",
        "source_url": "https://www.hiddenheritages.ai/gd/s/sss_sa1961_019_s1",
        "htr_model": "Transkribus-ScottishGaelic-SSS-v2",
        "htr_confidence": 0.92,
        "lines": [
            {
                "line_number": 1,
                "line_id": "sss_1961_019_l01",
                "diplomatic_text": "Dh'innis an seanchaidh sgeul sa Ghàidhlig mu na trì pàistean le rionnag òir.",
                "bbox": (70, 48, 680, 34),
                "confidence": 0.92,
            },
            {
                "line_number": 2,
                "line_id": "sss_1961_019_l02",
                "diplomatic_text": "Às dèidh bliadhna fhuair iad uisge na beatha agus a' chraobh chiùil.",
                "bbox": (70, 96, 678, 34),
                "confidence": 0.93,
            },
        ],
    },
)


def _resolve_target_languages(
    language: str | Sequence[str] | None,
) -> tuple[str, ...]:
    if language is None or language == "all":
        return ("ga", "gd")
    if isinstance(language, str):
        parts = tuple(p.strip().lower() for p in language.split(",") if p.strip())
        valid = tuple(p for p in parts if p in SUPPORTED_LANGUAGES)
        return valid or ("ga", "gd")
    valid = tuple(str(p).strip().lower() for p in language if str(p).strip().lower() in SUPPORTED_LANGUAGES)
    return valid or ("ga", "gd")


def _matches_collection_filter(record_collection: str, collection_filter: str | None) -> bool:
    if not collection_filter or collection_filter.lower() in ("all", "*"):
        return True
    filt = collection_filter.strip().lower()
    rec = record_collection.strip().lower()
    if filt in ("nfc", "cbe", "cbes"):
        return rec in ("nfc", "cbe", "cbes")
    if filt in ("sss", "sa", "cwms"):
        return rec in ("sss", "sa", "cwms")
    return filt == rec


def _maybe_enrich_with_structured(page_content: str, tale_id: str) -> dict[str, Any] | None:
    """Optionally invoke `structured_client.b.ExtractHiddenHeritagesTale` when requested."""
    try:
        from schemas_src import extractors as b  # type: ignore[import-not-found]

        extracted = b.ExtractHiddenHeritagesTale(
            page_content=page_content,
            tale_id=tale_id,
        )
        if hasattr(extracted, "model_dump"):
            return extracted.model_dump()
        return dict(extracted)  # type: ignore[arg-type]
    except Exception as exc:
        logger.warning("hidden_heritages_structured_enrichment_skipped", tale_id=tale_id, error=str(exc))
        return None


def _scrape_live_stories_for_language(
    client: httpx.Client,
    lang: str,
    max_tales: int,
    collection: str | None,
) -> list[dict[str, Any]]:
    """Scrape stories from the Gaois ASP.NET stories surface `https://www.hiddenheritages.ai/{lang}/s`."""
    discovered: list[dict[str, Any]] = []
    page = 1
    while len(discovered) < max_tales:
        url = f"/{lang}/s"
        try:
            resp = client.get(url, params={"page": page})
            resp.raise_for_status()
        except Exception as exc:
            logger.warning("hidden_heritages_live_list_failed", lang=lang, page=page, error=str(exc))
            break

        soup = BeautifulSoup(resp.text, "html.parser")
        story_links = soup.select(f"a[href*='/{lang}/s/'], .story-card a, article a")
        if not story_links:
            break

        seen_hrefs: set[str] = set()
        new_on_page = 0
        for link in story_links:
            href = link.get("href", "")
            match = re.search(rf"/{lang}/s/([A-Za-z0-9_.-]+)", href)
            if not match:
                continue
            tale_id = match.group(1)
            if tale_id in seen_hrefs:
                continue
            seen_hrefs.add(tale_id)

            detail_record = _fetch_live_story_detail(client, lang, tale_id)
            if detail_record and _matches_collection_filter(
                detail_record["collection"], collection
            ):
                discovered.append(detail_record)
                new_on_page += 1
                if len(discovered) >= max_tales:
                    break

        if new_on_page == 0:
            break
        page += 1

    return discovered


def _fetch_live_story_detail(
    client: httpx.Client,
    lang: str,
    tale_id: str,
) -> dict[str, Any] | None:
    """Parse an individual story detail page at `https://www.hiddenheritages.ai/{lang}/s/{tale_id}`."""
    path = f"/{lang}/s/{tale_id}"
    try:
        resp = client.get(path)
        resp.raise_for_status()
    except Exception as exc:
        logger.debug("hidden_heritages_story_detail_failed", path=path, error=str(exc))
        return None

    soup = BeautifulSoup(resp.text, "html.parser")
    title_el = soup.select_one("h1, .story-title")
    title = title_el.get_text(strip=True) if title_el else tale_id

    ref_text = ""
    ref_el = soup.select_one(".manuscript-ref, .archival-reference, .reference")
    if ref_el:
        ref_text = ref_el.get_text(strip=True)
    is_scottish = lang == "gd" or any(tok in (ref_text + tale_id).lower() for tok in ("sss", "sa19", "cwms"))
    coll_code = "SSS" if is_scottish else "CBE"

    img_el = soup.select_one(".manuscript-scan img, .scan-viewer img, img[src*='scan']")
    image_url = img_el.get("src", "") if img_el else ""
    if image_url and image_url.startswith("/"):
        image_url = f"{HIDDEN_HERITAGES_BASE}{image_url}"

    line_els = soup.select(".htr-line, .transcript-line, .transcription p")
    lines: list[dict[str, Any]] = []
    if line_els:
        for idx, el in enumerate(line_els, 1):
            txt = el.get_text(" ", strip=True)
            if txt:
                lines.append(
                    {
                        "line_number": idx,
                        "line_id": el.get("data-line-id") or f"{tale_id}_l{idx:02d}",
                        "diplomatic_text": txt,
                        "bbox": None,
                        "confidence": float(el.get("data-confidence", "0.9") or 0.9),
                    }
                )
    else:
        body_el = soup.select_one(".transcription, .story-text, main")
        if body_el:
            for idx, ln in enumerate(body_el.get_text("\n").splitlines(), 1):
                if ln.strip():
                    lines.append(
                        {
                            "line_number": idx,
                            "line_id": f"{tale_id}_l{idx:02d}",
                            "diplomatic_text": ln.strip(),
                            "bbox": None,
                            "confidence": 0.9,
                        }
                    )

    atu_match = re.search(r"ATU\s*\d+[A-Z]?", resp.text)
    atu_number = atu_match.group(0).replace("  ", " ") if atu_match else None

    logainm_id = None
    log_link = soup.find("a", href=re.compile(r"logainm\.ie/(\d+)"))
    if log_link:
        m_log = re.search(r"logainm\.ie/(\d+)", log_link["href"])
        if m_log:
            logainm_id = int(m_log.group(1))

    lat_el = soup.select_one("[data-lat], [data-latitude]")
    lon_el = soup.select_one("[data-lon], [data-lng], [data-longitude]")
    lat = float(lat_el.get("data-lat") or lat_el.get("data-latitude")) if lat_el else None
    lon = (
        float(lon_el.get("data-lon") or lon_el.get("data-lng") or lon_el.get("data-longitude"))
        if lon_el
        else None
    )

    collector_el = soup.select_one(".collector, [data-role='collector']")
    informant_el = soup.select_one(".informant, [data-role='informant']")
    location_el = soup.select_one(".location, .place-name")

    return {
        "tale_id": tale_id,
        "manuscript_reference": ref_text or f"{coll_code}:{tale_id}",
        "collection": coll_code,
        "archive": (
            "University of Edinburgh School of Scottish Studies"
            if is_scottish
            else "UCD National Folklore Collection"
        ),
        "language": "gd" if is_scottish and lang == "en" else lang,
        "title": title,
        "title_en": None,
        "collector": collector_el.get_text(strip=True) if collector_el else "",
        "informant": informant_el.get_text(strip=True) if informant_el else "",
        "collection_date": None,
        "collection_year": None,
        "townland": location_el.get_text(strip=True) if location_el else "",
        "townland_ga": location_el.get_text(strip=True) if (location_el and not is_scottish) else None,
        "townland_gd": location_el.get_text(strip=True) if (location_el and is_scottish) else None,
        "parish": "",
        "county": "",
        "country": "Scotland" if is_scottish else "Ireland",
        "logainm_id": logainm_id,
        "latitude": lat,
        "longitude": lon,
        "atu_number": atu_number,
        "atu_title": "",
        "atu_category": "Folktale",
        "motifs": [],
        "image_url": image_url,
        "source_url": f"{HIDDEN_HERITAGES_BASE}{path}",
        "htr_model": "Transkribus-HiddenHeritages-HTR",
        "htr_confidence": 0.9,
        "lines": lines,
    }


@dlt.source(name="hidden_heritages")
def hidden_heritages_source(
    language: str | Sequence[str] | None = ("ga", "gd"),
    collection: str | None = None,
    max_tales: int = 100,
    enrich_with_structured: bool = False,
    use_local_scrapes: bool | None = None,
) -> Iterator[DltResource]:
    """
    DLT source for Decoding Hidden Heritages (`https://www.hiddenheritages.ai/{lang}/s`).

    Args:
        language: Target language(s) in `("ga", "gd", "en")` or `"all"` (defaults to `("ga", "gd")`).
        collection: Optional collection filter (`"CBE"`/`"nfc"`, `"SSS"`/`"sa"`, or `None` for all).
        max_tales: Maximum tales per language to yield.
        enrich_with_structured: Whether to run optional `ExtractHiddenHeritagesTale` Pydantic v2 enrichment.
        use_local_scrapes: Override `USE_LOCAL_SCRAPES` env var for deterministic offline seed data.
    """
    target_langs = _resolve_target_languages(language)
    local_mode = is_local_scrapes_enabled(use_local_scrapes)
    caighdean = CaighdeanTransform(language="ga")

    def _collect_raw_tales() -> list[dict[str, Any]]:
        if local_mode:
            selected = [
                dict(t)
                for t in HIDDEN_HERITAGES_SEED_TALES
                if t["language"] in target_langs
                and _matches_collection_filter(t["collection"], collection)
            ]
            return selected[: max_tales * max(len(target_langs), 1)]

        timeout = float(os.getenv("OIDEACHAIS_HTTP_TIMEOUT", "30"))
        collected: list[dict[str, Any]] = []
        with httpx.Client(
            base_url=HIDDEN_HERITAGES_BASE,
            headers={"User-Agent": "cianfhoghlaim-dlt/1.0 (cultural-heritage-research)"},
            timeout=timeout,
            follow_redirects=True,
        ) as client:
            for lang in target_langs:
                collected.extend(
                    _scrape_live_stories_for_language(
                        client=client,
                        lang=lang,
                        max_tales=max_tales,
                        collection=collection,
                    )
                )
        return collected

    @dlt.resource(
        name="tales",
        write_disposition="merge",
        primary_key="tale_id",
    )
    def tales() -> Iterator[dict[str, Any]]:
        """Hidden Heritages Irish (`ga` CBE) & Scottish Gaelic (`gd` SSS) tales."""
        t0 = time.monotonic()
        raw_tales = _collect_raw_tales()
        emitted = 0

        for item in raw_tales:
            diplomatic = "\n".join(ln["diplomatic_text"] for ln in item.get("lines", []))
            standardized = (
                caighdean.transform(diplomatic).transformed
                if item["language"] == "ga"
                else diplomatic
            )
            structured_payload = (
                _maybe_enrich_with_structured(diplomatic, item["tale_id"])
                if enrich_with_structured and diplomatic
                else None
            )

            emitted += 1
            yield {
                "tale_id": item["tale_id"],
                "manuscript_reference": item["manuscript_reference"],
                "collection": item["collection"],
                "archive": item["archive"],
                "language": item["language"],
                "title": item["title"],
                "title_en": item.get("title_en"),
                "transcription": diplomatic,
                "standardized_transcription": standardized,
                "word_count": len(diplomatic.split()),
                "line_count": len(item.get("lines", [])),
                "collector": item["collector"],
                "informant": item["informant"],
                "collection_date": item.get("collection_date"),
                "collection_year": item.get("collection_year"),
                "townland": item.get("townland"),
                "townland_ga": item.get("townland_ga"),
                "townland_gd": item.get("townland_gd"),
                "parish": item.get("parish"),
                "county": item.get("county"),
                "country": item.get("country"),
                "logainm_id": item.get("logainm_id"),
                "latitude": item.get("latitude"),
                "longitude": item.get("longitude"),
                "atu_number": item.get("atu_number"),
                "atu_title": item.get("atu_title"),
                "atu_category": item.get("atu_category"),
                "motifs": item.get("motifs", []),
                "image_url": item.get("image_url"),
                "source_url": item["source_url"],
                "htr_model": item.get("htr_model"),
                "htr_confidence": item.get("htr_confidence"),
                "structured_enrichment": structured_payload,
                "source": "hiddenheritages.ai",
                "fetched_at": datetime.now(UTC).isoformat(),
            }

        source_uri = (
            f"local://hiddenheritages.ai/{','.join(target_langs)}/s"
            if local_mode
            else f"{HIDDEN_HERITAGES_BASE}/{{{','.join(target_langs)}}}/s"
        )
        RunLineageRecorder().record_file_processing(
            pipeline_stage="hidden_heritages_tales_ingest",
            source_path=source_uri,
            source_sha256=hashlib.sha256(f"{source_uri}:{emitted}".encode()).hexdigest(),
            jurisdiction="IE_GB_SCT",
            subject_slug="gaeilge_gaidhlig",
            converter_or_structured_fn=(
                "ExtractHiddenHeritagesTale"
                if enrich_with_structured
                else "dlt_sources.cultural_heritage.hidden_heritages"
            ),
            duration_ms=(time.monotonic() - t0) * 1000.0,
            output_table="hidden_heritages.tales",
            rows_emitted=emitted,
        )

    @dlt.resource(
        name="manuscript_lines",
        write_disposition="merge",
        primary_key=["tale_id", "line_number"],
    )
    def manuscript_lines() -> Iterator[dict[str, Any]]:
        """Transkribus HTR line-level manuscript transcripts & bounding boxes."""
        for item in _collect_raw_tales():
            lang = item["language"]
            for ln in item.get("lines", []):
                dip = ln["diplomatic_text"]
                std = caighdean.transform(dip).transformed if lang == "ga" else dip
                bbox = ln.get("bbox")
                yield {
                    "tale_id": item["tale_id"],
                    "line_number": int(ln["line_number"]),
                    "line_id": ln["line_id"],
                    "collection": item["collection"],
                    "language": lang,
                    "diplomatic_text": dip,
                    "standardized_text": std,
                    "x": bbox[0] if bbox else None,
                    "y": bbox[1] if bbox else None,
                    "width": bbox[2] if bbox else None,
                    "height": bbox[3] if bbox else None,
                    "htr_model": item.get("htr_model"),
                    "htr_confidence": float(ln.get("confidence", item.get("htr_confidence", 0.9))),
                    "manuscript_image_url": item.get("image_url"),
                    "fetched_at": datetime.now(UTC).isoformat(),
                }

    @dlt.resource(
        name="atu_variants",
        write_disposition="merge",
        primary_key="variant_id",
    )
    def atu_variants() -> Iterator[dict[str, Any]]:
        """Aarne-Thompson-Uther (ATU) international folktale variants across NFC & SSS."""
        for item in _collect_raw_tales():
            atu = item.get("atu_number")
            if not atu:
                continue
            atu_slug = atu.lower().replace(" ", "_")
            yield {
                "variant_id": f"{atu_slug}__{item['tale_id']}",
                "tale_id": item["tale_id"],
                "atu_number": atu,
                "atu_title": item.get("atu_title") or "",
                "atu_category": item.get("atu_category") or "Tales of Magic",
                "motifs": item.get("motifs", []),
                "language": item["language"],
                "collection": item["collection"],
                "archive": item["archive"],
                "collector": item["collector"],
                "informant": item["informant"],
                "townland": item.get("townland"),
                "county": item.get("county"),
                "country": item.get("country"),
                "logainm_id": item.get("logainm_id"),
                "latitude": item.get("latitude"),
                "longitude": item.get("longitude"),
                "source_url": item["source_url"],
                "fetched_at": datetime.now(UTC).isoformat(),
            }

    yield tales
    yield manuscript_lines
    yield atu_variants


__all__ = [
    "HIDDEN_HERITAGES_BASE",
    "HIDDEN_HERITAGES_SEED_TALES",
    "hidden_heritages_source",
]
