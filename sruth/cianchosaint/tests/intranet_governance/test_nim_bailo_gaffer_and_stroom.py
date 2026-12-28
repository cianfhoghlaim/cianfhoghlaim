"""Tests for SQLite WAL 5x5x5 NIM persistence, Bailo v2 air-gap gate, Gaffer firewall & Stroom."""

from __future__ import annotations

import asyncio
import inspect
from pathlib import Path

import pytest

from sruth.cianchosaint.agents.cianchosaint.tools.stroom_query import stroom_query
from sruth.cianchosaint.dlt_sources.cianchosaint.uk.bailo.model_registry import (
    BAILO_TIER_CHAIN_MODELS,
)
from sruth.cianchosaint.meaisinfhoghlaim.intranet_governance import (
    BailoApprovalState,
    BailoApprovalWorkflow,
    DurableIntranetCaseStore,
    GafferBuslAndSubJudiceGate,
)


def test_durable_nim_store_survives_reopen(tmp_path: Path) -> None:
    db_file = tmp_path / "intranet_cases.sqlite3"
    s1 = DurableIntranetCaseStore(db_file)
    rec = s1.record_nim_entry(
        case_ref="PSNI-2026-88",
        agency="psni",
        jurisdiction="NI",
        source_reliability="B",
        info_intelligence="2",
        handling_code="3",
        summary="Cross-border ANPR correlation pending PPS review.",
        assigned_shift="NIGHT-ALPHA",
        clearance_scope="INTERNAL",
        handover_notes="Escalate to CDIT supervisor at 07:00.",
    )
    assert rec["nim_grade"] == "B23"

    # Reopen from a brand-new instance simulating shift handover / restart
    s2 = DurableIntranetCaseStore(db_file)
    rows = s2.list_shift_handover(assigned_shift="NIGHT-ALPHA")
    assert len(rows) == 1
    assert rows[0]["case_ref"] == "PSNI-2026-88"
    assert rows[0]["nim_grade"] == "B23"
    assert rows[0]["handover_notes"] == "Escalate to CDIT supervisor at 07:00."


def test_live_offline_stroom_query_reads_local_sqlite_sink(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_file = tmp_path / "stroom_cases.sqlite3"
    store = DurableIntranetCaseStore(db_file)
    store.ingest_stroom_event(
        source_id="cianchosaint_agent",
        event_type="AUTH_ATTEMPT",
        message="Blocked external cloud egress attempt under air-gap mode",
        severity="WARN",
        jurisdiction="NI",
    )
    monkeypatch.setenv("CIANCHOSAINT_INTRANET_DB_PATH", str(db_file))
    # Unwrap HITL/clearance decorators to verify underlying offline Stroom SQLite sink
    fn = inspect.unwrap(stroom_query)
    res = asyncio.run(
        fn(
            query="air-gap",
            source_id="cianchosaint_agent",
            event_type="AUTH_ATTEMPT",
            analyst_user_id="officer_123",
        )
    )
    assert res["status"] == "ok"
    assert res["results"]["placeholder"] is False
    assert res["results"]["backend"] == "local_sqlite_stroom_sink"
    assert res["results"]["row_count"] == 1


def test_bailo_registry_has_no_minimax_and_blocks_cloud_in_airgap() -> None:
    ids = [m["model_id"] for m in BAILO_TIER_CHAIN_MODELS]
    assert not any("minimax" in mid.lower() for mid in ids)
    assert not any("gemini-2.5" in mid.lower() for mid in ids)
    assert "unsloth_studio/gemma-4-26b-a4b-it-gguf" in ids

    wf = BailoApprovalWorkflow()
    assert wf.check_model_allowed(
        "unsloth_studio/gemma-4-26b-a4b-it-gguf",
        clearance_scope="RESTRICTED",
        airgap_mode=True,
    )["allowed"] is True
    assert wf.check_model_allowed(
        "google_ai_ultra/gemini-4-carbon-aistudio",
        clearance_scope="PUBLIC",
        airgap_mode=True,
    )["allowed"] is False

    with pytest.raises(ValueError, match=r"(?i)intranet_approved"):
        wf.transition(
            "google_ai_ultra/gemini-4-carbon-aistudio",
            BailoApprovalState.INTRANET_APPROVED,
            reviewer="secops",
            justification="Should fail",
        )


def test_gaffer_sub_judice_and_busl_firewall() -> None:
    gate = GafferBuslAndSubJudiceGate()
    blocked = gate.validate_edge(
        source_type="criminal_complainant",
        target_type="political_party",
        jurisdiction="NI",
        clearance_scope="INTERNAL",
        provenance_sources=["doc_001"],
    )
    assert blocked["allowed"] is False
    assert blocked["sub_judice_firewall_triggered"] is True

    foreign = gate.validate_edge(
        source_type="agency",
        target_type="agency",
        jurisdiction="US",
        clearance_scope="PUBLIC",
    )
    assert foreign["allowed"] is False

    public_procurement = gate.validate_edge(
        source_type="donor",
        target_type="political_party",
        jurisdiction="EN",
        clearance_scope="PUBLIC",
        provenance_sources=["electoral_commission_uk_2026"],
    )
    assert public_procurement["allowed"] is True
