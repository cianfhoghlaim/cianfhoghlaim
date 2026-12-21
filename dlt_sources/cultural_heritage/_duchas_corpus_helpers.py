"""
Shared helpers for Dúchas.ie National Folklore Collection & Bailiúchán na Scol (CBES).

Provides:
- `TranscriptionLine` and `PageTranscription` dataclasses with synced bbox/x/y/width/height
- IIIF manuscript page URL builder and downloader (`doras.gaois.ie`)
- TEI-XML & HTML transcription parsers (`_fetch_page_transcription`, `_parse_tei_transcription`)
- Meitheal Dúchas crowdsourced correction fetcher
- Deterministic `USE_LOCAL_SCRAPES` Bailiúchán na Scol (`cbes`) offline fixtures & synthetic
  manuscript page PNG generator for offline HTR pipelines.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import os
import re
from dataclasses import dataclass, field
from typing import Any
from xml.etree import ElementTree as ET

import structlog

with contextlib.suppress(ImportError):
    from dlt.sources.incremental import Incremental  # noqa: F401

from dlt_sources.common._http_factories import HttpClientFactory, doras_client, duchas_client

logger = structlog.get_logger(__name__)

DORAS_IIIF = "https://doras.gaois.ie/islandora/object"
DUCHAS_BASE = "https://www.duchas.ie"
DUCHAS_API_V06 = "https://www.duchas.ie/api/v0.6"
MEITHEAL_BASE = "https://www.duchas.ie/meitheal"


def is_local_scrapes_enabled(override: bool | None = None) -> bool:
    """Return True when offline deterministic fixtures (`USE_LOCAL_SCRAPES`) are requested."""
    if override is not None:
        return bool(override)
    return os.getenv("USE_LOCAL_SCRAPES", "false").strip().lower() in ("1", "true", "yes")


@dataclass
class TranscriptionLine:
    """A single line from a Dúchas manuscript transcription."""

    line_id: str = ""
    line_number: int = 0
    text: str = ""
    bbox: tuple[int, int, int, int] | None = None
    x: int | None = None
    y: int | None = None
    width: int | None = None
    height: int | None = None

    def __post_init__(self) -> None:
        if self.bbox is not None and len(self.bbox) == 4:
            bx, by, bw, bh = self.bbox
            if self.x is None:
                self.x = int(bx)
            if self.y is None:
                self.y = int(by)
            if self.width is None:
                self.width = int(bw)
            if self.height is None:
                self.height = int(bh)
            self.bbox = (int(self.x), int(self.y), int(self.width), int(self.height))
        elif any(v is not None for v in (self.x, self.y, self.width, self.height)):
            self.x = int(self.x or 0)
            self.y = int(self.y or 0)
            self.width = int(self.width or 0)
            self.height = int(self.height or 0)
            self.bbox = (self.x, self.y, self.width, self.height)
        if not self.line_id and self.line_number:
            self.line_id = f"line_{self.line_number:04d}"


@dataclass
class PageTranscription:
    """Full-page transcription for a Dúchas manuscript page."""

    page_id: str = ""
    volume_number: str = ""
    page_number: int = 0
    lines: list[TranscriptionLine] = field(default_factory=list)
    full_text: str = ""
    transcriber: str = ""
    transcription_date: str = ""
    raw_xml: str = ""


# ---------------------------------------------------------------------------
# Deterministic offline Bailiúchán na Scol (CBES 1937-1939) seed fixtures
# ---------------------------------------------------------------------------

LOCAL_CBES_FIXTURES: tuple[dict[str, Any], ...] = (
    {
        "school_id": "4427858",
        "entry_id": "4427858",
        "volume_number": "0062",
        "page_id": "5001201",
        "page_number": 124,
        "county": "Galway",
        "county_ga": "Gaillimh",
        "school_name": "Scoil Náisiúnta an Spidéil",
        "school_roll_number": "13412A",
        "teacher_name": "Seán Ó Flatharta",
        "collector": "Máire Ní Chonghaile",
        "informant": "Pádraig Ó Cualáin (74)",
        "location": {
            "name_ga": "An Spidéal",
            "name_en": "Spiddal",
            "latitude": 53.2449,
            "longitude": -9.3046,
            "county": "Galway",
            "logainm_id": 19518,
            "logainm_url": "https://www.logainm.ie/19518.aspx",
        },
        "story_id": "5001201_s1",
        "title": "Sgeul Fhinn Mhic Cumhaill ⁊ an Fhathaigh",
        "language": "ga",
        "transcriber": "Meitheal Dúchas — Áine Ní Thuathail",
        "transcription_date": "2023-05-14",
        "tei_xml": (
            '<TEI xmlns="http://www.tei-c.org/ns/1.0">'
            "<teiHeader><fileDesc><titleStmt><respStmt>"
            "<name>Meitheal Dúchas — Áine Ní Thuathail</name>"
            "</respStmt></titleStmt><publicationStmt><date>2023-05-14</date>"
            "</publicationStmt></fileDesc></teiHeader>"
            '<text><body><pb n="124"/>'
            '<lb xml:id="l1" facs="60,40,640,34"/>Ḃí sgeul mór san oidhche sin i mBaile an Spidéil.<lb xml:id="l2" facs="60,105,640,34"/>'
            "Tháinig fear aosta isteach ⁊ d'inis sé sgeulta i nGaedhilg.<lb xml:id="
            '"l3" facs="60,170,640,34"/>Ḃí biadh ⁊ teine aca go ceann bliadhna.'
            "</body></text></TEI>"
        ),
        "lines": [
            {
                "line_id": "l1",
                "line_number": 1,
                "text": "Ḃí sgeul mór san oidhche sin i mBaile an Spidéil.",
                "bbox": (60, 40, 640, 34),
            },
            {
                "line_id": "l2",
                "line_number": 2,
                "text": "Tháinig fear aosta isteach ⁊ d'inis sé sgeulta i nGaedhilg.",
                "bbox": (60, 105, 640, 34),
            },
            {
                "line_id": "l3",
                "line_number": 3,
                "text": "Ḃí biadh ⁊ teine aca go ceann bliadhna.",
                "bbox": (60, 170, 640, 34),
            },
        ],
        "corrections": [
            {
                "correction_id": 101,
                "original_text": "sgeul mor",
                "corrected_text": "sgeul mór",
                "contributor": "Áine Ní Thuathail",
                "status": "approved",
                "verified": True,
                "date": "2023-05-14",
            }
        ],
    },
    {
        "school_id": "4602114",
        "entry_id": "4602114",
        "volume_number": "0418",
        "page_id": "5098312",
        "page_number": 57,
        "county": "Kerry",
        "county_ga": "Ciarraí",
        "school_name": "Scoil Dhún Chaoin",
        "school_roll_number": "14987B",
        "teacher_name": "Mícheál Ó Gaoithín",
        "collector": " Tomás Ó Sé",
        "informant": "Peig Sayers (65)",
        "location": {
            "name_ga": "Dún Chaoin",
            "name_en": "Dunquin",
            "latitude": 52.1235,
            "longitude": -10.4488,
            "county": "Kerry",
            "logainm_id": 23805,
            "logainm_url": "https://www.logainm.ie/23805.aspx",
        },
        "story_id": "5098312_s1",
        "title": "Na Trí Chomhairle ⁊ an Ríoghacht",
        "language": "ga",
        "transcriber": "Meitheal Dúchas — Donncha Ó Súilleabháin",
        "transcription_date": "2023-11-02",
        "tei_xml": (
            '<TEI xmlns="http://www.tei-c.org/ns/1.0">'
            "<teiHeader><fileDesc><titleStmt><respStmt>"
            "<name>Meitheal Dúchas — Donncha Ó Súilleabháin</name>"
            "</respStmt></titleStmt><publicationStmt><date>2023-11-02</date>"
            "</publicationStmt></fileDesc></teiHeader>"
            '<text><body><pb n="57"/>'
            '<lb xml:id="l1" facs="60,40,640,34"/>Ċuaidh an scéalaidhe chum an tighe ag ceud solus.<lb xml:id="l2" facs="60,105,640,34"/>'
            "Ḋein sé athrughadh ar an sgeul ⁊ bhí sé fearrde.<lb xml:id="
            '"l3" facs="60,170,640,34"/>Ní raibh aoinne san mbaile roimh thitim na h-oidhche.'
            "</body></text></TEI>"
        ),
        "lines": [
            {
                "line_id": "l1",
                "line_number": 1,
                "text": "Ċuaidh an scéalaidhe chum an tighe ag ceud solus.",
                "bbox": (60, 40, 640, 34),
            },
            {
                "line_id": "l2",
                "line_number": 2,
                "text": "Ḋein sé athrughadh ar an sgeul ⁊ bhí sé fearrde.",
                "bbox": (60, 105, 640, 34),
            },
            {
                "line_id": "l3",
                "line_number": 3,
                "text": "Ní raibh aoinne san mbaile roimh thitim na h-oidhche.",
                "bbox": (60, 170, 640, 34),
            },
        ],
        "corrections": [
            {
                "correction_id": 202,
                "original_text": "chum an tige",
                "corrected_text": "chum an tighe",
                "contributor": "Donncha Ó Súilleabháin",
                "status": "approved",
                "verified": True,
                "date": "2023-11-02",
            }
        ],
    },
    {
        "school_id": "4911032",
        "entry_id": "4911032",
        "volume_number": "1075",
        "page_id": "5214408",
        "page_number": 19,
        "county": "Donegal",
        "county_ga": "Dún na nGall",
        "school_name": "Scoil Ghaoth Dobhair",
        "school_roll_number": "15201C",
        "teacher_name": "Niall Ó Dónaill",
        "collector": "Bríd Ní Ghallchóir",
        "informant": "Séamus Mac Grianna (49)",
        "location": {
            "name_ga": "Gaoth Dobhair",
            "name_en": "Gweedore",
            "latitude": 55.0517,
            "longitude": -8.2392,
            "county": "Donegal",
            "logainm_id": 14981,
            "logainm_url": "https://www.logainm.ie/14981.aspx",
        },
        "story_id": "5214408_s1",
        "title": "Oidhche Shamhna i nGaoth Dobhair",
        "language": "ga",
        "transcriber": "Meitheal Dúchas — Caitlín Ní Bhaoill",
        "transcription_date": "2024-02-19",
        "tei_xml": (
            '<TEI xmlns="http://www.tei-c.org/ns/1.0">'
            "<teiHeader><fileDesc><titleStmt><respStmt>"
            "<name>Meitheal Dúchas — Caitlín Ní Bhaoill</name>"
            "</respStmt></titleStmt><publicationStmt><date>2024-02-19</date>"
            "</publicationStmt></fileDesc></teiHeader>"
            '<text><body><pb n="19"/>'
            '<lb xml:id="l1" facs="60,40,640,34"/>Ḟuaramar sgeulta sean-aimsire ó na seanchaidhthe.<lb xml:id="l2" facs="60,105,640,34"/>'
            "Ṁúin an múinteóir Gaedhilge do na páistí uilig.<lb xml:id="
            '"l3" facs="60,170,640,34"/>Ṗill siad abhaile tar éis bliadhain fhada.'
            "</body></text></TEI>"
        ),
        "lines": [
            {
                "line_id": "l1",
                "line_number": 1,
                "text": "Ḟuaramar sgeulta sean-aimsire ó na seanchaidhthe.",
                "bbox": (60, 40, 640, 34),
            },
            {
                "line_id": "l2",
                "line_number": 2,
                "text": "Ṁúin an múinteóir Gaedhilge do na páistí uilig.",
                "bbox": (60, 105, 640, 34),
            },
            {
                "line_id": "l3",
                "line_number": 3,
                "text": "Ṗill siad abhaile tar éis bliadhain fhada.",
                "bbox": (60, 170, 640, 34),
            },
        ],
        "corrections": [
            {
                "correction_id": 303,
                "original_text": "bliadain fhada",
                "corrected_text": "bliadhain fhada",
                "contributor": "Caitlín Ní Bhaoill",
                "status": "approved",
                "verified": True,
                "date": "2024-02-19",
            }
        ],
    },
)


def filter_local_cbes_fixtures(
    county: str | None = None,
    max_items: int | None = None,
) -> list[dict[str, Any]]:
    """Filter deterministic CBES fixtures by optional county and limit."""
    items = list(LOCAL_CBES_FIXTURES)
    if county:
        needle = county.strip().lower()
        items = [
            item
            for item in items
            if needle in item["county"].lower() or needle in item["county_ga"].lower()
        ]
    if max_items is not None and max_items > 0:
        items = items[:max_items]
    return items


def render_synthetic_manuscript_png(lines: list[str], width: int = 800) -> bytes:
    """Render deterministic manuscript-like horizontal ink bands for offline HTR tests.

    Produces clear horizontal ink lines (height ~32px, width ~620px, separated by
    ~34px parchment gaps) so `LineSegmenter` horizontal projection + Otsu thresholding
    reliably crops every line without external network calls.
    """
    from PIL import Image, ImageDraw

    line_count = max(len(lines), 1)
    height = max(260, 60 + line_count * 68)
    img = Image.new("RGB", (width, height), color=(245, 238, 220))
    draw = ImageDraw.Draw(img)

    for idx, line in enumerate(lines):
        y0 = 36 + idx * 66
        text_len = max(len(line.strip()), 12)
        band_width = min(width - 120, max(260, text_len * 11))
        # Draw word-like dark ink blocks along the baseline so projection & CC both succeed
        words = line.strip().split() or ["sgeul", "gaedhilge", "duchas"]
        cursor_x = 60
        per_word_gap = 12
        total_chars = max(sum(len(w) for w in words), 1)
        usable_w = max(240, band_width - per_word_gap * max(len(words) - 1, 0))
        for w_idx, word in enumerate(words):
            word_w = max(24, int(usable_w * (len(word) / total_chars)))
            if cursor_x + word_w > width - 50:
                break
            digest = hashlib.md5(f"{idx}:{w_idx}:{word}".encode()).digest()
            # Draw dense calligraphic strokes across 28px height
            for stroke in range(0, word_w, 5):
                top_jitter = digest[stroke % len(digest)] % 5
                bot_jitter = digest[(stroke + 3) % len(digest)] % 5
                draw.rectangle(
                    [
                        cursor_x + stroke,
                        y0 + top_jitter,
                        min(cursor_x + word_w, cursor_x + stroke + 3),
                        y0 + 30 - bot_jitter,
                    ],
                    fill=(28, 22, 18),
                )
            # Horizontal baseline tie across the word
            draw.rectangle(
                [cursor_x, y0 + 12, cursor_x + word_w, y0 + 20],
                fill=(32, 25, 20),
            )
            cursor_x += word_w + per_word_gap

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _get_doras_factory() -> HttpClientFactory:
    """Get HTTP client factory for Doras GAOIS IIIF API."""
    return doras_client()


def _get_duchas_factory(api_key: str | None = None) -> HttpClientFactory:
    """Get HTTP client factory for Dúchas.ie, attaching `X-Api-Key` when available."""
    resolved_key = api_key if api_key is not None else os.getenv("GAOIS_API_KEY", "")
    factory = duchas_client()
    if resolved_key:
        factory.headers["X-Api-Key"] = resolved_key
    factory.headers.setdefault("Accept", "application/json, application/xml, text/html;q=0.9")
    return factory


def _get_iiif_image_url(
    volume_number: str,
    page_number: int,
    collection: str = "cbes",
    size: str = "full",
    quality: str = "default",
    format: str = "jpg",
) -> str:
    """Construct IIIF Image API URL for a Dúchas manuscript page on `doras.gaois.ie`."""
    identifier = f"{collection}:{volume_number}:{page_number}"
    return f"{DORAS_IIIF}/{identifier}/full/{size}/0/{quality}.{format}"


def _download_iiif_image(
    volume_number: str,
    page_number: int,
    collection: str = "cbes",
    size: str = "full",
) -> bytes | None:
    """Download manuscript page image bytes via IIIF (or synthetic PNG if `USE_LOCAL_SCRAPES`)."""
    if is_local_scrapes_enabled():
        for fix in LOCAL_CBES_FIXTURES:
            if str(fix["volume_number"]) == str(volume_number) or str(fix["page_number"]) == str(
                page_number
            ):
                return render_synthetic_manuscript_png([ln["text"] for ln in fix["lines"]])
        return render_synthetic_manuscript_png(
            ["Ḃí sgeul mór san oidhche sin.", "Tháinig sé isteach ⁊ d'inis sé sgeulta."]
        )

    url = _get_iiif_image_url(str(volume_number), int(page_number), collection, size)
    factory = _get_doras_factory()

    with factory.create_client() as client:
        try:
            response = client.get(url)
            response.raise_for_status()
            return response.content
        except Exception as e:
            logger.warning(
                "duchas_iiif_error",
                volume=volume_number,
                page=page_number,
                error=str(e),
            )
            return None


def _fetch_meitheal_corrections(
    volume_number: str,
    page_id: str,
) -> list[dict[str, Any]]:
    """Fetch crowdsourced corrections from Meitheal Dúchas."""
    if is_local_scrapes_enabled():
        for fix in LOCAL_CBES_FIXTURES:
            if str(fix["volume_number"]) == str(volume_number) or str(fix["page_id"]) == str(
                page_id
            ):
                return [
                    {
                        "correction_id": c["correction_id"],
                        "original_text": c["original_text"],
                        "corrected_text": c["corrected_text"],
                        "contributor": c["contributor"],
                        "date": c["date"],
                        "status": c["status"],
                        "verified": c["verified"],
                    }
                    for c in fix["corrections"]
                ]
        return []

    corrections: list[dict[str, Any]] = []
    factory = _get_duchas_factory()
    path = f"/meitheal/corrections/{volume_number}/{page_id}"

    with factory.create_client() as client:
        try:
            response = client.get(path)
            response.raise_for_status()
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(response.text, "html.parser")

            for idx, correction in enumerate(soup.select(".correction-item, .edit-item"), 1):
                orig_el = correction.select_one(".original")
                corr_el = correction.select_one(".corrected")
                contrib_el = correction.select_one(".contributor")
                date_el = correction.select_one(".date")
                classes = correction.get("class") or []
                is_approved = "approved" in classes
                corrections.append(
                    {
                        "correction_id": int(correction.get("data-correction-id", idx)),
                        "original_text": orig_el.get_text(strip=True) if orig_el else "",
                        "corrected_text": corr_el.get_text(strip=True) if corr_el else "",
                        "contributor": contrib_el.get_text(strip=True) if contrib_el else "",
                        "date": date_el.get_text(strip=True) if date_el else "",
                        "status": "approved" if is_approved else "pending",
                        "verified": is_approved,
                    }
                )
        except Exception as e:
            logger.warning(
                "meitheal_corrections_error",
                volume=volume_number,
                page=page_id,
                error=str(e),
            )

    return corrections


def _first_not_none(*elements: ET.Element | None) -> ET.Element | None:
    for elem in elements:
        if elem is not None:
            return elem
    return None


def _extract_tei_header_metadata(xml_content: str) -> tuple[str, str]:
    """Extract `(transcriber, transcription_date)` from a TEI header when available."""
    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError:
        return "", ""

    ns = "{http://www.tei-c.org/ns/1.0}"
    name_el = _first_not_none(
        root.find(f".//{ns}respStmt/{ns}name"),
        root.find(".//respStmt/name"),
        root.find(f".//{ns}editor"),
        root.find(".//editor"),
    )
    date_el = _first_not_none(
        root.find(f".//{ns}publicationStmt/{ns}date"),
        root.find(".//publicationStmt/date"),
        root.find(f".//{ns}date"),
        root.find(".//date"),
    )
    transcriber = (name_el.text or "").strip() if name_el is not None else ""
    trans_date = (date_el.text or date_el.get("when", "") or "").strip() if date_el is not None else ""
    return transcriber, trans_date


def _parse_bbox_attr(raw: str | None) -> tuple[int, int, int, int] | None:
    """Parse `x,y,w,h` or `#xywh=x,y,w,h` attribute into a 4-int tuple."""
    if not raw:
        return None
    cleaned = raw.strip()
    if "xywh=" in cleaned:
        cleaned = cleaned.split("xywh=", 1)[1]
    parts = [p.strip() for p in cleaned.split(",")]
    if len(parts) == 4:
        try:
            return (int(float(parts[0])), int(float(parts[1])), int(float(parts[2])), int(float(parts[3])))
        except ValueError:
            return None
    return None


def _parse_tei_transcription(xml_content: str) -> list[TranscriptionLine]:
    """Parse TEI-XML transcription into `TranscriptionLine` objects.

    Handles `<lb/>` line breaks (including `xml:id`, `id`, `bbox`, and `facs` coords),
    `<pb/>` page breaks, `<gap/>`, `<unclear>`, and `<corr>`.
    """
    lines: list[TranscriptionLine] = []
    if not xml_content or not xml_content.strip():
        return lines

    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError:
        text = re.sub(r"<[^>]+>", "\n", xml_content)
        for i, line in enumerate(text.split("\n"), 1):
            stripped = line.strip()
            if stripped:
                lines.append(
                    TranscriptionLine(
                        line_id=f"line_{i:04d}",
                        line_number=i,
                        text=stripped,
                    )
                )
        return lines

    ns = "{http://www.tei-c.org/ns/1.0}"
    xml_id_attr = "{http://www.w3.org/XML/1998/namespace}id"

    # Build optional zone map from <facsimile><surface><zone xml:id="..." ulx=... uly=... lrx=... lry=.../>
    zones: dict[str, tuple[int, int, int, int]] = {}
    for zone in list(root.findall(f".//{ns}zone")) + list(root.findall(".//zone")):
        zid = zone.get(xml_id_attr) or zone.get("id")
        if zid:
            try:
                ulx = int(float(zone.get("ulx", "0")))
                uly = int(float(zone.get("uly", "0")))
                lrx = int(float(zone.get("lrx", "0")))
                lry = int(float(zone.get("lry", "0")))
                if lrx > ulx and lry > uly:
                    zones[zid] = (ulx, uly, lrx - ulx, lry - uly)
            except ValueError:
                pass

    body = root.find(f".//{ns}body")
    if body is None:
        body = root.find(".//body")
    if body is None:
        body = root

    current_tokens: list[str] = []
    line_number = 1
    current_line_id = ""
    current_bbox: tuple[int, int, int, int] | None = None

    def flush_line() -> None:
        nonlocal current_tokens, line_number, current_line_id, current_bbox
        joined = " ".join(tok for tok in current_tokens if tok).strip()
        if joined:
            lines.append(
                TranscriptionLine(
                    line_id=current_line_id or f"line_{line_number:04d}",
                    line_number=line_number,
                    text=joined,
                    bbox=current_bbox,
                )
            )
            line_number += 1
        current_tokens = []
        current_line_id = ""
        current_bbox = None

    def resolve_elem_bbox(elem: ET.Element) -> tuple[int, int, int, int] | None:
        direct = _parse_bbox_attr(elem.get("bbox"))
        if direct is not None:
            return direct
        facs = elem.get("facs")
        if facs:
            zone_key = facs.lstrip("#")
            if zone_key in zones:
                return zones[zone_key]
            parsed = _parse_bbox_attr(facs)
            if parsed is not None:
                return parsed
        return None

    def process_element(elem: ET.Element) -> None:
        nonlocal current_line_id, current_bbox

        tag = elem.tag
        if tag in (f"{ns}lb", "lb"):
            flush_line()
            current_line_id = elem.get(xml_id_attr) or elem.get("id") or ""
            current_bbox = resolve_elem_bbox(elem)
        elif tag in (f"{ns}pb", "pb"):
            flush_line()
        elif tag in (f"{ns}gap", "gap"):
            current_tokens.append("[...]")
        elif tag in (f"{ns}unclear", "unclear"):
            unclear_text = "".join(elem.itertext()).strip()
            if unclear_text:
                current_tokens.append(f"[{unclear_text}?]")
            if elem.tail and elem.tail.strip():
                current_tokens.append(elem.tail.strip())
            return
        elif tag in (f"{ns}l", "l", f"{ns}ab", "ab", f"{ns}p", "p") and not current_tokens:
            current_line_id = elem.get(xml_id_attr) or elem.get("id") or current_line_id
            current_bbox = resolve_elem_bbox(elem) or current_bbox

        if elem.text and elem.text.strip():
            current_tokens.append(elem.text.strip())

        for child in elem:
            process_element(child)

        if tag in (f"{ns}l", "l"):
            flush_line()

        if elem.tail and elem.tail.strip():
            current_tokens.append(elem.tail.strip())

    process_element(body)
    flush_line()
    return lines


def _fetch_page_transcription(
    volume_number: str,
    page_id: str,
    collection: str = "cbes",
) -> PageTranscription | None:
    """Fetch transcription for a specific Dúchas page (TEI-XML -> HTML -> offline fixture)."""
    if is_local_scrapes_enabled():
        for fix in LOCAL_CBES_FIXTURES:
            if str(fix["page_id"]) == str(page_id) or str(fix["volume_number"]) == str(
                volume_number
            ):
                parsed_lines = _parse_tei_transcription(fix["tei_xml"])
                transcriber, trans_date = _extract_tei_header_metadata(fix["tei_xml"])
                return PageTranscription(
                    page_id=str(page_id),
                    volume_number=str(volume_number),
                    page_number=int(fix["page_number"]),
                    lines=parsed_lines,
                    full_text="\n".join(line.text for line in parsed_lines),
                    transcriber=transcriber or fix.get("transcriber", ""),
                    transcription_date=trans_date or fix.get("transcription_date", ""),
                    raw_xml=fix["tei_xml"],
                )
        return None

    factory = _get_duchas_factory()

    with factory.create_client() as client:
        # 1. Try Gaois REST API v0.6 page endpoint when available
        api_path = f"/api/v0.6/{collection}/{page_id}"
        try:
            api_resp = client.get(api_path)
            if api_resp.status_code == 200 and "json" in api_resp.headers.get("content-type", ""):
                payload = api_resp.json()
                text_val = (
                    payload.get("transcript")
                    or payload.get("transcription")
                    or payload.get("text")
                    or ""
                )
                if isinstance(text_val, dict):
                    text_val = text_val.get("text", "")
                if text_val:
                    lines = [
                        TranscriptionLine(
                            line_id=f"line_{idx:04d}",
                            line_number=idx,
                            text=ln.strip(),
                        )
                        for idx, ln in enumerate(str(text_val).splitlines(), 1)
                        if ln.strip()
                    ]
                    return PageTranscription(
                        page_id=str(page_id),
                        volume_number=str(volume_number),
                        page_number=int(payload.get("pageNumber") or (page_id if str(page_id).isdigit() else 0)),
                        lines=lines,
                        full_text="\n".join(ln.text for ln in lines),
                        transcriber=str(payload.get("transcriber", "")),
                        transcription_date=str(payload.get("modifiedAt") or payload.get("transcriptionDate") or ""),
                        raw_xml="",
                    )
        except Exception as e:
            logger.debug("duchas_api_v06_page_fallback", volume=volume_number, page=page_id, error=str(e))

        # 2. Try TEI-XML endpoint
        xml_path = f"/xml/{collection}/{volume_number}/pages/{page_id}"
        try:
            response = client.get(xml_path)
            response.raise_for_status()
            lines = _parse_tei_transcription(response.text)
            transcriber, trans_date = _extract_tei_header_metadata(response.text)
            return PageTranscription(
                page_id=str(page_id),
                volume_number=str(volume_number),
                page_number=int(page_id) if str(page_id).isdigit() else 0,
                lines=lines,
                full_text="\n".join(line.text for line in lines),
                transcriber=transcriber,
                transcription_date=trans_date,
                raw_xml=response.text,
            )
        except Exception as e:
            logger.debug(
                "duchas_xml_fallback",
                volume=volume_number,
                page=page_id,
                error=str(e),
            )

        # 3. Fallback: HTML page
        html_path = f"/en/{collection}/{volume_number}/{page_id}"
        try:
            response = client.get(html_path)
            response.raise_for_status()
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(response.text, "html.parser")
            trans_div = soup.select_one(".transcription, .page-text, #transcription")
            if trans_div:
                raw_lines = [ln.strip() for ln in trans_div.get_text("\n").split("\n") if ln.strip()]
                lines = [
                    TranscriptionLine(
                        line_id=f"line_{i:04d}",
                        line_number=i,
                        text=line,
                    )
                    for i, line in enumerate(raw_lines, 1)
                ]
                transcriber_el = soup.select_one(".transcriber, .contributor")
                date_el = soup.select_one(".transcription-date, time")
                return PageTranscription(
                    page_id=str(page_id),
                    volume_number=str(volume_number),
                    page_number=int(page_id) if str(page_id).isdigit() else 0,
                    lines=lines,
                    full_text="\n".join(raw_lines),
                    transcriber=transcriber_el.get_text(strip=True) if transcriber_el else "",
                    transcription_date=date_el.get_text(strip=True) if date_el else "",
                    raw_xml="",
                )
        except Exception as e:
            logger.warning(
                "duchas_transcription_error",
                volume=volume_number,
                page=page_id,
                error=str(e),
            )

    return None


__all__ = [
    "DORAS_IIIF",
    "DUCHAS_API_V06",
    "DUCHAS_BASE",
    "LOCAL_CBES_FIXTURES",
    "MEITHEAL_BASE",
    "PageTranscription",
    "TranscriptionLine",
    "_download_iiif_image",
    "_fetch_meitheal_corrections",
    "_fetch_page_transcription",
    "_get_doras_factory",
    "_get_duchas_factory",
    "_get_iiif_image_url",
    "_parse_tei_transcription",
    "filter_local_cbes_fixtures",
    "is_local_scrapes_enabled",
    "render_synthetic_manuscript_png",
]
