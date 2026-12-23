"""MLflow 3.18+ LoggedModel helpers, presigned Garage S3 config, and code scorers.

Enforces ``models:/{model_id}`` URIs (replacing legacy ``runs:/`` paths),
pickle-free serialization formats, proxy-less presigned S3 artifact uploads,
and deterministic step-level scorers for HTR, bundle extraction, and X-ray QA.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

from cianfhoghlaim.observability.dataset_provenance import DatasetVersionSpec

PICKLE_FREE_FORMATS: Final[frozenset[str]] = frozenset(
    {
        "safetensors",
        "onnx",
        "gguf",
        "parquet",
        "json",
        "mlmodel_json",
        "torch_export",
    }
)

FORBIDDEN_SERIALIZATION_FORMATS: Final[frozenset[str]] = frozenset(
    {
        "pickle",
        "pkl",
        "joblib",
        "dill",
        "cloudpickle",
        "pytorch_pickle",
    }
)


def validate_pickle_free_format(fmt: str) -> str:
    """Validate that a model serialization format is explicitly pickle-free."""
    normalized = fmt.strip().lower()
    if normalized in FORBIDDEN_SERIALIZATION_FORMATS:
        raise ValueError(
            f"Forbidden pickle-based serialization format: {normalized!r}. "
            f"Use one of: {sorted(PICKLE_FREE_FORMATS)}."
        )
    if normalized not in PICKLE_FREE_FORMATS:
        raise ValueError(
            f"Unsupported or unverified serialization format: {normalized!r}. "
            f"Allowed pickle-free formats: {sorted(PICKLE_FREE_FORMATS)}."
        )
    return normalized


def build_logged_model_uri(model_id: str) -> str:
    """Build a canonical MLflow 3.18+ ``models:/{model_id}`` URI."""
    cleaned = model_id.strip()
    if not cleaned:
        raise ValueError("model_id must be non-empty.")
    if cleaned.startswith("runs:/"):
        raise ValueError(
            f"Legacy runs:/ URI is disallowed ({cleaned!r}); pass the LoggedModel model_id instead."
        )
    if "/" in cleaned or any(ch.isspace() for ch in cleaned):
        raise ValueError(f"model_id must not contain slashes or whitespace: {cleaned!r}")
    return f"models:/{cleaned}"


def build_presigned_s3_env(
    endpoint_url: str,
    bucket: str,
    *,
    region: str = "garage",
    ignore_tls: bool = False,
) -> dict[str, str]:
    """Return env vars configuring proxy-less presigned Garage S3 artifact access."""
    clean_endpoint = endpoint_url.strip().rstrip("/")
    clean_bucket = bucket.strip().strip("/")
    if not clean_endpoint:
        raise ValueError("endpoint_url must be non-empty.")
    if not clean_bucket:
        raise ValueError("bucket must be non-empty.")
    s3_root = f"s3://{clean_bucket}/"
    env: dict[str, str] = {
        "MLFLOW_S3_ENDPOINT_URL": clean_endpoint,
        "MLFLOW_DEFAULT_ARTIFACT_ROOT": s3_root,
        "MLFLOW_ARTIFACTS_DESTINATION": s3_root,
        "AWS_DEFAULT_REGION": region,
        "AWS_S3_FORCE_PATH_STYLE": "true",
        "MLFLOW_ENABLE_PROXY_MULTIPART_UPLOAD": "false",
        "MLFLOW_SERVE_ARTIFACTS": "false",
    }
    if ignore_tls:
        env["MLFLOW_S3_IGNORE_TLS"] = "true"
    return env


@dataclass(frozen=True, slots=True)
class LoggedModelSpec:
    """Validated metadata record for an MLflow 3.18+ ``LoggedModel``."""

    model_id: str
    name: str
    serialization_format: str
    dataset: DatasetVersionSpec
    artifact_uri: str = ""
    metrics: dict[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        build_logged_model_uri(self.model_id)
        if not self.name.strip():
            raise ValueError("LoggedModel name must be non-empty.")
        normalized_fmt = validate_pickle_free_format(self.serialization_format)
        object.__setattr__(self, "serialization_format", normalized_fmt)

    @property
    def model_uri(self) -> str:
        """Canonical ``models:/{model_id}`` URI."""
        return build_logged_model_uri(self.model_id)


def _levenshtein_distance(seq_a: Sequence[str], seq_b: Sequence[str]) -> int:
    len_a = len(seq_a)
    len_b = len(seq_b)
    if len_a == 0:
        return len_b
    if len_b == 0:
        return len_a
    prev = list(range(len_b + 1))
    for i, item_a in enumerate(seq_a, start=1):
        curr = [i] + [0] * len_b
        for j, item_b in enumerate(seq_b, start=1):
            cost = 0 if item_a == item_b else 1
            curr[j] = min(
                curr[j - 1] + 1,
                prev[j] + 1,
                prev[j - 1] + cost,
            )
        prev = curr
    return prev[len_b]


def score_cer_wer(reference: str, hypothesis: str) -> dict[str, float]:
    """Compute deterministic Character Error Rate (CER) and Word Error Rate (WER)."""
    ref_chars = list(reference)
    hyp_chars = list(hypothesis)
    if len(ref_chars) == 0:
        cer = 0.0 if len(hyp_chars) == 0 else 1.0
    else:
        cer = _levenshtein_distance(ref_chars, hyp_chars) / len(ref_chars)

    ref_words = reference.split()
    hyp_words = hypothesis.split()
    if len(ref_words) == 0:
        wer = 0.0 if len(hyp_words) == 0 else 1.0
    else:
        wer = _levenshtein_distance(ref_words, hyp_words) / len(ref_words)

    return {
        "cer": round(cer, 6),
        "wer": round(wer, 6),
        "char_accuracy": round(max(0.0, 1.0 - cer), 6),
        "word_accuracy": round(max(0.0, 1.0 - wer), 6),
    }


def score_bundle_completeness(
    required_fields: Sequence[str],
    payload: Mapping[str, Any],
) -> dict[str, float | list[str]]:
    """Score whether a structured extraction bundle contains all required fields."""
    if not required_fields:
        return {
            "score": 1.0,
            "present_count": 0.0,
            "required_count": 0.0,
            "missing_fields": [],
        }

    missing: list[str] = []
    for field_name in required_fields:
        if field_name not in payload:
            missing.append(field_name)
            continue
        value = payload[field_name]
        if value is None or (isinstance(value, str) and not value.strip()):
            missing.append(field_name)

    required_count = len(required_fields)
    present_count = required_count - len(missing)
    return {
        "score": round(present_count / required_count, 6),
        "present_count": float(present_count),
        "required_count": float(required_count),
        "missing_fields": missing,
    }


def score_asymmetric_counterfeit_f1(
    y_true: Sequence[int | bool],
    y_pred: Sequence[int | bool],
    *,
    fn_weight: float = 5.0,
    fp_weight: float = 1.0,
) -> dict[str, float]:
    """Compute F1 and asymmetric cost-weighted recall/F1 for counterfeit X-ray QA.

    Penalizes false negatives (missed counterfeits) more heavily than false
    positives (extra manual inspection).
    """
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have the same length.")
    if fn_weight <= 0 or fp_weight <= 0:
        raise ValueError("fn_weight and fp_weight must be positive.")

    tp = fp = tn = fn = 0
    for truth, pred in zip(y_true, y_pred, strict=True):
        t_pos = bool(truth)
        p_pos = bool(pred)
        if t_pos and p_pos:
            tp += 1
        elif not t_pos and p_pos:
            fp += 1
        elif t_pos and not p_pos:
            fn += 1
        else:
            tn += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    # Weighted F1 where missed counterfeits (FN) carry fn_weight penalty.
    weighted_denom = (2 * tp) + (fn_weight * fn) + (fp_weight * fp)
    weighted_f1 = (2 * tp / weighted_denom) if weighted_denom > 0 else 0.0

    return {
        "tp": float(tp),
        "fp": float(fp),
        "tn": float(tn),
        "fn": float(fn),
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "f1": round(f1, 6),
        "asymmetric_f1": round(weighted_f1, 6),
        "fn_weight": float(fn_weight),
        "fp_weight": float(fp_weight),
    }


__all__ = [
    "FORBIDDEN_SERIALIZATION_FORMATS",
    "PICKLE_FREE_FORMATS",
    "LoggedModelSpec",
    "build_logged_model_uri",
    "build_presigned_s3_env",
    "score_asymmetric_counterfeit_f1",
    "score_bundle_completeness",
    "score_cer_wer",
    "validate_pickle_free_format",
]
