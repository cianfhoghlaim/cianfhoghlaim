"""
Culture IE source: `duchas_images_source` (`duchas_corpus.py`).

DLT `@dlt.source` for Dúchas.ie manuscript page images (via Doras Gaois IIIF),
TEI-XML line transcriptions, Meitheal Dúchas crowdsourced corrections, and
joined HTR training samples. Supports deterministic `USE_LOCAL_SCRAPES=true`
Bailiúchán na Scol (`cbes`) offline fixtures and records lineage via
`RunLineageRecorder`.
"""

from __future__ import annotations

import contextlib
import hashlib
import re
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any
from xml.etree import ElementTree as ET

import dlt
import structlog
from dlt.sources import DltResource

with contextlib.suppress(ImportError):
    from dlt.sources.incremental import Incremental

from observability.run_lineage import RunLineageRecorder

from ._duchas_corpus_helpers import (
    DUCHAS_BASE,
    _download_iiif_image,
    _fetch_meitheal_corrections,
    _fetch_page_transcription,
    _get_duchas_factory,
    _get_iiif_image_url,
    _parse_tei_transcription,
    filter_local_cbes_fixtures,
    is_local_scrapes_enabled,
    render_synthetic_manuscript_png,
)

logger = structlog.get_logger(__name__)

_GAELIC_PUNCTUM_CHARS = frozenset("ḃċḋḟġṁṗṡṫḂĊḊḞĠṀṖṠṪ⁊")


