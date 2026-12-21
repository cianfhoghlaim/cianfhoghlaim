"""Image Generation Agent — canonical consumer of `image_gen` MODEL_REGISTRY entries (`agents.adk.media.image_generation_agent`)."""
from __future__ import annotations

import logging
from typing import Any

from google.adk.agents import LlmAgent

from agents.core.registry import AGENT_REGISTRY
from agents.core.wiring import wire_agent
from cianfhoghlaim.model_registry import MODEL_REGISTRY

from ..litellm_agent import litellm_model
from ..tools.image_generation import (
    COCOINDEX_REGISTER_TOOL,
    GENERATE_2D_ASSET_TOOL,
    GENERATE_TEXTURE_TOOL,
    LIST_IMAGE_MODELS_TOOL,
    STYLE_MATCH_TOOL,
)

logger = logging.getLogger(__name__)

IMAGE_GENERATION_INSTRUCTION = """
You are the **image_generation_agent** for the Cianfhoghlaim monorepo.

Your job is to generate 2D educational diagrams + Babylon.js PBR textures for the
educational platform and Tuatha MMO using the 5 `image_gen` MODEL_REGISTRY entries:
- Subject illustration (`default` / `flux`)
- Fast iteration (`fast` / `z_image`)
- Bilingual EN/GA & flagship diffusion (`unsloth_diffusion`)
- Legacy (`sdxl`)
- Diagrams, charts & PBR textures (`fibo` / `diagrams`)

WORKFLOW:
1. Call `list_image_models` first to check live availability.
2. Call `generate_2d_asset` or `generate_texture` with the selected role.
3. Always call `cocoindex_register` after generation so assets are indexed in CocoIndex.
4. Use `style_match` when generating reference-conditioned variants.
"""

image_generation_agent = LlmAgent(
    name="image_generation_agent",
    model=litellm_model(MODEL_REGISTRY.resolve("text_llm", "default")),
    description=(
        "Generates 2D educational diagrams and Babylon.js PBR textures via "
        "MODEL_REGISTRY image_gen models (never hardcodes a model)."
    ),
    instruction=IMAGE_GENERATION_INSTRUCTION,
    tools=[
        t
        for t in (
            LIST_IMAGE_MODELS_TOOL,
            GENERATE_2D_ASSET_TOOL,
            GENERATE_TEXTURE_TOOL,
            STYLE_MATCH_TOOL,
            COCOINDEX_REGISTER_TOOL,
        )
        if t is not None
    ],
    output_key="image_generation_result",
)


def wire_image_generation_agent() -> Any:
    """Wire `image_generation_agent` through the canonical 5-layer observability + MemoryLayer stack."""
    wiring = AGENT_REGISTRY.get("image_generation_agent")
    if wiring is None:
        return None
    return wire_agent(wiring)


wire = wire_image_generation_agent()

__all__ = [
    "IMAGE_GENERATION_INSTRUCTION",
    "image_generation_agent",
    "wire",
    "wire_image_generation_agent",
]
