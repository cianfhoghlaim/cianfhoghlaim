"""meaisinfhoghlaim.media_studio — Unified generative media, VLM/ImageGen, capture & graphics factory.

Promoted from ``sruth/tuatha`` (ImageGenRouter, VlmRouter, UnslothClient, FIBO pipelines,
DeepPanel/comic/mGBA capture, WebGPU shader contracts) so root and all ``sruth/*`` verticals
share one domain-agnostic media & graphics engine.
"""
from __future__ import annotations

from pathlib import Path

MEDIA_STUDIO_ROOT = Path(__file__).resolve().parent

__all__ = ["MEDIA_STUDIO_ROOT"]
