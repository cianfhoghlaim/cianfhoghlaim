"""
DLT Source for Dúchas.ie National Folklore Collection — Official Gaois REST API v0.6.

Collections:
- `cbes`: Bailiúchán na Scol / The Schools' Collection (1937-1939)
- `cbe`: Bailiúchán na Láimhscríbhinní / Main Manuscript Collection (1932+)
- `cbeg`: Photographic Collection
- `cbef`: Audio Collection

Resolution order:
1. `USE_LOCAL_SCRAPES=true` deterministic offline Irish Schools' Collection (`cbes`) fixtures.
2. Official Gaois REST API v0.6 (`https://www.duchas.ie/api/v0.6/{cbes,cbe,stories}`)
   with `X-Api-Key: os.getenv("GAOIS_API_KEY")` header when set.
3. Public `/xml/cbes/{school_id}` TEI-XML & HTML volume listing fallback.

Every ingestion pass records a structured lineage row via
`observability.run_lineage.RunLineageRecorder().record_file_processing(...)`.
"""

from __future__ import annotations

import hashlib
import os
import re
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any
from xml.etree import ElementTree as ET

import dlt
from bs4 import BeautifulSoup
from dlt.sources import DltResource

from dlt_sources.common._http_factories import HttpClientFactory, duchas_client
from observability.logging import get_logger
from observability.run_lineage import RunLineageRecorder

from ._duchas_corpus_helpers import (
    DUCHAS_API_V06,
    DUCHAS_BASE,
    _parse_tei_transcription,
    filter_local_cbes_fixtures,
    is_local_scrapes_enabled,
)

logger = get_logger(__name__)


def _get_duchas_factory(api_key: str | None = None) -> HttpClientFactory:
    """Get HTTP client factory for Dúchas.ie with optional Gaois API v0.6 key."""
    resolved_key = api_key if api_key is not None else os.getenv("GAOIS_API_KEY", "")
    factory = duchas_client()
    if resolved_key:
        factory.headers["X-Api-Key"] = resolved_key
    factory.headers.setdefault("Accept", "application/json, application/xml, text/html;q=0.9")
    return factory


def _record_duchas_lineage(
    *,
    stage: str,
    source_path: str,
    rows_emitted: int,
    duration_ms: float,
    output_table: str,
    status: str = "completed",
    error_message: str | None = None,
) -> None:
    """Record Dúchas DLT resource execution in DuckLake / DuckDB observability lineage."""
    try:
        sha = hashlib.sha256(f"{source_path}:{rows_emitted}".encode()).hexdigest()
        RunLineageRecorder().record_file_processing(
            pipeline_stage=stage,
            source_path=source_path,
            source_sha256=sha,
            status=status,
            jurisdiction="IE",
            subject_slug="gaeilge",
            converter_or_baml_fn="dlt_sources.cultural_heritage.duchas",
            duration_ms=duration_ms,
            output_table=output_table,
            rows_emitted=rows_emitted,
            error_message=error_message,
        )
    except Exception as exc:
        logger.warning("duchas_lineage_record_failed", stage=stage, error=str(exc))


