"""student_secondary_workflow — ADK 2 Pillar 1 Workflow graph for JC + LC + TY students.

Per openspec/changes/2026-09-23-upgrade-to-adk2-pillars-1-2-3-v1/.

    START ─► load_subjects (function, 0 LLM) ─► homework_tracker (agent)
                                              │
                                              ▼
                                        cba_planner (agent)
                                              │
                                              ▼
                                       study_plan (agent)
                                              │
                                              ▼
                                    exam_timetable (agent)

Licence: BUSL-1.1 Cianfhoghlaim edition (per LICENSE.md).
"""
from __future__ import annotations

import logging
import os

from google.adk import Event, Workflow
from google.adk.workflow import START

logger = logging.getLogger(__name__)


def load_subjects(_ctx, _node_input):
    """The 0-LLM function node — loads the student's enrolled subjects."""
    student_id = os.environ.get("STUDENT_ID", "s00001")
    return Event(output={
        "student_id": student_id,
        "subjects_url": f"md:cianfhoghlaim.education.british_isles.ireland.class_roster/{student_id}/subjects",
    })


def _jc_subject():
    from agents.adk.jc_subject_agent import jc_subject_agent

    return jc_subject_agent


def _lc_subject():
    from agents.adk.lc_subject_agent import lc_subject_agent

    return lc_subject_agent


def _curriculum():
    from agents.adk.curriculum_agent import curriculum_agent

    return curriculum_agent


def build_student_secondary_workflow() -> Workflow:
    return Workflow(
        name="student_secondary_workflow",
        description=(
            "JC + LC + TY student workflow (Pillar 1 graph): "
            "load_subjects (0 LLM) → jc_subject_agent → lc_subject_agent → curriculum_agent."
        ),
        edges=[
            (START, load_subjects, _jc_subject(), _lc_subject(), _curriculum()),
        ],
    )


_workflow_cache: Workflow | None = None


def __getattr__(name: str):
    global _workflow_cache
    if name == "student_secondary_workflow":
        if _workflow_cache is None:
            _workflow_cache = build_student_secondary_workflow()
        return _workflow_cache
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
