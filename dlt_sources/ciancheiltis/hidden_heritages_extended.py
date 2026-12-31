"""
Cross-Gaelic Hidden Heritages & Dúchas Folklore Alignment Source.

Computes cross-Gaelic (`ga` UCD National Folklore Collection CBE / Dúchas CBES
<-> `gd` University of Edinburgh School of Scottish Studies SSS) alignments over
the real `https://www.hiddenheritages.ai/{lang}/s` and `https://www.duchas.ie/api/v0.6`
surfaces (with deterministic `USE_LOCAL_SCRAPES` support).

Resources yielded by `@dlt.source(name="hidden_heritages_extended")`:
- `cross_gaelic_atu_alignments`: Paired Irish (`ga`) and Scottish Gaelic (`gd`)
  ATU folktale variants (`ATU 300`, `ATU 480`, `ATU 707`) with Thompson motif
  Jaccard overlap, shared Goidelic lexical cognates, and North Channel geodesic
  distance (`distance_km`).
- `oral_histories`: Long-form Gaelic seanchas & oral-history narratives across
  Gaeltacht and Gàidhealtachd archives.
- `place_name_lore`: Dindshenchas / place-name lore tied to Logainm & Hebridean
  WGS84 coordinates.
"""

from __future__ import annotations

import hashlib
import math
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt
import structlog
from dlt.sources import DltResource

from observability.run_lineage import RunLineageRecorder

from .hidden_heritages import HIDDEN_HERITAGES_BASE, hidden_heritages_source

logger = structlog.get_logger(__name__)

# Canonical Goidelic (`ga` <-> `gd`) folklore cognate pairs
GOIDELIC_COGNATE_LEXICON: tuple[tuple[str, str, str], ...] = (
    ("rí", "rìgh", "king"),
    ("mac", "mac", "son"),
    ("oidhche", "oidhche", "night"),
    ("oíche", "oidhche", "night"),
    ("tráigh", "tràigh", "strand/beach"),
    ("trá", "tràigh", "strand/beach"),
    ("cloidheamh", "claidheamh", "sword"),
    ("claíomh", "claidheamh", "sword"),
    ("tobar", "tobar", "well"),
    ("biadh", "biadh", "food"),
    ("bia", "biadh", "food"),
    ("baile", "baile", "townland/homestead"),
    ("sgeul", "sgeul", "tale/story"),
    ("scéal", "sgeul", "tale/story"),
    ("seanchaidhe", "seanchaidh", "storyteller/tradition-bearer"),
    ("seanchaí", "seanchaidh", "storyteller/tradition-bearer"),
    ("bliadhna", "bliadhna", "year"),
    ("uisce", "uisge", "water"),
)


def _haversine_km(
    lat1: float | None,
    lon1: float | None,
    lat2: float | None,
    lon2: float | None,
) -> float | None:
    """Compute geodesic distance in kilometres across the Irish Sea / Sruth na Maoile."""
    if None in (lat1, lon1, lat2, lon2):
        return None
    r_earth = 6371.0
    phi1 = math.radians(float(lat1))  # type: ignore[arg-type]
    phi2 = math.radians(float(lat2))  # type: ignore[arg-type]
    d_phi = math.radians(float(lat2) - float(lat1))  # type: ignore[arg-type]
    d_lam = math.radians(float(lon2) - float(lon1))  # type: ignore[arg-type]
    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
    return round(2.0 * r_earth * math.asin(math.sqrt(a)), 2)


def _detect_shared_cognates(ga_text: str, gd_text: str) -> list[dict[str, str]]:
    """Detect shared Goidelic lexical cognates present in paired `ga` and `gd` transcripts."""
    ga_lower = ga_text.lower()
    gd_lower = gd_text.lower()
    found: list[dict[str, str]] = []
    seen_glosses: set[str] = set()
    for ga_form, gd_form, gloss in GOIDELIC_COGNATE_LEXICON:
        if gloss in seen_glosses:
            continue
        if ga_form in ga_lower and gd_form in gd_lower:
            seen_glosses.add(gloss)
            found.append({"ga": ga_form, "gd": gd_form, "gloss_en": gloss})
    return found