@dlt.source(name="cultural_heritage_duchas_folklore")
def duchas_source(
    collection: str = "cbes",
    max_pages: int = 100,
    per_page: int = 50,
    county: str | None = None,
    transcribed_only: bool = False,
    api_key: str | None = None,
    use_local_scrapes: bool | None = None,
) -> Iterator[DltResource]:
    """
    Source for Dúchas.ie National Folklore Collection (Gaois REST API v0.6 + TEI-XML + offline).

    Args:
        collection: Collection identifier (`cbes`, `cbe`, `cbeg`, `cbef`)
        max_pages: Maximum pages to fetch
        per_page: Items per page
        county: Filter by county name
        transcribed_only: Only fetch transcribed items
        api_key: Optional Gaois API key (defaults to `GAOIS_API_KEY` env var)
        use_local_scrapes: Override `USE_LOCAL_SCRAPES` env var for offline mode
    """
    if collection not in ("cbes", "cbe", "cbeg", "cbef"):
        raise ValueError(f"Unknown collection: {collection}")

    local_mode = is_local_scrapes_enabled(use_local_scrapes)

    @dlt.resource(
        name="volumes",
        write_disposition="merge",
        primary_key="entry_id",
    )
    def volumes_resource() -> Iterator[dict[str, Any]]:
        """Fetch collection volumes via Gaois REST API v0.6 -> HTML fallback -> local fixtures."""
        t0 = time.monotonic()
        emitted = 0

        if local_mode:
            fixtures = filter_local_cbes_fixtures(county=county, max_items=max_pages * per_page)
            for fix in fixtures:
                emitted += 1
                yield {
                    "entry_id": fix["entry_id"],
                    "volume_number": fix["volume_number"],
                    "page_count": 320,
                    "transcription_status": True,
                    "county": fix["county"],
                    "location": fix["location"]["name_ga"],
                    "collector": fix["teacher_name"],
                    "school_name": fix["school_name"],
                    "collection": collection,
                    "api_surface": "local_scrapes_fixture",
                    "source_url": f"{DUCHAS_API_V06}/{collection}/{fix['entry_id']}",
                    "fetched_at": datetime.now(UTC).isoformat(),
                }
            _record_duchas_lineage(
                stage="duchas_volumes_ingest",
                source_path=f"local://duchas/{collection}/volumes",
                rows_emitted=emitted,
                duration_ms=(time.monotonic() - t0) * 1000.0,
                output_table="cultural_heritage_duchas_folklore.volumes",
            )
            return

        factory = _get_duchas_factory(api_key=api_key)
        with factory.create_client() as client:
            # 1. Official Gaois REST API v0.6 (`/api/v0.6/cbes` or `/api/v0.6/cbe`)
            if collection in ("cbes", "cbe"):
                api_path = f"/api/v0.6/{collection}"
                for page in range(1, max_pages + 1):
                    params: dict[str, Any] = {"Page": page, "PerPage": per_page}
                    if county:
                        params["County"] = county
                    if transcribed_only:
                        params["Transcribed"] = "true"
                    try:
                        resp = client.get(api_path, params=params)
                        if resp.status_code == 200 and "json" in resp.headers.get(
                            "content-type", ""
                        ):
                            payload = resp.json()
                            items = (
                                payload
                                if isinstance(payload, list)
                                else payload.get("items")
                                or payload.get("results")
                                or payload.get("volumes")
                                or []
                            )
                            if not items:
                                break
                            for raw in items:
                                emitted += 1
                                yield _normalize_api_v06_volume(raw, collection, page)
                            if len(items) < per_page:
                                break
                            continue
                    except Exception as exc:
                        logger.debug(
                            "duchas_api_v06_volumes_fallback",
                            collection=collection,
                            page=page,
                            error=str(exc),
                        )
                    break

            # 2. Fallback to HTML volume listings if v0.6 returned nothing
            if emitted == 0:
                html_path = (
                    f"/en/{collection}/volumes"
                    if collection in ("cbes", "cbe")
                    else ("/en/cbeg" if collection == "cbeg" else "/en/cbef/recordings")
                )
                for page in range(1, max_pages + 1):
                    params = {"Page": page, "PerPage": per_page}
                    if transcribed_only:
                        params["Transcribed"] = "true"
                    if county:
                        params["County"] = county
                    try:
                        response = client.get(html_path, params=params)
                        response.raise_for_status()
                    except Exception as e:
                        logger.warning("duchas_fetch_error", page=page, error=str(e))
                        break

                    soup = BeautifulSoup(response.text, "html.parser")
                    items_found = False
                    for item in _extract_volume_items(soup, collection):
                        items_found = True
                        emitted += 1
                        item["collection"] = collection
                        item["api_surface"] = "html_fallback"
                        item["source_url"] = f"{DUCHAS_BASE}{html_path}?Page={page}"
                        item["fetched_at"] = datetime.now(UTC).isoformat()
                        yield item

                    if not items_found:
                        break

        _record_duchas_lineage(
            stage="duchas_volumes_ingest",
            source_path=f"{DUCHAS_API_V06}/{collection}",
            rows_emitted=emitted,
            duration_ms=(time.monotonic() - t0) * 1000.0,
            output_table="cultural_heritage_duchas_folklore.volumes",
        )

    @dlt.resource(
        name="stories",
        write_disposition="merge",
        primary_key="story_id",
    )
    def stories_resource() -> Iterator[dict[str, Any]]:
        """Fetch Dúchas stories via official Gaois REST API v0.6 `/api/v0.6/stories` or fixtures."""
        t0 = time.monotonic()
        emitted = 0

        if local_mode:
            fixtures = filter_local_cbes_fixtures(county=county, max_items=max_pages * per_page)
            for fix in fixtures:
                lines = _parse_tei_transcription(fix["tei_xml"])
                emitted += 1
                yield {
                    "story_id": fix["story_id"],
                    "entry_id": fix["entry_id"],
                    "page_id": fix["page_id"],
                    "volume_number": fix["volume_number"],
                    "page_number": fix["page_number"],
                    "collection": collection,
                    "title": fix["title"],
                    "language": fix["language"],
                    "transcript": "\n".join(ln.text for ln in lines),
                    "collector": fix["collector"].strip(),
                    "informant": fix["informant"],
                    "school_name": fix["school_name"],
                    "county": fix["county"],
                    "townland_ga": fix["location"]["name_ga"],
                    "townland_en": fix["location"]["name_en"],
                    "logainm_id": fix["location"]["logainm_id"],
                    "latitude": fix["location"]["latitude"],
                    "longitude": fix["location"]["longitude"],
                    "api_surface": "local_scrapes_fixture",
                    "source_url": f"{DUCHAS_API_V06}/stories/{fix['story_id']}",
                    "fetched_at": datetime.now(UTC).isoformat(),
                }
            _record_duchas_lineage(
                stage="duchas_stories_ingest",
                source_path=f"local://duchas/{collection}/stories",
                rows_emitted=emitted,
                duration_ms=(time.monotonic() - t0) * 1000.0,
                output_table="cultural_heritage_duchas_folklore.stories",
            )
            return

        factory = _get_duchas_factory(api_key=api_key)
        with factory.create_client() as client:
            for page in range(1, max_pages + 1):
                params: dict[str, Any] = {
                    "Collection": collection,
                    "Page": page,
                    "PerPage": per_page,
                }
                if county:
                    params["County"] = county
                try:
                    resp = client.get("/api/v0.6/stories", params=params)
                    if resp.status_code == 200 and "json" in resp.headers.get("content-type", ""):
                        payload = resp.json()
                        stories = (
                            payload
                            if isinstance(payload, list)
                            else payload.get("stories")
                            or payload.get("items")
                            or payload.get("results")
                            or []
                        )
                        if not stories:
                            break
                        for raw in stories:
                            emitted += 1
                            yield _normalize_api_v06_story(raw, collection)
                        if len(stories) < per_page:
                            break
                    else:
                        break
                except Exception as exc:
                    logger.warning("duchas_api_v06_stories_error", page=page, error=str(exc))
                    break

        _record_duchas_lineage(
            stage="duchas_stories_ingest",
            source_path=f"{DUCHAS_API_V06}/stories",
            rows_emitted=emitted,
            duration_ms=(time.monotonic() - t0) * 1000.0,
            output_table="cultural_heritage_duchas_folklore.stories",
        )

    @dlt.resource(
        name="schools_xml",
        write_disposition="merge",
        primary_key="school_id",
    )
    def schools_xml_resource() -> Iterator[dict[str, Any]]:
        """Fetch Schools' Collection (`cbes`) school metadata via API v0.6 -> `/xml/cbes/{id}`."""
        if collection != "cbes":
            return

        t0 = time.monotonic()
        emitted = 0

        if local_mode:
            fixtures = filter_local_cbes_fixtures(county=county, max_items=max_pages * per_page)
            for fix in fixtures:
                parsed_lines = _parse_tei_transcription(fix["tei_xml"])
                emitted += 1
                yield {
                    "school_id": fix["school_id"],
                    "entry_id": fix["entry_id"],
                    "volume_number": fix["volume_number"],
                    "volume_status": 4,
                    "school_name": fix["school_name"],
                    "school_roll_number": fix["school_roll_number"],
                    "teacher_name": fix["teacher_name"],
                    "location": dict(fix["location"]),
                    "pages": [
                        {
                            "page_id": fix["page_id"],
                            "page_number": str(fix["page_number"]),
                            "line_count": len(parsed_lines),
                        }
                    ],
                    "page_count": 1,
                    "api_surface": "local_scrapes_fixture",
                    "source_url": f"{DUCHAS_BASE}/xml/cbes/{fix['school_id']}",
                }
            _record_duchas_lineage(
                stage="duchas_schools_xml_ingest",
                source_path="local://duchas/cbes/schools_xml",
                rows_emitted=emitted,
                duration_ms=(time.monotonic() - t0) * 1000.0,
                output_table="cultural_heritage_duchas_folklore.schools_xml",
            )
            return

        school_ids: list[str] = []
        factory = _get_duchas_factory(api_key=api_key)

        with factory.create_client() as client:
            # Try API v0.6 `/api/v0.6/cbes` first for school IDs
            try:
                resp = client.get(
                    "/api/v0.6/cbes",
                    params={"Page": 1, "PerPage": per_page, **({"County": county} if county else {})},
                )
                if resp.status_code == 200 and "json" in resp.headers.get("content-type", ""):
                    payload = resp.json()
                    entries = (
                        payload
                        if isinstance(payload, list)
                        else payload.get("items") or payload.get("results") or []
                    )
                    for entry in entries:
                        sid = str(entry.get("id") or entry.get("schoolId") or entry.get("entryID") or "")
                        if sid:
                            school_ids.append(sid)
            except Exception as exc:
                logger.debug("duchas_api_v06_cbes_list_fallback", error=str(exc))

            # Fallback to HTML listing for school IDs
            if not school_ids:
                for page in range(1, min(max_pages, 10) + 1):
                    params: dict[str, Any] = {"Page": page, "PerPage": per_page}
                    if county:
                        params["County"] = county
                    try:
                        response = client.get("/en/cbes/volumes", params=params)
                        response.raise_for_status()
                        soup = BeautifulSoup(response.text, "html.parser")
                        links = soup.find_all("a", href=re.compile(r"/cbes/\d+"))
                        if not links:
                            break
                        for link in links:
                            match = re.search(r"/cbes/(\d+)", link["href"])
                            if match:
                                school_ids.append(match.group(1))
                    except Exception as e:
                        logger.warning("schools_xml_error", page=page, error=str(e))
                        break

            for school_id in sorted(set(school_ids)):
                record = _fetch_school_api_or_xml(client, school_id)
                if record:
                    emitted += 1
                    yield record

        _record_duchas_lineage(
            stage="duchas_schools_xml_ingest",
            source_path=f"{DUCHAS_BASE}/xml/cbes",
            rows_emitted=emitted,
            duration_ms=(time.monotonic() - t0) * 1000.0,
            output_table="cultural_heritage_duchas_folklore.schools_xml",
        )

    yield volumes_resource
    yield stories_resource
    if collection == "cbes":
        yield schools_xml_resource


