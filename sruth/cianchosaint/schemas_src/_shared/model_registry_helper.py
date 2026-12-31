# CIANCHOSAINT model_registry_helper — runtime StructuredClientRegistry bridge.
#
# Canonical bridge between:
#   - Structured output clients (`StructuredClientRegistry` — Primary, Fallback,
#     Emergency, LastResort)
#   - Centralised `MODEL_REGISTRY` (`cianfhoghlaim.model_registry` / `meaisinfhoghlaim.models`)
#   - `schemas_src/_shared/provider_router_config.yaml` (`{{ registry.<family>.<role> }}`)
#
# Licence: BUSL-1.1 (per LICENSE.md)

"""CIANCHOSAINT `model_registry_helper` — runtime `StructuredClientRegistry` builder."""

from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from cianfhoghlaim.structured_output import ClientEndpointSpec, StructuredClientRegistry

logger = logging.getLogger(__name__)

PROVIDER_ROUTER_CONFIG_PATH = Path(__file__).parent / "provider_router_config.yaml"

CLIENT_PRIMARY = "Primary"
CLIENT_FALLBACK = "Fallback"
CLIENT_EMERGENCY = "Emergency"
CLIENT_LAST_RESORT = "LastResort"

CLIENT_TO_PROVIDER = {
    CLIENT_PRIMARY: "unsloth_studio",
    CLIENT_FALLBACK: "litellm",
    CLIENT_EMERGENCY: "minimax_token_plan",
    CLIENT_LAST_RESORT: "gemini_api",
}

_REGISTRY_PATTERN = re.compile(r"\{\{\s*registry\.([a-z_]+)\.([a-z_]+)\s*\}\}")


@dataclass
class ResolvedProviderConfig:
    """Resolved config for one provider in the chain (after MODEL_REGISTRY lookup)."""

    name: str
    client_name: str
    base_url: str
    api_key: str
    model: str
    backend: str = "openai_compatible"
    timeout_seconds: float = 30.0
    enabled: bool = True


def _resolve_registry_placeholder(family: str, role: str) -> str:
    """Resolve a `{{ registry.<family>.<role> }}` placeholder via MODEL_REGISTRY."""
    from cianfhoghlaim.model_registry import model_for

    return model_for(family, role)


def _substitute_registry_placeholders(value: str) -> str:
    """Substitute all `{{ registry.<family>.<role> }}` placeholders in a string."""

    def _replace(match: re.Match[str]) -> str:
        family = match.group(1)
        role = match.group(2)
        return _resolve_registry_placeholder(family, role)

    return _REGISTRY_PATTERN.sub(_replace, value)


def _parse_yaml_simple(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def load_resolved_provider_configs(
    config_path: Path | None = None,
) -> list[ResolvedProviderConfig]:
    """Load `provider_router_config.yaml` and resolve all `MODEL_REGISTRY` placeholders."""
    if config_path is None:
        config_path = PROVIDER_ROUTER_CONFIG_PATH

    cfg = _parse_yaml_simple(config_path)
    provider_order = cfg.get("provider_order", [])
    provider_overrides = cfg.get("provider_overrides", {})

    resolved: list[ResolvedProviderConfig] = []
    for provider_name in provider_order:
        if provider_name not in provider_overrides:
            logger.warning("provider %s not in provider_overrides; skipping", provider_name)
            continue
        overrides = provider_overrides[provider_name]
        raw_model = overrides.get("model", "")
        resolved_model = _substitute_registry_placeholders(raw_model)
        client_name = next(
            (cn for cn, pn in CLIENT_TO_PROVIDER.items() if pn == provider_name),
            provider_name,
        )
        backend = "google_ai_ultra" if provider_name == "gemini_api" else "openai_compatible"
        api_key_env = f"{provider_name.upper()}_API_KEY"
        api_key = os.environ.get(api_key_env, "")
        resolved.append(
            ResolvedProviderConfig(
                name=provider_name,
                client_name=client_name,
                base_url=overrides.get("base_url", ""),
                api_key=api_key,
                model=resolved_model,
                backend=backend,
                timeout_seconds=float(overrides.get("timeout_seconds", 30.0)),
                enabled=bool(overrides.get("enabled", True)),
            )
        )
    return resolved


def configure_client_registry(
    config_path: Path | None = None,
) -> StructuredClientRegistry:
    """Build a `StructuredClientRegistry` from the resolved provider configs."""
    resolved_configs = load_resolved_provider_configs(config_path)
    clients: dict[str, list[ClientEndpointSpec]] = {}

    for config in resolved_configs:
        if not config.enabled:
            logger.info("provider %s disabled; skipping", config.name)
            continue
        api_key_env = "GEMINI_API_KEY" if config.name == "gemini_api" else f"{config.name.upper()}_API_KEY"
        spec = ClientEndpointSpec(
            name=config.name,
            backend=config.backend,
            model=config.model,
            base_url=config.base_url,
            api_key_env=api_key_env,
            temperature=0.0,
        )
        clients[config.client_name] = [spec]

    return StructuredClientRegistry(primary=CLIENT_PRIMARY, clients=clients)


def get_model_for_tier(tier: str) -> str:
    """Return the `MODEL_REGISTRY`-resolved model key for a given provider tier name."""
    for config in load_resolved_provider_configs():
        if config.name == tier:
            return config.model
    raise KeyError(f"Unknown tier: {tier}")


__all__ = [
    "CLIENT_EMERGENCY",
    "CLIENT_FALLBACK",
    "CLIENT_LAST_RESORT",
    "CLIENT_PRIMARY",
    "CLIENT_TO_PROVIDER",
    "PROVIDER_ROUTER_CONFIG_PATH",
    "ResolvedProviderConfig",
    "_REGISTRY_PATTERN",
    "_substitute_registry_placeholders",
    "configure_client_registry",
    "get_model_for_tier",
    "load_resolved_provider_configs",
]
