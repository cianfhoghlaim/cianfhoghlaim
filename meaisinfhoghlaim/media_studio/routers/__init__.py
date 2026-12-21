"""meaisinfhoghlaim.media_studio.routers — unified image-gen & VLM router facade.

Promoted from ``tuatha.asset_generation.{image_gen,vlm}``.
Per the centralized-model-registry contract: every model choice
routes through ``MODEL_REGISTRY.resolve(family, role)`` — no
hardcoded model strings.
"""
from __future__ import annotations

from .router import (
    DEFAULT_IMAGE_GEN_ROLE,
    STUB_MODEL_KEY,
    ImageGenBackend,
    ImageGenRouter,
    StubImageGenBackend,
    UnslothImageGenBackend,
)
from .unsloth_client import (
    CHAT_ENDPOINT,
    DEFAULT_BASE_URL,
    IMAGES_ENDPOINT,
    MAX_RETRIES,
    UnslothClient,
    UnslothClientError,
)
from .vlm_router import (
    DEFAULT_VLM_ROLE,
    DIAGRAM_POINTING_ROLE,
    PAGE_IMAGE_ROLE,
    SPECIALIST_VLM_ROLE,
    STUB_VLM_MODEL_KEY,
    StubVlmBackend,
    UnslothVlmBackend,
    VlmBackend,
    VlmRouter,
)

__all__ = [
    # Unsloth client
    "CHAT_ENDPOINT",
    "DEFAULT_BASE_URL",
    # Image-gen router
    "DEFAULT_IMAGE_GEN_ROLE",
    # VLM router
    "DEFAULT_VLM_ROLE",
    "DIAGRAM_POINTING_ROLE",
    "IMAGES_ENDPOINT",
    "MAX_RETRIES",
    "PAGE_IMAGE_ROLE",
    "SPECIALIST_VLM_ROLE",
    "STUB_MODEL_KEY",
    "STUB_VLM_MODEL_KEY",
    "ImageGenBackend",
    "ImageGenRouter",
    "StubImageGenBackend",
    "StubVlmBackend",
    "UnslothClient",
    "UnslothClientError",
    "UnslothImageGenBackend",
    "UnslothVlmBackend",
    "VlmBackend",
    "VlmRouter",
]