def _normalize_api_v06_volume(raw: dict[str, Any], collection: str, page: int) -> dict[str, Any]:
    """Normalize a Gaois REST API v0.6 volume record."""
    entry_id = str(raw.get("id") or raw.get("entryID") or raw.get("volumeId") or "")
    school = raw.get("school") or {}
    return {
        "entry_id": entry_id,
        "volume_number": str(raw.get("volumeNumber") or raw.get("referenceNumber") or ""),
        "page_count": raw.get("totalPages") or raw.get("pageCount"),
        "transcription_status": bool(raw.get("transcribed", True) or raw.get("status", 0)),
        "county": raw.get("county") or school.get("county"),
        "location": raw.get("place") or school.get("place") or school.get("name"),
        "collector": raw.get("collector") or school.get("teacher"),
        "school_name": school.get("name") if isinstance(school, dict) else None,
        "collection": collection,
        "api_surface": "gaois_api_v0.6",
        "source_url": f"{DUCHAS_API_V06}/{collection}/{entry_id or page}",
        "fetched_at": datetime.now(UTC).isoformat(),
    }


def _normalize_api_v06_story(raw: dict[str, Any], collection: str) -> dict[str, Any]:
    """Normalize a Gaois REST API v0.6 `/api/v0.6/stories` record."""
    story_id = str(raw.get("id") or raw.get("storyId") or raw.get("entryID") or "")
    transcript = raw.get("transcript") or raw.get("transcription") or raw.get("text") or ""
    if isinstance(transcript, dict):
        transcript = transcript.get("text") or ""
    place = raw.get("place") if isinstance(raw.get("place"), dict) else {}
    return {
        "story_id": story_id,
        "entry_id": str(raw.get("volumeId") or raw.get("entryID") or story_id),
        "page_id": str(raw.get("pageId") or ""),
        "volume_number": str(raw.get("volumeNumber") or ""),
        "page_number": _safe_int(str(raw.get("pageNumber") or "")) or 0,
        "collection": str(raw.get("collection") or collection),
        "title": raw.get("title") or raw.get("titleGA") or "",
        "language": raw.get("language") or "ga",
        "transcript": str(transcript),
        "collector": str(raw.get("collector") or ""),
        "informant": str(raw.get("informant") or ""),
        "school_name": str(raw.get("schoolName") or ""),
        "county": str(raw.get("county") or place.get("county") or ""),
        "townland_ga": place.get("nameGA") or "",
        "townland_en": place.get("nameEN") or "",
        "logainm_id": place.get("logainmId") or raw.get("placeID"),
        "latitude": _safe_float(str(place.get("lat") or raw.get("latitude") or "")),
        "longitude": _safe_float(str(place.get("lon") or raw.get("longitude") or "")),
        "api_surface": "gaois_api_v0.6",
        "source_url": f"{DUCHAS_API_V06}/stories/{story_id}",
        "fetched_at": datetime.now(UTC).isoformat(),
    }


