"""8 NCCA Leaving Certificate Subject Specialists (`agents.tuatha`)."""
from __future__ import annotations

import importlib
from typing import Any

from .wiring import (
    NCCA_SUBJECT_SPECS,
    SubjectAgentWiring,
    build_ncca_subject_agent,
    register_ncca_subjects_in_agent_registry,
)

_LAZY_SUBJECTS: dict[str, tuple[str, str]] = {
    "gael_agent": (".gael_agent", "gael_agent"),
    "math_agent": (".math_agent", "math_agent"),
    "appm_agent": (".appm_agent", "appm_agent"),
    "chem_agent": (".chem_agent", "chem_agent"),
    "comp_agent": (".comp_agent", "comp_agent"),
    "engl_agent": (".engl_agent", "engl_agent"),
    "geog_agent": (".geog_agent", "geog_agent"),
    "hist_agent": (".hist_agent", "hist_agent"),
}


def __getattr__(name: str) -> Any:
    if name in _LAZY_SUBJECTS:
        mod_path, attr = _LAZY_SUBJECTS[name]
        mod = importlib.import_module(mod_path, __name__)
        return getattr(mod, attr)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "NCCA_SUBJECT_SPECS",
    "SubjectAgentWiring",
    "appm_agent",
    "build_ncca_subject_agent",
    "chem_agent",
    "comp_agent",
    "engl_agent",
    "gael_agent",
    "geog_agent",
    "hist_agent",
    "math_agent",
    "register_ncca_subjects_in_agent_registry",
]
