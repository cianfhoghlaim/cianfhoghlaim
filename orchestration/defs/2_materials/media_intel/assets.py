"""Layer 2 Materials — 5 Pydantic v2 extraction assets for the media-intel 7-axis MediaDescriptor."""
from typing import Any

from dagster import AssetExecutionContext, asset


@asset(
    group_name="2_materials_media_intel_cross_comics",
    compute_kind="structured",
    description="L2 Materials — Class A. Extracts 7-axis MediaDescriptor via ExtractComicDescriptor (3-tier MODEL_REGISTRY).",
)
def comic_descriptor_l2(
    context: AssetExecutionContext,
    marvel_hickman_comics_l1: dict[str, Any],
) -> dict[str, Any]:
    from agents.meaisinfhoghlaim.media_intel import extract_comic_descriptor_tool

    descriptors = [
        extract_comic_descriptor_tool(
            image_url=row.get("source_url", ""),
            caption_text=row.get("work", ""),
            source_url=row.get("source_url", ""),
            source_page=1,
            work=row.get("work", ""),
        )
        for row in marvel_hickman_comics_l1["rows"]
    ]
    context.add_output_metadata({"descriptor_count": len(descriptors)})
    return {"descriptors": descriptors, "descriptor_count": len(descriptors)}


@asset(
    group_name="2_materials_media_intel_cross_prose",
    compute_kind="structured",
    description="L2 Materials — Class B. Extracts 7-axis MediaDescriptor via ExtractProseDescriptor (3-tier MODEL_REGISTRY).",
)
def prose_descriptor_l2(
    context: AssetExecutionContext,
    wheel_of_time_prose_l1: dict[str, Any],
) -> dict[str, Any]:
    from agents.meaisinfhoghlaim.media_intel import extract_prose_descriptor_tool

    descriptors = [
        extract_prose_descriptor_tool(
            text=row.get("work", ""),
            source_url=row.get("source_url", ""),
            source_paragraph=1,
            work=row.get("work", "The Wheel of Time"),
        )
        for row in wheel_of_time_prose_l1["rows"]
    ]
    context.add_output_metadata({"descriptor_count": len(descriptors)})
    return {"descriptors": descriptors, "descriptor_count": len(descriptors)}


@asset(
    group_name="2_materials_media_intel_cross_animation",
    compute_kind="structured",
    description="L2 Materials — Class C. Extracts 7-axis MediaDescriptor via ExtractAnimationDescriptor (3-tier MODEL_REGISTRY).",
)
def animation_descriptor_l2(
    context: AssetExecutionContext,
    avatar_animation_l1: dict[str, Any],
) -> dict[str, Any]:
    from agents.meaisinfhoghlaim.media_intel import extract_animation_descriptor_tool

    descriptors = [
        extract_animation_descriptor_tool(
            image_url=row.get("source_url", ""),
            audio=None,
            subtitle=row.get("work", ""),
            source_url=row.get("source_url", ""),
            source_frame=1,
            work=row.get("work", ""),
        )
        for row in avatar_animation_l1["rows"]
    ]
    context.add_output_metadata({"descriptor_count": len(descriptors)})
    return {"descriptors": descriptors, "descriptor_count": len(descriptors)}


@asset(
    group_name="2_materials_media_intel_cross_games",
    compute_kind="structured",
    description="L2 Materials — Class D. Extracts 7-axis MediaDescriptor via ExtractGameplayDescriptor (description-only).",
)
def gameplay_descriptor_l2(
    context: AssetExecutionContext,
    gameplay_capture_l1: dict[str, Any],
) -> dict[str, Any]:
    from agents.meaisinfhoghlaim.media_intel import extract_gameplay_descriptor_tool

    descriptors = [
        extract_gameplay_descriptor_tool(
            image_url=row.get("source_url", ""),
            session_log=row.get("work", ""),
            source_url=row.get("source_url", ""),
            source_timestamp=row.get("source_timestamp", ""),
            work=row.get("work", ""),
        )
        for row in gameplay_capture_l1["rows"]
    ]
    context.add_output_metadata({"descriptor_count": len(descriptors)})
    return {"descriptors": descriptors, "descriptor_count": len(descriptors)}


@asset(
    group_name="2_materials_media_intel_cross_official",
    compute_kind="structured",
    description="L2 Materials — Class E. Extracts 7-axis MediaDescriptor via ExtractOfficialDocumentDescriptor.",
)
def official_document_descriptor_l2(
    context: AssetExecutionContext,
    ncca_sec_dfe_sqa_wjec_desc_l1: dict[str, Any],
    uk_government_l1: dict[str, Any],
    ie_government_l1: dict[str, Any],
    crown_dependencies_government_l1: dict[str, Any],
    uk_departments_l1: dict[str, Any],
    ie_departments_l1: dict[str, Any],
    sct_departments_l1: dict[str, Any],
    wls_departments_l1: dict[str, Any],
    ni_departments_l1: dict[str, Any],
) -> dict[str, Any]:
    from agents.meaisinfhoghlaim.media_intel import extract_official_document_descriptor_tool

    all_official_rows = (
        ncca_sec_dfe_sqa_wjec_desc_l1["rows"]
        + uk_government_l1["rows"]
        + ie_government_l1["rows"]
        + crown_dependencies_government_l1["rows"]
        + uk_departments_l1["rows"]
        + ie_departments_l1["rows"]
        + sct_departments_l1["rows"]
        + wls_departments_l1["rows"]
        + ni_departments_l1["rows"]
    )
    descriptors = [
        extract_official_document_descriptor_tool(
            pdf_page_url=row.get("source_url", ""),
            metadata=f"Issuer: {row.get('rights_holder', '')}; Date: unknown; Version: unknown",
            source_url=row.get("source_url", ""),
            source_timestamp=row.get("source_timestamp", ""),
            work=row.get("work", row.get("title", "")),
        )
        for row in all_official_rows
    ]
    context.add_output_metadata({"descriptor_count": len(descriptors)})
    return {"descriptors": descriptors, "descriptor_count": len(descriptors)}


__all__ = [
    "animation_descriptor_l2",
    "comic_descriptor_l2",
    "gameplay_descriptor_l2",
    "official_document_descriptor_l2",
    "prose_descriptor_l2",
]
