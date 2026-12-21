"""Media, Asset Generation, and Real-Time Voice ADK Agents (`agents.adk.media`)."""
from __future__ import annotations

from .comic_scholarship_agent import (
    COMIC_SCHOLARSHIP_INSTRUCTION,
    COMIC_SCHOLARSHIP_TOOLS,
    build_comic_scholarship_agent,
    comic_scholarship_agent,
    media_descriptor_agent,
)
from .image_generation_agent import (
    IMAGE_GENERATION_INSTRUCTION,
    image_generation_agent,
    wire_image_generation_agent,
)
from .retro_pattern_agent import (
    RETRO_PATTERN_INSTRUCTION,
    build_retro_pattern_agent,
    retro_pattern_agent,
)
from .voice_agent import PIPECAT_URL, VoiceAgent, voice_agent

__all__ = [
    "COMIC_SCHOLARSHIP_INSTRUCTION",
    "COMIC_SCHOLARSHIP_TOOLS",
    "IMAGE_GENERATION_INSTRUCTION",
    "PIPECAT_URL",
    "RETRO_PATTERN_INSTRUCTION",
    "VoiceAgent",
    "build_comic_scholarship_agent",
    "build_retro_pattern_agent",
    "comic_scholarship_agent",
    "image_generation_agent",
    "media_descriptor_agent",
    "retro_pattern_agent",
    "voice_agent",
    "wire_image_generation_agent",
]
