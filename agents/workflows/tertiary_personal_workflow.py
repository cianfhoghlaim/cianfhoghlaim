"""tertiary_personal_workflow — ADK 2 Pillar 1 Workflow graph for UoG tertiary students.

Per openspec/changes/2026-09-23-upgrade-to-adk2-pillars-1-2-3-v1/.

    START ─► load_profile (function, 0 LLM) ─► uoa_portal (agent)
                                                │
                                                ▼
                                       students_union_root (agent)

Licence: BUSL-1.1 Cianfhoghlaim edition (per LICENSE.md).
"""
from __future__ import annotations

import logging
import os

from google.adk import Event, Workflow
from google.adk.workflow import START

logger = logging.getLogger(__name__)


def load_profile(_ctx, _node_input):
    student_id = os.environ.get("UO_PORTAL_USER", "default")
    return Event(output={
        "student_id": student_id,
        "programmes_url": f"md:cianfhoghlaim.tertiary.uog.modules/{student_id}/programmes",
    })


def _personal_archive():
    from agents.adk.personal_archive_module_assistant import (
        personal_archive_module_assistant,
    )

    return personal_archive_module_assistant


def _education_research():
    from agents.adk.education_research_agent import education_research_agent

    return education_research_agent


def build_tertiary_personal_workflow() -> Workflow:
    return Workflow(
        name="tertiary_personal_workflow",
        description=(
            "UoG tertiary personal workflow (Pillar 1 graph): "
            "load_profile (0 LLM) → personal_archive_module_assistant → education_research_agent."
        ),
        edges=[
            (START, load_profile, _personal_archive(), _education_research()),
        ],
    )


_workflow_cache: Workflow | None = None


def __getattr__(name: str):
    global _workflow_cache
    if name == "tertiary_personal_workflow":
        if _workflow_cache is None:
            _workflow_cache = build_tertiary_personal_workflow()
        return _workflow_cache
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
