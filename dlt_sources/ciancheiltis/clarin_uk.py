"""CLARIN-UK / OTA OAI-PMH & British Isles minority-language corpus DLT source.

Canonical home in `dlt_sources.lexicographic.vernaculars.clarin_uk`.
Supports live OAI-PMH / HTTP metadata harvesting and offline replay via
`USE_LOCAL_SCRAPES=true` (reading cached JSON/JSONL manifests from
`CLARIN_UK_CACHE_DIR`, `stedding/ingest_queue/clarin_uk`, or `stedding/scrapes/clarin_uk`).
"""
from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt

logger = logging.getLogger(__name__)

CLARIN_UK_ENDPOINTS: dict[str, dict[str, Any]] = {
    "ota_oai_pmh": {
        "name": "Oxford Text Archive (CLARIN-UK B-Centre)",
        "oai_pmh_url": "https://ota.bodleian.ox.ac.uk/repository/oai/request",
        "languages": ["cy", "gd", "gv", "kw", "uls", "ga"],
        "jurisdictions": [
            "wales",
            "scotland",
            "isle_of_man",
            "cornwall",
            "northern_ireland",
            "ireland",
        ],
    },
    "corcencc_welsh": {
        "name": "CorCenCC — National Corpus of Contemporary Welsh",
        "metadata_url": "https://corcencc.org/",
        "languages": ["cy"],
        "jurisdictions": ["wales"],
    },
    "dasg_scottish_gaelic": {
        "name": "DASG — Digital Archive of Scottish Gaelic (Corpas na Gàidhlig)",
        "metadata_url": "https://dasg.ac.uk/corpus/",
        "languages": ["gd"],
        "jurisdictions": ["scotland"],
    },
    "manx_corpus": {
        "name": "Culture Vannin / Manx National Corpus (Gaelg)",
        "metadata_url": "https://www.learnmanx.com/",
        "languages": ["gv"],
        "jurisdictions": ["isle_of_man"],
    },
    "cornish_corpus": {
        "name": "Akademi Kernewek / Cornish Corpus (Kernewek)",
        "metadata_url": "https://www.akademikernewek.org.uk/",
        "languages": ["kw"],
        "jurisdictions": ["cornwall"],
    },
    "ulster_scots_corpus": {
        "name": "Ulster-Scots Agency / Ullans Language Archive",
        "metadata_url": "https://www.ulsterscotsagency.com/",
        "languages": ["uls"],
        "jurisdictions": ["northern_ireland"],
    },
}

_OAI_NS = {
    "oai": "http://www.openarchives.org/OAI/2.0/",
    "dc": "http://purl.org/dc/elements/1.1/",
}


def _use_local_scrapes() -> bool:
    return os.environ.get("USE_LOCAL_SCRAPES", "").lower() in {"1", "true", "yes"}


def _default_cache_dir() -> Path:
    env_dir = os.environ.get("CLARIN_UK_CACHE_DIR")
    if env_dir:
        return Path(env_dir)
    repo_root = Path(__file__).resolve().parents[3]
    ingest_q = repo_root / "stedding" / "ingest_queue" / "clarin_uk"
    if ingest_q.is_dir():
        return ingest_q
    return repo_root / "stedding" / "scrapes" / "clarin_uk"


def _load_local_scrape_records(cache_dir: Path) -> Iterator[dict[str, Any]]:
    """Yield cached CLARIN-UK records from JSON/JSONL files if present."""
    if not cache_dir.is_dir():
        return
    for path in sorted(cache_dir.glob("*.json*")):
        try:
            if path.suffix == ".jsonl":
                for raw_line in path.read_text(encoding="utf-8").splitlines():
                    line = raw_line.strip()
                    if line:
                        record = json.loads(line)
                        record.setdefault("cache_source", str(path))
                        yield record
            else:
                payload = json.loads(path.read_text(encoding="utf-8"))
                items = payload if isinstance(payload, list) else [payload]
                for record in items:
                    if isinstance(record, dict):
                        record.setdefault("cache_source", str(path))
                        yield record
        except Exception as exc:
            logger.warning("clarin_uk: failed reading local cache %s: %s", path, exc)


