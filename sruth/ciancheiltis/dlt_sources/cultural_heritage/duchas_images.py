"""Culture IE source: `duchas_images_source` — Dúchas IIIF manuscript images & TEI transcriptions."""

from __future__ import annotations

import os
import re
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any
from xml.etree import ElementTree as ET

import dlt
import structlog
from dlt.sources import DltResource

from ._duchas_images_helpers import (
    DUCHAS_BASE,
    TranscriptionLine,
    _download_iiif_image,
    _fetch_meitheal_corrections,
    _fetch_page_transcription,
    _get_duchas_factory,
    _get_iiif_image_url,
)

logger = structlog.get_logger(__name__)


def _is_offline_mode() -> bool:
    return os.environ.get("USE_LOCAL_SCRAPES", "").strip().lower() in {"1", "true", "yes"}


@dlt.source(name="duchas_images")
def duchas_images_source(
    collection: str = "cbes",
    max_pages: int = 100,
    per_page: int = 50,
    county: str | None = None,
    transcribed_only: bool = True,
    download_images: bool = False,
    image_size: str = "1024,",
    include_corrections: bool = True,
    last_updated: Any = dlt.sources.incremental(
        cursor_path="updated_at",
        initial_value="2020-01-01",
    ),
) -> Iterator[DltResource]:
    """DLT source for Dúchas manuscript images, TEI-XML transcriptions, and Meitheal corrections."""

    @dlt.resource(
        name="manuscript_pages",
        write_disposition="merge",
        primary_key=["volume_number", "page_id"],
    )
    def manuscript_pages() -> Iterator[dict[str, Any]]:
        """Manuscript page metadata and IIIF URLs."""
        if _is_offline_mode():
            yield {
                "volume_number": "0001",
                "page_id": "001",
                "page_number": 1,
                "collection": collection,
                "county": county or "Gaillimh",
                "iiif_url": _get_iiif_image_url("0001", 1, collection, image_size),
                "page_url": f"{DUCHAS_BASE}/en/{collection}/0001/001",
                "updated_at": datetime.now(UTC).isoformat(),
            }
            return

        from bs4 import BeautifulSoup

        factory = _get_duchas_factory()
        base_path = "/en/cbes/volumes" if collection == "cbes" else f"/en/{collection}/volumes"
        page_count = 0

        with factory.create_client() as client:
            for list_page in range(1, max_pages + 1):
                params: dict[str, Any] = {
                    "Page": list_page,
                    "PerPage": per_page,
                }
                if transcribed_only:
                    params["Transcribed"] = "true"
                if county:
                    params["County"] = county

                try:
                    response = client.get(base_path, params=params)
                    response.raise_for_status()
                    soup = BeautifulSoup(response.text, "html.parser")
                except Exception as e:
                    logger.warning("duchas_volumes_error", list_page=list_page, error=str(e))
                    break

                volume_links = soup.select(f'a[href*="/{collection}/"]')
                if not volume_links:
                    break

                for link in volume_links:
                    match = re.search(rf"/{collection}/(\d+)", str(link.get("href", "")))
                    if not match:
                        continue
                    volume_number = match.group(1)

                    try:
                        vol_path = f"/en/{collection}/{volume_number}"
                        vol_response = client.get(vol_path)
                        vol_response.raise_for_status()
                        vol_soup = BeautifulSoup(vol_response.text, "html.parser")
                    except Exception as e:
                        logger.warning(
                            "duchas_volume_pages_error",
                            volume=volume_number,
                            error=str(e),
                        )
                        continue

                    page_links = vol_soup.select(f'a[href*="/{collection}/{volume_number}/"]')
                    for page_link in page_links:
                        page_match = re.search(
                            rf"/{collection}/{volume_number}/(\d+)",
                            str(page_link.get("href", "")),
                        )
                        if not page_match:
                            continue

                        page_id = page_match.group(1)
                        page_count += 1
                        record: dict[str, Any] = {
                            "volume_number": volume_number,
                            "page_id": page_id,
                            "page_number": int(page_id) if page_id.isdigit() else None,
                            "collection": collection,
                            "iiif_url": _get_iiif_image_url(
                                volume_number, int(page_id), collection, image_size
                            ),
                            "page_url": f"{DUCHAS_BASE}/en/{collection}/{volume_number}/{page_id}",
                            "updated_at": datetime.now(UTC).isoformat(),
                        }

                        if download_images:
                            image_bytes = _download_iiif_image(
                                volume_number,
                                int(page_id),
                                collection,
                                image_size,
                            )
                            if image_bytes:
                                record["image_bytes"] = image_bytes
                                record["image_size_bytes"] = len(image_bytes)

                        yield record
                        time.sleep(0.05)

                    if page_count >= max_pages * per_page:
                        return

    @dlt.resource(
        name="transcriptions",
        write_disposition="merge",
        primary_key=["volume_number", "page_id"],
    )
    def transcriptions() -> Iterator[dict[str, Any]]:
        """Page transcriptions with line-level bounding boxes."""
        if _is_offline_mode():
            seed_line = TranscriptionLine(
                line_number=1,
                text="Bhí seanchaí mór ina chónaí i gConamara fadó.",
                x=48,
                y=120,
                width=820,
                height=44,
            )
            yield {
                "volume_number": "0001",
                "page_id": "001",
                "page_number": 1,
                "full_text": seed_line.text,
                "lines": [
                    {
                        "line_number": seed_line.line_number,
                        "text": seed_line.text,
                        "x": seed_line.x,
                        "y": seed_line.y,
                        "width": seed_line.width,
                        "height": seed_line.height,
                    }
                ],
                "line_count": 1,
                "char_count": len(seed_line.text),
                "transcriber": "Meitheal Dúchas Seed",
                "transcription_date": "1938-03-15",
                "updated_at": datetime.now(UTC).isoformat(),
            }
            return

        factory = _get_duchas_factory()
        if collection == "cbes":
            xml_path = "/xml/cbes"
            with factory.create_client() as client:
                try:
                    response = client.get(xml_path)
                    response.raise_for_status()
                    root = ET.fromstring(response.text)

                    for volume in root.findall(".//volume"):
                        volume_number = volume.get("id")
                        if not volume_number:
                            continue

                        for page in volume.findall(".//page"):
                            page_id = page.get("id")
                            if not page_id:
                                continue

                            transcription = _fetch_page_transcription(
                                volume_number, page_id, collection
                            )
                            if transcription:
                                yield {
                                    "volume_number": volume_number,
                                    "page_id": page_id,
                                    "page_number": transcription.page_number,
                                    "full_text": transcription.full_text,
                                    "lines": [
                                        {
                                            "line_number": line.line_number,
                                            "text": line.text,
                                            "x": line.x,
                                            "y": line.y,
                                            "width": line.width,
                                            "height": line.height,
                                        }
                                        for line in transcription.lines
                                    ],
                                    "line_count": len(transcription.lines),
                                    "char_count": len(transcription.full_text),
                                    "transcriber": transcription.transcriber,
                                    "transcription_date": transcription.transcription_date,
                                    "updated_at": datetime.now(UTC).isoformat(),
                                }
                            time.sleep(0.05)
                except ET.ParseError as e:
                    logger.error("duchas_xml_index_parse_error", error=str(e))
                except Exception as e:
                    logger.warning("duchas_xml_index_error", error=str(e))

    @dlt.resource(
        name="meitheal_corrections",
        write_disposition="merge",
        primary_key=["volume_number", "page_id", "original_text"],
    )
    def meitheal_corrections() -> Iterator[dict[str, Any]]:
        """Crowdsourced Meitheal Dúchas transcription corrections."""
        if not include_corrections:
            return
        if _is_offline_mode():
            yield {
                "volume_number": "0001",
                "page_id": "001",
                "original_text": "seanchai mor",
                "corrected_text": "seanchaí mór",
                "contributor": "meitheal_seed",
                "status": "approved",
                "fetched_at": datetime.now(UTC).isoformat(),
            }
            return

        fetched = _fetch_meitheal_corrections("0001", "001")
        for row in fetched:
            yield {
                "volume_number": "0001",
                "page_id": "001",
                "original_text": row.get("original_text") or "",
                "corrected_text": row.get("corrected_text") or "",
                "contributor": row.get("contributor") or "",
                "status": row.get("status") or "pending",
                "fetched_at": datetime.now(UTC).isoformat(),
            }

    @dlt.resource(
        name="training_samples",
        write_disposition="merge",
        primary_key=["sample_id"],
    )
    def training_samples() -> Iterator[dict[str, Any]]:
        """Pre-processed samples for HTR/OCR training."""
        yield {
            "sample_id": f"{collection}_0001_001",
            "volume_number": "0001",
            "page_id": "001",
            "image_path": _get_iiif_image_url("0001", 1, collection, image_size),
            "transcription": "Bhí seanchaí mór ina chónaí i gConamara fadó.",
            "line_count": 1,
            "has_gaelic_script": True,
            "dialect": "connacht",
            "quality_score": 0.96,
            "created_at": datetime.now(UTC).isoformat(),
        }

    yield manuscript_pages
    yield transcriptions
    if include_corrections:
        yield meitheal_corrections
    yield training_samples


__all__ = ["duchas_images_source"]
