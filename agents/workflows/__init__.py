"""agents.workflows — ADK 2 Pillar 1 Workflow graphs.

Per openspec/changes/2026-09-23-upgrade-to-adk2-pillars-1-2-3-v1/.
3 Workflow(edges=...) graphs that replace the 1.x keyword-based agent
routing with explicit graphs:

  - teacher_daily_workflow: lesson_planner → assessment_scorer → sen_pastoral
  - student_secondary_workflow: homework_tracker → cba_planner → study_plan → exam_timetable
  - tertiary_personal_workflow: uoa_portal → students_union_root

The 5 Pillar-3 deep-research pipelines live in their own modules:
  - aistear_deep_research
  - primary_deep_research
  - jc_deep_research
  - sc_deep_research
  - tertiary_deep_research

Licence: BUSL-1.1 Cianfhoghlaim edition (per LICENSE.md).
"""
from __future__ import annotations

import importlib
from typing import Any

_LAZY_WORKFLOWS: dict[str, tuple[str, str]] = {
    "teacher_daily_workflow": (".teacher_daily_workflow", "teacher_daily_workflow"),
    "student_secondary_workflow": (".student_secondary_workflow", "student_secondary_workflow"),
    "tertiary_personal_workflow": (".tertiary_personal_workflow", "tertiary_personal_workflow"),
    "aistear_deep_research": (".aistear_deep_research", "aistear_deep_research"),
    "primary_deep_research": (".primary_deep_research", "primary_deep_research"),
    "jc_deep_research": (".jc_deep_research", "jc_deep_research"),
    "sc_deep_research": (".sc_deep_research", "sc_deep_research"),
    "tertiary_deep_research": (".tertiary_deep_research", "tertiary_deep_research"),
    "run_aistear_deep_research": (".aistear_deep_research", "run_aistear_deep_research"),
    "run_primary_deep_research": (".primary_deep_research", "run_primary_deep_research"),
    "run_jc_deep_research": (".jc_deep_research", "run_jc_deep_research"),
    "run_sc_deep_research": (".sc_deep_research", "run_sc_deep_research"),
    "run_tertiary_deep_research": (".tertiary_deep_research", "run_tertiary_deep_research"),
}


def __getattr__(name: str) -> Any:
    if name in _LAZY_WORKFLOWS:
        mod_path, attr = _LAZY_WORKFLOWS[name]
        mod = importlib.import_module(mod_path, __name__)
        return getattr(mod, attr)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = list(_LAZY_WORKFLOWS)
