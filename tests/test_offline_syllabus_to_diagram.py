"""Tests for shared British Isles corpus substrate, zero cross-`sruth` imports,
safeguarding palettes, and hydrated tables in `stedding/lakehouse/tuatha_workbench.duckdb`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (
    REPO_ROOT,
    REPO_ROOT / "packages" / "dlt-common" / "src",
    REPO_ROOT / "packages" / "fleet" / "src",
    REPO_ROOT / "packages" / "theming" / "src",
):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cianfhoghlaim.dlt_common import (  # noqa: E402
    BRITISH_ISLES_SUBNATIONS,
    SCHOOL_SAFEGUARDING_POLICIES,
    extract_pdf_page_metadata,
)
from cianfhoghlaim.fleet.docling_grid_segmenter import detect_grid  # noqa: E402
from cianfhoghlaim.fleet.equivalency_graph import (  # noqa: E402
    map_cross_jurisdiction_equivalencies,
)
from cianfhoghlaim.fleet.ocr_consensus import (  # noqa: E402
    EnsemblePathOutput,
    consensus_vote,
)
from cianfhoghlaim.fleet.pedagogy_overlay import (  # noqa: E402
    CANONICAL_PEDAGOGY_PRINCIPLES,
    apply_pedagogy_overlay,
)
from cianfhoghlaim.fleet.tools.bilingual_align import WORKSPACE_ROOT  # noqa: E402
from scripts.curriculum_hydrate import WORKBENCH_DUCKDB_PATH, _parse_args  # noqa: E402


def test_zero_cross_sruth_imports_in_promoted_packages() -> None:
    promoted_files = [
        REPO_ROOT / "packages/dlt-common/src/cianfhoghlaim/dlt_common/official_corpus.py",
        REPO_ROOT / "packages/fleet/src/cianfhoghlaim/fleet/celtic_bonus.py",
        REPO_ROOT / "packages/fleet/src/cianfhoghlaim/fleet/docling_grid_segmenter.py",
        REPO_ROOT / "packages/fleet/src/cianfhoghlaim/fleet/ocr_consensus.py",
        REPO_ROOT / "packages/fleet/src/cianfhoghlaim/fleet/pedagogy_overlay.py",
        REPO_ROOT / "packages/fleet/src/cianfhoghlaim/fleet/equivalency_graph.py",
        REPO_ROOT / "packages/fleet/src/cianfhoghlaim/fleet/tools/bilingual_align.py",
    ]
    for path in promoted_files:
        text = path.read_text(encoding="utf-8")
        assert "sruth." not in text
        assert "from sruth" not in text
        assert "gemini_hackathon" not in text
        assert "ciancheiltis" not in text
    assert "sruth" not in str(WORKSPACE_ROOT)


def test_british_isles_subnations_and_safeguarding_substrate() -> None:
    assert set(BRITISH_ISLES_SUBNATIONS.keys()) == {
        "IE",
        "EN",
        "SC",
        "WL",
        "NI",
        "IM",
        "JE",
        "GG",
    }
    assert len(SCHOOL_SAFEGUARDING_POLICIES) == 5
    for pol in SCHOOL_SAFEGUARDING_POLICIES:
        assert pol.age_appropriateness_rule
        assert pol.zero_pii_offline_htr_rule
        assert pol.verified_syllabus_grounding_rule
        theme_file = (
            REPO_ROOT
            / "packages/theming/src/cianfhoghlaim/theming/themes"
            / pol.theme_palette_file
        )
        assert theme_file.exists(), f"Missing promoted safeguarding palette: {theme_file}"
        parsed = json.loads(theme_file.read_text(encoding="utf-8"))
        assert "palette" in parsed and parsed["palette"].get("primary")


def test_extract_pdf_page_metadata_on_real_ncca_pdf() -> None:
    sample_pdf = (
        REPO_ROOT
        / "downloads/british_isles/republic_of_ireland/leaving_certificate/chemistry/en/SCSEC09_guideline_material_eng.pdf"
    )
    meta = extract_pdf_page_metadata(sample_pdf)
    assert meta["sha256"] == "9aba5939ec4db90dd590956bdafeee5a9fa3edb84d4c70157297966d0940791e"
    assert meta["page_count"] == 3
    assert meta["has_text_layer"] is True
    assert len(meta["pages"]) == 3
    assert len(meta["pages"][0]["bbox"]) == 4


def test_fleet_grid_ocr_pedagogy_and_equivalency_helpers() -> None:
    grid = detect_grid(
        [
            "| Lesson 1 | Lesson 2 |",
            "Variables",
            "Selection",
            "Assign values",
            "Read inputs",
            "Branch with if",
            "Nested elif",
        ]
    )
    assert grid is not None and grid.is_valid()
    assert "| Variables |" in grid.to_markdown()

    winner, score, text = consensus_vote(
        [
            EnsemblePathOutput(path="pypdf_textlayer", raw_response="Mandatory Experiment 1.1 Flame tests"),
            EnsemblePathOutput(path="pypdfium2", raw_response="Mandatory Experiment 1.1 Flame tests"),
        ]
    )
    assert winner in {"pypdf_textlayer", "pypdfium2"}
    assert score == 1.0
    assert "Flame tests" in (text or "")

    assert len(CANONICAL_PEDAGOGY_PRINCIPLES) == 12
    annotated = apply_pedagogy_overlay(
        {"id": "cs_g1", "cells": [{"id": "c1", "text": "Python loop code and flow diagram"}]}
    )
    assert "primm" in annotated["cell_annotations"]["c1"]
    assert "dual_coding" in annotated["cell_annotations"]["c1"]

    edges = map_cross_jurisdiction_equivalencies("Primary Standard Titration", subject="chemistry")
    assert len(edges) == 7
    assert {e.target_jurisdiction for e in edges} == {"EN", "SC", "WL", "NI", "IM", "JE", "GG"}


def test_curriculum_hydrate_cli_supports_positional_and_flags() -> None:
    a1 = _parse_args(["--all", "--offline-local"])
    assert a1.hydrate_all is True and a1.offline_local is True
    a2 = _parse_args(["geography", "--dry-run", "--limit", "2"])
    assert a2.subcommand == "geography" and a2.dry_run is True and a2.limit == 2
    a3 = _parse_args(["--subject", "chemistry", "--jurisdiction", "IE", "--policies"])
    assert a3.subject == "chemistry" and a3.jurisdiction == "IE" and a3.policies is True


def test_tuatha_workbench_duckdb_populated_with_real_provenance() -> None:
    assert WORKBENCH_DUCKDB_PATH.exists(), (
        f"Expected hydrated DuckDB at {WORKBENCH_DUCKDB_PATH}"
    )
    conn = duckdb.connect(str(WORKBENCH_DUCKDB_PATH), read_only=True)
    try:
        doc_count = conn.execute("SELECT COUNT(*) FROM official_syllabus_documents").fetchone()[0]
        assert doc_count >= 120
        empty_sha = conn.execute(
            "SELECT COUNT(*) FROM official_syllabus_documents WHERE sha256_hash IS NULL OR length(trim(sha256_hash)) < 64"
        ).fetchone()[0]
        assert empty_sha == 0

        page_count = conn.execute("SELECT COUNT(*) FROM official_pdf_pages").fetchone()[0]
        assert page_count >= 3985

        pol_count = conn.execute("SELECT COUNT(*) FROM school_safeguarding_policies").fetchone()[0]
        assert pol_count == 5

        chem_rows = conn.execute(
            """
            SELECT experiment_id, jurisdiction, celtic_language, apparatus_json,
                   reagents_and_hazards_json, procedure_steps_json, linked_lo_codes_json,
                   source_pdf_sha256, page_number, title_celtic
            FROM stem_chemistry_experiments
            """
        ).fetchall()
        assert len(chem_rows) >= 8
        chem_jurisdictions = {r[1] for r in chem_rows}
        assert {"IE", "EN", "SC", "WL", "NI"}.issubset(chem_jurisdictions)
        for row in chem_rows:
            assert len(json.loads(row[3])) >= 2
            assert len(json.loads(row[4])) >= 2
            assert len(json.loads(row[5])) >= 3
            assert len(json.loads(row[6])) >= 1
            assert len(row[7]) == 64
            assert row[8] >= 1
            assert row[9].strip() != ""

        maths_rows = conn.execute(
            "SELECT visual_id, jurisdiction, formula_booklet_ref, worked_step_rubric_json, source_pdf_sha256 FROM stem_mathematics_visuals"
        ).fetchall()
        assert len(maths_rows) >= 8
        for row in maths_rows:
            assert row[2].strip() != ""
            assert len(json.loads(row[3])) >= 2
            assert len(row[4]) == 64

        cs_rows = conn.execute(
            "SELECT infographic_id, jurisdiction, pedagogy_principles_json, infographic_archetype, source_pdf_sha256 FROM stem_computer_science_infographics"
        ).fetchall()
        assert len(cs_rows) >= 8
        archetypes = {r[3] for r in cs_rows}
        assert archetypes == {"TaxonomyDataCard", "ArchitectureFlow", "StateMachine"}
        all_principles = {p for r in cs_rows for p in json.loads(r[2])}
        assert {"PRIMM", "Dual Coding", "Semantic Waves"}.issubset(all_principles)

        bad_media = conn.execute(
            """
            SELECT COUNT(*) FROM media_power_descriptors
            WHERE shippable != FALSE
               OR shippable_art_path IS NOT NULL
               OR licence != 'CRRA-2000-SI-567-2021-TDM-description-only'
            """
        ).fetchone()[0]
        assert bad_media == 0
        media_keys = {
            r[0]
            for r in conn.execute("SELECT DISTINCT media_key FROM media_power_descriptors").fetchall()
        }
        assert {
            "dc_absolute_superman",
            "marvel_hickman_avengers_secret_wars",
            "avatar_the_last_airbender",
            "hades",
        }.issubset(media_keys)

        bad_anam = conn.execute(
            """
            SELECT COUNT(*) FROM anam_particles_v1
            WHERE shippable != FALSE
               OR shippable_art_path IS NOT NULL
               OR licence != 'CRRA-2000-SI-567-2021-TDM-description-only'
            """
        ).fetchone()[0]
        assert bad_anam == 0
        anam_count = conn.execute("SELECT COUNT(*) FROM anam_particles_v1").fetchone()[0]
        assert anam_count >= 5

        audit_count = conn.execute("SELECT COUNT(*) FROM hydration_audit_history").fetchone()[0]
        assert audit_count >= 9
    finally:
        conn.close()
