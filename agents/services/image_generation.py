"""Image Generation Service (`agents.services.image_generation`).

Generates educational diagrams, textures, and artwork via `MODEL_REGISTRY`
(`image_gen` family) routed through LiteLLM / InvokeAI.
Also exports `ImageGenerator = ImageGenerationService` for Dagster `orchestration/resources.py`.
"""
from __future__ import annotations

import base64
import io
import os
import random
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

import httpx
from PIL import Image

from cianfhoghlaim.model_registry import MODEL_REGISTRY

INVOKEAI_URL = os.environ.get("INVOKEAI_URL", "http://localhost:9090")
LITELLM_URL = os.environ.get("LITELLM_URL", "http://localhost:4000")
LITELLM_API_KEY = os.environ.get("LITELLM_API_KEY", "sk-1234")


def _image_model_keys() -> list[str]:
    entries = MODEL_REGISTRY.filter(family="image_gen", available=True)
    if entries:
        return [e.key for e in entries]
    return [e.key for e in MODEL_REGISTRY.filter(family="image_gen")]


IMAGE_MODELS: list[str] = _image_model_keys()


class ImageSize(StrEnum):
    SQUARE_512 = "512x512"
    SQUARE_768 = "768x768"
    SQUARE_1024 = "1024x1024"
    PORTRAIT_768 = "768x1024"
    LANDSCAPE_1024 = "1024x768"
    WIDE_1536 = "1536x768"


class ArtworkStyle(StrEnum):
    ABSTRACT = "abstract art, non-representational, geometric shapes, flowing forms"
    MINIMALIST = "minimalist design, clean lines, simple shapes, negative space"
    PHOTOGRAPHIC = "photorealistic, high detail, professional photography"
    ILLUSTRATED = "digital illustration, artistic, stylized, hand-drawn feel"
    PSYCHEDELIC = "psychedelic art, vibrant colors, surreal, trippy patterns"
    GEOMETRIC = "geometric patterns, mathematical, symmetrical, precise shapes"
    SURREAL = "surrealist art, dreamlike, unexpected combinations"
    COLLAGE = "collage style, mixed media, layered elements, cut-out aesthetic"
    GRADIENT = "gradient design, smooth color transitions, ombre, color blending"
    RETRO = "retro design, vintage aesthetic, 80s/90s vibes, nostalgic"
    FUTURISTIC = "futuristic design, sci-fi aesthetic, cyberpunk, neon accents"
    ORGANIC = "organic shapes, natural forms, fluid, nature-inspired"
    GLITCH = "glitch art, digital distortion, corrupted data aesthetic"
    NEON = "neon lights, glowing, dark background, synthwave aesthetic"


class MusicGenreStyle(StrEnum):
    ELECTRONIC = "electronic music aesthetic, digital, synthesized, club visuals"
    AMBIENT = "ambient atmosphere, ethereal, soft, floating, peaceful"
    DNB = "drum and bass energy, dynamic, fast-moving, urban"
    LIQUID = "liquid drum and bass, smooth, flowing water, calming"
    TECHNO = "techno aesthetic, industrial, mechanical, dark warehouse"
    HOUSE = "house music vibes, uplifting, colorful, dance"
    CHILLOUT = "chillout atmosphere, relaxed, sunset colors, lounge"
    JAZZ = "jazz aesthetic, vintage, sophisticated, warm tones"
    CLASSICAL = "classical music elegance, orchestral, refined, timeless"


@dataclass
class GeneratedImage:
    image_bytes: bytes
    prompt: str
    model: str
    width: int
    height: int
    seed: int = 0
    guidance_scale: float = 7.5
    steps: int = 20
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def image(self) -> Image.Image:
        return Image.open(io.BytesIO(self.image_bytes))

    def save(self, path: str, format: str = "PNG") -> None:
        self.image.save(path, format=format)

    def to_base64(self) -> str:
        return base64.b64encode(self.image_bytes).decode("utf-8")

    def to_data_url(self) -> str:
        img = self.image
        mime = f"image/{img.format.lower()}" if img.format else "image/png"
        return f"data:{mime};base64,{self.to_base64()}"


