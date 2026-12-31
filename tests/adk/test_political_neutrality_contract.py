"""Structural contract tests for the non-partisan British Isles political Pydantic v2 schema."""
from __future__ import annotations

from pathlib import Path

from schemas_src import types

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_PATH = REPO_ROOT / "sruth" / "cianchosaint" / "docs" / "POLITICAL-LAKEHOUSE-AND-ADK.md"


def test_structured_schema_defines_all_required_provenance_types() -> None:
    jur_enum = getattr(types, "PoliticalJurisdiction")
    members = set(jur_enum.__members__.keys())
    for code in ("IE", "NI", "ENG", "SC", "WL", "BI_SHARED"):
        assert code in members, f"Missing jurisdiction enum member {code}"

    prov_cls = getattr(types, "PoliticalSourceProvenance")
    prov_fields = set(prov_cls.model_fields.keys())
    for required in ("doc_id", "title", "jurisdiction", "year", "origin_surface", "source_url_or_path", "sha256"):
        assert required in prov_fields, f"Missing PoliticalSourceProvenance field: {required}"

    for cls_name in (
        "PoliticalAdvisorRecord",
        "PoliticalFunderInterestRecord",
        "PoliticalEventRecord",
        "NeutralAttributedClaim",
    ):
        cls = getattr(types, cls_name)
        fields = set(cls.model_fields.keys())
        assert "sources" in fields, f"{cls_name} must require `sources` provenance list"
        assert "analyst_review_required" in fields, f"{cls_name} must require `analyst_review_required`"

    claim_cls = getattr(types, "NeutralAttributedClaim")
    claim_fields = set(claim_cls.model_fields.keys())
    for required in ("statement", "jurisdiction", "sources", "publication_year", "contested_claim", "analyst_review_required"):
        assert required in claim_fields, f"Missing NeutralAttributedClaim field: {required}"


def test_structured_schema_contains_zero_partisan_scoring_or_ranking_fields() -> None:
    forbidden_field_fragments = (
        "score",
        "rating",
        "rank",
        "ranking",
        "bias_score",
        "endorsement",
        "trust_score",
        "credibility_score",
        "vote_recommendation",
        "partisan_grade",
    )

    for cls_name in (
        "PoliticalSourceProvenance",
        "PoliticalAdvisorRecord",
        "PoliticalFunderInterestRecord",
        "PoliticalEventRecord",
        "NeutralAttributedClaim",
    ):
        cls = getattr(types, cls_name)
        for field_name in cls.model_fields.keys():
            for bad in forbidden_field_fragments:
                assert bad not in field_name, (
                    f"Forbidden partisan/scoring field `{field_name}` found in {cls_name}"
                )


def test_political_lakehouse_doc_exists_and_references_contract() -> None:
    assert DOCS_PATH.is_file()
    doc = DOCS_PATH.read_text(encoding="utf-8")
    assert "british_isles_politics.duckdb" in doc
    assert "political_document_provenance" in doc
    assert "adk web agents/adk/apps" in doc
