"""endpoint_recovery package — exposes the canonical 3-strategy helper."""

from dlt_sources.common.endpoint_recovery import (
    PROBE_LIST,
    BackendUsed,
    EndpointRecoveryStrategy,
    RecoveredPage,
    declare_asset_check,
    fetch,
    probe_all_39,
)

__all__ = [
    "PROBE_LIST",
    "BackendUsed",
    "EndpointRecoveryStrategy",
    "RecoveredPage",
    "declare_asset_check",
    "fetch",
    "probe_all_39",
]
