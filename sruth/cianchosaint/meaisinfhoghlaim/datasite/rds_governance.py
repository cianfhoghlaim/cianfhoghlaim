# CIANCHOSAINT — AST-Verified Remote Data Science (`PySyft` `@syft_function` / `UserCode` rewrite).
#
# Partner agencies submit declarative analytical jobs or Python expressions that:
#   1. Pass strict static safety inspection (no imports, dunders, filesystem/net I/O, or raw dumps)
#   2. Enforce a minimum k-anonymity cohort floor (`MIN_AGGREGATION_COHORT = 5`)
#   3. Run on the TwinAsset Mock Twin for preview
#   4. Wait in an approval queue for explicit data-owner review + HITL confirmation
#   5. Execute on the Private Twin via a single-use SHA-256 execution token
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Static-verified Remote Data Science approval queue for sovereign Datasites."""

from __future__ import annotations

import ast
import hashlib
import secrets
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal

from ..crypto_custody.canonical_cbor import compute_custody_sha256
from .twin import TwinAsset, TwinExecutionReceipt

ProposalStatus = Literal["PENDING_APPROVAL", "APPROVED", "REJECTED", "EXECUTED"]

ALLOWED_DECLARATIVE_OPS: frozenset[str] = frozenset(
    {"count", "mean", "sum", "histogram", "cosine_topk", "linear_gradient_step"}
)
MIN_AGGREGATION_COHORT: int = 5
FORBIDDEN_AST_CALLS: frozenset[str] = frozenset(
    {"eval", "exec", "open", "compile", "__import__", "getattr", "setattr", "delattr", "globals", "locals"}
)


class RDSSafetyError(ValueError):
    """Raised when a remote query plan or code snippet violates static safety policy."""


class RDSGovernanceError(PermissionError):
    """Raised when approval state, token reuse, or ownership checks fail."""


def inspect_query_plan_safety(
    *,
    operation: str,
    target_field: str | None = None,
    min_cohort_size: int = MIN_AGGREGATION_COHORT,
    expression_code: str | None = None,
) -> dict[str, Any]:
    """Deterministically inspect a declarative RDS operation (and optional AST expression)."""
    op = str(operation or "").strip().lower()
    if op not in ALLOWED_DECLARATIVE_OPS:
        raise RDSSafetyError(
            f"Unsupported/unsafe RDS operation {op!r}; allowed={sorted(ALLOWED_DECLARATIVE_OPS)}"
        )
    if min_cohort_size < MIN_AGGREGATION_COHORT:
        raise RDSSafetyError(
            f"min_cohort_size={min_cohort_size} violates k-anonymity floor ({MIN_AGGREGATION_COHORT})."
        )
    if op in ("mean", "sum", "histogram") and not (target_field and target_field.strip()):
        raise RDSSafetyError(f"Operation {op!r} requires an explicit target_field")

    if expression_code:
        try:
            tree = ast.parse(expression_code, mode="exec")
        except SyntaxError as exc:
            raise RDSSafetyError(f"Invalid Python syntax in expression_code: {exc}") from exc
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                raise RDSSafetyError("Imports are strictly forbidden in Remote Data Science jobs.")
            if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
                raise RDSSafetyError(f"Dunder attribute access {node.attr!r} is forbidden.")
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_AST_CALLS:
                    raise RDSSafetyError(f"Call to {node.func.id!r} is forbidden in RDS jobs.")
                if isinstance(node.func, ast.Attribute) and node.func.attr in FORBIDDEN_AST_CALLS:
                    raise RDSSafetyError(f"Call to '.{node.func.attr}' is forbidden in RDS jobs.")

    return {
        "operation": op,
        "target_field": target_field.strip() if target_field else None,
        "min_cohort_size": int(min_cohort_size),
        "ast_checked": bool(expression_code),
    }


def _execute_declarative_op(
    rows: list[dict[str, Any]],
    *,
    operation: str,
    target_field: str | None,
    min_cohort_size: int,
) -> dict[str, Any]:
    """Run a pure aggregate operation on `rows`, enforcing the k-anonymity cohort floor."""
    n = len(rows)
    if n < min_cohort_size:
        raise RDSSafetyError(
            f"Aggregate suppressed: cohort size {n} < min_cohort_size={min_cohort_size}"
        )
    if operation == "count":
        return {"operation": "count", "count": n}
    if operation == "sum":
        assert target_field is not None
        total = sum(float(r[target_field]) for r in rows if r.get(target_field) is not None)
        return {"operation": "sum", "target_field": target_field, "count": n, "value": round(total, 6)}
    if operation == "mean":
        assert target_field is not None
        vals = [float(r[target_field]) for r in rows if r.get(target_field) is not None]
        if len(vals) < min_cohort_size:
            raise RDSSafetyError(
                f"Aggregate suppressed: non-null cohort {len(vals)} < min_cohort_size={min_cohort_size}"
            )
        return {
            "operation": "mean",
            "target_field": target_field,
            "count": len(vals),
            "value": round(sum(vals) / len(vals), 6),
        }
    if operation == "histogram":
        assert target_field is not None
        counts: dict[str, int] = {}
        for r in rows:
            bucket = str(r.get(target_field, "unknown"))
            counts[bucket] = counts.get(bucket, 0) + 1
        # Suppress buckets smaller than min_cohort_size to prevent singling out.
        safe_buckets = {k: v for k, v in counts.items() if v >= min_cohort_size}
        suppressed_buckets = sum(1 for v in counts.values() if v < min_cohort_size)
        return {
            "operation": "histogram",
            "target_field": target_field,
            "buckets": safe_buckets,
            "suppressed_bucket_count": suppressed_buckets,
        }
    raise RDSSafetyError(
        f"Declarative execution for {operation!r} must use dedicated FedRAG/FL coordinator."
    )


@dataclass
class RemoteExecutionProposal:
    """Governance proposal queued for data-owner review before Private Twin execution."""

    proposal_id: str
    asset_id: str
    owner_org: str
    requester_org: str
    statutory_basis: str
    operation: str
    target_field: str | None
    min_cohort_size: int
    proposal_sha256: str
    created_at: str
    status: ProposalStatus = "PENDING_APPROVAL"
    reviewer_actor: str | None = None
    review_reason: str = ""
    _execution_token_hash: str | None = field(default=None, repr=False)
    token_consumed: bool = False
    mock_preview_result: dict[str, Any] = field(default_factory=dict)


class RDSApprovalQueue:
    """Thread-safe queue governing Remote Data Science execution on sovereign TwinAssets."""

    def __init__(self) -> None:
        self._proposals: dict[str, RemoteExecutionProposal] = {}
        self._raw_tokens: dict[str, str] = {}  # proposal_id -> single-use token (owner side only)
        self._receipts: list[TwinExecutionReceipt] = []
        self._lock = threading.Lock()

    def submit_proposal(
        self,
        *,
        twin: TwinAsset,
        requester_org: str,
        statutory_basis: str,
        operation: str,
        target_field: str | None = None,
        min_cohort_size: int = MIN_AGGREGATION_COHORT,
        expression_code: str | None = None,
    ) -> RemoteExecutionProposal:
        """Validate safety, test on Mock Twin (when cohort allows), and queue for owner review."""
        if not requester_org.strip():
            raise RDSGovernanceError("requester_org must not be empty")
        if not statutory_basis.strip():
            raise RDSGovernanceError("statutory_basis must not be empty")

        checked = inspect_query_plan_safety(
            operation=operation,
            target_field=target_field,
            min_cohort_size=min_cohort_size,
            expression_code=expression_code,
        )
        # Validate on mock twin without aborting if synthetic preview is intentionally tiny.
        mock_result: dict[str, Any] = {}
        try:
            mock_result = twin.run_on_mock(
                lambda rows: _execute_declarative_op(
                    rows,
                    operation=checked["operation"],
                    target_field=checked["target_field"],
                    min_cohort_size=checked["min_cohort_size"],
                )
            )
        except RDSSafetyError as exc:
            mock_result = {"preview_note": str(exc)}

        proposal_id = f"rds-{secrets.token_hex(6)}"
        created_at = datetime.now(UTC).isoformat()
        digest = compute_custody_sha256(
            {
                "asset_id": twin.asset_id,
                "created_at": created_at,
                "min_cohort_size": checked["min_cohort_size"],
                "operation": checked["operation"],
                "owner_org": twin.owner_org,
                "proposal_id": proposal_id,
                "requester_org": requester_org.strip().lower(),
                "statutory_basis": statutory_basis.strip(),
                "target_field": checked["target_field"] or "",
            }
        )
        proposal = RemoteExecutionProposal(
            proposal_id=proposal_id,
            asset_id=twin.asset_id,
            owner_org=twin.owner_org,
            requester_org=requester_org.strip().lower(),
            statutory_basis=statutory_basis.strip(),
            operation=checked["operation"],
            target_field=checked["target_field"],
            min_cohort_size=checked["min_cohort_size"],
            proposal_sha256=digest,
            created_at=created_at,
            mock_preview_result=mock_result,
        )
        with self._lock:
            self._proposals[proposal_id] = proposal
        return proposal

    def approve_proposal(
        self,
        proposal_id: str,
        *,
        owner_org: str,
        reviewer_actor: str,
        reason: str = "Approved under statutory basis",
    ) -> str:
        """Approve a pending proposal and return its single-use execution token."""
        with self._lock:
            proposal = self._proposals.get(proposal_id)
            if proposal is None:
                raise KeyError(f"Unknown proposal_id={proposal_id!r}")
            if proposal.owner_org != owner_org.strip().lower():
                raise RDSGovernanceError(
                    f"Org {owner_org!r} cannot approve proposal owned by {proposal.owner_org!r}"
                )
            if proposal.status != "PENDING_APPROVAL":
                raise RDSGovernanceError(
                    f"Proposal {proposal_id!r} cannot be approved from status {proposal.status!r}"
                )
            raw_token = secrets.token_urlsafe(24)
            proposal.status = "APPROVED"
            proposal.reviewer_actor = reviewer_actor
            proposal.review_reason = reason
            proposal._execution_token_hash = hashlib.sha256(raw_token.encode("ascii")).hexdigest()
            self._raw_tokens[proposal_id] = raw_token
            return raw_token

    def reject_proposal(
        self,
        proposal_id: str,
        *,
        owner_org: str,
        reviewer_actor: str,
        reason: str,
    ) -> RemoteExecutionProposal:
        with self._lock:
            proposal = self._proposals.get(proposal_id)
            if proposal is None:
                raise KeyError(f"Unknown proposal_id={proposal_id!r}")
            if proposal.owner_org != owner_org.strip().lower():
                raise RDSGovernanceError(
                    f"Org {owner_org!r} cannot reject proposal owned by {proposal.owner_org!r}"
                )
            proposal.status = "REJECTED"
            proposal.reviewer_actor = reviewer_actor
            proposal.review_reason = reason
            return proposal

    def execute_approved(
        self,
        proposal_id: str,
        *,
        twin: TwinAsset,
        execution_token: str,
    ) -> tuple[dict[str, Any], TwinExecutionReceipt]:
        """Consume the single-use token and run the approved operation on `twin._private_records`."""
        with self._lock:
            proposal = self._proposals.get(proposal_id)
            if proposal is None:
                raise KeyError(f"Unknown proposal_id={proposal_id!r}")
            if proposal.asset_id != twin.asset_id:
                raise RDSGovernanceError("Proposal asset_id does not match provided TwinAsset")
            if proposal.token_consumed:
                raise RDSGovernanceError("Single-use RDS execution token already consumed")
            if proposal.status != "APPROVED" or not proposal._execution_token_hash:
                raise RDSGovernanceError(f"Proposal {proposal_id!r} is not APPROVED")
            candidate_hash = hashlib.sha256(execution_token.encode("ascii")).hexdigest()
            if not secrets.compare_digest(candidate_hash, proposal._execution_token_hash):
                raise RDSGovernanceError("Invalid RDS execution token")
            # Consume BEFORE running so exceptions cannot permit token replay.
            proposal.token_consumed = True
            proposal.status = "EXECUTED"
            self._raw_tokens.pop(proposal_id, None)

        result = twin.execute_on_private(
            lambda rows: _execute_declarative_op(
                rows,
                operation=proposal.operation,
                target_field=proposal.target_field,
                min_cohort_size=proposal.min_cohort_size,
            ),
            _approved_token_verified=True,
        )
        receipt = TwinExecutionReceipt(
            proposal_id=proposal.proposal_id,
            asset_id=twin.asset_id,
            owner_org=twin.owner_org,
            requester_org=proposal.requester_org,
            operation=proposal.operation,
            private_sha256=twin.private_sha256,
            result_sha256=compute_custody_sha256(result),
            executed_at=datetime.now(UTC).isoformat(),
            details={"statutory_basis": proposal.statutory_basis, "reviewer": proposal.reviewer_actor},
        )
        with self._lock:
            self._receipts.append(receipt)
        return result, receipt

    def get_proposal(self, proposal_id: str) -> RemoteExecutionProposal:
        with self._lock:
            if proposal_id not in self._proposals:
                raise KeyError(f"Unknown proposal_id={proposal_id!r}")
            return self._proposals[proposal_id]

    def list_receipts(self) -> list[TwinExecutionReceipt]:
        with self._lock:
            return list(self._receipts)
