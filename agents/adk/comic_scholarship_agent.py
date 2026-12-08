"""agents/adk/comic_scholarship_agent.py — Google ADK Agent for Comic Scholarship & Stack Automation.

Constructed via `make_litellm_agent` (`MODEL_REGISTRY` 3-tier Gemini -> Vertex ->
local Unsloth Gemma 4 chain; zero hardcoded model strings). Bridges:
  - Standalone comic reading, studying, art/colorist analysis, and documentation
  - Live deployed `bonneagar` comic stack (`Issuarr :8090`, `Codex :9810`,
    `DieselTech CBL` reading orders, Metron & ComicVine catalogs)
  - Tuatha Educational MMO `media-intel` (`provenance.shippable = False` invariant)
"""
from __future__ import annotations

from typing import Any

from .litellm_agent import make_litellm_agent
from .tools.comic_stack_tools import COMIC_SCHOLARSHIP_TOOLS

COMIC_SCHOLARSHIP_INSTRUCTION = """
You are the **comic_scholarship_agent** for the Cianfhoghlaim & Tuatha platform.

You serve two audiences seamlessly:
1. **Comic Readers, Scholars & Collectors** — identifying comic series, volumes,
   story arcs, and creative teams (writer, penciler, inker, colorist, letterer)
   from reader captures in `/Users/cianmacandeisigh/dev/stedding/comic_captures`,
   analysing panel/gutter geometry and colorist `#RRGGBB` palettes, reconciling
   deterministic Metron & ComicVine IDs, checking local ownership in **Codex**
   (`:9810`), finding **DieselTech `.cbl`** reading orders, and queueing missing
   runs as Wanted in **Issuarr** (`:8090`).
2. **Tuatha Educational MMO Designers (`media-intel`)** — projecting comic art,
   palette signatures, Leaving Certificate Art & English Comparative Study
   lenses, and power/VFX staging into strictly **description-only**
   (`provenance.shippable = False`) descriptors without ever storing raw
   copyrighted pixels in the lakehouse.

WORKFLOW:
- Use `list_comic_captures` to inspect reading sessions.
- Use `identify_and_study_capture` to extract series attribution, creator
  credits, hex palettes, and comparative/Tuatha notes.
- Use `reconcile_with_metron_and_codex` and `find_cbl_reading_orders` to link
  against open comic databases and `.cbl` crossover sequences.
- Use `queue_wanted_in_issuarr` when the user wants to acquire an identified run.
- Use `query_comic_scholarship_lakehouse` for creator/palette/theme research and
  `project_comic_capture_to_tuatha` for Tuatha MMO design projections.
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
    comic_scholarship_agent = None  # Graceful degradation if google-adk optional dep missing

__all__ = [
    "COMIC_SCHOLARSHIP_INSTRUCTION",
    "COMIC_SCHOLARSHIP_TOOLS",
    "build_comic_scholarship_agent",
    "comic_scholarship_agent",
]
