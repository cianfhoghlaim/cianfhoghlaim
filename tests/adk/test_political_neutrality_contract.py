"""Structural contract tests for the non-partisan British Isles political BAML schema."""
from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BAML_PATH = (
    REPO_ROOT
    / "baml_src"
    / "sruth"
    / "cianchosaint"
    / "politics"
    / "british_isles_political_provenance.baml"
)
DOCS_PATH = REPO_ROOT / "sruth" / "cianchosaint" / "docs" / "POLITICAL-LAKEHOUSE-AND-ADK.md"


def _extract_block(text: str, kind: str, name: str) -> str:
    pattern = rf"{kind}\s+{re.escape(name)}\s*\{{([^}}]*)\}}"
    match = re.search(pattern, text, flags=re.DOTALL)
    assert match is not None, f"Missing {kind} {name} in {BAML_PATH}"
    return match.group(1)


def _field_names(block: str) -> set[str]:
    names: set[str] = set()
    for raw_line in block.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("//"):
            continue
        token = line.split()[0]
        if re.match(r"^[a-z_][a-z0-9_]*$", token):
            names.add(token)
    return names


def test_baml_defines_all_required_provenance_types() -> None:
    text = BAML_PATH.read_text(encoding="utf-8")

    jur_block = _extract_block(text, "enum", "PoliticalJurisdiction")
    for code in ("IE", "NI", "ENG", "SC", "WL", "BI_SHARED"):
        assert re.search(rf"\b{code}\b", jur_block), f"Missing jurisdiction enum member {code}"

    prov_fields = _field_names(_extract_block(text, "class", "PoliticalSourceProvenance"))
    for required in ("doc_id", "title", "jurisdiction", "year", "origin_surface", "source_url_or_path", "sha256"):
        assert required in prov_fields, f"Missing PoliticalSourceProvenance field: {required}"

    for cls_name in (
        "PoliticalAdvisorRecord",
        "PoliticalFunderInterestRecord",
        "PoliticalEventRecord",
        "NeutralAttributedClaim",
    ):
        fields = _field_names(_extract_block(text, "class", cls_name))
        assert "sources" in fields, f"{cls_name} must require `sources` provenance list"
        assert "analyst_review_required" in fields, f"{cls_name} must require `analyst_review_required`"

    claim_fields = _field_names(_extract_block(text, "class", "NeutralAttributedClaim"))
    for required in ("statement", "jurisdiction", "sources", "publication_year", "contested_claim", "analyst_review_required"):
        assert required in claim_fields, f"Missing NeutralAttributedClaim field: {required}"


def test_baml_contains_zero_partisan_scoring_or_ranking_fields() -> None:
    text = BAML_PATH.read_text(encoding="utf-8")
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
        fields = _field_names(_extract_block(text, "class", cls_name))
        for field_name in fields:
            for bad in forbidden_field_fragments:
                assert bad not in field_name, (
                    f"Forbidden partisan/scoring field `{field_name}` found in {cls_name}"
                )


def test_political_lakehouse_doc_exists_and_references_contract() -> None:
    assert DOCS_PATH.is_file()
    doc = DOCS_PATH.read_text(encoding="utf-8")
    assert "british_isles_politics.duckdb" in doc
    assert "political_document_provenance" in doc
    assert "british_isles_political_provenance.baml" in doc
    assert "adk web agents/adk/apps" in doc
