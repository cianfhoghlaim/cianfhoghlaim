"""Tests for clearance-locked FedRAG, Differential Privacy, and Byzantine-robust FL."""

from __future__ import annotations

import asyncio
import json

import numpy as np
import pytest

from sruth.cianchosaint.agents.cianchosaint.tools.cross_jurisdiction_query import (
    cross_jurisdiction_query,
)
from sruth.cianchosaint.meaisinfhoghlaim.federated import (
    AgencyLocalDataset,
    NumpyFederatedCoordinator,
    PrivacyBudgetAccountant,
    PrivacyBudgetExhaustedError,
    build_default_tri_national_fedrag,
    clip_l2_norm,
)


def _synthetic_shards(*, inject_byzantine: bool = False) -> list[AgencyLocalDataset]:
    rng = np.random.default_rng(7)
    true_w = np.array([1.5, -1.0, 0.8, 0.5], dtype=np.float64)
    specs = [
        ("ga", "ireland", "ie_shard"),
        ("psni", "northern_ireland", "ni_shard"),
        ("met", "uk", "en_shard"),
        ("mi5_palace_barracks", "northern_ireland", "pb_shard"),
        ("mod", "uk", "mod_shard"),
    ]
    shards: list[AgencyLocalDataset] = []
    for idx, (org, jur, asset) in enumerate(specs):
        X = rng.normal(size=(50, 4))
        y = ((X @ true_w) > 0.0).astype(np.float64)
        shards.append(
            AgencyLocalDataset(
                org_id=org,
                jurisdiction=jur,
                asset_id=asset,
                features=X,
                labels=y,
                is_byzantine_poison=(inject_byzantine and idx == len(specs) - 1),
            )
        )
    return shards


def test_fedrag_clearance_elevation_and_local_only_lock() -> None:
    fedrag = build_default_tri_national_fedrag()

    pub_res = fedrag.query(
        query="MiCA crypto seizure POCA",
        requester_org="ga",
        target_orgs=["ga", "psni", "met"],
    )
    assert pub_res["effective_clearance_scope"] == "public"
    assert pub_res["allow_cloud_egress"] is True
    assert len(pub_res["contexts"]) >= 1
    assert len(pub_res["custody_merkle_root"]) == 64

    # Adding an INTERNAL node MUST elevate scope and lock out cloud egress
    internal_res = fedrag.query(
        query="Palace Barracks oversight Stroom audit Bailo",
        requester_org="ga",
        target_orgs=["ga", "mi5_palace_barracks", "mod"],
    )
    assert internal_res["effective_clearance_scope"] == "internal"
    assert internal_res["allow_cloud_egress"] is False
    assert "gemma-4" in internal_res["recommended_model"].lower()


def test_cross_jurisdiction_query_tool_backward_compat_and_fedrag() -> None:
    res = asyncio.run(
        cross_jurisdiction_query(
            "crypto seizure cooperation",
            ["ireland", "northern_ireland", "uk"],
            cross_border=True,
            include_internal_nodes=True,
        )
    )
    assert res["form_type"] == "CROSS_JURISDICTION_QUERY"
    assert all(entry["consulted"] is True for entry in res["routing_plan"])
    assert res["effective_clearance_scope"] == "internal"
    assert res["allow_cloud_egress"] is False
    assert len(res["warnings"]) == 1
    assert len(res["fedrag_contexts"]) >= 1


def test_clip_l2_and_privacy_budget_exhaustion() -> None:
    vec = np.array([3.0, 4.0])
    clipped = clip_l2_norm(vec, 2.5)
    assert np.isclose(np.linalg.norm(clipped), 2.5)

    acct = PrivacyBudgetAccountant(max_epsilon=5.0)
    acct.charge(datasite_id="ga", asset_id="ie_shard", epsilon=3.0)
    assert np.isclose(acct.remaining("ga", "ie_shard"), 2.0)
    with pytest.raises(PrivacyBudgetExhaustedError):
        acct.charge(datasite_id="ga", asset_id="ie_shard", epsilon=2.5)


def test_multi_krum_and_trimmed_mean_resist_byzantine_poisoning() -> None:
    shards_poisoned = _synthetic_shards(inject_byzantine=True)

    fedavg = NumpyFederatedCoordinator(
        model_id="test-fedavg",
        feature_dim=4,
        strategy="fedavg",
        noise_multiplier=0.0,
        max_epsilon=50.0,
        seed=1,
    ).run_rounds(shards_poisoned, num_rounds=2)

    krum = NumpyFederatedCoordinator(
        model_id="test-krum",
        feature_dim=4,
        strategy="multi_krum",
        noise_multiplier=0.0,
        max_epsilon=50.0,
        num_byzantine=1,
        seed=1,
    ).run_rounds(shards_poisoned, num_rounds=2)

    trimmed = NumpyFederatedCoordinator(
        model_id="test-trimmed",
        feature_dim=4,
        strategy="trimmed_mean",
        noise_multiplier=0.0,
        max_epsilon=50.0,
        seed=1,
    ).run_rounds(shards_poisoned, num_rounds=2)

    assert float(np.linalg.norm(fedavg.weights)) > 50.0
    assert float(np.linalg.norm(krum.weights)) < 5.0
    assert float(np.linalg.norm(trimmed.weights)) < 5.0
    assert all("mod" not in r.selected_orgs for r in krum.rounds)

    # Bailo v2 Model Card & Stroom JSONL integrity
    assert krum.bailo_model_card["schemaId"] == "hmgcc-bailo-model-card-v2"
    assert len(krum.bailo_model_card["sourceDatasets"]) == 5
    events = [json.loads(line) for line in krum.stroom_audit_jsonl.splitlines()]
    assert len(events) == 2
    assert events[0]["EventDetail"]["Strategy"] == "multi_krum"
