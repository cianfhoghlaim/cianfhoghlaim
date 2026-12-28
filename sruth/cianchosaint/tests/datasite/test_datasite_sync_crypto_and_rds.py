"""Tests for OpenMined-inspired sovereign Datasite, E2EE, TwinAsset, and RDS governance."""

from __future__ import annotations

import pytest

from sruth.cianchosaint.meaisinfhoghlaim.datasite import (
    DatasiteCryptoError,
    DatasiteEventRouter,
    DatasiteIgnoreFilter,
    DatasitePolicy,
    DatasitePolicyError,
    RDSApprovalQueue,
    RDSGovernanceError,
    RDSSafetyError,
    SovereignDatasiteNode,
    TwinAsset,
    TwinAssetError,
    build_default_agency_policy,
    compute_3way_sync_decision,
    inspect_query_plan_safety,
    open_datasite_envelope,
    seal_datasite_envelope,
)


def _sample_twin(owner_org: str = "ga") -> TwinAsset:
    mock_rows = [
        {"jurisdiction": "ie", "category": "vasp", "risk_score": 0.25},
        {"jurisdiction": "ie", "category": "vasp", "risk_score": 0.40},
        {"jurisdiction": "ie", "category": "vasp", "risk_score": 0.55},
        {"jurisdiction": "ie", "category": "vasp", "risk_score": 0.30},
        {"jurisdiction": "ie", "category": "vasp", "risk_score": 0.50},
    ]
    private_rows = [
        {"jurisdiction": "ie", "category": "vasp", "risk_score": 0.70},
        {"jurisdiction": "ie", "category": "vasp", "risk_score": 0.80},
        {"jurisdiction": "ie", "category": "vasp", "risk_score": 0.90},
        {"jurisdiction": "ie", "category": "vasp", "risk_score": 0.60},
        {"jurisdiction": "ie", "category": "vasp", "risk_score": 0.75},
        {"jurisdiction": "ie", "category": "rare_one", "risk_score": 0.99},
    ]
    return TwinAsset(
        asset_id="ie-vasp-risk-2026",
        owner_org=owner_org,
        jurisdiction="ie",
        clearance_scope="internal",
        schema_columns=("jurisdiction", "category", "risk_score"),
        mock_records=mock_rows,
        private_records=private_rows,
    )


def test_ignore_filter_blocks_private_vaults_and_traversal() -> None:
    flt = DatasiteIgnoreFilter()
    with pytest.raises(DatasitePolicyError):
        flt.assert_publishable("stedding/chosaint_vault/secret.parquet")
    with pytest.raises(DatasitePolicyError):
        flt.assert_publishable("models/gemma-4.gguf")
    with pytest.raises(DatasitePolicyError):
        flt.assert_publishable("/inbox/../../etc/passwd")
    assert flt.assert_publishable("/inbox/requests/job_1.cbor") == "/inbox/requests/job_1.cbor"


def test_3way_sync_decisions_and_conflict_quarantine() -> None:
    node = SovereignDatasiteNode(org_id="ga", jurisdiction="ie")
    node.set_policy(
        build_default_agency_policy("ga", jurisdiction="ie", trusted_peers=("psni",))
    )
    # Initial pull
    r1 = node.sync_with_remote(path="/inbox/requests/a.cbor", remote_content=b"v1", peer_org="psni")
    assert r1.decision == "FAST_FORWARD_PULL"
    # Identical state is NO_OP
    r2 = node.sync_with_remote(path="/inbox/requests/a.cbor", remote_content=b"v1", peer_org="psni")
    assert r2.decision == "NO_OP"
    # Divergent local + remote MUST quarantine instead of overwriting
    node.write_bytes(actor_org="ga", path="/inbox/requests/a.cbor", content=b"local-v2")
    r3 = node.sync_with_remote(path="/inbox/requests/a.cbor", remote_content=b"remote-v2", peer_org="psni")
    assert r3.decision == "CONFLICT_QUARANTINED"
    assert "/inbox/requests/a.cbor" in node.list_quarantined_paths()
    assert node.read_bytes(actor_org="ga", path="/inbox/requests/a.cbor") == b"local-v2"

    push = compute_3way_sync_decision(
        path="/outbox/responses/x.cbor",
        last_synced_sha256="aaa",
        local_sha256="bbb",
        remote_sha256="aaa",
    )
    assert push.decision == "PUSH_LOCAL"


