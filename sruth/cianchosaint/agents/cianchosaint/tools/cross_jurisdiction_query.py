# CIANCHOSAINT — cross-jurisdiction query tool (PSNI ↔ Garda ↔ Met/UKIC/MoD/IDF).
#
# Upgraded with OpenMined-inspired clearance-locked `CrossAgencyFedRAGCoordinator`
# while maintaining 100% backward compatibility with the legacy routing schema.
#
# Licence: BUSL-1.1 (per LICENSE.md)

"""
Cross-Jurisdiction Query Tool.

Routes queries across multiple British-Isles policing/defence/oversight
jurisdictions (`ireland`, `northern_ireland`, `uk`) via privacy-preserving,
clearance-locked Federated RAG (`CrossAgencyFedRAGCoordinator`).
"""

from __future__ import annotations

from typing import Any

try:
    from google.adk.tools import FunctionTool
except Exception:  # pragma: no cover
    FunctionTool = None  # type: ignore[assignment]

try:
    from ....meaisinfhoghlaim.federated.fedrag import build_default_tri_national_fedrag
except ImportError:  # pragma: no cover - when sruth/cianchosaint is top-level on sys.path
    from sruth.cianchosaint.meaisinfhoghlaim.federated.fedrag import (
        build_default_tri_national_fedrag,
    )


async def cross_jurisdiction_query(
    query: str,
    jurisdictions: list[str],
    cross_border: bool = False,
    *,
    requester_org: str = "ga",
    include_internal_nodes: bool = False,
) -> dict[str, Any]:
    """Route a query across multiple policing/defence jurisdictions using `FedRAG`.

    Preserves the backward-compatible keys (`form_type`, `query`, `jurisdictions`,
    `cross_border`, `routing_plan`, `warnings`) while enriching the response with
    live federated retrieval, provenance Merkle roots, and clearance-locked model
    egress metadata.
    """
    valid = {"ireland", "northern_ireland", "uk"}
    jurisdictions = [j for j in jurisdictions if j in valid] or ["ireland"]

    target_orgs: list[str] = []
    for j in jurisdictions:
        if j == "ireland":
            target_orgs.append("ga")
            if include_internal_nodes:
                target_orgs.append("idf")
        elif j == "northern_ireland":
            target_orgs.append("psni")
            if include_internal_nodes:
                target_orgs.append("mi5_palace_barracks")
        elif j == "uk":
            target_orgs.append("met")
            if include_internal_nodes:
                target_orgs.append("mod")

    fedrag = build_default_tri_national_fedrag()
    fedrag_result = fedrag.query(
        query=query,
        requester_org=requester_org,
        target_orgs=target_orgs,
        per_peer_k=2,
        final_k=5,
    )

    routing: dict[str, Any] = {
        "form_type": "CROSS_JURISDICTION_QUERY",
        "query": query,
        "jurisdictions": jurisdictions,
        "cross_border": cross_border,
        "routing_plan": [
            {
                "jurisdiction": j,
                "agent": _agent_for_jurisdiction(j),
                "consulted": True,
            }
            for j in jurisdictions
        ],
        "effective_clearance_scope": fedrag_result["effective_clearance_scope"],
        "allow_cloud_egress": fedrag_result["allow_cloud_egress"],
        "recommended_model": fedrag_result["recommended_model"],
        "custody_merkle_root": fedrag_result["custody_merkle_root"],
        "consulted_orgs": fedrag_result["consulted_orgs"],
        "fedrag_contexts": fedrag_result["contexts"],
        "warnings": [
            (
                "Cross-border queries may require manual "
                "coordination between forces — flag this for "
                "human review."
            ),
        ]
        if cross_border
        else [],
    }
    return routing


def _agent_for_jurisdiction(jurisdiction: str) -> str:
    """Return the canonical cianchosaint agent name for a jurisdiction."""
    return {
        "ireland": "ga_root_agent",
        "northern_ireland": "psni_root_agent",
        "uk": "met_root_agent",
    }.get(jurisdiction, "ga_root_agent")


cross_jurisdiction_query_tool = (
    FunctionTool(func=cross_jurisdiction_query) if FunctionTool is not None else cross_jurisdiction_query
)


__all__ = [
    "cross_jurisdiction_query",
    "cross_jurisdiction_query_tool",
]
