"""Offline & air-gapped BAML ClientRegistry builder for Cianfhoghlaim.

Enforces the hard workspace boundary (`stedding/` zero-egress vault rule) and
the ``CIANFHOGHLAIM_OFFLINE_ONLY`` toggle by overriding BAML LLM clients at
runtime via ``baml_py.ClientRegistry`` so zero requests leave the local
Unsloth Studio Gemma 4 endpoint (``http://localhost:8888/v1``).
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import baml_py

_TRUTHY_ENV_VALUES: frozenset[str] = frozenset({"1", "true", "yes", "on"})

OFFLINE_TEXT_CLIENTS: tuple[str, ...] = (
    "Primary",
    "Default",
    "BIEPV3Extract",
    "BIEPV3ExtractStrong",
    "AnamMapClient",
    # Secondary text aliases in baml_src/clients.baml so no cloud fallback leaks
    "LitellmClient",
    "LiteLLM",
    "ExtractEn",
    "ExtractEnStrong",
    "Extractor",
    "ExtractorFast",
    "FastAnalyzer",
    "FastExtraction",
    "OideachaisDefault",
    "CelticContentFallback",
    "Gemini2FlashAlias",
    "Vertex",
    "Unsloth",
)

OFFLINE_VISION_CLIENTS: tuple[str, ...] = (
    "MediaIntelPrimary",
    "BIEPV3Vision",
    "HadesBoonClient",
    "ComicParticleClient",
    "GbaMagicClient",
    # Secondary vision aliases in baml_src/clients.baml
    "VisionExtractor",
    "ArtworkAnalyzer",
    "LocalVision",
    "LocalVisionGemma4",
    "OfflineLocalVision",
    "UnslothGemma4Vision",
    "LlamaSwapGemma4Vision",
)


ZONE_B_MARKERS: tuple[str, ...] = (
    "stedding",
    "dlithe_vault",
    "chosaint_vault",
    "identity",
)


def is_zone_b_private(source_path: str | os.PathLike[str] | None) -> bool:
    """Return True if ``source_path`` resolves inside any Zone-B vault surface.

    Checks both the normalized raw path segments and the symlink-resolved path
    parts against :data:`ZONE_B_MARKERS` (``stedding``, ``dlithe_vault``,
    ``chosaint_vault``, ``identity``).
    """
    if source_path is None:
        return False
    raw = os.fspath(source_path).strip()
    if not raw:
        return False
    # Normalize slashes for cross-platform path strings as well as Path parts
    normalized = raw.replace("\\", "/")
    parts_lower = {p.lower() for p in Path(normalized).parts if p not in ("", ".")}
    if any(marker in parts_lower for marker in ZONE_B_MARKERS):
        return True
    try:
        resolved_parts = {
            p.lower() for p in Path(raw).expanduser().resolve(strict=False).parts
        }
        return any(marker in resolved_parts for marker in ZONE_B_MARKERS)
    except OSError:
        return False


def _path_is_in_stedding(source_path: str | os.PathLike[str]) -> bool:
    """Backwards-compatible alias for :func:`is_zone_b_private`."""
    return is_zone_b_private(source_path)


def is_offline_mode(source_path: str | os.PathLike[str] | None = None) -> bool:
    """Return True when offline-only inference is active.

    Offline mode is triggered whenever:
    1. ``CIANFHOGHLAIM_OFFLINE_ONLY`` is truthy (``"1"``, ``"true"``, ``"yes"``), OR
    2. ``source_path`` points inside ``stedding/`` (zero-egress local vault rule).
    """
    env_flag = os.environ.get("CIANFHOGHLAIM_OFFLINE_ONLY", "").strip().lower()
    if env_flag in _TRUTHY_ENV_VALUES:
        return True
    return bool(source_path is not None and _path_is_in_stedding(source_path))


def build_baml_client_registry(
    *,
    offline_only: bool | None = None,
    source_path: str | os.PathLike[str] | None = None,
    primary_client: str | None = None,
) -> baml_py.ClientRegistry:
    """Build a ``baml_py.ClientRegistry`` with air-gapped Unsloth overrides when offline.

    When offline (``offline_only=True`` or ``is_offline_mode(source_path)`` is True):
    - Registers text extraction clients (``Primary``, ``Default``, ``BIEPV3Extract``,
      ``BIEPV3ExtractStrong``, ``AnamMapClient``, etc.) against ``"openai-generic"``
      at ``UNSLOTH_BASE_URL`` (default ``http://localhost:8888/v1``) with
      ``model=UNSLOTH_MODEL`` (default ``unsloth/gemma-4-26B-A4B-it-GGUF``).
    - Registers vision & media-intel clients (``MediaIntelPrimary``, ``BIEPV3Vision``,
      ``HadesBoonClient``, ``ComicParticleClient``, ``GbaMagicClient``, etc.) against
      ``"openai-generic"`` at ``UNSLOTH_BASE_URL`` with
      ``model=UNSLOTH_VISION_MODEL`` (default ``unsloth/gemma-4-E4B-it-GGUF``).
    - If ``primary_client`` is explicitly supplied, calls ``registry.set_primary(primary_client)``.

    When online, returns an empty ``baml_py.ClientRegistry`` so BAML uses the
    compiled 3-tier fallback chain from ``baml_src/clients.baml``.
    """
    import baml_py

    registry = baml_py.ClientRegistry()
    raw_base = os.environ.get("UNSLOTH_BASE_URL", "http://localhost:8888/v1")
    in_docker = Path("/.dockerenv").exists() or os.environ.get("IN_DOCKER") == "1"
    base_url = (
        raw_base.replace("host.docker.internal", "localhost")
        if not in_docker
        else raw_base
    )
    api_key = os.environ.get("UNSLOTH_API_KEY", "local-unsloth")
    text_model = os.environ.get("UNSLOTH_MODEL", "unsloth/gemma-4-26B-A4B-it-GGUF")
    vision_model = os.environ.get(
        "UNSLOTH_VISION_MODEL", "unsloth/gemma-4-E4B-it-GGUF"
    )

    text_options = {
        "base_url": base_url,
        "api_key": api_key,
        "model": text_model,
        "temperature": 0.1,
    }
    vision_options = {
        "base_url": base_url,
        "api_key": api_key,
        "model": vision_model,
        "temperature": 0.1,
    }

    # Always override concrete Tier-3 Unsloth leaves on host so Tier-3 fallback
    # in online mode never fails DNS on `host.docker.internal:8888`.
    if not in_docker and "host.docker.internal" in raw_base:
        registry.add_llm_client(
            name="UnslothGemma4",
            provider="openai-generic",
            options=dict(text_options),
        )
        registry.add_llm_client(
            name="UnslothGemma4Light",
            provider="openai-generic",
            options=dict(vision_options),
        )
        registry.add_llm_client(
            name="UnslothGemma4Vision",
            provider="openai-generic",
            options=dict(vision_options),
        )

    effective_offline = (
        offline_only if offline_only is not None else is_offline_mode(source_path)
    )
    if not effective_offline:
        return registry

    for client_name in OFFLINE_TEXT_CLIENTS:
        registry.add_llm_client(
            name=client_name,
            provider="openai-generic",
            options=dict(text_options),
        )

    for client_name in OFFLINE_VISION_CLIENTS:
        registry.add_llm_client(
            name=client_name,
            provider="openai-generic",
            options=dict(vision_options),
        )

    if primary_client:
        registry.set_primary(primary_client)

    return registry


__all__ = [
    "OFFLINE_TEXT_CLIENTS",
    "OFFLINE_VISION_CLIENTS",
    "ZONE_B_MARKERS",
    "build_baml_client_registry",
    "is_offline_mode",
    "is_zone_b_private",
]
