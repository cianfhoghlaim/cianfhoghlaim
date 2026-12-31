# CIANCHOSAINT — Google ADK Tools for OpenMined-Inspired Federated Datasites & Training.
#
# Wires Mock-vs-Private Twin inspection, AST-verified Remote Data Science (RDS)
# approval workflows, and Byzantine-robust DP federated training into all 6
# Cianchosaint persona root agents (`ga`, `psni`, `met`, `intel`, `mod`, `idf`).
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Federated Datasite, TwinAsset, RDS, and DP-FL tools for `sruth/cianchosaint`."""

from __future__ import annotations

from typing import Any

import numpy as np

try:
    from ....meaisinfhoghlaim.datasite.node import SovereignDatasiteNode
    from ....meaisinfhoghlaim.datasite.twin import TwinAsset
    from ....meaisinfhoghlaim.federated.fl_coordinator import (
        AgencyLocalDataset,
        AggregationStrategy,
        NumpyFederatedCoordinator,
    )
except ImportError:  # pragma: no cover - when sruth/cianchosaint is top-level on sys.path
    from sruth.cianchosaint.meaisinfhoghlaim.datasite.node import SovereignDatasiteNode
    from sruth.cianchosaint.meaisinfhoghlaim.datasite.twin import TwinAsset
    from sruth.cianchosaint.meaisinfhoghlaim.federated.fl_coordinator import (
        AgencyLocalDataset,
        AggregationStrategy,
        NumpyFederatedCoordinator,
    )
from ..security import (
    ClearanceScope,
    require_clearance_scope,
    require_hitl_confirmation,
    wrap_adk_hitl_tool,
)
from .collaboration_workspace import get_default_workspace_manager


def inspect_datasite_mock_twin(
    workspace_id: str,
    owner_org: str,
    asset_id: str,
    max_rows: int = 10,
) -> dict[str, Any]:
    """Inspect schema metadata and synthetic Mock Twin preview rows (never Private Twin)."""
    mgr = get_default_workspace_manager()
    ws = mgr.get_workspace(workspace_id)
    node = ws.datasites.get(owner_org.strip().lower())
    if node is None:
        raise KeyError(f"Datasite {owner_org!r} not registered in workspace {workspace_id!r}")
    twin: TwinAsset = node.get_twin(asset_id)
    return {
        "metadata": twin.metadata(),
        "mock_preview": twin.get_mock_preview(max_rows=max_rows),
        "private_records_exposed": False,
    }


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Propose Cross-Agency Remote Data Science Job",
    reason=(
        "Submits an AST-verified declarative query proposal against another agency's "
        "TwinAsset under a stated statutory basis. Requires internal clearance and HITL confirmation."
    ),
)
def propose_cross_agency_rds_job(
    workspace_id: str,
    owner_org: str,
    asset_id: str,
    requester_org: str,
    statutory_basis: str,
    operation: str,
    target_field: str | None = None,
    actor: str = "analyst",
) -> dict[str, Any]:
    """Submit a declarative RDS proposal (validated on Mock Twin, queued for owner approval)."""
    mgr = get_default_workspace_manager()
    proposal = mgr.submit_rds_proposal(
        workspace_id,
        owner_org=owner_org,
        asset_id=asset_id,
        requester_org=requester_org,
        statutory_basis=statutory_basis,
        operation=operation,
        target_field=target_field,
        actor=actor,
    )
    return {
        "proposal_id": proposal.proposal_id,
        "status": proposal.status,
        "owner_org": proposal.owner_org,
        "requester_org": proposal.requester_org,
        "asset_id": proposal.asset_id,
        "operation": proposal.operation,
        "proposal_sha256": proposal.proposal_sha256,
        "mock_preview_result": proposal.mock_preview_result,
    }


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Approve Cross-Agency Remote Data Science Job",
    reason=(
        "Grants a single-use execution token allowing an approved declarative aggregate job "
        "to execute on a sovereign Private Twin. Requires owner-side HITL approval."
    ),
)
def approve_cross_agency_rds_job(
    workspace_id: str,
    owner_org: str,
    proposal_id: str,
    reviewer_actor: str,
    reason: str = "Approved under March 2026 Cork UK-Ireland Summit framework",
) -> dict[str, Any]:
    """Approve a pending RDS proposal and return confirmation metadata + single-use token."""
    mgr = get_default_workspace_manager()
    token = mgr.approve_rds_proposal(
        workspace_id,
        owner_org=owner_org,
        proposal_id=proposal_id,
        reviewer_actor=reviewer_actor,
        reason=reason,
    )
    return {
        "proposal_id": proposal_id,
        "owner_org": owner_org.strip().lower(),
        "status": "APPROVED",
        "single_use_execution_token": token,
    }


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Run Tri-National Federated Training Exercise",
    reason=(
        "Executes an offline, DP-bounded, Byzantine-robust federated training exercise across "
        "synthetic IE/NI/EN institutional shards and emits a GCHQ Bailo v2 Model Card + Stroom audit log."
    ),
)
def run_federated_cross_agency_training(
    model_id: str = "tri-national-crypto-risk-v1",
    strategy: AggregationStrategy = "multi_krum",
    num_rounds: int = 3,
    noise_multiplier: float = 0.6,
    max_epsilon: float = 15.0,
) -> dict[str, Any]:
    """Run a deterministic offline DP + Byzantine-robust FL round across IE/NI/EN agency shards."""
    rng = np.random.default_rng(2026)
    true_w = np.array([1.2, -0.8, 0.9, 0.4], dtype=np.float64)
    agency_specs = [
        ("ga", "ireland", "ie_vasp_risk_shard"),
        ("psni", "northern_ireland", "ni_octf_risk_shard"),
        ("met", "uk", "en_nca_risk_shard"),
        ("mi5_palace_barracks", "northern_ireland", "ni_pb_indicator_shard"),
        ("mod", "uk", "uk_mod_resilience_shard"),
    ]
    shards: list[AgencyLocalDataset] = []
    for org_id, jur, asset_id in agency_specs:
        X = rng.normal(size=(40, len(true_w)))
        logits = X @ true_w
        y = (logits > 0.0).astype(np.float64)
        shards.append(
            AgencyLocalDataset(
                org_id=org_id,
                jurisdiction=jur,
                asset_id=asset_id,
                features=X,
                labels=y,
            )
        )
    coord = NumpyFederatedCoordinator(
        model_id=model_id,
        feature_dim=len(true_w),
        strategy=strategy,
        clip_norm=2.0,
        noise_multiplier=noise_multiplier,
        max_epsilon=max_epsilon,
        num_byzantine=1,
        seed=2026,
    )
    res = coord.run_rounds(shards, num_rounds=num_rounds)
    return {
        "model_id": res.model_id,
        "strategy": res.strategy,
        "rounds_completed": len(res.rounds),
        "final_mean_loss": res.rounds[-1].mean_loss if res.rounds else None,
        "privacy_summary": res.privacy_summary,
        "bailo_model_card": res.bailo_model_card,
        "stroom_audit_event_count": len(res.stroom_audit_jsonl.splitlines()),
    }


def _wrap_tool(fn: Any, *, clearance_scope: ClearanceScope) -> Any:
    try:
        return wrap_adk_hitl_tool(fn, clearance_scope=clearance_scope)
    except Exception:  # pragma: no cover
        return fn


def _wrap_public_tool(fn: Any) -> Any:
    try:
        from google.adk.tools import FunctionTool

        return FunctionTool(func=fn)
    except Exception:  # pragma: no cover
        return fn


inspect_datasite_mock_twin_tool = _wrap_public_tool(inspect_datasite_mock_twin)
propose_cross_agency_rds_job_tool = _wrap_tool(
    propose_cross_agency_rds_job, clearance_scope=ClearanceScope.INTERNAL
)
approve_cross_agency_rds_job_tool = _wrap_tool(
    approve_cross_agency_rds_job, clearance_scope=ClearanceScope.INTERNAL
)
run_federated_cross_agency_training_tool = _wrap_tool(
    run_federated_cross_agency_training, clearance_scope=ClearanceScope.INTERNAL
)

__all__ = [
    "SovereignDatasiteNode",
    "approve_cross_agency_rds_job",
    "approve_cross_agency_rds_job_tool",
    "inspect_datasite_mock_twin",
    "inspect_datasite_mock_twin_tool",
    "propose_cross_agency_rds_job",
    "propose_cross_agency_rds_job_tool",
    "run_federated_cross_agency_training",
    "run_federated_cross_agency_training_tool",
]
