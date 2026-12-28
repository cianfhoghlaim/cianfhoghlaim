# CIANCHOSAINT — Mock-vs-Private Twin Assets (`PySyft` `TwinAPIEndpoint` rewrite).
#
# Partner agencies develop and validate queries/models against the schema-identical
# synthetic `mock_records` preview without ever seeing `_private_records`. Execution
# against `_private_records` requires an approved single-use RDS token.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Schema-parity Mock-vs-Private Twin assets for sovereign British-Isles Datasites."""

from __future__ import annotations

import copy
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from ..crypto_custody.canonical_cbor import compute_custody_sha256


class TwinAssetError(ValueError):
    """Raised when Mock/Private schema parity fails or unauthorized private access occurs."""


class TwinAsset:
    """Encapsulated dual dataset: public/synthetic Mock Twin + air-gapped Private Twin."""

    def __init__(
        self,
        *,
        asset_id: str,
        owner_org: str,
        jurisdiction: str,
        clearance_scope: str,
        schema_columns: Sequence[str],
        mock_records: Sequence[Mapping[str, Any]],
        private_records: Sequence[Mapping[str, Any]],
        description: str = "",
    ) -> None:
        clean_id = asset_id.strip()
        if not clean_id:
            raise TwinAssetError("asset_id must not be empty")
        expected_cols = tuple(sorted(set(str(c).strip() for c in schema_columns if str(c).strip())))
        if not expected_cols:
            raise TwinAssetError("schema_columns must not be empty")

        self._validate_rows("mock_records", mock_records, expected_cols)
        self._validate_rows("private_records", private_records, expected_cols)

        self.asset_id = clean_id
        self.owner_org = owner_org.strip().lower()
        self.jurisdiction = jurisdiction.strip().lower()
        self.clearance_scope = clearance_scope.strip().lower()
        self.schema_columns: tuple[str, ...] = expected_cols
        self.description = description
        self._mock_records: list[dict[str, Any]] = [copy.deepcopy(dict(r)) for r in mock_records]
        self._private_records: list[dict[str, Any]] = [copy.deepcopy(dict(r)) for r in private_records]
        self.mock_sha256: str = compute_custody_sha256(
            {"asset_id": self.asset_id, "schema": list(expected_cols), "rows": self._mock_records}
        )
        self.private_sha256: str = compute_custody_sha256(
            {"asset_id": self.asset_id, "schema": list(expected_cols), "rows": self._private_records}
        )

    @staticmethod
    def _validate_rows(
        label: str,
        rows: Sequence[Mapping[str, Any]],
        expected_cols: tuple[str, ...],
    ) -> None:
        expected_set = set(expected_cols)
        for idx, row in enumerate(rows):
            row_keys = set(str(k) for k in row.keys())
            if row_keys != expected_set:
                raise TwinAssetError(
                    f"Schema parity violation in {label}[{idx}]: expected={sorted(expected_set)}, "
                    f"got={sorted(row_keys)}"
                )

    def metadata(self) -> dict[str, Any]:
        """Safe public/partner metadata summary (never exposes raw private records)."""
        return {
            "asset_id": self.asset_id,
            "owner_org": self.owner_org,
            "jurisdiction": self.jurisdiction,
            "clearance_scope": self.clearance_scope,
            "schema_columns": list(self.schema_columns),
            "mock_row_count": len(self._mock_records),
            "mock_sha256": self.mock_sha256,
            "private_sha256": self.private_sha256,
            "description": self.description,
        }

    def get_mock_preview(self, *, max_rows: int = 20) -> list[dict[str, Any]]:
        """Return a deep copy of synthetic Mock Twin rows safe for external prototyping."""
        if max_rows < 1:
            return []
        return [copy.deepcopy(r) for r in self._mock_records[:max_rows]]

    def run_on_mock(self, executor: Callable[[list[dict[str, Any]]], Any]) -> Any:
        """Execute a validated analytical function against the synthetic Mock Twin."""
        return executor([copy.deepcopy(r) for r in self._mock_records])

    def execute_on_private(
        self,
        executor: Callable[[list[dict[str, Any]]], Any],
        *,
        _approved_token_verified: bool = False,
    ) -> Any:
        """Execute an approved function on `_private_records`.

        Direct calls without an approved RDS governance token fail closed.
        """
        if not _approved_token_verified:
            raise TwinAssetError(
                f"Direct access to private twin {self.asset_id!r} is forbidden. "
                "Submit and approve a RemoteExecutionProposal via RDSApprovalQueue."
            )
        return executor([copy.deepcopy(r) for r in self._private_records])


@dataclass(frozen=True)
class TwinExecutionReceipt:
    """Immutable receipt emitted when an approved RDS job runs on a Private Twin."""

    proposal_id: str
    asset_id: str
    owner_org: str
    requester_org: str
    operation: str
    private_sha256: str
    result_sha256: str
    executed_at: str
    details: dict[str, Any] = field(default_factory=dict)
