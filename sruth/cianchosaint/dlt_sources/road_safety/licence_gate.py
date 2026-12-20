"""Open-data geospatial licence quarantine gate (`geospatial_licence_registry.yaml`).

Fail-closed check run before any DLT connector fetches or merges external
British Isles geospatial data. Blocks non-commercial (CC BY-NC-*), NoDerivs,
unsupported legacy LPS licences, and `verify_pending` datasets.

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

import yaml

DatasetLicenceStatus = Literal["approved", "quarantined_nc", "verify_pending"]
DatasetJurisdiction = Literal["IE", "NI", "ENG", "BI_SHARED"]

DEFAULT_REGISTRY_PATH = Path(__file__).with_name("geospatial_licence_registry.yaml")

QUARANTINED_NC_KEYS: frozenset[str] = frozenset(
    {
        "fabdem_v1_2",
        "osni_2010_lidar",
        "opw_floodinfo_ie",
        "tailte_mapgenie",
    }
)


class LicenceQuarantineError(PermissionError):
    """Raised when code attempts to ingest a quarantined or unallowlisted dataset/URL."""


@dataclass(frozen=True)
class DatasetLicenceRecord:
    dataset_key: str
    name: str
    jurisdiction: DatasetJurisdiction
    status: DatasetLicenceStatus
    licence_spdx: str
    attribution_required: str
    allowed_domains: tuple[str, ...]
    substitute_dataset_key: str | None = None
    reason: str | None = None


@lru_cache(maxsize=4)
def load_licence_registry(
    registry_path: Path = DEFAULT_REGISTRY_PATH,
) -> dict[str, DatasetLicenceRecord]:
    """Load and parse `geospatial_licence_registry.yaml` keyed by `dataset_key`."""
    raw = yaml.safe_load(registry_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or not isinstance(raw.get("entries"), list):
        raise ValueError(f"Invalid geospatial licence registry: {registry_path}")

    records: dict[str, DatasetLicenceRecord] = {}
    for entry in raw["entries"]:
        key = str(entry["dataset_key"]).strip()
        domains = tuple(str(d).strip().lower() for d in entry.get("allowed_domains", ()))
        records[key] = DatasetLicenceRecord(
            dataset_key=key,
            name=str(entry.get("name") or key),
            jurisdiction=entry["jurisdiction"],
            status=entry["status"],
            licence_spdx=str(entry["licence_spdx"]),
            attribution_required=str(entry.get("attribution_required") or ""),
            allowed_domains=domains,
            substitute_dataset_key=entry.get("substitute_dataset_key"),
            reason=entry.get("reason"),
        )
    return records


def _hostname_matches_domain(hostname: str, allowed_domain: str) -> bool:
    host = hostname.lower().rstrip(".")
    dom = allowed_domain.lower().rstrip(".")
    return host == dom or host.endswith(f".{dom}")


def assert_dataset_allowed(
    dataset_key: str,
    url: str | None = None,
    *,
    registry_path: Path = DEFAULT_REGISTRY_PATH,
) -> DatasetLicenceRecord:
    """Assert `dataset_key` (and optional `url`) is approved for ingestion.

    Raises `LicenceQuarantineError` fail-closed for unknown keys, `quarantined_nc`,
    `verify_pending`, or URLs whose host is outside `allowed_domains`.
    """
    registry = load_licence_registry(registry_path)
    record = registry.get(dataset_key)
    if record is None:
        raise LicenceQuarantineError(
            f"Dataset '{dataset_key}' is not registered in {registry_path.name}."
        )

    if record.status != "approved":
        sub_hint = (
            f" Use substitute '{record.substitute_dataset_key}' instead."
            if record.substitute_dataset_key
            else ""
        )
        reason_hint = f" Reason: {record.reason}" if record.reason else ""
        raise LicenceQuarantineError(
            f"Dataset '{dataset_key}' is blocked (status={record.status}, "
            f"licence={record.licence_spdx}).{reason_hint}{sub_hint}"
        )

    if url is not None:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        if not host or parsed.scheme not in {"http", "https"}:
            raise LicenceQuarantineError(
                f"Invalid URL '{url}' for dataset '{dataset_key}' (must be http/https)."
            )
        if not any(_hostname_matches_domain(host, dom) for dom in record.allowed_domains):
            raise LicenceQuarantineError(
                f"Host '{host}' is not in allowed_domains {record.allowed_domains} "
                f"for dataset '{dataset_key}'."
            )

    return record


def list_quarantined_datasets(
    *,
    registry_path: Path = DEFAULT_REGISTRY_PATH,
) -> list[DatasetLicenceRecord]:
    """Return all non-approved (`quarantined_nc` / `verify_pending`) registry entries."""
    registry = load_licence_registry(registry_path)
    return [rec for rec in registry.values() if rec.status != "approved"]


__all__ = [
    "DEFAULT_REGISTRY_PATH",
    "QUARANTINED_NC_KEYS",
    "DatasetJurisdiction",
    "DatasetLicenceRecord",
    "DatasetLicenceStatus",
    "LicenceQuarantineError",
    "assert_dataset_allowed",
    "list_quarantined_datasets",
    "load_licence_registry",
]
