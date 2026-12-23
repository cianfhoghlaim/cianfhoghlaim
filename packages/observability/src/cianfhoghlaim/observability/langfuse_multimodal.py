"""Langfuse v4 multimodal media token and SDK experiment helpers.

Pure-stdlib and offline-safe: intentionally contains zero direct
``from langfuse import Langfuse`` imports so callers can build reference tokens
and verify experiment summaries without network access or SDK coupling.
"""
from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from cianfhoghlaim.observability.dataset_provenance import (
    DatasetVersionSpec,
    build_dataset_eval_tags,
)


@dataclass(frozen=True, slots=True)
class LangfuseMediaRef:
    """Content-addressed media reference serialized as a Langfuse v4 token."""

    media_type: str
    media_id: str
    source: str = "base64_data_uri"
    sha256_digest: str | None = None
    bucket_uri: str | None = None

    def __post_init__(self) -> None:
        if not self.media_type.strip() or "/" not in self.media_type:
            raise ValueError(f"media_type must be a valid MIME type, got {self.media_type!r}.")
        if not self.media_id.strip():
            raise ValueError("media_id must be non-empty.")
        if not self.source.strip():
            raise ValueError("source must be non-empty.")

    def to_token(self) -> str:
        """Render the canonical Langfuse v4 inline media reference token."""
        return (
            f"@@@langfuseMedia:type={self.media_type}"
            f"|id={self.media_id}"
            f"|source={self.source}@@@"
        )

    def to_metadata(self) -> dict[str, str]:
        """Return safe reference metadata with no raw binary payload."""
        meta: dict[str, str] = {
            "media_type": self.media_type,
            "media_id": self.media_id,
            "source": self.source,
        }
        if self.sha256_digest:
            meta["sha256_digest"] = self.sha256_digest
        if self.bucket_uri:
            meta["bucket_uri"] = self.bucket_uri
        return meta


def build_langfuse_media_token(
    media_type: str,
    media_id: str,
    *,
    source: str = "base64_data_uri",
) -> str:
    """Convenience builder returning a Langfuse v4 media reference token."""
    return LangfuseMediaRef(media_type=media_type, media_id=media_id, source=source).to_token()


def build_experiment_config(
    experiment_name: str,
    dataset: DatasetVersionSpec,
    *,
    run_name: str | None = None,
    tags: Mapping[str, str] | None = None,
    flush_on_complete: bool = True,
    use_propagate_attributes: bool = True,
) -> dict[str, Any]:
    """Build a Langfuse v4 ``client.run_experiment()`` configuration dictionary.

    Explicitly encodes the v4 contract: use ``propagate_attributes()`` rather
    than deprecated ``update_current_trace()``, and flush after experiment run.
    """
    if not experiment_name.strip():
        raise ValueError("experiment_name must be non-empty.")
    resolved_tags = build_dataset_eval_tags(dataset, extra=tags)
    return {
        "name": experiment_name,
        "run_name": run_name or f"{experiment_name}:{dataset.version}",
        "dataset_name": dataset.name,
        "dataset_version": dataset.version,
        "dataset_digest": dataset.content_digest,
        "sensitivity_tier": dataset.tier.value,
        "tags": resolved_tags,
        "flush_on_complete": flush_on_complete,
        "use_propagate_attributes": use_propagate_attributes,
        "deprecated_update_current_trace_allowed": False,
    }


def _extract_item_count(summary: Mapping[str, Any]) -> int:
    if "item_count" in summary and isinstance(summary["item_count"], int):
        return summary["item_count"]
    for key in ("items", "item_results", "results"):
        if key in summary and isinstance(summary[key], Sequence) and not isinstance(summary[key], str):
            return len(summary[key])
    return 0


def _extract_scores(summary: Mapping[str, Any]) -> dict[str, float]:
    raw_scores: dict[str, float] = {}
    for container_key in ("scores", "metrics", "run_evaluations"):
        container = summary.get(container_key)
        if isinstance(container, Mapping):
            for key, value in container.items():
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    raw_scores[str(key)] = float(value)
    return raw_scores


def verify_in_memory_experiment_summary(
    summary: Mapping[str, Any],
    *,
    required_metrics: Sequence[str] = (),
    min_items: int = 1,
    require_scores: bool = True,
) -> dict[str, Any]:
    """Validate an in-memory ``client.run_experiment()`` summary prior to flush.

    Raises:
        ValueError: If item count, score presence, or required metric invariants fail.
    """
    item_count = _extract_item_count(summary)
    if item_count < min_items:
        raise ValueError(
            f"Experiment summary has {item_count} items, expected at least {min_items}."
        )

    scores = _extract_scores(summary)
    if require_scores and not scores:
        raise ValueError("Experiment summary contains no numeric scores or metrics.")

    missing_metrics: list[str] = []
    non_finite_metrics: list[str] = []
    for metric_name in required_metrics:
        if metric_name not in scores:
            missing_metrics.append(metric_name)
            continue
        if not math.isfinite(scores[metric_name]):
            non_finite_metrics.append(metric_name)

    if missing_metrics:
        raise ValueError(f"Experiment summary missing required metrics: {missing_metrics}")
    if non_finite_metrics:
        raise ValueError(f"Experiment summary has non-finite metrics: {non_finite_metrics}")

    return {
        "valid": True,
        "item_count": item_count,
        "score_names": sorted(scores.keys()),
        "scores": scores,
    }


__all__ = [
    "LangfuseMediaRef",
    "build_experiment_config",
    "build_langfuse_media_token",
    "verify_in_memory_experiment_summary",
]
