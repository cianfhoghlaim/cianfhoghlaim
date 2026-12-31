"""Culture IE source: `duchas_images_htr_source`.

HTR (Handwritten Text Recognition) variant of the Dúchas.ie Bailiúchán na Scol
(`cbes`) loader optimized for fine-tuning Gemma 4 (`gemma-4-26B-A4B` / `gemma-4-E4B`) and PyLaia HTR models.

Fixes the 3 helper call-signature contracts with `_duchas_corpus_helpers.py`:
- `_get_iiif_image_url(volume_number, page_number, collection, size)`
- `_fetch_page_transcription(volume_number, page_id, collection) -> PageTranscription | None`
- `_download_iiif_image(volume_number, page_number, collection, size) -> bytes | None`
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt
import structlog
from dlt.sources import DltResource

with contextlib.suppress(ImportError):
    from dlt.sources.incremental import Incremental

from observability.run_lineage import RunLineageRecorder, resolve_stedding_root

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


def _persist_htr_image(
    image_bytes: bytes,
    collection: str,
    volume_number: int | str,
    page_id: int | str,
    image_dir: Path | None = None,
) -> tuple[str, int, int]:
    """Persist downloaded IIIF image bytes to `stedding/lakehouse/duchas_htr_images/` and read dimensions."""
    target_dir = image_dir or (resolve_stedding_root() / "lakehouse" / "duchas_htr_images")
    target_dir.mkdir(parents=True, exist_ok=True)
    ext = "png" if image_bytes[:8] == b"\x89PNG\r\n\x1a\n" else "jpg"
    out_path = target_dir / f"{collection}_{volume_number}_{page_id}.{ext}"
    out_path.write_bytes(image_bytes)

    width, height = 0, 0
    try:
        from PIL import Image

        with Image.open(io.BytesIO(image_bytes)) as im:
            width, height = im.size
    except Exception:
        pass
    return str(out_path), width, height


@dlt.source(name="duchas_htr")
def duchas_images_htr_source(
    collection: str = "cbes",
    max_pages: int = 100,
    per_page: int = 50,
    county: str | None = None,
    transcribed_only: bool = True,
    download_images: bool = True,
    image_size: str = "full",
    include_corrections: bool = True,
    use_local_scrapes: bool | None = None,
    image_output_dir: str | Path | None = None,
    last_updated: Incremental[str] = dlt.sources.incremental(  # noqa: B008
        cursor_path="updated_at",
        initial_value="2020-01-01",
    ),
) -> Iterator[DltResource]:
    """
    DLT source for Dúchas manuscript page images + TEI-XML transcriptions
    optimized for HTR fine-tuning.
    """
    local_mode = is_local_scrapes_enabled(use_local_scrapes)
    resolved_img_dir = Path(image_output_dir) if image_output_dir else None

    @dlt.resource(
        name="manuscript_pages_htr",
        write_disposition="merge",
        primary_key=["volume_number", "page_id"],
        columns={
            "volume_number": {"data_type": "bigint"},
            "page_id": {"data_type": "bigint"},
            "image_url": {"data_type": "text"},
            "image_path": {"data_type": "text"},
            "transcription_xml": {"data_type": "text"},
            "transcription_text": {"data_type": "text"},
            "page_width": {"data_type": "bigint"},
            "page_height": {"data_type": "bigint"},
            "county": {"data_type": "text"},
            "school": {"data_type": "text"},
            "teacher": {"data_type": "text"},
            "collection": {"data_type": "text"},
            "transcribed": {"data_type": "bool"},
            "updated_at": {"data_type": "timestamp"},
        },
    )
    def manuscript_pages_htr() -> Iterator[dict[str, Any]]:
        """Manuscript page metadata + images + transcriptions for HTR training."""
        t0 = time.monotonic()
        page_count = 0

        if local_mode:
            fixtures = filter_local_cbes_fixtures(county=county, max_items=max_pages)
            for fix in fixtures:
                vol_int = int(fix["volume_number"])
                pid_int = int(fix["page_id"])
                pnum_int = int(fix["page_number"])
                parsed_lines = _parse_tei_transcription(fix["tei_xml"])
                full_text = "\n".join(ln.text for ln in parsed_lines)
                img_url = _get_iiif_image_url(
                    str(fix["volume_number"]), pnum_int, collection, image_size
                )
                image_path = ""
                width, height = 800, 260
                if download_images:
                    img_bytes = render_synthetic_manuscript_png([ln.text for ln in parsed_lines])
                    image_path, width, height = _persist_htr_image(
                        img_bytes,
                        collection,
                        fix["volume_number"],
                        fix["page_id"],
                        image_dir=resolved_img_dir,
                    )
                page_count += 1
                yield {
                    "volume_number": vol_int,
                    "page_id": pid_int,
                    "image_url": img_url,
                    "image_path": image_path,
                    "transcription_xml": fix["tei_xml"],
                    "transcription_text": full_text,
                    "page_width": width,
                    "page_height": height,
                    "county": fix["county"],
                    "school": fix["school_name"],
                    "teacher": fix["teacher_name"],
                    "collection": collection,
                    "transcribed": True,
                    "updated_at": datetime.now(UTC).isoformat(),
                }
            RunLineageRecorder().record_file_processing(
                pipeline_stage="duchas_htr_pages_ingest",
                source_path=f"local://duchas/{collection}/manuscript_pages_htr",
                source_sha256=hashlib.sha256(f"{collection}:htr:{page_count}".encode()).hexdigest(),
                jurisdiction="IE",
                subject_slug="gaeilge",
                converter_or_structured_fn="dlt_sources.cultural_heritage.duchas_images_htr",
                duration_ms=(time.monotonic() - t0) * 1000.0,
                output_table="duchas_htr.manuscript_pages_htr",
                rows_emitted=page_count,
            )
            return

        from bs4 import BeautifulSoup

        factory = _get_duchas_factory()
        base_path = f"/en/{collection}/volumes"
        volumes_fetched = 0

        with factory.create_client() as client:
            for list_page in range(1, max_pages + 1):
                params: dict[str, Any] = {"Page": list_page, "PerPage": per_page}
                if transcribed_only:
                    params["Transcribed"] = "true"
                if county:
                    params["County"] = county

                try:
                    resp = client.get(base_path, params=params)
                    resp.raise_for_status()
                except Exception as e:
                    logger.warning("duchas_pages_htr.fetch_failed", list_page=list_page, error=str(e))
                    continue

                soup = BeautifulSoup(resp.text, "html.parser")
                vol_links = soup.select(f"a[href*='/volumes/'], a[href*='/{collection}/']")
                if not vol_links:
                    break

                for volume_link in vol_links:
                    volume_href = volume_link.get("href", "")
                    if not volume_href:
                        continue
                    try:
                        volume_number = int(volume_href.rstrip("/").split("/")[-1])
                    except ValueError:
                        continue

                    page_ids = _fetch_volume_pages(client, collection, volume_number)
                    for page_id in page_ids:
                        page_data = _fetch_page_data(
                            client,
                            collection,
                            volume_number,
                            page_id,
                            download_images=download_images,
                            image_size=image_size,
                            image_dir=resolved_img_dir,
                        )
                        if page_data:
                            page_count += 1
                            yield page_data

                    volumes_fetched += 1
                    if volumes_fetched >= max_pages:
                        break

        RunLineageRecorder().record_file_processing(
            pipeline_stage="duchas_htr_pages_ingest",
            source_path=f"{DUCHAS_BASE}{base_path}",
            source_sha256=hashlib.sha256(f"{collection}:htr:{page_count}".encode()).hexdigest(),
            jurisdiction="IE",
            subject_slug="gaeilge",
            converter_or_structured_fn="dlt_sources.cultural_heritage.duchas_images_htr",
            duration_ms=(time.monotonic() - t0) * 1000.0,
            output_table="duchas_htr.manuscript_pages_htr",
            rows_emitted=page_count,
        )

    @dlt.resource(
        name="meitheal_corrections",
        write_disposition="merge",
        primary_key=["volume_number", "page_id", "correction_id"],
    )
    def meitheal_corrections() -> Iterator[dict[str, Any]]:
        """Meitheal Dúchas crowdsourced corrections (verified training data)."""
        if not include_corrections:
            return

        if local_mode:
            fixtures = filter_local_cbes_fixtures(county=county, max_items=max_pages)
            for fix in fixtures:
                for corr in fix["corrections"]:
                    yield {
                        "volume_number": int(fix["volume_number"]),
                        "page_id": int(fix["page_id"]),
                        "correction_id": int(corr["correction_id"]),
                        "original_text": corr["original_text"],
                        "corrected_text": corr["corrected_text"],
                        "corrector": corr["contributor"],
                        "verified": bool(corr["verified"]),
                        "updated_at": datetime.now(UTC).isoformat(),
                    }
            return

        factory = _get_duchas_factory()
        with factory.create_client() as client:
            for volume_number in range(1, max_pages + 1):
                corrections = _fetch_volume_corrections_html(client, collection, volume_number)
                for correction in corrections:
                    yield {
                        "volume_number": volume_number,
                        "page_id": correction.get("page_id"),
                        "correction_id": correction.get("correction_id"),
                        "original_text": correction.get("original_text", ""),
                        "corrected_text": correction.get("corrected_text", ""),
                        "corrector": correction.get("corrector", ""),
                        "verified": correction.get("verified", False),
                        "updated_at": correction.get("updated_at", datetime.now(UTC).isoformat()),
                    }

    yield manuscript_pages_htr
    if include_corrections:
        yield meitheal_corrections


def _fetch_volume_pages(client: Any, collection: str, volume_number: int) -> list[int]:
    """Fetch all page IDs for a volume."""
    try:
        resp = client.get(f"/en/{collection}/volumes/{volume_number}/pages")
        resp.raise_for_status()
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(resp.text, "html.parser")
        page_ids: list[int] = []
        for link in soup.select("a[href*='/pages/']"):
            href = link.get("href", "")
            try:
                page_ids.append(int(href.rstrip("/").split("/")[-1]))
            except ValueError:
                continue
        return page_ids
    except Exception as e:
        logger.warning("duchas.volume_pages_failed", volume=volume_number, error=str(e))
        return []


def _fetch_page_data(
    client: Any,
    collection: str,
    volume_number: int,
    page_id: int,
    download_images: bool = True,
    image_size: str = "full",
    image_dir: Path | None = None,
) -> dict[str, Any] | None:
    """Fetch a single page: IIIF image URL + IIIF download + TEI-XML transcription."""
    try:
        resp = client.get(f"/en/{collection}/volumes/{volume_number}/pages/{page_id}")
        resp.raise_for_status()
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(resp.text, "html.parser")

        vol_str = f"{volume_number:04d}" if volume_number < 10000 else str(volume_number)

        # 1. Fixed call signature for `_get_iiif_image_url(volume_number, page_number, collection, size)`
        iiif_el = soup.select_one("[data-iiif-url], img[src*='doras.gaois.ie']")
        if iiif_el:
            image_url = iiif_el.get("data-iiif-url") or iiif_el.get("src") or ""
        else:
            image_url = _get_iiif_image_url(vol_str, page_id, collection, image_size)

        if not image_url:
            return None

        # 2. Fixed call signature for `_fetch_page_transcription(volume_number, page_id, collection)`
        page_trans = _fetch_page_transcription(vol_str, str(page_id), collection)
        if page_trans is None or not page_trans.full_text:
            return None

        # 3. Fixed call signature for `_download_iiif_image(volume_number, page_number, collection, size)`
        image_path = ""
        page_width, page_height = 0, 0
        if download_images:
            image_bytes = _download_iiif_image(
                vol_str,
                page_trans.page_number or page_id,
                collection,
                image_size,
            )
            if image_bytes:
                image_path, page_width, page_height = _persist_htr_image(
                    image_bytes,
                    collection,
                    vol_str,
                    page_id,
                    image_dir=image_dir,
                )

        if page_width == 0 or page_height == 0:
            page_width, page_height = _get_iiif_dimensions(client, image_url)

        return {
            "volume_number": volume_number,
            "page_id": page_id,
            "image_url": image_url,
            "image_path": image_path,
            "transcription_xml": page_trans.raw_xml,
            "transcription_text": page_trans.full_text,
            "page_width": page_width,
            "page_height": page_height,
            "county": _extract_county(soup),
            "school": _extract_school(soup),
            "teacher": _extract_teacher(soup),
            "collection": collection,
            "transcribed": True,
            "updated_at": datetime.now(UTC).isoformat(),
        }
    except Exception as e:
        logger.warning(
            "duchas.page_fetch_failed",
            volume=volume_number,
            page=page_id,
            error=str(e),
        )
        return None


def _get_iiif_dimensions(client: Any, image_url: str) -> tuple[int, int]:
    """Get image dimensions from IIIF `info.json` endpoint."""
    try:
        parts = image_url.split("/full/")
        info_url = f"{parts[0]}/info.json" if len(parts) > 1 else image_url.rsplit("/", 1)[0] + "/info.json"
        resp = client.get(info_url)
        resp.raise_for_status()
        info = resp.json()
        return int(info.get("width", 0)), int(info.get("height", 0))
    except Exception:
        return 0, 0


def _fetch_volume_corrections_html(
    client: Any,
    collection: str,
    volume_number: int,
) -> list[dict[str, Any]]:
    """Fetch Meitheal Dúchas crowdsourced corrections for a volume."""
    try:
        resp = client.get(f"/en/{collection}/volumes/{volume_number}/corrections")
        resp.raise_for_status()
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(resp.text, "html.parser")
        corrections: list[dict[str, Any]] = []
        for row in soup.select("tr.correction-row"):
            page_id = int(row.get("data-page-id", "0"))
            corrections.append(
                {
                    "page_id": page_id,
                    "correction_id": int(row.get("data-correction-id", "0")),
                    "original_text": row.get("data-original", ""),
                    "corrected_text": row.get("data-corrected", ""),
                    "corrector": row.get("data-corrector", ""),
                    "verified": row.get("data-verified", "false") == "true",
                }
            )
        if not corrections:
            # Fallback to helper per-page endpoint when available
            for corr in _fetch_meitheal_corrections(str(volume_number), "1"):
                corrections.append(
                    {
                        "page_id": 1,
                        "correction_id": corr.get("correction_id", 0),
                        "original_text": corr.get("original_text", ""),
                        "corrected_text": corr.get("corrected_text", ""),
                        "corrector": corr.get("contributor", ""),
                        "verified": corr.get("verified", False),
                    }
                )
        return corrections
    except Exception:
        return []


def _extract_county(soup: Any) -> str:
    el = soup.select_one(".county-name")
    return el.get_text(strip=True) if el else ""


def _extract_school(soup: Any) -> str:
    el = soup.select_one(".school-name")
    return el.get_text(strip=True) if el else ""


def _extract_teacher(soup: Any) -> str:
    el = soup.select_one(".teacher-name")
    return el.get_text(strip=True) if el else ""


__all__ = ["duchas_images_htr_source"]
