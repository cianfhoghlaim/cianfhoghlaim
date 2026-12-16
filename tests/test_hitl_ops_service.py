"""Unit & integration tests for observability/hitl_ops_service.py."""

from __future__ import annotations

from pathlib import Path

import pytest

from observability.hitl_ops_service import (
    HitlReviewStore,
    compute_anam_delta_e,
    get_architecture_topology_and_explanations,
    get_bonneagar_and_lakehouse_status,
    get_hitl_queue,
    get_lakehouse_and_observability_snapshot,
    plan_or_execute_ops_action,
    preview_caighdean_normalization,
    revalidate_ipad_response,
    seed_hitl_demo_workspace,
)


def test_hitl_store_approvals_and_qlora_export(tmp_path: Path) -> None:
    db = tmp_path / "hitl.duckdb"
    store = HitlReviewStore(db_path=db)

    assert store.approve_zotero(
        {
            "annotation_id": "ann_001",
            "paper_name": "gaBERT_2022.pdf",
            "storage_key": "2IL6MQ4N",
            "page_number": 4,
            "semantic_tag": "methodology",
            "highlighted_text": "gaBERT outperforms mBERT on Irish dependency parsing.",
            "author_comment": "Key baseline for ciancheiltis.",
        }
    )["ok"]

    ipad_res = store.approve_ipad_exam(
        {
            "script_id": "scr_001",
            "subject_slug": "chemistry",
            "language_code": "ga",
            "question_id": "Ceist 1(a)",
            "edited_transcript": "Na2CO3 + 2HCl -> 2NaCl + H2O + CO2 (toirtmheas déanta)",
            "latex_steps": ["2*x + 4 = 2*(x + 2)"],
            "chemical_equations": ["Na2CO3 + 2HCl -> 2NaCl + H2O + CO2"],
            "code_blocks": ["def f(n):\n    return n * 2"],
            "awarded_marks": 10.0,
            "max_marks": 10.0,
        }
    )
    assert ipad_res["ok"] and ipad_res["validation"]["all_passed"] is True
    assert ipad_res["validation"]["fada_count"] >= 1

    her_res = store.approve_heritage_htr(
        {
            "item_id": "duchas_01",
            "source_kind": "duchas",
            "collection": "cbes",
            "dialect": "Connacht",
            "diplomatic_text": "Bhí sgeul fada ⁊ bhí an oidhche dorcha",
        }
    )
    assert her_res["ok"]
    assert "scéal" in her_res["caighdean_text"].lower()
    assert "agus" in her_res["caighdean_text"].lower()

    med_res = store.approve_media_descriptor(
        {
            "descriptor_id": "hades2_01",
            "media_class": "game",
            "work_slug": "hades2",
            "palette_hex": ["#2DD4BF", "#F59E0B"],
            "shippable": False,
        }
    )
    assert med_res["ok"] and med_res["delta_e_anam"] == 0.0

    with pytest.raises(ValueError, match="shippable=False"):
        store.approve_media_descriptor({"descriptor_id": "bad", "shippable": True})

    counts = store.summary_counts()
    assert counts["zotero"] == 1
    assert counts["ipad_exams"] == 1
    assert counts["heritage_htr"] == 1
    assert counts["media_intel"] == 1
    assert counts["syllabus_provenance"] == 0

    qlora = store.export_approved_heritage_qlora_jsonl(tmp_path / "qlora.jsonl")
    assert qlora["exported_count"] == 1
    assert Path(qlora["output_path"]).exists()


def test_live_validators_caighdean_and_delta_e() -> None:
    res = revalidate_ipad_response(
        subject_slug="chemistry",
        transcript="Cothromóid cheart",
        latex_steps=["(x + 1)**2 = x**2 + 2*x + 1"],
        chemical_equations=["2H2 + O2 -> 2H2O"],
        code_blocks=["x = sum([1, 2, 3])"],
        language_code="ga",
    )
    assert res["all_passed"] is True
    assert res["fada_count"] == 1

    norm = preview_caighdean_normalization("Bliadhain ⁊ sgeul")
    assert norm["seanchlo_char_count"] >= 1
    assert norm["changed"] is True

    de = compute_anam_delta_e(["#2DD4BF"])
    assert de["passed_gate"] is True and de["min_delta_e"] == 0.0


def test_ops_dry_run_enforces_keep_volumes_and_allowlist() -> None:
    stop_plan = plan_or_execute_ops_action(
        action_kind="stack_stop", target_id="lakehouse", dry_run=True
    )
    assert stop_plan["dry_run"] is True
    assert "--keep-volumes" in stop_plan["command"]
    assert stop_plan["non_destructive_verified"] is True

    pipe_plan = plan_or_execute_ops_action(
        action_kind="pipeline_run", target_id="ingest-duchas", dry_run=True
    )
    assert "ingest-duchas" in pipe_plan["command_str"]

    with pytest.raises(ValueError, match="allowlist"):
        plan_or_execute_ops_action(action_kind="stack_up", target_id="rm -rf /", dry_run=True)


def test_seed_demo_and_all_four_queues_and_architecture_graph(tmp_path: Path) -> None:
    seed = seed_hitl_demo_workspace(
        stedding_root=tmp_path,
        hitl_db_path=tmp_path / "hitl.duckdb",
        lineage_db_path=tmp_path / "lineage.duckdb",
    )
    assert seed["seeded"] is True
    assert Path(seed["demo_ipad_pdf"]).exists()

    topo = get_architecture_topology_and_explanations()
    assert len(topo["planes"]) == 6
    assert len(topo["edges"]) == 5

    status = get_bonneagar_and_lakehouse_status(include_live_docker=False)
    assert status["stack_count"] >= 50
    assert len(status["lakehouse_services"]) == 12

    snap = get_lakehouse_and_observability_snapshot(
        lineage_db_path=tmp_path / "lineage.duckdb",
        hitl_db_path=tmp_path / "hitl.duckdb",
    )
    assert len(snap["observability_runs"]["file_processing_runs"]) >= 1
    assert len(snap["observability_runs"]["media_capture_runs"]) >= 1

    for domain in ("zotero", "heritage_htr", "media_intel"):
        q = get_hitl_queue(domain, limit=3, hitl_db_path=tmp_path / "hitl.duckdb")
        assert len(q["items"]) >= 1
