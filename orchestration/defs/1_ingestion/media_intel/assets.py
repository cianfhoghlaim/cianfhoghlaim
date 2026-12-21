"""Layer 1 Ingestion — 13 DLT source assets for the media-intel reference-corpus spine."""
from typing import Any

from dagster import AssetExecutionContext, asset


@asset(
    group_name="1_ingestion_media_intel_cross_comics",
    compute_kind="dlt",
    description="Class A — Comics. Ingests Jonathan Hickman Marvel panel descriptors (description-only).",
)
def marvel_hickman_comics_l1(context: AssetExecutionContext) -> dict[str, Any]:
    from dlt_sources.media_comics.comics.hickman_marvel.scrape import (
        marvel_hickman_panel_descriptors,
    )

    rows = list(marvel_hickman_panel_descriptors())
    context.add_output_metadata({"row_count": len(rows)})
    return {"rows": rows, "row_count": len(rows)}


@asset(
    group_name="1_ingestion_media_intel_cross_prose",
    compute_kind="dlt",
    description="Class B — Prose. Ingests Wheel of Time passage descriptors (0-pixel control group).",
)
def wheel_of_time_prose_l1(context: AssetExecutionContext) -> dict[str, Any]:
    from dlt_sources.media_text.prose.wheel_of_time.scrape import (
        wheel_of_time_passage_descriptors,
    )

    rows = list(wheel_of_time_passage_descriptors())
    context.add_output_metadata({"row_count": len(rows)})
    return {"rows": rows, "row_count": len(rows)}


@asset(
    group_name="1_ingestion_media_intel_cross_animation",
    compute_kind="dlt",
    description="Class C — Animation. Ingests ATLA / Korra frame descriptors (description-only).",
)
def avatar_animation_l1(context: AssetExecutionContext) -> dict[str, Any]:
    from dlt_sources.media_text.animation.atla_korra_aang_film.scrape import (
        avatar_frame_descriptors,
    )

    rows = list(avatar_frame_descriptors())
    context.add_output_metadata({"row_count": len(rows)})
    return {"rows": rows, "row_count": len(rows)}


@asset(
    group_name="1_ingestion_media_intel_cross_games",
    compute_kind="dlt",
    description="Class D — Games. Ingests local deterministic gameplay capture descriptors (description-only).",
)
def gameplay_capture_l1(context: AssetExecutionContext) -> dict[str, Any]:
    from dlt_sources.media_games.games.hades_wow_golden_sun_pokemon.capture import (
        gameplay_capture_descriptors,
    )

    rows = list(gameplay_capture_descriptors())
    context.add_output_metadata({"row_count": len(rows)})
    return {"rows": rows, "row_count": len(rows)}


@asset(
    group_name="1_ingestion_media_intel_cross_official",
    compute_kind="dlt",
    description="Class E — Official educational body sub-bucket (NCCA / SEC / DfE / SQA / WJEC).",
)
def ncca_sec_dfe_sqa_wjec_desc_l1(context: AssetExecutionContext) -> dict[str, Any]:
    from dlt_sources.media_text.official.ncca_sec_celt_duchas_wikipedia.scrape import (
        ncca_sec_dfe_sqa_wjec_desc_source,
    )

    rows = [record for src in ncca_sec_dfe_sqa_wjec_desc_source() for record in src]
    context.add_output_metadata({"row_count": len(rows)})
    return {"rows": rows, "row_count": len(rows)}


@asset(
    group_name="1_ingestion_media_intel_gb_cross_official",
    compute_kind="dlt",
    description="Class E — Official UK government sub-bucket.",
)
def uk_government_l1(context: AssetExecutionContext) -> dict[str, Any]:
    from dlt_sources.media_text.official.government.uk.scrape import uk_government_source

    rows = [record for src in uk_government_source() for record in src]
    context.add_output_metadata({"row_count": len(rows)})
    return {"rows": rows, "row_count": len(rows)}


