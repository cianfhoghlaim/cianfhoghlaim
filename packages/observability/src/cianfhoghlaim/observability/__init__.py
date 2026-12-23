"""Shared observability bridge package re-exporting root `observability`."""
from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[5]
_ROOT_OBS_DIR = REPO_ROOT / "observability"

if _ROOT_OBS_DIR.is_dir():
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    if str(_ROOT_OBS_DIR) not in __path__:
        __path__.append(str(_ROOT_OBS_DIR))

from . import env_config  # noqa: E402
from .dataset_provenance import VAULT_PATH_MARKERS as VAULT_PATH_MARKERS  # noqa: E402
from .dataset_provenance import DatasetVersionSpec as DatasetVersionSpec  # noqa: E402
from .dataset_provenance import SensitivityTier as SensitivityTier  # noqa: E402
from .dataset_provenance import assert_cloud_eval_allowed as assert_cloud_eval_allowed  # noqa: E402
from .dataset_provenance import build_dataset_eval_tags as build_dataset_eval_tags  # noqa: E402
from .dataset_provenance import compute_field_provenance_hash as compute_field_provenance_hash  # noqa: E402
from .dataset_provenance import is_vault_uri as is_vault_uri  # noqa: E402
from .langfuse_multimodal import LangfuseMediaRef as LangfuseMediaRef  # noqa: E402
from .langfuse_multimodal import build_experiment_config as build_experiment_config  # noqa: E402
from .langfuse_multimodal import build_langfuse_media_token as build_langfuse_media_token  # noqa: E402
from .langfuse_multimodal import (  # noqa: E402
    verify_in_memory_experiment_summary as verify_in_memory_experiment_summary,
)
from .mlflow_logged_model import FORBIDDEN_SERIALIZATION_FORMATS as FORBIDDEN_SERIALIZATION_FORMATS  # noqa: E402
from .mlflow_logged_model import PICKLE_FREE_FORMATS as PICKLE_FREE_FORMATS  # noqa: E402
from .mlflow_logged_model import LoggedModelSpec as LoggedModelSpec  # noqa: E402
from .mlflow_logged_model import build_logged_model_uri as build_logged_model_uri  # noqa: E402
from .mlflow_logged_model import build_presigned_s3_env as build_presigned_s3_env  # noqa: E402
from .mlflow_logged_model import score_asymmetric_counterfeit_f1 as score_asymmetric_counterfeit_f1  # noqa: E402
from .mlflow_logged_model import score_bundle_completeness as score_bundle_completeness  # noqa: E402
from .mlflow_logged_model import score_cer_wer as score_cer_wer  # noqa: E402
from .mlflow_logged_model import validate_pickle_free_format as validate_pickle_free_format  # noqa: E402

_NEW_EXPORTS = [
    "FORBIDDEN_SERIALIZATION_FORMATS",
    "PICKLE_FREE_FORMATS",
    "VAULT_PATH_MARKERS",
    "DatasetVersionSpec",
    "LangfuseMediaRef",
    "LoggedModelSpec",
    "SensitivityTier",
    "assert_cloud_eval_allowed",
    "build_dataset_eval_tags",
    "build_experiment_config",
    "build_langfuse_media_token",
    "build_logged_model_uri",
    "build_presigned_s3_env",
    "compute_field_provenance_hash",
    "is_vault_uri",
    "score_asymmetric_counterfeit_f1",
    "score_bundle_completeness",
    "score_cer_wer",
    "validate_pickle_free_format",
    "verify_in_memory_experiment_summary",
]

try:
    import observability as _root_obs  # type: ignore[import-not-found]
    from observability import *  # type: ignore[import-not-found]  # noqa: F403

    __all__ = [*list(getattr(_root_obs, "__all__", [])), "env_config", *_NEW_EXPORTS]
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
        *_NEW_EXPORTS,
    ]
