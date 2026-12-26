"""Layer 5 Agent Ops — ADK media_descriptor_agent execution asset, job, and schedule."""
from typing import Any

from dagster import (
    AssetExecutionContext,
    DefaultScheduleStatus,
    Definitions,
    ScheduleDefinition,
    asset,
    define_asset_job,
)

from cianfhoghlaim.model_registry import MODEL_REGISTRY


@asset(
    group_name="5_agent_ops_media_intel_cross_media",
    compute_kind="adk",
    description=(
        "L5 Agent Ops — ADK media_descriptor_agent execution asset "
        "(3-tier MODEL_REGISTRY Gemini 4 Neon -> Vertex -> Unsloth Gemma 4)."
    ),
)
def media_descriptor_agent_run(
    context: AssetExecutionContext,
    media_intel_explorer_cross_medium_notebook: dict[str, Any],
) -> dict[str, Any]:
    resolved_model = MODEL_REGISTRY.resolve("text_llm", "default")
    ready = bool(media_intel_explorer_cross_medium_notebook["ready"])
    context.add_output_metadata(
        {
            "agent": "media_descriptor_agent",
            "model": resolved_model,
            "ready": ready,
        }
    )
    return {
        "agent": "media_descriptor_agent",
        "model": resolved_model,
        "ready": ready,
    }


media_intel_job = define_asset_job(
    name="media_intel_job",
    selection=[
        "marvel_hickman_comics_l1",
        "wheel_of_time_prose_l1",
        "avatar_animation_l1",
        "gameplay_capture_l1",
        "ncca_sec_dfe_sqa_wjec_desc_l1",
        "uk_government_l1",
        "ie_government_l1",
        "crown_dependencies_government_l1",
        "uk_departments_l1",
        "ie_departments_l1",
        "sct_departments_l1",
        "wls_departments_l1",
        "ni_departments_l1",
        "comic_descriptor_l2",
        "prose_descriptor_l2",
        "animation_descriptor_l2",
        "gameplay_descriptor_l2",
        "official_document_descriptor_l2",
        "media_descriptors_embedding",
        "cross_medium_compare_embedding",
        "media_intel_explorer_per_medium_notebook",
        "media_intel_explorer_cross_medium_notebook",
        "media_descriptor_agent_run",
    ],
)

media_intel_daily = ScheduleDefinition(
    name="media_intel_daily",
    cron_schedule="0 2 * * *",
    job=media_intel_job,
    execution_timezone="UTC",
    default_status=DefaultScheduleStatus.STOPPED,
)

defs = Definitions(
    assets=[media_descriptor_agent_run],
    jobs=[media_intel_job],
    schedules=[media_intel_daily],
)

__all__ = [
    "defs",
    "media_descriptor_agent_run",
    "media_intel_daily",
    "media_intel_job",
]
