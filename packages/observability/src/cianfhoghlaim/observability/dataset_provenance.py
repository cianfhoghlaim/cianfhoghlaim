"""Dataset provenance, sensitivity tiers, and Zone-B air-gap guards.

Pure-stdlib, zero-egress helpers binding datasets to MLflow 3.18+ and
Langfuse v4 evaluations without DagsHub/DVC/Argilla dependencies.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any, Final

_SEMVER_RE: Final[re.Pattern[str]] = re.compile(r"^\d+\.\d+\.\d+$")
_SHA256_RE: Final[re.Pattern[str]] = re.compile(r"^[0-9a-fA-F]{64}$")

# Path/URI substrings that are strictly Zone-B air-gapped (never cloud eval).
VAULT_PATH_MARKERS: Final[tuple[str, ...]] = (
    "stedding/chosaint_vault",
    "chosaint_vault",
    "stedding/dlithe_vault",
    "dlithe_vault",
    "stedding/identity",
    "photos_export",
    "stedding/photos",
)


class SensitivityTier(StrEnum):
    """Data egress classification aligned with the Zone-A / Zone-B boundary."""

    PUBLIC = "public"
    INTERNAL = "internal"
    VAULT = "vault"


@dataclass(frozen=True, slots=True)
class DatasetVersionSpec:
    """Immutable identifier for a versioned multimodal dataset snapshot."""

    name: str
    version: str
    content_digest: str
    source_uri: str
    tier: SensitivityTier = SensitivityTier.INTERNAL
    description: str = ""

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Dataset name must be non-empty.")
        if not _SEMVER_RE.match(self.version):
            raise ValueError(
                f"Dataset version must follow MAJOR.MINOR.PATCH semver, got {self.version!r}."
            )
        if not _SHA256_RE.match(self.content_digest):
            raise ValueError(
                "content_digest must be a 64-character hexadecimal SHA-256 string."
            )
        if not self.source_uri.strip():
            raise ValueError("source_uri must be non-empty.")
        object.__setattr__(self, "content_digest", self.content_digest.lower())

    @property
    def dataset_ref(self) -> str:
        """Canonical ``name@version`` reference string."""
        return f"{self.name}@{self.version}"


def _canonicalize(value: Any) -> Any:
    if isinstance(value, Path):
        return value.as_posix()
    if isinstance(value, StrEnum):
        return value.value
    if isinstance(value, Mapping):
        return {str(k): _canonicalize(v) for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))}
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return [_canonicalize(item) for item in value]
    if isinstance(value, (bytes, bytearray)):
        return hashlib.sha256(value).hexdigest()
    return value


def compute_field_provenance_hash(
    fields: Mapping[str, Any],
    *,
    algorithm: str = "sha256",
) -> str:
    """Compute a deterministic Metaxy-style provenance hash over field values."""
    if algorithm not in hashlib.algorithms_available:
        raise ValueError(f"Unsupported hash algorithm: {algorithm!r}")
    payload = json.dumps(
        _canonicalize(fields),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    return hashlib.new(algorithm, payload).hexdigest()


def is_vault_uri(uri: str) -> bool:
    """Return True if ``uri`` references a Zone-B vault or raw photos export path."""
    normalized = uri.replace("\\", "/").lower()
    return any(marker in normalized for marker in VAULT_PATH_MARKERS)


def assert_cloud_eval_allowed(tier: SensitivityTier, uri: str) -> None:
    """Fail-closed guard preventing Zone-B vault data from entering cloud evals.

    Raises:
        PermissionError: If ``tier`` is ``VAULT`` or ``uri`` matches any vault path marker.
    """
    if tier is SensitivityTier.VAULT:
        raise PermissionError(
            f"Cloud evaluation blocked for VAULT-tier dataset ({uri!r}); "
            "route to local Tier-3 Gemma 4 on :8888 instead."
        )
    if is_vault_uri(uri):
        raise PermissionError(
            f"Cloud evaluation blocked for protected Zone-B URI ({uri!r}); "
            "route to local Tier-3 Gemma 4 on :8888 instead."
        )


def build_dataset_eval_tags(
    spec: DatasetVersionSpec,
    *,
    extra: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Build standardized provenance tags for MLflow runs and Langfuse experiments."""
    tags: dict[str, str] = {
        "dataset.name": spec.name,
        "dataset.version": spec.version,
        "dataset.ref": spec.dataset_ref,
        "dataset.sha256": spec.content_digest,
        "dataset.source_uri": spec.source_uri,
        "dataset.sensitivity_tier": spec.tier.value,
    }
    if extra:
        for key, value in extra.items():
            tags[str(key)] = str(value)
    return tags


__all__ = [
    "VAULT_PATH_MARKERS",
    "DatasetVersionSpec",
    "SensitivityTier",
    "assert_cloud_eval_allowed",
    "build_dataset_eval_tags",
    "compute_field_provenance_hash",
    "is_vault_uri",
]
