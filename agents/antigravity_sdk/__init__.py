"""Google Antigravity SDK & Paseo ACP Orchestration Bridge.

Provides typed Python wrappers around:
1. ``google.antigravity`` (`Agent`, `LocalAgentConfig`, `CapabilitiesConfig`) with
   graceful ``ImportError`` handling and ``cianfhoghlaim.model_registry``
   integration (:mod:`agents.antigravity_sdk.sdk_bridge`).
2. Self-hosted **Paseo** (`https://paseo.sh/`, `:6767`, `paseo.cianfhoghlaim.ie`)
   CLI & HTTP session dispatch driving ``/usr/local/bin/agy acp`` across isolated
   Git worktrees (:mod:`agents.antigravity_sdk.paseo_client`).
"""

from agents.antigravity_sdk.deep_research_context import (
    DeepResearchContextPacket,
    build_grounded_antigravity_prompt,
    load_deep_research_context,
    run_grounded_antigravity_task,
)
from agents.antigravity_sdk.paseo_client import (
    PaseoClient,
    PaseoClientError,
    PaseoDaemonStatus,
    PaseoSession,
    WorktreeStatus,
)
from agents.antigravity_sdk.sdk_bridge import (
    ANTIGRAVITY_INSTALL_INSTRUCTIONS,
    AntigravityAgentResult,
    AntigravityBridge,
    AntigravityCapabilities,
    AntigravityLocalConfig,
    AntigravitySDKNotInstalledError,
    create_local_agent,
    is_antigravity_sdk_available,
    resolve_antigravity_model,
)

__all__ = [
    "ANTIGRAVITY_INSTALL_INSTRUCTIONS",
    "AntigravityAgentResult",
    "AntigravityBridge",
    "AntigravityCapabilities",
    "AntigravityLocalConfig",
    "AntigravitySDKNotInstalledError",
    "DeepResearchContextPacket",
    "PaseoClient",
    "PaseoClientError",
    "PaseoDaemonStatus",
    "PaseoSession",
    "WorktreeStatus",
    "build_grounded_antigravity_prompt",
    "create_local_agent",
    "is_antigravity_sdk_available",
    "load_deep_research_context",
    "resolve_antigravity_model",
    "run_grounded_antigravity_task",
]
