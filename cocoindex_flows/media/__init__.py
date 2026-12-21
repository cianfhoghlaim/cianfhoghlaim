"""Canonical `cocoindex_flows.media` domain package.

Unifies `media/`, `media_intel/`, and `tuatha_media_intel/` while retaining
backwards-compatible submodule aliases (`image_generation_flow`,
`media_power_embedding`, `retro_design_embedding`).
"""

from __future__ import annotations

from . import (
    apple_photos,
    celtic_assets,
    comic_scholarship,
    cross_medium_compare,
    descriptors,
    image_generation,
    power_descriptors,
    retro_design,
    tuatha,
    wheel_of_time,
)
from . import (
    image_generation as image_generation_flow,
)
from . import (
    power_descriptors as media_power_embedding,
)
from . import (
    retro_design as retro_design_embedding,
)

__all__ = [
    "apple_photos",
    "celtic_assets",
    "comic_scholarship",
    "cross_medium_compare",
    "descriptors",
    "image_generation",
    "image_generation_flow",
    "media_power_embedding",
    "power_descriptors",
    "retro_design",
    "retro_design_embedding",
    "tuatha",
    "wheel_of_time",
]