class ImageGenerationService:
    """Image generation service using LiteLLM / InvokeAI via `MODEL_REGISTRY`."""

    def __init__(
        self,
        api_url: str = LITELLM_URL,
        api_key: str = LITELLM_API_KEY,
        invokeai_url: str = INVOKEAI_URL,
        preferred_model: str | None = None,
    ) -> None:
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key
        self.invokeai_url = invokeai_url.rstrip("/")
        self.preferred_model = preferred_model
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> ImageGenerationService:
        self._client = httpx.AsyncClient(
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=300.0,
        )
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    async def _call_image_model(
        self,
        prompt: str,
        size: tuple[int, int] = (1024, 1024),
        model: str | None = None,
        negative_prompt: str = "",
        guidance_scale: float = 7.5,
        steps: int = 20,
        seed: int | None = None,
    ) -> dict[str, Any]:
        own_client = self._client is None
        client = self._client or httpx.AsyncClient(
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=300.0,
        )
        models_to_try = [model] if model else IMAGE_MODELS
        last_error: str | None = None
        try:
            for current_model in models_to_try:
                try:
                    payload: dict[str, Any] = {
                        "model": current_model,
                        "prompt": prompt,
                        "size": f"{size[0]}x{size[1]}",
                        "n": 1,
                        "response_format": "b64_json",
                        "guidance_scale": guidance_scale,
                        "steps": steps,
                    }
                    if negative_prompt:
                        payload["negative_prompt"] = negative_prompt
                    if seed is not None:
                        payload["seed"] = seed
                    url = (
                        f"{self.api_url}/images/generations"
                        if self.api_url.endswith("/v1")
                        else f"{self.api_url}/v1/images/generations"
                    )
                    response = await client.post(url, json=payload)
                    if response.status_code == 200:
                        return dict(response.json())
                    last_error = f"HTTP {response.status_code}: {response.text}"
                except Exception as exc:
                    last_error = str(exc)
                    continue
        finally:
            if own_client:
                await client.aclose()
        raise RuntimeError(f"All image models failed. Last error: {last_error}")

    def _build_prompt(
        self,
        base_prompt: str,
        style: ArtworkStyle | str | None = None,
        genre: MusicGenreStyle | str | None = None,
        style_reference: Any = None,
        additional_modifiers: list[str] | None = None,
    ) -> str:
        parts = [base_prompt]
        if isinstance(style, ArtworkStyle):
            parts.append(style.value)
        elif isinstance(style, str) and style:
            parts.append(style)
        if isinstance(genre, MusicGenreStyle):
            parts.append(genre.value)
        elif isinstance(genre, str) and genre:
            parts.append(f"{genre} aesthetic")
        if style_reference:
            if getattr(style_reference, "generation_prompt", None):
                parts.append(style_reference.generation_prompt)
            elif getattr(style_reference, "style", None):
                s = style_reference.style
                if s.primary_style:
                    parts.append(f"{s.primary_style} style")
                if s.mood:
                    parts.append(f"{s.mood} mood")
        parts.extend(["high quality", "detailed", "professional design"])
        if additional_modifiers:
            parts.extend(additional_modifiers)
        return ", ".join(parts)

    @staticmethod
    def _default_negative_prompt() -> str:
        return (
            "watermark, signature, blurry, low quality, pixelated, distorted, "
            "cropped, out of frame, disfigured"
        )

    async def generate(
        self,
        prompt: str,
        style: ArtworkStyle | str | None = None,
        genre: MusicGenreStyle | str | None = None,
        style_reference: Any = None,
        size: tuple[int, int] | ImageSize = ImageSize.SQUARE_1024,
        negative_prompt: str | None = None,
        guidance_scale: float = 7.5,
        steps: int = 20,
        seed: int | None = None,
        model: str | None = None,
    ) -> GeneratedImage:
        w, h = map(int, size.value.split("x")) if isinstance(size, ImageSize) else size
        full_prompt = self._build_prompt(prompt, style, genre, style_reference)
        neg_prompt = (
            negative_prompt if negative_prompt is not None else self._default_negative_prompt()
        )
        response = await self._call_image_model(
            prompt=full_prompt,
            size=(w, h),
            model=model or self.preferred_model,
            negative_prompt=neg_prompt,
            guidance_scale=guidance_scale,
            steps=steps,
            seed=seed,
        )
        data = response.get("data", [{}])[0]
        b64_image = data.get("b64_json", "")
        if not b64_image:
            raise RuntimeError("No image data in response")
        chosen_model = model or self.preferred_model or (IMAGE_MODELS[0] if IMAGE_MODELS else "")
        return GeneratedImage(
            image_bytes=base64.b64decode(b64_image),
            prompt=full_prompt,
            model=chosen_model,
            width=w,
            height=h,
            seed=seed or 0,
            guidance_scale=guidance_scale,
            steps=steps,
            metadata={"negative_prompt": neg_prompt},
        )

    async def generate_variations(
        self,
        image_bytes: bytes,
        prompt: str | None = None,
        num_variations: int = 4,
        strength: float = 0.7,
        **kwargs: Any,
    ) -> list[GeneratedImage]:
        _ = (image_bytes, strength)
        base_seed = kwargs.pop("seed", None) or random.randint(0, 2**31 - 1)
        return [
            await self.generate(
                prompt=prompt or "variation",
                seed=base_seed + i,
                **kwargs,
            )
            for i in range(num_variations)
        ]

    async def style_transfer(
        self,
        content_prompt: str,
        style_image_bytes: bytes,
        style_strength: float = 0.75,
        **kwargs: Any,
    ) -> GeneratedImage:
        from .vision import VisionService

        async with VisionService() as vision:
            style_analysis = await vision.analyze_artwork(style_image_bytes)
        return await self.generate(
            prompt=content_prompt,
            style_reference=style_analysis,
            guidance_scale=kwargs.pop("guidance_scale", 7.5 + (style_strength * 5)),
            **kwargs,
        )


# Dagster `orchestration/resources.py` compatibility alias
ImageGenerator = ImageGenerationService


async def generate_artwork(
    prompt: str,
    style: ArtworkStyle | str | None = None,
    genre: MusicGenreStyle | str | None = None,
    size: tuple[int, int] | ImageSize = ImageSize.SQUARE_1024,
    **kwargs: Any,
) -> GeneratedImage:
    async with ImageGenerationService() as service:
        return await service.generate(prompt=prompt, style=style, genre=genre, size=size, **kwargs)


__all__ = [
    "IMAGE_MODELS",
    "INVOKEAI_URL",
    "LITELLM_API_KEY",
    "LITELLM_URL",
    "ArtworkStyle",
    "GeneratedImage",
    "ImageGenerationService",
    "ImageGenerator",
    "ImageSize",
    "MusicGenreStyle",
    "generate_artwork",
]