def _detect_dialect(county: str) -> str:
    c = (county or "").lower()
    if any(k in c for k in ("galway", "gaillimh", "mayo", "maigh eo", "roscommon")):
        return "connacht"
    if any(k in c for k in ("kerry", "ciarraí", "cork", "corcaigh", "waterford", "clare")):
        return "munster"
    if any(k in c for k in ("donegal", "dún na ngall")):
        return "ulster"
    return "general"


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
    use_local_scrapes: bool | None = None,
    last_updated: Incremental[str] = dlt.sources.incremental(  # noqa: B008
        cursor_path="updated_at",
        initial_value="2020-01-01",
    ),
) -> Iterator[DltResource]:
    """
    DLT source for Dúchas manuscript images, TEI-XML transcriptions, Meitheal
    corrections, and HTR training samples.
    """
    local_mode = is_local_scrapes_enabled(use_local_scrapes)

    @dlt.resource(
        name="manuscript_pages",
        write_disposition="merge",
        primary_key=["volume_number", "page_id"],
    )
    def manuscript_pages() -> Iterator[dict[str, Any]]:
        """Manuscript page metadata and optional IIIF images."""
        t0 = time.monotonic()
        emitted = 0

        if local_mode:
            fixtures = filter_local_cbes_fixtures(county=county, max_items=max_pages)
            for fix in fixtures:
                vol = str(fix["volume_number"])
                pid = str(fix["page_id"])
                pnum = int(fix["page_number"])
                record: dict[str, Any] = {
                    "volume_number": vol,
                    "page_id": pid,
                    "page_number": pnum,
                    "collection": collection,
                    "county": fix["county"],
                    "school_name": fix["school_name"],
                    "iiif_url": _get_iiif_image_url(vol, pnum, collection, image_size),
                    "page_url": f"{DUCHAS_BASE}/en/{collection}/{vol}/{pid}",
                    "updated_at": datetime.now(UTC).isoformat(),
                }
                if download_images:
                    img_bytes = render_synthetic_manuscript_png([ln["text"] for ln in fix["lines"]])
                    record["image_bytes"] = img_bytes
                    record["image_size_bytes"] = len(img_bytes)
                emitted += 1
                yield record
            RunLineageRecorder().record_file_processing(
                pipeline_stage="duchas_manuscript_pages",
                source_path=f"local://duchas/{collection}/manuscript_pages",
                source_sha256=hashlib.sha256(f"{collection}:{emitted}".encode()).hexdigest(),
                jurisdiction="IE",
                subject_slug="gaeilge",
                converter_or_structured_fn="dlt_sources.cultural_heritage.duchas_corpus",
                duration_ms=(time.monotonic() - t0) * 1000.0,
                output_table="duchas_images.manuscript_pages",
                rows_emitted=emitted,
            )
            return

        from bs4 import BeautifulSoup

        factory = _get_duchas_factory()
        base_path = "/en/cbes/volumes" if collection == "cbes" else f"/en/{collection}/volumes"
        page_count = 0

        with factory.create_client() as client:
            for list_page in range(1, max_pages + 1):
                params: dict[str, Any] = {"Page": list_page, "PerPage": per_page}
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
                    match = re.search(rf"/{collection}/(\d+)", link.get("href", ""))
                    if not match:
                        continue
                    volume_number = match.group(1)

                    try:
                        vol_response = client.get(f"/en/{collection}/{volume_number}")
                        vol_response.raise_for_status()
                        vol_soup = BeautifulSoup(vol_response.text, "html.parser")
                    except Exception as e:
                        logger.warning("duchas_volume_pages_error", volume=volume_number, error=str(e))
                        continue

                    page_links = vol_soup.select(f'a[href*="/{collection}/{volume_number}/"]')
                    for page_link in page_links:
                        page_match = re.search(
                            rf"/{collection}/{volume_number}/(\d+)",
                            page_link.get("href", ""),
                        )
                        if not page_match:
                            continue

                        page_id = page_match.group(1)
                        page_num = int(page_id) if page_id.isdigit() else 0
                        page_count += 1

                        record = {
                            "volume_number": volume_number,
                            "page_id": page_id,
                            "page_number": page_num or None,
                            "collection": collection,
                            "county": county or "",
                            "iiif_url": _get_iiif_image_url(
                                volume_number, page_num, collection, image_size
                            ),
                            "page_url": f"{DUCHAS_BASE}/en/{collection}/{volume_number}/{page_id}",
                            "updated_at": datetime.now(UTC).isoformat(),
                        }

                        if download_images:
                            image_bytes = _download_iiif_image(
                                volume_number, page_num, collection, image_size
                            )
                            if image_bytes:
                                record["image_bytes"] = image_bytes
                                record["image_size_bytes"] = len(image_bytes)

                        yield record
                        if page_count >= max_pages * per_page:
                            return

    @dlt.resource(
        name="transcriptions",
        write_disposition="merge",
        primary_key=["volume_number", "page_id"],
    )
    def transcriptions() -> Iterator[dict[str, Any]]:
        """Page transcriptions with line breaks and synced coordinates."""
        if local_mode:
            fixtures = filter_local_cbes_fixtures(county=county, max_items=max_pages)
            for fix in fixtures:
                parsed_lines = _parse_tei_transcription(fix["tei_xml"])
                full_text = "\n".join(ln.text for ln in parsed_lines)
                yield {
                    "volume_number": str(fix["volume_number"]),
                    "page_id": str(fix["page_id"]),
                    "page_number": int(fix["page_number"]),
                    "county": fix["county"],
                    "full_text": full_text,
                    "lines": [
                        {
                            "line_id": line.line_id,
                            "line_number": line.line_number,
                            "text": line.text,
                            "x": line.x,
                            "y": line.y,
                            "width": line.width,
                            "height": line.height,
                        }
                        for line in parsed_lines
                    ],
                    "line_count": len(parsed_lines),
                    "char_count": len(full_text),
                    "transcriber": fix["transcriber"],
                    "transcription_date": fix["transcription_date"],
                    "updated_at": datetime.now(UTC).isoformat(),
                }
            return

        factory = _get_duchas_factory()
        if collection == "cbes":
            with factory.create_client() as client:
                try:
                    response = client.get("/xml/cbes")
                    response.raise_for_status()
                    root = ET.fromstring(response.text)

                    emitted = 0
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
                                emitted += 1
                                yield {
                                    "volume_number": volume_number,
                                    "page_id": page_id,
                                    "page_number": transcription.page_number,
                                    "full_text": transcription.full_text,
                                    "lines": [
                                        {
                                            "line_id": line.line_id,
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
                                if emitted >= max_pages * per_page:
                                    return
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
        """Verified crowdsourced transcription corrections from Meitheal Dúchas."""
        if not include_corrections:
            return

        if local_mode:
            fixtures = filter_local_cbes_fixtures(county=county, max_items=max_pages)
            for fix in fixtures:
                for corr in fix["corrections"]:
                    yield {
                        "volume_number": str(fix["volume_number"]),
                        "page_id": str(fix["page_id"]),
                        "correction_id": corr["correction_id"],
                        "original_text": corr["original_text"],
                        "corrected_text": corr["corrected_text"],
                        "contributor": corr["contributor"],
                        "status": corr["status"],
                        "verified": corr["verified"],
                        "fetched_at": datetime.now(UTC).isoformat(),
                    }
            return

        for page_rec in manuscript_pages():
            vol = str(page_rec["volume_number"])
            pid = str(page_rec["page_id"])
            for corr in _fetch_meitheal_corrections(vol, pid):
                if corr.get("original_text") or corr.get("corrected_text"):
                    yield {
                        "volume_number": vol,
                        "page_id": pid,
                        "correction_id": corr.get("correction_id", 0),
                        "original_text": corr.get("original_text") or "",
                        "corrected_text": corr.get("corrected_text") or "",
                        "contributor": corr.get("contributor") or "",
                        "status": corr.get("status", "pending"),
                        "verified": bool(corr.get("verified", False)),
                        "fetched_at": datetime.now(UTC).isoformat(),
                    }

    @dlt.resource(
        name="training_samples",
        write_disposition="merge",
        primary_key=["sample_id"],
    )
    def training_samples() -> Iterator[dict[str, Any]]:
        """Aligned IIIF image + transcription records ready for HTR fine-tuning."""
        if local_mode:
            fixtures = filter_local_cbes_fixtures(county=county, max_items=max_pages)
            for fix in fixtures:
                vol = str(fix["volume_number"])
                pid = str(fix["page_id"])
                pnum = int(fix["page_number"])
                parsed_lines = _parse_tei_transcription(fix["tei_xml"])
                full_text = "\n".join(ln.text for ln in parsed_lines)
                yield {
                    "sample_id": f"{collection}_{vol}_{pid}",
                    "volume_number": vol,
                    "page_id": pid,
                    "image_url": _get_iiif_image_url(vol, pnum, collection, image_size),
                    "transcription": full_text,
                    "line_count": len(parsed_lines),
                    "has_gaelic_script": any(ch in _GAELIC_PUNCTUM_CHARS for ch in full_text),
                    "dialect": _detect_dialect(fix["county"]),
                    "county": fix["county"],
                    "quality_score": 0.96,
                    "created_at": datetime.now(UTC).isoformat(),
                }
            return

        for trans_rec in transcriptions():
            vol = str(trans_rec["volume_number"])
            pid = str(trans_rec["page_id"])
            pnum = int(trans_rec.get("page_number") or (pid if pid.isdigit() else 0))
            full_text = str(trans_rec.get("full_text") or "")
            if not full_text:
                continue
            yield {
                "sample_id": f"{collection}_{vol}_{pid}",
                "volume_number": vol,
                "page_id": pid,
                "image_url": _get_iiif_image_url(vol, pnum, collection, image_size),
                "transcription": full_text,
                "line_count": int(trans_rec.get("line_count") or 0),
                "has_gaelic_script": any(ch in _GAELIC_PUNCTUM_CHARS for ch in full_text),
                "dialect": _detect_dialect(str(trans_rec.get("county") or county or "")),
                "county": str(trans_rec.get("county") or county or ""),
                "quality_score": 0.9,
                "created_at": datetime.now(UTC).isoformat(),
            }

    yield manuscript_pages
    yield transcriptions
    if include_corrections:
        yield meitheal_corrections
    yield training_samples


__all__ = ["duchas_images_source"]
