"""University of Galway past-exam-papers Dagster group (L1-L2 tertiary pipeline)."""
from dagster import (
    DefaultScheduleStatus,
    Definitions,
    ScheduleDefinition,
    define_asset_job,
)

from dlt_sources.british_isles.republic_of_ireland.education.university.exam_papers import (
    GROUP_NAME,
    uog_exam_assets,
)

(
    uog_exam_login_health,
    uog_exam_module_discovery,
    uog_exam_papers_download,
    uog_exam_papers_ocr_extract,
    uog_exam_los_map,
) = uog_exam_assets

_uog_exam_papers_job = define_asset_job(
    name="uog_exam_papers_job",
    selection=uog_exam_assets,
    description=(
        "Materialise every UoG exam-papers asset in order: login health -> "
        "module discovery -> paper download -> Pydantic v2 extract -> LO map."
    ),
)

uog_exam_papers_nightly = ScheduleDefinition(
    job=_uog_exam_papers_job,
    cron_schedule="0 2 * * *",
    execution_timezone="UTC",
    default_status=DefaultScheduleStatus.STOPPED,
    description=(
        "Nightly UoG exam-papers materialisation. STOPPED by default; "
        "enable once INFISICAL_TOKEN + OOG_STUDENT_PASSWORD are set."
    ),
)


def build_uog_exam_definitions() -> Definitions:
    """Build a Dagster Definitions object containing the uog_exam_papers group."""
    return Definitions(
        assets=uog_exam_assets,
        jobs=[_uog_exam_papers_job],
        schedules=[uog_exam_papers_nightly],
    )


defs = build_uog_exam_definitions()

__all__ = [
    "GROUP_NAME",
    "build_uog_exam_definitions",
    "defs",
    "uog_exam_assets",
    "uog_exam_login_health",
    "uog_exam_los_map",
    "uog_exam_module_discovery",
    "uog_exam_papers_download",
    "uog_exam_papers_nightly",
    "uog_exam_papers_ocr_extract",
]
