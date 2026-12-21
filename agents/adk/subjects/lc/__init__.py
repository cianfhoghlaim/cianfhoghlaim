"""Ireland Leaving Certificate per-subject agents & Phase 1 study planner (`agents.adk.subjects.lc`)."""
from __future__ import annotations

from .applied_mathematics import applied_mathematics_agent
from .biology import biology_agent
from .chemistry import chemistry_agent
from .computer_science import computer_science_agent
from .english import english_agent
from .gaeilge import gaeilge_agent
from .geography import geography_agent
from .mathematics import mathematics_agent
from .physics import physics_agent
from .planner import generate_study_plan

__all__ = [
    "applied_mathematics_agent",
    "biology_agent",
    "chemistry_agent",
    "computer_science_agent",
    "english_agent",
    "gaeilge_agent",
    "generate_study_plan",
    "geography_agent",
    "mathematics_agent",
    "physics_agent",
]
