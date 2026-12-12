"""ADK Web entrypoint (`root_agent`) for the Cianfhoghlaim root coordinator."""
from __future__ import annotations

from agents.adk.litellm_agent import make_litellm_agent
from agents.adk.lc_subject_agent import lc_subject_agent
from agents.adk.jc_subject_agent import jc_subject_agent
from agents.adk.geospatial_agent import geospatial_agent

root_agent = make_litellm_agent(
    name="cianfhoghlaim_root",
    description=(
        "Cianfhoghlaim root educational coordinator routing across Irish "
        "Leaving Certificate, Junior Cycle, and British Isles geospatial agents."
    ),
    model_alias="default",
    temperature=0.3,
    instruction=(
        "You are the Cianfhoghlaim root coordinator. Delegate Leaving "
        "Certificate queries to `lc_subject_agent`, Junior Cycle queries to "
        "`jc_subject_agent`, and spatial/LSOA/school-access queries to "
        "`geospatial_agent`."
    ),
    sub_agents=[lc_subject_agent, jc_subject_agent, geospatial_agent],
)

__all__ = ["root_agent"]
