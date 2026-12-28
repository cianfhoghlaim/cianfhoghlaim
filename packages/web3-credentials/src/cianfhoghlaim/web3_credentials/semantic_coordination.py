"""Three-primitive semantic coordination protocol.

Formalises invariant-preserving data and agent transformations via three minimal
primitives:

1. ``ContentDeclaration`` — canonical digest + metadata of source content.
2. ``BoundaryConstraint`` — required keys, numeric bounds, jurisdiction/clearance
   constraints, and allowed drift budget.
3. ``SemanticVerificationProof`` — deterministic hash-chained proof confirming
   whether a transformed payload preserves the declared invariants.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field


def _canonical_sha256(obj: Any) -> str:
    encoded = json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return "0x" + hashlib.sha256(encoded).hexdigest()


class ContentDeclaration(BaseModel):
    """Primitive 1: Canonical declaration of source content entering a pipeline."""

    declaration_id: str
    modality: str = "structured_json"
    schema_uri: str = "urn:cianfhoghlaim:schema:v1"
    clearance_scope: str = "PUBLIC"
    jurisdiction: str = "BI_SHARED"
    payload_sha256: str
    declared_at_utc: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())

    @classmethod
    def from_payload(
        cls,
        declaration_id: str,
        payload: Any,
        *,
        modality: str = "structured_json",
        schema_uri: str = "urn:cianfhoghlaim:schema:v1",
        clearance_scope: str = "PUBLIC",
        jurisdiction: str = "BI_SHARED",
    ) -> ContentDeclaration:
        return cls(
            declaration_id=declaration_id,
            modality=modality,
            schema_uri=schema_uri,
            clearance_scope=clearance_scope.upper(),
            jurisdiction=jurisdiction.upper(),
            payload_sha256=_canonical_sha256(payload),
        )


class BoundaryConstraint(BaseModel):
    """Primitive 2: Explicit invariant constraints any downstream transform must preserve."""

    constraint_id: str
    required_fields: list[str] = Field(default_factory=list)
    numeric_bounds: dict[str, tuple[float | None, float | None]] = Field(default_factory=dict)
    allowed_clearance_scopes: list[str] = Field(default_factory=lambda: ["PUBLIC", "INTERNAL", "RESTRICTED"])
    allowed_jurisdictions: list[str] = Field(default_factory=list)
    require_human_review: bool = False
    forbid_financial_advice_flag: bool = False


class SemanticVerificationProof(BaseModel):
    """Primitive 3: Hash-chained proof emitted after verifying a transformation."""

    declaration_id: str
    constraint_id: str
    source_sha256: str
    transformed_sha256: str
    proof_digest: str
    valid: bool
    violations: list[str] = Field(default_factory=list)
    verified_at_utc: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


def verify_semantic_coordination(
    declaration: ContentDeclaration,
    transformed_payload: dict[str, Any],
    constraint: BoundaryConstraint,
) -> SemanticVerificationProof:
    """Verify that ``transformed_payload`` satisfies ``constraint`` for ``declaration``."""
    violations: list[str] = []

    for key in constraint.required_fields:
        if key not in transformed_payload or transformed_payload[key] is None:
            violations.append(f"missing_required_field:{key}")

    for field_name, (low, high) in constraint.numeric_bounds.items():
        if field_name not in transformed_payload:
            violations.append(f"missing_bounded_field:{field_name}")
            continue
        val = transformed_payload[field_name]
        if not isinstance(val, (int, float)) or isinstance(val, bool):
            violations.append(f"non_numeric_field:{field_name}")
            continue
        if low is not None and float(val) < low:
            violations.append(f"below_lower_bound:{field_name}={val}<{low}")
        if high is not None and float(val) > high:
            violations.append(f"above_upper_bound:{field_name}={val}>{high}")

    if declaration.clearance_scope not in {c.upper() for c in constraint.allowed_clearance_scopes}:
        violations.append(f"clearance_scope_disallowed:{declaration.clearance_scope}")

    if constraint.allowed_jurisdictions and declaration.jurisdiction not in {
        j.upper() for j in constraint.allowed_jurisdictions
    }:
        violations.append(f"jurisdiction_disallowed:{declaration.jurisdiction}")

    if constraint.require_human_review and not bool(transformed_payload.get("human_review_required", False)):
        violations.append("missing_human_review_required_flag")

    if constraint.forbid_financial_advice_flag and bool(transformed_payload.get("is_financial_advice", False)):
        violations.append("financial_advice_forbidden")

    transformed_sha = _canonical_sha256(transformed_payload)
    proof_digest = _canonical_sha256(
        {
            "declaration_id": declaration.declaration_id,
            "constraint_id": constraint.constraint_id,
            "source_sha256": declaration.payload_sha256,
            "transformed_sha256": transformed_sha,
            "violations": violations,
        }
    )

    return SemanticVerificationProof(
        declaration_id=declaration.declaration_id,
        constraint_id=constraint.constraint_id,
        source_sha256=declaration.payload_sha256,
        transformed_sha256=transformed_sha,
        proof_digest=proof_digest,
        valid=len(violations) == 0,
        violations=violations,
    )


__all__ = [
    "BoundaryConstraint",
    "ContentDeclaration",
    "SemanticVerificationProof",
    "verify_semantic_coordination",
]
