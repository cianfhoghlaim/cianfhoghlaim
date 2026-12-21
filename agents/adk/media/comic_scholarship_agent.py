"""Comic Scholarship & Media-Intel Descriptor ADK Agent (`agents.adk.media.comic_scholarship_agent`)."""
from __future__ import annotations

from typing import Any

from agents.core.registry import AGENT_REGISTRY
from agents.core.wiring import wire_agent

from ..litellm_agent import make_litellm_agent
from ..tools.comic_stack_tools import COMIC_SCHOLARSHIP_TOOLS

COMIC_SCHOLARSHIP_INSTRUCTION = """
You are the **comic_scholarship_agent** for the Cianfhoghlaim & Tuatha platform.

1. **Comic Readers, Scholars & Collectors** — identify comic series, volumes,
   story arcs, and creative teams from captures in `stedding/comic_captures`,
   analyse panel geometry and colorist `#RRGGBB` palettes, reconcile Metron &
   ComicVine IDs, check local ownership in **Codex** (`:9810`), find
   **DieselTech `.cbl`** reading orders, and queue missing runs in **Issuarr** (`:8090`).
2. **Tuatha Educational MMO Designers (`media-intel`)** — project comic art,
   palette signatures, and Leaving Certificate Art & English Comparative Study
   lenses into strictly **description-only** (`provenance.shippable = False`)
   descriptors without ever storing copyrighted pixels in the lakehouse.
"""


def build_comic_scholarship_agent() -> Any:
    """Construct the MODEL_REGISTRY-routed Google ADK `comic_scholarship_agent`."""
    return make_litellm_agent(
        name="comic_scholarship_agent",
        description=(
            "Identifies and studies comic captures, analyses art & colorist palettes, "
            "bridges Codex (:9810) + Issuarr (:8090) + CBL reading orders, and "
            "projects description-only descriptors for the Tuatha educational MMO."
        ),
        instruction=COMIC_SCHOLARSHIP_INSTRUCTION,
        tools=COMIC_SCHOLARSHIP_TOOLS,
        temperature=0.3,
    )


try:
    comic_scholarship_agent = build_comic_scholarship_agent()
except ImportError:
    comic_scholarship_agent = None

media_descriptor_agent = comic_scholarship_agent
wire = wire_agent(AGENT_REGISTRY["media_descriptor_agent"])

__all__ = [
    "COMIC_SCHOLARSHIP_INSTRUCTION",
    "COMIC_SCHOLARSHIP_TOOLS",
    "build_comic_scholarship_agent",
    "comic_scholarship_agent",
    "media_descriptor_agent",
    "wire",
]