def _fetch_school_api_or_xml(client: Any, school_id: str) -> dict[str, Any] | None:
    """Try `/api/v0.6/cbes/{school_id}` JSON first, falling back to `/xml/cbes/{school_id}` TEI-XML."""
    try:
        api_resp = client.get(f"/api/v0.6/cbes/{school_id}")
        if api_resp.status_code == 200 and "json" in api_resp.headers.get("content-type", ""):
            data = api_resp.json()
            school = data.get("school") if isinstance(data.get("school"), dict) else {}
            pages = data.get("pages") if isinstance(data.get("pages"), list) else []
            return {
                "school_id": school_id,
                "entry_id": str(data.get("id") or data.get("entryID") or school_id),
                "volume_number": str(data.get("volumeNumber") or ""),
                "volume_status": _safe_int(str(data.get("status") or "")),
                "school_name": school.get("name") or data.get("schoolName"),
                "school_roll_number": school.get("rollNumber") or data.get("schoolRollNumber"),
                "teacher_name": school.get("teacher") or data.get("teacherName"),
                "location": {
                    "name_ga": school.get("nameGA"),
                    "name_en": school.get("nameEN") or school.get("name"),
                    "latitude": _safe_float(str(school.get("latitude") or "")),
                    "longitude": _safe_float(str(school.get("longitude") or "")),
                    "county": school.get("county"),
                    "logainm_id": school.get("placeID"),
                    "logainm_url": (
                        f"https://www.logainm.ie/{school['placeID']}.aspx"
                        if school.get("placeID")
                        else None
                    ),
                },
                "pages": pages,
                "page_count": int(data.get("totalPages") or len(pages)),
                "api_surface": "gaois_api_v0.6",
                "source_url": f"{DUCHAS_API_V06}/cbes/{school_id}",
            }
    except Exception as exc:
        logger.debug("school_api_v06_fallback_to_xml", school_id=school_id, error=str(exc))

    return _fetch_school_xml(client, school_id)