@asset(
    group_name="1_ingestion_media_intel_ie_official",
    compute_kind="dlt",
    description="Class E — Official Ireland government sub-bucket.",
)
def ie_government_l1(context: AssetExecutionContext) -> dict[str, Any]:
    from dlt_sources.media_text.official.government.ie.scrape import ie_government_source

    rows = [record for src in ie_government_source() for record in src]
    context.add_output_metadata({"row_count": len(rows)})
    return {"rows": rows, "row_count": len(rows)}


@asset(
    group_name="1_ingestion_media_intel_gb_cdp_official",
    compute_kind="dlt",
    description="Class E — Official Crown Dependencies government sub-bucket.",
)
def crown_dependencies_government_l1(context: AssetExecutionContext) -> dict[str, Any]:
    from dlt_sources.media_text.official.government.crown_dependencies.scrape import (
        crown_dependencies_government_source,
    )

    rows = [record for src in crown_dependencies_government_source() for record in src]
    context.add_output_metadata({"row_count": len(rows)})
    return {"rows": rows, "row_count": len(rows)}


@asset(
    group_name="1_ingestion_media_intel_gb_eng_official",
    compute_kind="dlt",
    description="Class E — Official UK departments sub-bucket.",
)
def uk_departments_l1(context: AssetExecutionContext) -> dict[str, Any]:
    from dlt_sources.media_text.official.departments.uk.scrape import uk_departments_source

    rows = [record for src in uk_departments_source() for record in src]
    context.add_output_metadata({"row_count": len(rows)})
    return {"rows": rows, "row_count": len(rows)}


@asset(
    group_name="1_ingestion_media_intel_ie_official",
    compute_kind="dlt",
    description="Class E — Official Ireland departments sub-bucket.",
)
def ie_departments_l1(context: AssetExecutionContext) -> dict[str, Any]:
    from dlt_sources.media_text.official.departments.ie.scrape import ie_departments_source

    rows = [record for src in ie_departments_source() for record in src]
    context.add_output_metadata({"row_count": len(rows)})
    return {"rows": rows, "row_count": len(rows)}


@asset(
    group_name="1_ingestion_media_intel_gb_sct_official",
    compute_kind="dlt",
    description="Class E — Official Scotland departments sub-bucket.",
)
def sct_departments_l1(context: AssetExecutionContext) -> dict[str, Any]:
    from dlt_sources.media_text.official.departments.sct.scrape import sct_departments_source

    rows = [record for src in sct_departments_source() for record in src]
    context.add_output_metadata({"row_count": len(rows)})
    return {"rows": rows, "row_count": len(rows)}


@asset(
    group_name="1_ingestion_media_intel_gb_wls_official",
    compute_kind="dlt",
    description="Class E — Official Wales departments sub-bucket.",
)
def wls_departments_l1(context: AssetExecutionContext) -> dict[str, Any]:
    from dlt_sources.media_text.official.departments.wls.scrape import wls_departments_source

    rows = [record for src in wls_departments_source() for record in src]
    context.add_output_metadata({"row_count": len(rows)})
    return {"rows": rows, "row_count": len(rows)}


@asset(
    group_name="1_ingestion_media_intel_gb_nir_official",
    compute_kind="dlt",
    description="Class E — Official Northern Ireland departments sub-bucket.",
)
def ni_departments_l1(context: AssetExecutionContext) -> dict[str, Any]:
    from dlt_sources.media_text.official.departments.ni.scrape import ni_departments_source

    rows = [record for src in ni_departments_source() for record in src]
    context.add_output_metadata({"row_count": len(rows)})
    return {"rows": rows, "row_count": len(rows)}


__all__ = [
    "avatar_animation_l1",
    "crown_dependencies_government_l1",
    "gameplay_capture_l1",
    "ie_departments_l1",
    "ie_government_l1",
    "marvel_hickman_comics_l1",
    "ncca_sec_dfe_sqa_wjec_desc_l1",
    "ni_departments_l1",
    "sct_departments_l1",
    "uk_departments_l1",
    "uk_government_l1",
    "wheel_of_time_prose_l1",
    "wls_departments_l1",
]
