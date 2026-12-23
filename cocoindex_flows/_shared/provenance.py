"""Metaxy-style record-and-field provenance diffing for CocoIndex 1.4 flows.

Prevents unchanged DuckLake / corpus rows from re-embedding on GPU/VLM when
neither content, schema version, nor embedding model has changed, and computes
deterministic dataset digests for MLflow 3.18+ / Langfuse v4 run binding.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any

_DEFAULT_ID_KEYS: tuple[str, ...] = (
    "chunk_id",
    "record_id",
    "document_id",
    "id",
    "source_uri",
    "source_url",
    "s3_uri",
    "url",
    "filename",
)


def compute_content_hash(payload: str | bytes) -> str:
    """Return a deterministic SHA-256 hex digest of a text or binary payload."""
    data = payload.encode("utf-8") if isinstance(payload, str) else bytes(payload)
    return hashlib.sha256(data).hexdigest()


def compute_field_provenance_hash(
    content_hash: str,
    schema_version: str,
    model_id: str,
    extra_salt: str = "",
) -> str:
    """Compute a field-level provenance hash binding content, schema, and model.

    Changing any of ``content_hash``, ``schema_version``, ``model_id``, or
    ``extra_salt`` invalidates the provenance hash so downstream stages
    re-compute only the affected records.
    """
    material = f"{content_hash}|{schema_version}|{model_id}|{extra_salt}".encode()
    return hashlib.sha256(material).hexdigest()


def _default_key_fn(record: Any) -> str:
    if isinstance(record, Mapping):
        for key in _DEFAULT_ID_KEYS:
            val = record.get(key)
            if val:
                return str(val)
    for key in _DEFAULT_ID_KEYS:
        val = getattr(record, key, None)
        if val:
            return str(val)
    raise KeyError(
        f"Could not infer record key for provenance diffing; supply key_fn. "
        f"Checked keys: {_DEFAULT_ID_KEYS}"
    )


def _default_hash_fn(record: Any) -> str:
    if isinstance(record, Mapping):
        for key in ("field_provenance_hash", "content_hash"):
            val = record.get(key)
            if val:
                return str(val)
        return compute_content_hash(repr(sorted(record.items())))
    for key in ("field_provenance_hash", "content_hash"):
        val = getattr(record, key, None)
        if val:
            return str(val)
    return compute_content_hash(repr(record))


def diff_pending_records[T](
    records: Sequence[T] | Iterable[T],
    existing_hashes: Mapping[str, str],
    *,
    key_fn: Callable[[T], str] | None = None,
    hash_fn: Callable[[T], str] | None = None,
    schema_version: str = "v1",
    model_id: str = "",
    extra_salt: str = "",
) -> tuple[list[T], int]:
    """Filter ``records`` down to only new or changed records against ``existing_hashes``.

    Returns ``(pending_records, skipped_count)`` so unchanged rows are never
    re-embedded on GPU/VLM. If ``model_id`` is provided, ``hash_fn``'s output
    is combined with ``schema_version``, ``model_id``, and ``extra_salt`` via
    :func:`compute_field_provenance_hash` unless the record already carries a
    ``field_provenance_hash``.
    """
    resolve_key = key_fn or _default_key_fn
    resolve_hash = hash_fn or _default_hash_fn

    pending: list[T] = []
    skipped = 0

    for record in records:
        rec_key = resolve_key(record)
        raw_hash = resolve_hash(record)
        has_precomputed = (
            isinstance(record, Mapping) and bool(record.get("field_provenance_hash"))
        ) or bool(getattr(record, "field_provenance_hash", None))

        if model_id and not has_precomputed:
            effective_hash = compute_field_provenance_hash(
                raw_hash,
                schema_version=schema_version,
                model_id=model_id,
                extra_salt=extra_salt,
            )
        else:
            effective_hash = raw_hash

        if existing_hashes.get(rec_key) == effective_hash:
            skipped += 1
        else:
            pending.append(record)

    return pending, skipped


def compute_dataset_digest(hashes: Iterable[str]) -> str:
    """Compute a deterministic SHA-256 dataset digest from an iterable of hashes.

    Suitable for binding an immutable dataset version tag in MLflow 3.18+ or
    Langfuse v4 traces regardless of input row order.
    """
    normalized = sorted(str(h) for h in hashes if h)
    joined = "\n".join(normalized).encode("utf-8")
    return hashlib.sha256(joined).hexdigest()


__all__ = [
    "compute_content_hash",
    "compute_dataset_digest",
    "compute_field_provenance_hash",
    "diff_pending_records",
]