def test_datasite_policy_enforces_acl_and_extensions() -> None:
    policy = DatasitePolicy.from_mapping(
        {
            "owner_org": "psni",
            "jurisdiction": "ni",
            "permissions": [
                {
                    "user": "ga",
                    "access": ["write", "rpc"],
                    "paths": ["/inbox/requests"],
                    "file_types": [".cbor"],
                }
            ],
            "allowed_http_hosts": ["www.psni.police.uk"],
        }
    )
    assert policy.check_access(peer_org="ga", action="write", path="/inbox/requests/q.cbor", payload_bytes=64)
    assert policy.check_egress_host("www.psni.police.uk") is True
    with pytest.raises(DatasitePolicyError):
        policy.check_access(peer_org="met", action="write", path="/inbox/requests/q.cbor")
    with pytest.raises(DatasitePolicyError):
        policy.check_access(peer_org="ga", action="write", path="/inbox/requests/q.exe")
    with pytest.raises(DatasitePolicyError):
        policy.check_egress_host("untrusted.example.com")


def test_x25519_ed25519_aesgcm_envelope_and_replay_protection() -> None:
    ga = SovereignDatasiteNode(org_id="ga", jurisdiction="ie")
    psni = SovereignDatasiteNode(org_id="psni", jurisdiction="ni")
    met = SovereignDatasiteNode(org_id="met", jurisdiction="en")
    psni.set_policy(build_default_agency_policy("psni", jurisdiction="ni", trusted_peers=("ga",)))

    router = DatasiteEventRouter(psni)

    @router.on_request("status.ping")
    def _ping(sender_org: str, body: dict) -> dict:
        return {"ok": True, "from": sender_org, "echo": body["case_ref"]}

    env = seal_datasite_envelope(
        sender=ga.keypair,
        recipient_bundle=psni.public_bundle(),
        endpoint="status.ping",
        payload={"case_ref": "CORK-2026-001"},
        nonce=1,
        now_ts=1_766_000_000,
    )
    resp_env = router.dispatch_envelope(
        envelope=env,
        sender_bundle=ga.public_bundle(),
        now_ts=1_766_000_010,
    )
    resp_body = open_datasite_envelope(
        resp_env,
        recipient=ga.keypair,
        sender_bundle=psni.public_bundle(),
        now_ts=1_766_000_020,
    )
    assert resp_body == {"ok": True, "from": "ga", "echo": "CORK-2026-001"}

    # Replay MUST fail
    with pytest.raises(DatasiteCryptoError, match="replay"):
        router.dispatch_envelope(
            envelope=env,
            sender_bundle=ga.public_bundle(),
            now_ts=1_766_000_025,
        )

    # Wrong recipient MUST fail
    with pytest.raises(DatasiteCryptoError, match="recipient"):
        open_datasite_envelope(
            env,
            recipient=met.keypair,
            sender_bundle=ga.public_bundle(),
            now_ts=1_766_000_025,
        )


def test_twin_asset_isolation_and_rds_single_use_token() -> None:
    twin = _sample_twin("ga")
    with pytest.raises(TwinAssetError):
        twin.execute_on_private(lambda rows: len(rows))

    # Schema mismatch rejected
    with pytest.raises(TwinAssetError):
        TwinAsset(
            asset_id="bad",
            owner_org="ga",
            jurisdiction="ie",
            clearance_scope="internal",
            schema_columns=("a", "b"),
            mock_records=[{"a": 1, "b": 2}],
            private_records=[{"a": 1}],
        )

    # Unsafe AST / small cohort rejected
    with pytest.raises(RDSSafetyError):
        inspect_query_plan_safety(operation="mean", target_field="risk_score", min_cohort_size=2)
    with pytest.raises(RDSSafetyError):
        inspect_query_plan_safety(
            operation="count",
            expression_code="import os\nos.listdir('/')",
        )
    with pytest.raises(RDSSafetyError):
        inspect_query_plan_safety(
            operation="count",
            expression_code="x = ().__class__.__subclasses__()",
        )

    queue = RDSApprovalQueue()
    proposal = queue.submit_proposal(
        twin=twin,
        requester_org="psni",
        statutory_basis="March 2026 Cork UK-Ireland Summit MoU",
        operation="histogram",
        target_field="category",
    )
    assert proposal.status == "PENDING_APPROVAL"
    # Unauthorized org cannot approve
    with pytest.raises(RDSGovernanceError):
        queue.approve_proposal(proposal.proposal_id, owner_org="psni", reviewer_actor="bad")

    token = queue.approve_proposal(proposal.proposal_id, owner_org="ga", reviewer_actor="ga.lead")
    result, receipt = queue.execute_approved(
        proposal.proposal_id, twin=twin, execution_token=token
    )
    assert result["buckets"] == {"vasp": 5}
    assert result["suppressed_bucket_count"] == 1  # rare_one suppressed (< 5)
    assert receipt.owner_org == "ga"

    # Re-use of single-use token MUST fail
    with pytest.raises(RDSGovernanceError, match="already consumed"):
        queue.execute_approved(proposal.proposal_id, twin=twin, execution_token=token)
