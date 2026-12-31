# CIANCHOSAINT — per-constituency Google ADK agent fleet.
#
# This is NEW-BUILD code (not wholesale-copied). Authored per the
# `cianchosaint-per-constituency-agents-v1` change, drawing on the
# Cianfhoghlaim PATTERN files at `agents/adk/tuatha_root_agent.py`,
# `agents/adk/celtic_tutor_agent.py`, `agents/adk/curriculum_comparison_agent.py`,
# and `agents/adk/litellm_agent.py`.
#
# Licence: BUSL-1.1 (per LICENSE.md)
#
# Part of the cianchosaint Google ADK agent framework. The
# `CianchosaintAgentBase` is the common base class for all 24
# cianchosaint agents — 3 root agents (GA / MET / PSNI) + 15
# specialists (5 per jurisdiction) + 7 tools (form fillers +
# cross-jurisdiction lookups).

"""
Common base class for all cianchosaint per-constituency agents.

Provides:
- `CianchosaintAgentBase` — the parent class that all GA / MET / PSNI
  agents inherit from. Holds the optional `provider_router` parameter
  and exposes `check_osint_source()` + `get_active_model()` helpers
  for the 4-tier ModelProviderRouter.
- `read_osint_allowlist()` — reads
  `dlt_sources/cianchosaint/common/osint_allowlist.yaml` (the canonical
  allowlist of OSINT domains the agents are permitted to consult).
- `DEFAULT_MODEL` — the canonical default model resolved via
  `cianfhoghlaim.model_registry.MODEL_REGISTRY` (`"gemini-3.5-flash-aistudio"`).
- `OSINT_ALLOWLIST_PATH` — the on-disk path to the allowlist YAML.

The OSINT allowlist is the security boundary for the cianchosaint
platform — agents MUST consult `check_osint_source()` before reading
from any external URL, and MUST refuse to proceed if the source is
not on the allowlist.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from cianfhoghlaim.model_registry import MODEL_REGISTRY

from .security import (
    ClearancePolicy,
    ClearanceScope,
    ClearanceSecurityPlugin,
    ClearanceViolationError,
    clearance_satisfies,
    get_clearance_policy,
    make_clearance_scoped_adk_agent,
    normalize_clearance_scope,
    resolve_model_for_clearance,
)

DEFAULT_MODEL = MODEL_REGISTRY.resolve("text_llm", "default")

OSINT_ALLOWLIST_PATH = Path(
    "dlt_sources/cianchosaint/common/osint_allowlist.yaml"
)


def read_osint_allowlist() -> dict[str, Any]:
    """Read the cianchosaint OSINT allowlist from disk.

    Returns:
        A dict with shape `{"domains": [...], "version": str,
        "last_updated": str}`. Returns an empty allowlist if the
        file is missing or malformed (fail-closed: agents will
        refuse to consult any external source).

    Reference:
        dlt_sources/cianchosaint/common/osint_allowlist.yaml
    """
    try:
        with OSINT_ALLOWLIST_PATH.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
            if not isinstance(data, dict):
                return {"domains": [], "version": "0.0.0"}
            data.setdefault("domains", [])
            return data
    except (FileNotFoundError, yaml.YAMLError):
        return {"domains": [], "version": "0.0.0"}


class CianchosaintAgentBase:
    """The common base class for all cianchosaint per-constituency agents.

    Subclasses (the 3 root agents + the 15 specialists) inherit from
    this class to gain:
    - The optional `provider_router` parameter (the 4-tier
      ModelProviderRouter; injected via the constructor).
    - The `check_osint_source()` helper (the security gate).
    - The `get_active_model()` helper (resolves the active model
      via the provider router or falls back to `DEFAULT_MODEL`).

    Args:
        provider_router: Optional 4-tier ModelProviderRouter instance.
            When `None`, the agent uses `DEFAULT_MODEL` directly. When
            provided, `get_active_model()` queries the router's
            `resolve()` method to pick the active model.

    Reference:
        openspec/changes/cianchosaint-per-constituency-agents-v1
    """

    def __init__(
        self,
        provider_router: Any | None = None,
        *,
        model_alias: str | None = None,
        clearance_scope: ClearanceScope | str | None = None,
    ) -> None:
        self.provider_router = provider_router
        self.model_alias = model_alias
        self.clearance_scope = normalize_clearance_scope(clearance_scope)
        self.osint_allowlist = read_osint_allowlist()

    def check_osint_source(self, url: str) -> bool:
        """Check whether `url` is on the OSINT allowlist.

        Args:
            url: The URL the agent wants to consult.

        Returns:
            True if the URL's domain is on the allowlist; False
            otherwise. Fail-closed: returns False if the allowlist
            cannot be read.

        Usage:
            >>> agent.check_osint_source("https://www.irishstatutebook.ie/eli/2024/act/1")
            True
            >>> agent.check_osint_source("https://example.com/secret")
            False
        """
        domains = self.osint_allowlist.get("domains", [])
        if not domains:
            return False
        for allowed in domains:
            if allowed in url:
                return True
        return False

    def get_active_model(self) -> str:
        """Return the active model for this agent honoring RBAC `ClearanceScope`.

        Resolves through `provider_router` when `clearance_scope == 'public'`,
        or enforces local-only Tier 3 Unsloth Studio Gemma 4 when
        `clearance_scope` is `'internal'` or `'restricted'`.
        """
        if self.clearance_scope in (ClearanceScope.INTERNAL, ClearanceScope.RESTRICTED):
            return resolve_model_for_clearance(
                self.clearance_scope,
                role=self.model_alias or "default",
            )
        if self.provider_router is not None:
            try:
                return self.provider_router.resolve()
            except Exception:
                pass
        return resolve_model_for_clearance(
            self.clearance_scope,
            role=self.model_alias or "default",
        )

    @property
    def allow_cloud_egress(self) -> bool:
        """Return True iff this agent's clearance tier allows external cloud egress."""
        return self.clearance_scope == ClearanceScope.PUBLIC

    def get_clearance_policy(self) -> ClearancePolicy:
        """Return the evaluated RBAC `ClearancePolicy` for this agent's scope."""
        return get_clearance_policy(
            self.clearance_scope,
            role=self.model_alias or "default",
        )

    def validate_clearance(self, required_scope: ClearanceScope | str) -> None:
        """Raise `ClearanceViolationError` if this agent lacks `required_scope`."""
        if not clearance_satisfies(self.clearance_scope, required_scope):
            req = normalize_clearance_scope(required_scope)
            raise ClearanceViolationError(
                f"{type(self).__name__} holds ClearanceScope.{self.clearance_scope.name}, "
                f"which cannot access ClearanceScope.{req.name}."
            )

    def build_adk_security_plugin(self) -> ClearanceSecurityPlugin:
        """Build a Google ADK 2.16+ `ClearanceSecurityPlugin` bound to this agent's scope."""
        return ClearanceSecurityPlugin(default_scope=self.clearance_scope)

    def build_scoped_adk_agent(
        self,
        name: str,
        *,
        description: str = "",
        instruction: str = "",
        tools: list[Any] | None = None,
        **kwargs: Any,
    ) -> Any:
        """Construct a Google ADK 2.16 `LlmAgent` bound to this persona's RBAC clearance scope."""
        return make_clearance_scoped_adk_agent(
            name=name,
            clearance_scope=self.clearance_scope,
            role=self.model_alias or "default",
            description=description,
            instruction=instruction,
            tools=tools,
            **kwargs,
        )


__all__ = [
    "CianchosaintAgentBase",
    "ClearanceScope",
    "DEFAULT_MODEL",
    "OSINT_ALLOWLIST_PATH",
    "read_osint_allowlist",
]
