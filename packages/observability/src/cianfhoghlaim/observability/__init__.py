"""Shared observability bridge package re-exporting root `observability`."""
from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[5]
_ROOT_OBS_DIR = REPO_ROOT / "observability"

# Extend package __path__ so submodules like `cianfhoghlaim.observability.langfuse_config`,
# `cianfhoghlaim.observability.logfire_config`, `cianfhoghlaim.observability.logging`, etc.
# resolve directly to the root `observability/` directory.
if _ROOT_OBS_DIR.is_dir():
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    if str(_ROOT_OBS_DIR) not in __path__:
        __path__.append(str(_ROOT_OBS_DIR))

from . import env_config  # noqa: E402,F401

try:
    import observability as _root_obs  # type: ignore[import-not-found]
    from observability import *  # type: ignore[import-not-found]  # noqa: E402,F401,F403

    __all__ = list(getattr(_root_obs, "__all__", [])) + ["env_config"]
except ImportError:

    def init_observability() -> bool:
        return False

    def init_all_observability() -> dict[str, bool]:
        return {"datadog": False, "mlflow": False, "langfuse": False, "logfire": False}

    def is_initialized() -> bool:
        return False

    def is_llmobs_enabled() -> bool:
        return False

    def get_tracer() -> Any:
        return None

    def get_langfuse_client() -> Any:
        return None

    def get_logger(name: str | None = None) -> logging.Logger:
        return logging.getLogger(name or __name__)

    __all__ = [
        "env_config",
        "get_langfuse_client",
        "get_logger",
        "get_tracer",
        "init_all_observability",
        "init_observability",
        "is_initialized",
        "is_llmobs_enabled",
    ]