def _extract_volume_items(soup: BeautifulSoup, collection: str) -> Iterator[dict[str, Any]]:
    """Extract volume items from HTML based on collection type."""
    if collection in ("cbe", "cbes"):
        for row in soup.select("table tbody tr, .volume-item, .list-item"):
            item = _parse_volume_row(row, collection)
            if item:
                yield item
    elif collection == "cbeg":
        for item in soup.select(".photo-item, .gallery-item, .result-item"):
            photo = _parse_photo_item(item)
            if photo:
                yield photo
    elif collection == "cbef":
        for item in soup.select(".recording-item, .audio-item, .result-item"):
            audio = _parse_audio_item(item)
            if audio:
                yield audio


def _parse_volume_row(row: Any, collection: str) -> dict[str, Any] | None:
    """Parse a volume row from HTML."""
    link = row.find("a", href=re.compile(rf"/{collection}/\d+"))
    if not link:
        return None
    match = re.search(rf"/{collection}/(\d+)", link["href"])
    if not match:
        return None

    return {
        "entry_id": match.group(1),
        "volume_number": _extract_text(row, ".volume-number, .vol-num"),
        "page_count": _extract_text(row, ".page-count"),
        "transcription_status": "transcribed" in (row.get("class") or [])
        or bool(row.find(class_=re.compile("transcribed"))),
        "county": _extract_text(row, ".county"),
        "location": _extract_text(row, ".location"),
        "collector": _extract_text(row, ".collector, .person"),
    }


