"""Dagster asset wiring Wave 3 RAGAS & Citation Groundedness evaluations into observability_lineage.duckdb."""

import dagster as dg

from scripts.run_wave3_ragas_eval_batch import run_wave3_ragas_eval


@dg.asset(
    key=dg.AssetKey(["british_isles", "observability", "wave3_ragas_eval_runs"]),
    group_name="british_isles_education",
    description="Evaluates all 6 core English-first syllabus provenance subjects and records RAGAS runs in observability_lineage.duckdb.",
    tags={"stage": "stage_1_english_first", "wave": "wave_3"},
)
def wave3_ragas_eval_runs(context) -> dg.MaterializeResult:
    summary = run_wave3_ragas_eval()
    context.log.info(
        f"Evaluated {summary['subjects_evaluated']} subjects; all_passed={summary['all_passed']}"
    )
    return dg.MaterializeResult(
        metadata={
            "subjects_evaluated": int(summary["subjects_evaluated"]),
            "all_passed": bool(summary["all_passed"]),
        }
    )
