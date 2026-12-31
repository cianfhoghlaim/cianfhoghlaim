"""Offline & air-gapped structured client registry builder for Cianfhoghlaim.

Enforces the hard workspace boundary (`stedding/` zero-egress vault rule) and
the ``CIANFHOGHLAIM_OFFLINE_ONLY`` toggle so zero requests leave the local
Unsloth Studio Gemma 4 endpoint (``http://localhost:8888/v1``) or local
Hugging Face ``transformers`` cache (``local_files_only=True``).
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_TRUTHY_ENV_VALUES: frozenset[str] = frozenset({"1", "true", "yes", "on"})

OFFLINE_TEXT_CLIENTS: tuple[str, ...] = (
    "Primary",
    "Default",
    "BIEPV3Extract",
    "BIEPV3ExtractStrong",
    "AnamMapClient",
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


@dataclass(slots=True)
class OfflineClientConfig:
    """Scoped host configuration mirroring Transformers.js 4.4 `env` isolation."""

    offline_only: bool
    base_url: str
    api_key: str
    text_model: str
    vision_model: str
    hf_cache_dir: str
    local_files_only: bool
    primary_client: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "offline_only": self.offline_only,
            "base_url": self.base_url,
            "text_model": self.text_model,
            "vision_model": self.vision_model,
            "hf_cache_dir": self.hf_cache_dir,
            "local_files_only": self.local_files_only,
            "primary_client": self.primary_client,
        }


def is_zone_b_private(source_path: str | os.PathLike[str] | None) -> bool:
    """Return True if ``source_path`` resolves inside any Zone-B vault surface."""
    if source_path is None:
        return False
    raw = os.fspath(source_path).strip()
    if not raw:
        return False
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


def is_offline_mode(source_path: str | os.PathLike[str] | None = None) -> bool:
    """Return True when offline-only zero-egress inference is active."""
    env_flag = os.environ.get("CIANFHOGHLAIM_OFFLINE_ONLY", "").strip().lower()
    if env_flag in _TRUTHY_ENV_VALUES:
        return True
    return bool(source_path is not None and is_zone_b_private(source_path))


def build_structured_client_registry(
    *,
    offline_only: bool | None = None,
    source_path: str | os.PathLike[str] | None = None,
    primary_client: str | None = None,
) -> OfflineClientConfig:
    """Build a zero-egress-aware client config for Pydantic AI + HF Transformers."""
    raw_base = os.environ.get("UNSLOTH_BASE_URL", "http://localhost:8888/v1")
    in_docker = Path("/.dockerenv").exists() or os.environ.get("IN_DOCKER") == "1"
    base_url = (
        raw_base.replace("host.docker.internal", "localhost")
        if not in_docker
        else raw_base
    )
    effective_offline = (
        offline_only if offline_only is not None else is_offline_mode(source_path)
    )
    return OfflineClientConfig(
        offline_only=effective_offline,
        base_url=base_url,
        api_key=os.environ.get("UNSLOTH_API_KEY", "local-unsloth"),
        text_model=os.environ.get("UNSLOTH_MODEL", "unsloth/gemma-4-26B-A4B-it-GGUF"),
        vision_model=os.environ.get("UNSLOTH_VISION_MODEL", "unsloth/gemma-4-E4B-it-GGUF"),
        hf_cache_dir=os.environ.get("HF_LOCAL_CACHE_DIR", "./stedding/models/hf-local"),
        local_files_only=effective_offline,
        primary_client=primary_client,
    )


__all__ = [
    "OFFLINE_TEXT_CLIENTS",
    "OFFLINE_VISION_CLIENTS",
    "ZONE_B_MARKERS",
    "OfflineClientConfig",
    "build_structured_client_registry",
    "is_offline_mode",
    "is_zone_b_private",
]
