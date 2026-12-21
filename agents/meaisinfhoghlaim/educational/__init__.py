"""3 Educational Agents (`agents.meaisinfhoghlaim.educational`).

Exports:
  - `academic_history_agent`
  - `celtic_grammar_agent`
  - `celtic_morphology_agent`
"""
from __future__ import annotations

import importlib
from typing import Any

_LAZY_EDU_AGENTS: dict[str, tuple[str, str]] = {
    "academic_history_agent": (".academic_history_agent", "academic_history_agent"),
    "academic_history_agent_wire": (".academic_history_agent", "academic_history_agent_wire"),
    "celtic_grammar_agent": (".celtic_grammar_agent", "celtic_grammar_agent"),
    "celtic_grammar_agent_wire": (".celtic_grammar_agent", "celtic_grammar_agent_wire"),
    "celtic_morphology_agent": (".celtic_morphology_agent", "celtic_morphology_agent"),
    "celtic_morphology_agent_wire": (".celtic_morphology_agent", "celtic_morphology_agent_wire"),
}


def __getattr__(name: str) -> Any:
    if name in _LAZY_EDU_AGENTS:
        mod_path, attr = _LAZY_EDU_AGENTS[name]
        mod = importlib.import_module(mod_path, __name__)
        return getattr(mod, attr)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = list(_LAZY_EDU_AGENTS)
