"""Canonical schema-naming helper for DuckLake, LanceDB, and Cognee (`schemas_src/_shared/dltq_naming.py`).

Consolidates the canonical `<quadrant>_<table>` naming contract and the
historical legacy alias mapper (`legacy_to_dlq_table_name`) into a single
source of truth (with `dltq_naming_legacy.py` retained as a thin re-export shim).

Canonical pattern:
  - DuckLake: `cianfhoghlaim.<quadrant>_<table>`
  - LanceDB:  `cianfhoghlaim.<quadrant>_<lang>_<table>`
  - Cognee:   `cianfhoghlaim.agents_<agent>`
"""
from __future__ import annotations

import re

DUCKLAKE_NAMESPACE: str = "cianfhoghlaim"

QUADRANTS: tuple[str, ...] = (
    "media",          # CocoIndex flows (per-language image-gen + asset indexes)
    "agents",         # ADK / fleet agent cognee_datasets
    "lc",             # Leaving Certificate
    "ie",             # Republic of Ireland (gov.ie circulars + NCCA policies)
    "bi",             # British Isles (en/wl/sct/ni/iom/jey/ggy)
    "meaisin",        # meaisinfhoghlaim services (alignment, OCR, evaluation)
    "tuatha",         # Tuatha formative assessment MMO
    "croilar",        # converged portal surface
    "ciandlithe",     # British Isles Law Intelligence Graph (BLIG v1)
    "ciancheiltis",   # Celtic & insular vernaculars
    "cianchosaint",   # OSINT, cyber defence & BIPP v2 accountability
    "bonneagar",      # infrastructure stacks
    "orchestration",  # Dagster assets + sensors
)

_SEGMENT_RE = re.compile(r"^[a-z][a-z0-9_]{0,62}$")

# Historical legacy dataset/table aliases mapped to canonical names.
_LEGACY_FORMS: dict[str, str] = {
    "oideachais_root": "agents_root",
    "oideachais_curriculum": "agents_curriculum",
    "oideachais_translation": "agents_translation",
    "oideachais_corpus": "agents_corpus",
    "oideachais_research": "agents_research",
    "oideachais_education_research": "agents_education_research",
    "oideachais_bunchloch_research": "agents_bunchloch_research",
    "oideachais_geospatial": "agents_geospatial",
    "oideachais_statistics": "agents_statistics",
    "oideachais_curriculum_comparison": "agents_curriculum_comparison",
    "oideachais_agui_curriculum": "agents_agui_curriculum",
    "oideachais_mcp_curriculum": "agents_mcp_curriculum",
}


def _validate_segment(value: str, name: str) -> None:
    """Raise ValueError if the segment is not a valid quadrant/table/lang token."""
    if not isinstance(value, str) or not _SEGMENT_RE.match(value):
        raise ValueError(
            f"dltq_naming: {name}={value!r} is not a valid segment "
            f"(must match {_SEGMENT_RE.pattern} - lowercase ASCII, "
            f"start with letter, <= 63 chars, [a-z0-9_] only)"
        )


def to_dlq_table_name(
    quadrant: str,
    table: str,
    language: str | None = None,
) -> str:
    """Return the canonical fully-qualified table name for `(quadrant, table[, language])`."""
    _validate_segment(quadrant, "quadrant")
    _validate_segment(table, "table")
    if language is not None:
        _validate_segment(language, "language")
        return f"{DUCKLAKE_NAMESPACE}.{quadrant}_{language}_{table}"
    return f"{DUCKLAKE_NAMESPACE}.{quadrant}_{table}"


def to_dlq_cognee_dataset(agent: str) -> str:
    """Return the canonical `cognee_dataset` name for an agent."""
    return to_dlq_table_name("agents", agent)


def to_dlq_lance_table(language: str, table: str) -> str:
    """Return the canonical LanceDB table name for a per-language media table."""
    return to_dlq_table_name("media", table, language=language)


def legacy_to_dlq_table_name(legacy: str) -> str:
    """Map a legacy Cognee/LanceDB/DuckLake table name to its canonical form."""
    if not isinstance(legacy, str) or not legacy:
        raise ValueError(
            f"dltq_naming_legacy: legacy name must be non-empty string, got {legacy!r}"
        )

    if legacy in _LEGACY_FORMS.values() or legacy.startswith(f"{DUCKLAKE_NAMESPACE}."):
        return legacy

    if legacy.startswith("oideachais_"):
        agent = legacy[len("oideachais_"):]
        return to_dlq_cognee_dataset(agent)

    if legacy.startswith("cianfhoghlaim_"):
        agent = legacy[len("cianfhoghlaim_"):]
        return to_dlq_cognee_dataset(agent)

    if legacy.startswith("media.image_gen_chunks_"):
        language = legacy[len("media.image_gen_chunks_"):]
        return to_dlq_lance_table(language, "image_gen_chunks")

    if legacy in _LEGACY_FORMS:
        return _LEGACY_FORMS[legacy]

    raise ValueError(
        f"dltq_naming_legacy: {legacy!r} is not a recognised legacy form. "
        f"Known prefixes: 'oideachais_', 'cianfhoghlaim_' (Cognee), "
        f"'media.image_gen_chunks_' (LanceDB)."
    )


__all__ = [
    "DUCKLAKE_NAMESPACE",
    "QUADRANTS",
    "_LEGACY_FORMS",
    "legacy_to_dlq_table_name",
    "to_dlq_cognee_dataset",
    "to_dlq_lance_table",
    "to_dlq_table_name",
]
