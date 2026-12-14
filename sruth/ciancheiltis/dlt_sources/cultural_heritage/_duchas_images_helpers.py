"""Shared helpers for `ciancheiltis.dlt_sources.cultural_heritage.duchas_images`."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any
from xml.etree import ElementTree as ET

import structlog

from ..common._http_factories import doras_client, duchas_client

logger = structlog.get_logger(__name__)

DORAS_IIIF = "https://doras.gaois.ie/islandora/object"
DUCHAS_BASE = "https://www.duchas.ie"
MEITHEAL_BASE = "https://www.duchas.ie/meitheal"


@dataclass
class TranscriptionLine:
    """Single transcribed line from a Dúchas manuscript page with optional bounding box."""

    line_number: int = 0
    text: str = ""
    x: int | None = None
    y: int | None = None
    width: int | None = None
    height: int | None = None
    line_id: str = ""
    bbox: tuple[int, int, int, int] | None = None

    def __post_init__(self) -> None:
        if not self.line_id and self.line_number:
            self.line_id = f"line_{self.line_number}"
        if self.bbox is not None and self.x is None:
            self.x, self.y, self.width, self.height = self.bbox
        elif self.bbox is None and all(
            v is not None for v in (self.x, self.y, self.width, self.height)
        ):
            self.bbox = (
                int(self.x),  # type: ignore[arg-type]
                int(self.y),  # type: ignore[arg-type]
                int(self.width),  # type: ignore[arg-type]
                int(self.height),  # type: ignore[arg-type]
            )


@dataclass
class PageTranscription:
    """Transcribed Dúchas manuscript page with line-level geometry and provenance."""

    page_id: str = ""
    volume_number: str = ""
    page_number: int = 0
    lines: list[TranscriptionLine] = field(default_factory=list)
    full_text: str = ""
    transcriber: str = ""
    transcription_date: str = ""


def _get_doras_factory():
    """Get HTTP client factory for Doras GAOIS IIIF API."""
    return doras_client()


def _get_duchas_factory():
    """Get HTTP client factory for Dúchas.ie."""
    return duchas_client()


def _get_iiif_image_url(
    volume_number: str,
    page_number: int,
    collection: str = "cbes",
    size: str = "full",
    quality: str = "default",
    format: str = "jpg",
) -> str:
    """Construct IIIF image URL for a manuscript page."""
    identifier = f"{collection}:{volume_number}:{page_number}"
    return f"{DORAS_IIIF}/{identifier}/full/{size}/0/{quality}.{format}"


def _download_iiif_image(
    volume_number: str,
    page_number: int,
    collection: str = "cbes",
    size: str = "full",
) -> bytes | None:
    """Download manuscript page image via IIIF."""
    url = _get_iiif_image_url(volume_number, page_number, collection, size)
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
    corrections: list[dict[str, Any]] = []
    factory = _get_duchas_factory()
    path = f"/meitheal/corrections/{volume_number}/{page_id}"

    with factory.create_client() as client:
        try:
            response = client.get(path)
            response.raise_for_status()
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(response.text, "html.parser")
            for correction in soup.select(".correction-item, .edit-item"):
                orig_el = correction.select_one(".original")
                corr_el = correction.select_one(".corrected")
                contrib_el = correction.select_one(".contributor")
                date_el = correction.select_one(".date")
                corrections.append(
                    {
                        "original_text": orig_el.get_text(strip=True) if orig_el else None,
                        "corrected_text": corr_el.get_text(strip=True) if corr_el else None,
                        "contributor": contrib_el.get_text(strip=True) if contrib_el else None,
                        "date": date_el.get_text(strip=True) if date_el else None,
                        "status": (
                            "approved"
                            if "approved" in (correction.get("class") or [])
                            else "pending"
                        ),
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


def _parse_bbox_attrs(elem: ET.Element) -> tuple[int | None, int | None, int | None, int | None]:
    """Extract optional pixel bounding-box attributes (`ulx`/`uly`/`lrx`/`lry` or `x`/`y`/`w`/`h`)."""
    if "x" in elem.attrib and "y" in elem.attrib:
        try:
            return (
                int(elem.attrib["x"]),
                int(elem.attrib["y"]),
                int(elem.attrib.get("width", elem.attrib.get("w", 0))),
                int(elem.attrib.get("height", elem.attrib.get("h", 0))),
            )
        except ValueError:
            return (None, None, None, None)
    if "ulx" in elem.attrib and "uly" in elem.attrib:
        try:
            ulx = int(elem.attrib["ulx"])
            uly = int(elem.attrib["uly"])
            lrx = int(elem.attrib.get("lrx", ulx))
            lry = int(elem.attrib.get("lry", uly))
            return (ulx, uly, max(0, lrx - ulx), max(0, lry - uly))
        except ValueError:
            return (None, None, None, None)
    return (None, None, None, None)


def _parse_tei_transcription(xml_content: str) -> list[TranscriptionLine]:
    """Parse TEI-XML transcription into `TranscriptionLine` records."""
    lines: list[TranscriptionLine] = []

    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError:
        text = re.sub(r"<[^>]+>", "\n", xml_content)
        for i, line in enumerate(text.split("\n"), 1):
            cleaned = line.strip()
            if cleaned:
                lines.append(TranscriptionLine(line_number=i, text=cleaned))
        return lines

    body = root.find(".//{http://www.tei-c.org/ns/1.0}body")
    if body is None:
        body = root.find(".//body")
    if body is None:
        body = root

    current_line: list[str] = []
    current_bbox: tuple[int | None, int | None, int | None, int | None] = (None, None, None, None)
    line_number = 1

    def flush_line() -> None:
        nonlocal current_line, current_bbox, line_number
        if current_line:
            joined = " ".join(part for part in current_line if part).strip()
            if joined:
                x, y, w, h = current_bbox
                lines.append(
                    TranscriptionLine(
                        line_number=line_number,
                        text=joined,
                        x=x,
                        y=y,
                        width=w,
                        height=h,
                    )
                )
                line_number += 1
            current_line = []
            current_bbox = (None, None, None, None)

    def process_element(elem: ET.Element) -> None:
        nonlocal current_bbox, line_number

        if elem.tag in ("{http://www.tei-c.org/ns/1.0}lb", "lb"):
            flush_line()
            current_bbox = _parse_bbox_attrs(elem)
        elif elem.tag in ("{http://www.tei-c.org/ns/1.0}pb", "pb"):
            flush_line()
            line_number = 1
        elif elem.tag in ("{http://www.tei-c.org/ns/1.0}gap", "gap"):
            current_line.append("[...]")
        elif elem.tag in ("{http://www.tei-c.org/ns/1.0}unclear", "unclear"):
            unclear_text = "".join(elem.itertext()).strip()
            if unclear_text:
                current_line.append(f"[{unclear_text}?]")
            if elem.tail and elem.tail.strip():
                current_line.append(elem.tail.strip())
            return

        if elem.text and elem.text.strip():
            current_line.append(elem.text.strip())

        for child in elem:
            process_element(child)

        if elem.tail and elem.tail.strip():
            current_line.append(elem.tail.strip())

    process_element(body)
    flush_line()
    return lines


def _fetch_page_transcription(
    volume_number: str,
    page_id: str,
    collection: str = "cbes",
) -> PageTranscription | None:
    """Fetch transcription for a specific page via TEI-XML with HTML fallback."""
    factory = _get_duchas_factory()

    with factory.create_client() as client:
        xml_path = f"/xml/{collection}/{volume_number}/pages/{page_id}"
        try:
            response = client.get(xml_path)
            response.raise_for_status()
            lines = _parse_tei_transcription(response.text)
            return PageTranscription(
                page_id=page_id,
                volume_number=volume_number,
                page_number=int(page_id) if page_id.isdigit() else 0,
                lines=lines,
                full_text="\n".join(line.text for line in lines),
                transcriber="Meitheal Dúchas TEI",
                transcription_date="",
            )
        except Exception as e:
            logger.debug(
                "duchas_xml_fallback",
                volume=volume_number,
                page=page_id,
                error=str(e),
            )

        html_path = f"/en/{collection}/{volume_number}/{page_id}"
        try:
            response = client.get(html_path)
            response.raise_for_status()
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(response.text, "html.parser")
            trans_div = soup.select_one(".transcription, .page-text, #transcription")
            if trans_div:
                text = trans_div.get_text("\n", strip=True)
                lines = [
                    TranscriptionLine(line_number=i + 1, text=line.strip())
                    for i, line in enumerate(text.split("\n"))
                    if line.strip()
                ]
                return PageTranscription(
                    page_id=page_id,
                    volume_number=volume_number,
                    page_number=int(page_id) if page_id.isdigit() else 0,
                    lines=lines,
                    full_text=text,
                    transcriber="Meitheal Dúchas HTML",
                    transcription_date="",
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
    "DUCHAS_BASE",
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
]
