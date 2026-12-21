"""Vision Analysis Service (`agents.services.vision`).

Analyzes educational diagrams and artwork via `MODEL_REGISTRY` (Unsloth Studio Gemma 4
vision + Google AI Ultra Gemini 4 Neon).
"""
from __future__ import annotations

import base64
import io
import json
import os
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

import httpx
from PIL import Image

from cianfhoghlaim.model_registry import MODEL_REGISTRY

LITELLM_URL = os.environ.get(
    "UNSLOTH_BASE_URL",
    os.environ.get("LITELLM_URL", os.environ.get("LITELLM_BASE_URL", "http://localhost:8888/v1")),
)
LITELLM_API_KEY = os.environ.get(
    "UNSLOTH_API_KEY", os.environ.get("LITELLM_API_KEY", "unsloth")
)


def _resolve_vision_models() -> list[str]:
    return [
        MODEL_REGISTRY.resolve("text_llm", "fallback"),
        MODEL_REGISTRY.resolve("text_llm", "fallback_light"),
        MODEL_REGISTRY.resolve("text_llm", "multimodal"),
        MODEL_REGISTRY.resolve("text_llm", "default"),
    ]


VISION_MODELS = _resolve_vision_models()


class ArtStyle(StrEnum):
    ABSTRACT = "abstract"
    PHOTOGRAPHIC = "photographic"
    ILLUSTRATED = "illustrated"
    MINIMALIST = "minimalist"
    PSYCHEDELIC = "psychedelic"
    GEOMETRIC = "geometric"
    SURREAL = "surreal"
    COLLAGE = "collage"
    TYPOGRAPHIC = "typographic"
    GRADIENT = "gradient"
    RETRO = "retro"
    FUTURISTIC = "futuristic"
    ORGANIC = "organic"
    GLITCH = "glitch"
    THREE_D = "3d"


class MoodCategory(StrEnum):
    ENERGETIC = "energetic"
    CALM = "calm"
    DARK = "dark"
    UPLIFTING = "uplifting"
    MELANCHOLIC = "melancholic"
    MYSTERIOUS = "mysterious"
    DREAMY = "dreamy"
    AGGRESSIVE = "aggressive"
    NOSTALGIC = "nostalgic"
    ETHEREAL = "ethereal"


@dataclass
class StyleAnalysis:
    primary_style: str = ""
    secondary_styles: list[str] = field(default_factory=list)
    color_scheme: str = ""
    dominant_colors: list[str] = field(default_factory=list)
    accent_colors: list[str] = field(default_factory=list)
    mood: str = ""
    mood_keywords: list[str] = field(default_factory=list)
    composition: str = ""
    visual_weight: str = ""
    texture: str = ""
    lighting: str = ""
    depth: str = ""
    movement: str = ""


@dataclass
class ArtworkAnalysis:
    description: str = ""
    style: StyleAnalysis | None = None
    genre_associations: list[str] = field(default_factory=list)
    visual_elements: list[str] = field(default_factory=list)
    text_detected: str = ""
    subjects: list[str] = field(default_factory=list)
    influences: list[str] = field(default_factory=list)
    generation_prompt: str = ""
    raw_response: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "description": self.description,
            "style": vars(self.style) if self.style else None,
            "genre_associations": self.genre_associations,
            "visual_elements": self.visual_elements,
            "text_detected": self.text_detected,
            "subjects": self.subjects,
            "influences": self.influences,
            "generation_prompt": self.generation_prompt,
        }