def _fetch_oai_pmh_records(
    oai_url: str,
    max_records: int = 50,
    timeout_s: float = 10.0,
) -> Iterator[dict[str, Any]]:
    """Fetch Dublin Core OAI-PMH records from CLARIN-UK / OTA with resumptionToken pagination."""
    resumption_token: str | None = None
    now = datetime.now(UTC).isoformat()
    count = 0

    while count < max_records:
        if resumption_token:
            query = f"{oai_url}?verb=ListRecords&resumptionToken={resumption_token}"
        else:
            query = f"{oai_url}?verb=ListRecords&metadataPrefix=oai_dc"

        req = urllib.request.Request(
            query, headers={"User-Agent": "cianfhoghlaim-clarin-uk/1.0"}
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                xml_bytes = resp.read()
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            logger.warning("clarin_uk: OAI-PMH fetch failed for %s: %s", oai_url, exc)
            return

        try:
            root = ET.fromstring(xml_bytes)
        except ET.ParseError as exc:
            logger.warning("clarin_uk: invalid XML from %s: %s", oai_url, exc)
            return

        records = root.findall(".//oai:record", _OAI_NS)
        if not records:
            break

        for rec in records:
            if count >= max_records:
                break
            header = rec.find("oai:header", _OAI_NS)
            identifier = (
                header.findtext("oai:identifier", default="", namespaces=_OAI_NS)
                if header is not None
                else ""
            )
            title = rec.findtext(".//dc:title", default="", namespaces=_OAI_NS)
            language = rec.findtext(".//dc:language", default="", namespaces=_OAI_NS)
            description = rec.findtext(".//dc:description", default="", namespaces=_OAI_NS)
            if not identifier:
                continue
            count += 1
            yield {
                "record_id": identifier,
                "endpoint_key": "ota_oai_pmh",
                "title": title,
                "language": language or "unknown",
                "description": description,
                "source_url": oai_url,
                "harvest_mode": "oai_pmh_live",
                "indexed_at": now,
            }

        token_el = root.find(".//oai:resumptionToken", _OAI_NS)
        resumption_token = token_el.text.strip() if (token_el is not None and token_el.text) else None
        if not resumption_token:
            break


def _seed_catalogue_records(languages: set[str] | None = None) -> Iterator[dict[str, Any]]:
    """Emit canonical CLARIN-UK & British Isles corpus registry metadata rows."""
    now = datetime.now(UTC).isoformat()
    for key, meta in CLARIN_UK_ENDPOINTS.items():
        langs = meta["languages"]
        if languages and not (languages & set(langs)):
            continue
        yield {
            "record_id": f"clarin_uk:{key}",
            "endpoint_key": key,
            "title": meta["name"],
            "languages": langs,
            "jurisdictions": meta["jurisdictions"],
            "source_url": meta.get("oai_pmh_url") or meta.get("metadata_url"),
            "harvest_mode": "local_cache" if _use_local_scrapes() else "catalogue_metadata",
            "indexed_at": now,
        }


@dlt.resource(
    name="clarin_uk_corpus_metadata",
    write_disposition="merge",
    primary_key=["record_id"],
)
def clarin_uk_corpus_metadata(
    languages: list[str] | None = None,
    max_oai_records: int = 50,
    cache_dir: str | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield CLARIN-UK / OTA & Celtic corpus metadata records."""
    lang_filter = set(languages) if languages else None

    if _use_local_scrapes():
        resolved_cache = Path(cache_dir) if cache_dir else _default_cache_dir()
        yielded_cached = False
        for rec in _load_local_scrape_records(resolved_cache):
            yielded_cached = True
            yield rec
        if not yielded_cached:
            yield from _seed_catalogue_records(lang_filter)
        return

    yield from _seed_catalogue_records(lang_filter)
    oai_url = CLARIN_UK_ENDPOINTS["ota_oai_pmh"]["oai_pmh_url"]
    yield from _fetch_oai_pmh_records(oai_url, max_records=max_oai_records)


@dlt.source(name="clarin_uk")
def clarin_uk_source(
    languages: list[str] | None = None,
    max_oai_records: int = 50,
    cache_dir: str | None = None,
):
    """DLT source for CLARIN-UK / OTA and British Isles minority language corpora."""
    return clarin_uk_corpus_metadata(
        languages=languages,
        max_oai_records=max_oai_records,
        cache_dir=cache_dir,
    )


__all__ = [
    "CLARIN_UK_ENDPOINTS",
    "clarin_uk_corpus_metadata",
    "clarin_uk_source",
]
