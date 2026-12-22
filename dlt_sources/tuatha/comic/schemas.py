"""dlt_sources/media_comics/schemas.py — Canonical DuckLake table schemas for Comic Scholarship & Tuatha Media-Intel.

Mirrors `scripts/_curriculum_table_schemas.py` and enforces the `media-intel`
description-only invariant (`provenance_shippable == False` — zero raw pixels
or copyrighted panel blobs are ever stored in DuckLake or LanceDB).
"""
from __future__ import annotations

from typing import Literal, TypedDict

AcquisitionStatus = Literal["owned_in_codex", "wanted_in_issuarr", "cbl_matched", "untracked"]


class ComicCaptureRow(TypedDict):
    capture_sha256: str
    capture_id: str
    capture_filename: str
    local_capture_uri: str
    captured_at: str
    reading_session_id: str
    series_slug: str
    series_title: str
    volume_start_year: int | None
    issue_number_hint: str
    story_arc: str
    publisher: str
    imprint: str
    writer: str
    penciler: str
    inker: str
    colorist: str
    characters_json: str
    attribution_confidence: float
    attribution_evidence: str
    page_format: str
    panel_count: int
    gutter_and_border_style: str
    line_and_inking_style: str
    lighting_and_color_mood: str
    dominant_hex_json: str
    accent_hex_json: str
    emissive_hex_json: str
    contrast_strategy: str
    palette_art_note: str
    narrative_and_mythology_notes: str
    comparative_theme: str
    comparative_cultural_context: str
    comparative_genre: str
    comparative_general_vision: str
    tuatha_mmo_design_notes: str
    provenance_rights_holder: str
    provenance_licence: str
    provenance_derivation_class: Literal["description_only"]
    provenance_shippable: Literal[False]
    extraction_backend: str
    extracted_at: str
    stub: bool


class ComicSeriesCatalogRow(TypedDict):
    series_slug: str
    series_title: str
    volume_start_year: int | None
    publisher: str
    imprint: str
    primary_writer: str
    primary_artist: str
    primary_colorist: str
    capture_count: int
    metron_series_id: int | None
    comicvine_volume_id: int | None
    codex_owned_issues: int
    issuarr_status: AcquisitionStatus
    matched_cbl_lists_json: str
    catalog_search_queries_json: str
    updated_at: str


class ComicCreatorStyleRow(TypedDict):
    creator_style_id: str
    creator_name: str
    role: Literal["writer", "penciler", "inker", "colorist"]
    series_slug: str
    series_title: str
    publisher: str
    sample_capture_count: int
    signature_hex_palette_json: str
    style_summary: str
    lc_art_comparative_note: str
    updated_at: str


class ComicTuathaDescriptorRow(TypedDict):
    descriptor_id: str
    capture_sha256: str
    work: str
    scene_id: str
    medium: Literal["Comic"]
    actor: str
    power_name: str
    power_system: str
    element: str
    scale_tier: str
    dominant_hex_json: str
    emissive_hex_json: str
    visual_composition: str
    motion_vocabulary: str
    vfx_particle_notes: str
    anam_celtic_deity_hint: str
    tuatha_mmo_design_notes: str
    provenance_rights_holder: str
    provenance_shippable: Literal[False]
    extracted_at: str
    stub: bool


COMIC_TABLE_SCHEMAS: dict[str, type] = {
    "media_comics_captures": ComicCaptureRow,
    "media_comics_series_catalog": ComicSeriesCatalogRow,
    "media_comics_creator_styles": ComicCreatorStyleRow,
    "media_comics_tuatha_descriptors": ComicTuathaDescriptorRow,
}

COMIC_PRIMARY_KEYS: dict[str, tuple[str, ...]] = {
    "media_comics_captures": ("capture_sha256",),
    "media_comics_series_catalog": ("series_slug",),
    "media_comics_creator_styles": ("creator_name", "role", "series_slug"),
    "media_comics_tuatha_descriptors": ("descriptor_id",),
}

COMIC_CANONICAL_TABLE_NAMES: dict[str, str] = {
    "media_comics_captures": "cianfhoghlaim.media.comics.captures",
    "media_comics_series_catalog": "cianfhoghlaim.media.comics.series_catalog",
    "media_comics_creator_styles": "cianfhoghlaim.media.comics.creator_styles",
    "media_comics_tuatha_descriptors": "cianfhoghlaim.media.comics.tuatha_descriptors",
}


def assert_comic_row_description_only(row: dict[str, object]) -> None:
    """Enforce the strict `media-intel` description-only (`shippable=False`) invariant."""
    if "provenance_shippable" in row and row["provenance_shippable"] is not False:
        raise ValueError(
            f"Comic lakehouse row violates description-only invariant: "
            f"provenance_shippable must be False, got {row['provenance_shippable']!r}"
        )
    for forbidden_key in ("image_bytes", "raw_png", "image_b64", "panel_pixels"):
        if forbidden_key in row:
            raise ValueError(
                f"Comic lakehouse row contains forbidden pixel payload key {forbidden_key!r}"
            )


__all__ = [
    "COMIC_CANONICAL_TABLE_NAMES",
    "COMIC_PRIMARY_KEYS",
    "COMIC_TABLE_SCHEMAS",
    "AcquisitionStatus",
    "ComicCaptureRow",
    "ComicCreatorStyleRow",
    "ComicSeriesCatalogRow",
    "ComicTuathaDescriptorRow",
    "assert_comic_row_description_only",
]