class VisionService:
    """Vision analysis service routed through `MODEL_REGISTRY`."""

    def __init__(
        self,
        api_url: str = LITELLM_URL,
        api_key: str = LITELLM_API_KEY,
        preferred_model: str | None = None,
    ) -> None:
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key
        self.preferred_model = preferred_model
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> VisionService:
        self._client = httpx.AsyncClient(
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=120.0,
        )
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    @staticmethod
    def _encode_image(image_bytes: bytes) -> str:
        img = Image.open(io.BytesIO(image_bytes))
        mime_type = f"image/{img.format.lower()}" if img.format else "image/jpeg"
        b64 = base64.b64encode(image_bytes).decode("utf-8")
        return f"data:{mime_type};base64,{b64}"

    async def _call_vision_model(
        self,
        image_data: str,
        prompt: str,
        model: str | None = None,
    ) -> dict[str, Any]:
        own_client = self._client is None
        client = self._client or httpx.AsyncClient(
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=120.0,
        )
        models_to_try = [model] if model else VISION_MODELS
        chat_url = (
            f"{self.api_url}/chat/completions"
            if self.api_url.endswith("/v1")
            else f"{self.api_url}/v1/chat/completions"
        )
        last_error: str | None = None
        try:
            for current_model in models_to_try:
                try:
                    response = await client.post(
                        chat_url,
                        json={
                            "model": current_model,
                            "messages": [
                                {
                                    "role": "user",
                                    "content": [
                                        {"type": "text", "text": prompt},
                                        {"type": "image_url", "image_url": {"url": image_data}},
                                    ],
                                }
                            ],
                            "max_tokens": 2000,
                        },
                    )
                    if response.status_code == 200:
                        return dict(response.json())
                    last_error = f"HTTP {response.status_code}: {response.text}"
                except Exception as exc:
                    last_error = str(exc)
                    continue
        finally:
            if own_client:
                await client.aclose()
        raise RuntimeError(f"All vision models failed. Last error: {last_error}")

    async def analyze_artwork(
        self,
        image_bytes: bytes,
        detailed: bool = True,
    ) -> ArtworkAnalysis:
        image_data = self._encode_image(image_bytes)
        prompt = (
            "Analyze this image and return JSON with keys: description, style "
            "(primary_style, secondary_styles, color_scheme, dominant_colors, accent_colors, "
            "mood, mood_keywords, composition, visual_weight, texture, lighting, depth, movement), "
            "genre_associations, visual_elements, text_detected, subjects, influences, generation_prompt."
            if detailed
            else "Briefly describe this image, its visual style, colors, and mood."
        )
        response = await self._call_vision_model(image_data, prompt, model=self.preferred_model)
        content = response.get("choices", [{}])[0].get("message", {}).get("content", "")
        analysis = ArtworkAnalysis(raw_response=response)
        if detailed:
            try:
                json_str = content
                if "```json" in content:
                    json_str = content.split("```json")[1].split("```")[0]
                elif "```" in content:
                    json_str = content.split("```")[1].split("```")[0]
                data = json.loads(json_str.strip())
                analysis.description = data.get("description", "")
                analysis.genre_associations = data.get("genre_associations", [])
                analysis.visual_elements = data.get("visual_elements", [])
                analysis.text_detected = data.get("text_detected", "")
                analysis.subjects = data.get("subjects", [])
                analysis.influences = data.get("influences", [])
                analysis.generation_prompt = data.get("generation_prompt", "")
                if isinstance(data.get("style"), dict):
                    sd = data["style"]
                    analysis.style = StyleAnalysis(
                        primary_style=sd.get("primary_style", ""),
                        secondary_styles=sd.get("secondary_styles", []),
                        color_scheme=sd.get("color_scheme", ""),
                        dominant_colors=sd.get("dominant_colors", []),
                        accent_colors=sd.get("accent_colors", []),
                        mood=sd.get("mood", ""),
                        mood_keywords=sd.get("mood_keywords", []),
                        composition=sd.get("composition", ""),
                        visual_weight=sd.get("visual_weight", ""),
                        texture=sd.get("texture", ""),
                        lighting=sd.get("lighting", ""),
                        depth=sd.get("depth", ""),
                        movement=sd.get("movement", ""),
                    )
            except json.JSONDecodeError:
                analysis.description = content
        else:
            analysis.description = content
        return analysis

    async def extract_style_prompt(self, image_bytes: bytes) -> str:
        image_data = self._encode_image(image_bytes)
        response = await self._call_vision_model(
            image_data,
            "Output ONLY a detailed image-generation prompt capturing this image's visual style.",
            model=self.preferred_model,
        )
        return str(response.get("choices", [{}])[0].get("message", {}).get("content", "")).strip()

    async def compare_artworks(
        self,
        image1_bytes: bytes,
        image2_bytes: bytes,
    ) -> dict[str, Any]:
        a1 = await self.analyze_artwork(image1_bytes, detailed=True)
        a2 = await self.analyze_artwork(image2_bytes, detailed=True)
        s1 = set([a1.style.primary_style] + (a1.style.secondary_styles if a1.style else []))
        s2 = set([a2.style.primary_style] + (a2.style.secondary_styles if a2.style else []))
        m1 = set(a1.style.mood_keywords if a1.style else [])
        m2 = set(a2.style.mood_keywords if a2.style else [])
        return {
            "style_similarity": len(s1 & s2) / max(len(s1 | s2), 1),
            "mood_similarity": len(m1 & m2) / max(len(m1 | m2), 1),
            "shared_styles": list(s1 & s2),
            "shared_moods": list(m1 & m2),
            "analysis1": a1.to_dict(),
            "analysis2": a2.to_dict(),
        }


async def analyze_artwork(
    image_source: str | bytes,
    detailed: bool = True,
) -> ArtworkAnalysis:
    if isinstance(image_source, str):
        with open(image_source, "rb") as f:
            image_bytes = f.read()
    else:
        image_bytes = image_source
    async with VisionService() as service:
        return await service.analyze_artwork(image_bytes, detailed)


__all__ = [
    "LITELLM_API_KEY",
    "LITELLM_URL",
    "VISION_MODELS",
    "ArtStyle",
    "ArtworkAnalysis",
    "MoodCategory",
    "StyleAnalysis",
    "VisionService",
    "analyze_artwork",
]