def _parse_photo_item(item: Any) -> dict[str, Any] | None:
    """Parse a photographic collection item."""
    link = item.find("a", href=re.compile(r"/cbeg/\d+"))
    if not link:
        return None
    match = re.search(r"/cbeg/(\d+)", link["href"])
    if not match:
        return None

    return {
        "entry_id": match.group(1),
        "archival_reference": _extract_text(item, ".reference"),
        "subject": _extract_text(item, ".subject, .title"),
        "date": _extract_text(item, ".date"),
        "location": _extract_text(item, ".location"),
        "handbook_topic_id": _extract_attr(item, "data-topic-id"),
        "logainm_id": _extract_attr(item, "data-logainm-id"),
    }


def _parse_audio_item(item: Any) -> dict[str, Any] | None:
    """Parse an audio collection item."""
    link = item.find("a", href=re.compile(r"/cbef/\d+"))
    if not link:
        return None
    match = re.search(r"/cbef/(\d+)", link["href"])
    if not match:
        return None

    return {
        "entry_id": match.group(1),
        "carrier_id": _extract_text(item, ".carrier"),
        "format": _extract_text(item, ".format"),
        "recording_date": _extract_text(item, ".date"),
        "collector": _extract_text(item, ".collector"),
        "informant": _extract_text(item, ".informant"),
        "location": _extract_text(item, ".location"),
    }


def _fetch_school_xml(client: Any, school_id: str) -> dict[str, Any] | None:
    """Fetch and parse Schools' Collection TEI-XML (`/xml/cbes/{school_id}`)."""
    xml_path = f"/xml/cbes/{school_id}"

    try:
        response = client.get(xml_path)
        if response.status_code != 200:
            logger.debug(
                "school_xml_not_found",
                school_id=school_id,
                status_code=response.status_code,
            )
            return None

        root = ET.fromstring(response.text)

        location_elem = root.find(".//schoolLocation")
        location = None
        if location_elem is not None:
            location = {
                "name_ga": location_elem.findtext("nameGA"),
                "name_en": location_elem.findtext("nameEN"),
                "latitude": _safe_float(location_elem.findtext("lat")),
                "longitude": _safe_float(location_elem.findtext("lon")),
                "county": location_elem.findtext("county"),
                "logainm_url": location_elem.get("href"),
            }

        pages = [
            {"page_id": p.get("id"), "page_number": p.text}
            for p in root.findall(".//page")
        ]

        return {
            "school_id": school_id,
            "entry_id": root.get("entryID"),
            "volume_number": root.get("volumeNumber"),
            "volume_status": _safe_int(root.get("volumeStatus")),
            "school_name": root.findtext(".//schoolName"),
            "school_roll_number": root.findtext(".//schoolRollNumber"),
            "teacher_name": root.findtext(".//teacherName"),
            "location": location,
            "pages": pages,
            "page_count": len(pages),
            "api_surface": "tei_xml_fallback",
            "source_url": f"{DUCHAS_BASE}{xml_path}",
        }

    except ET.ParseError as e:
        logger.error("school_xml_parse_error", school_id=school_id, error=str(e))
        return None
    except Exception as e:
        logger.warning("school_xml_error", school_id=school_id, error=str(e))
        return None


def _extract_text(element: Any, selector: str) -> str | None:
    """Extract text from element using CSS selector."""
    for sel in selector.split(","):
        found = element.select_one(sel.strip())
        if found:
            return found.get_text(strip=True)
    return None


def _extract_attr(element: Any, attr: str) -> str | None:
    """Extract attribute value from element."""
    return element.get(attr)


def _safe_float(value: str | None) -> float | None:
    """Safely convert to float."""
    if value:
        try:
            return float(value)
        except ValueError:
            pass
    return None


def _safe_int(value: str | None) -> int | None:
    """Safely convert to int."""
    if value:
        try:
            return int(value)
        except ValueError:
            pass
    return None


__all__ = ["duchas_source"]