@dlt.source(name="hidden_heritages_extended")
def hidden_heritages_extended_source(
    max_tales: int = 100,
    use_local_scrapes: bool | None = None,
) -> Iterator[DltResource]:
    """Cross-Gaelic (`ga` CBE/CBES <-> `gd` SSS) ATU & place-name lore alignment source."""

    def _load_base_tales() -> list[dict[str, Any]]:
        base = hidden_heritages_source(
            language=("ga", "gd"),
            max_tales=max_tales,
            use_local_scrapes=use_local_scrapes,
        )
        return list(base.resources["tales"])

    @dlt.resource(
        name="cross_gaelic_atu_alignments",
        write_disposition="merge",
        primary_key="alignment_id",
    )
    def cross_gaelic_atu_alignments() -> Iterator[dict[str, Any]]:
        """Pair Irish (`ga`) and Scottish Gaelic (`gd`) tales sharing an ATU tale type."""
        t0 = time.monotonic()
        tales = _load_base_tales()
        ga_by_atu: dict[str, list[dict[str, Any]]] = {}
        gd_by_atu: dict[str, list[dict[str, Any]]] = {}

        for tale in tales:
            atu = tale.get("atu_number")
            if not atu:
                continue
            if tale.get("language") == "ga":
                ga_by_atu.setdefault(atu, []).append(tale)
            elif tale.get("language") == "gd":
                gd_by_atu.setdefault(atu, []).append(tale)

        emitted = 0
        for atu_number in sorted(set(ga_by_atu).intersection(gd_by_atu)):
            for ga_tale in ga_by_atu[atu_number]:
                for gd_tale in gd_by_atu[atu_number]:
                    ga_motifs = set(ga_tale.get("motifs") or [])
                    gd_motifs = set(gd_tale.get("motifs") or [])
                    shared_motifs = sorted(ga_motifs & gd_motifs)
                    union_motifs = ga_motifs | gd_motifs
                    motif_jaccard = (
                        round(len(shared_motifs) / len(union_motifs), 4) if union_motifs else 0.0
                    )
                    cognates = _detect_shared_cognates(
                        f"{ga_tale.get('transcription', '')} {ga_tale.get('standardized_transcription', '')}",
                        str(gd_tale.get("transcription", "")),
                    )
                    distance_km = _haversine_km(
                        ga_tale.get("latitude"),
                        ga_tale.get("longitude"),
                        gd_tale.get("latitude"),
                        gd_tale.get("longitude"),
                    )
                    alignment_id = f"{atu_number.lower().replace(' ', '_')}__{ga_tale['tale_id']}__{gd_tale['tale_id']}"
                    emitted += 1
                    yield {
                        "alignment_id": alignment_id,
                        "atu_number": atu_number,
                        "atu_title": ga_tale.get("atu_title") or gd_tale.get("atu_title") or "",
                        "ga_tale_id": ga_tale["tale_id"],
                        "ga_title": ga_tale["title"],
                        "ga_collection": ga_tale["collection"],
                        "ga_collector": ga_tale["collector"],
                        "ga_county": ga_tale.get("county"),
                        "ga_townland": ga_tale.get("townland_ga") or ga_tale.get("townland"),
                        "ga_logainm_id": ga_tale.get("logainm_id"),
                        "ga_source_url": ga_tale["source_url"],
                        "gd_tale_id": gd_tale["tale_id"],
                        "gd_title": gd_tale["title"],
                        "gd_collection": gd_tale["collection"],
                        "gd_collector": gd_tale["collector"],
                        "gd_county": gd_tale.get("county"),
                        "gd_townland": gd_tale.get("townland_gd") or gd_tale.get("townland"),
                        "gd_source_url": gd_tale["source_url"],
                        "shared_motifs": shared_motifs,
                        "motif_jaccard_score": motif_jaccard,
                        "shared_cognates": cognates,
                        "cognate_count": len(cognates),
                        "distance_km": distance_km,
                        "computed_at": datetime.now(UTC).isoformat(),
                    }

        RunLineageRecorder().record_file_processing(
            pipeline_stage="hidden_heritages_cross_gaelic_alignment",
            source_path=f"{HIDDEN_HERITAGES_BASE}/{{ga,gd}}/s",
            source_sha256=hashlib.sha256(f"cross_gaelic:{emitted}".encode()).hexdigest(),
            jurisdiction="IE_GB_SCT",
            subject_slug="gaeilge_gaidhlig",
            converter_or_structured_fn="dlt_sources.cultural_heritage.hidden_heritages_extended",
            duration_ms=(time.monotonic() - t0) * 1000.0,
            output_table="hidden_heritages_extended.cross_gaelic_atu_alignments",
            rows_emitted=emitted,
        )

    @dlt.resource(
        name="oral_histories",
        write_disposition="merge",
        primary_key="history_id",
    )
    def oral_histories() -> Iterator[dict[str, Any]]:
        """Long-form Gaelic oral-history & seanchas narratives from NFC (`CBE`) and `SSS`."""
        for tale in _load_base_tales():
            year = tale.get("collection_year")
            decade = f"{(int(year) // 10) * 10}s" if year else "unknown"
            yield {
                "history_id": f"oh_{tale['tale_id']}",
                "tale_id": tale["tale_id"],
                "language": tale["language"],
                "collection": tale["collection"],
                "archive": tale["archive"],
                "county": tale.get("county") or "",
                "country": tale.get("country") or "",
                "decade": decade,
                "collector": tale.get("collector") or "",
                "informant": tale.get("informant") or "",
                "summary": tale.get("title_en") or tale["title"],
                "diplomatic_transcript": tale.get("transcription") or "",
                "standardized_transcript": tale.get("standardized_transcription") or "",
                "manuscript_image_url": tale.get("image_url") or "",
                "transcript_url": tale["source_url"],
                "fetched_at": datetime.now(UTC).isoformat(),
            }

    @dlt.resource(
        name="place_name_lore",
        write_disposition="merge",
        primary_key="lore_id",
    )
    def place_name_lore() -> Iterator[dict[str, Any]]:
        """Dindshenchas / place-name lore anchored to Logainm & Hebridean WGS84 coordinates."""
        for tale in _load_base_tales():
            if tale.get("latitude") is None or tale.get("longitude") is None:
                continue
            yield {
                "lore_id": f"place_{tale['tale_id']}",
                "tale_id": tale["tale_id"],
                "language": tale["language"],
                "place_name_ga": tale.get("townland_ga"),
                "place_name_gd": tale.get("townland_gd"),
                "place_name_en": tale.get("townland"),
                "parish": tale.get("parish"),
                "county": tale.get("county"),
                "country": tale.get("country"),
                "logainm_id": tale.get("logainm_id"),
                "latitude": tale.get("latitude"),
                "longitude": tale.get("longitude"),
                "atu_number": tale.get("atu_number"),
                "transcript_excerpt": (tale.get("standardized_transcription") or tale.get("transcription") or "")[:280],
                "source_url": tale["source_url"],
                "fetched_at": datetime.now(UTC).isoformat(),
            }

    yield cross_gaelic_atu_alignments
    yield oral_histories
    yield place_name_lore


__all__ = [
    "GOIDELIC_COGNATE_LEXICON",
    "hidden_heritages_extended_source",
]
