"""NCCA Leaving Certificate Geography Specialist (`agents.tuatha.geog_agent`)."""
from __future__ import annotations

from .wiring import build_ncca_subject_agent

geog_agent, geog_agent_wire = build_ncca_subject_agent("geog")
geography_agent = geog_agent

__all__ = ["geog_agent", "geog_agent_wire", "geography_agent"]
