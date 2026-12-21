"""Offline test suite for Wave 2 / Epic-12: Croilar Zero-Egress Split Credential Pipeline.

Verifies:
1. Deterministic Zone-A vs. Zone-B classification (including fail-closed default).
2. Zero raw text leakage for Zone-B sensitive files using canary secrets.
3. Local Tier-3 Gemma 4 (:8888) zero-egress routing enforcement.
4. Real corpus split scan determinism (when ``cian_mac_an_déisigh_uí_liatháin/`` is present).
5. CocoIndex 1.4 App import, memo type ID, and ``cocoindex_api_scan.py`` 0 findings.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from dlt_sources.portfolio.cv.split_credentials import (
    TIER3_LOCAL_GEMMA4_ENDPOINT,
    ZONE_B_FORBIDDEN_FIELDS,
    PrivacyZone,
    ZeroEgressViolationError,
    build_zone_a_record,
    classify_privacy_zone,
    croilar_split_credentials_source,
    enforce_local_tier3_route,
    get_credential_corpus_dir,
    is_zone_a_public,
    public_credentials_resource,
    redacted_attestations_resource,
    scan_split_credentials,
)


@pytest.mark.parametrize(
    "rel_path",
    [
        "README.md",
        "FAMILY_HISTORY.md",
        "achievement/2026_2027_msc_in_ai_university_gaillimhe.pdf",
        "achievement/bachelors_degree_parchment.jpeg",
        "achievement/torthai_ghaeilge.pdf",
        "teaching/teaching_registration.pdf",
        "teaching/bcs_pgce_computing_scholarship.png",
        "identity/lineage/references/clippings/deisi-wikipedia.md",
        "identity/lineage/references/clippings/ui_liathain-wikipedia.md",
        "identity/lineage/neil_deacy_cookes_corner-galway_advertiser.pdf",
        "identity/lineage/uncle_eamonn_memorial_combined.pdf",
    ],
)
def test_zone_a_public_classification(rel_path: str) -> None:
    assert classify_privacy_zone(rel_path) is PrivacyZone.ZONE_A_PUBLIC
    assert is_zone_a_public(rel_path) is True


@pytest.mark.parametrize(
    "rel_path",
    [
        "identity/disability/cian_disability_2015_2026.pdf",
        "identity/disability/cian_disability_2627.pdf",
        "identity/vetting/garda_vetting_roi.pdf",
        "identity/vetting/children_first_certificate.pdf",
        "identity/vetting/enhanced_cert_ni.pdf",
        "identity/vetting/enhanced_cert_ucl.pdf",
        "identity/politics/fine_gael_member_latest.pdf",
        "identity/politics/alliance_membership.pdf",
        "identity/lineage/old_passports_dual_citizen_verification_roi_uk.pdf",
        "identity/lineage/lyons_deacy_birthcert.pdf",
        "teaching/school_placement/plickers_data/scoresheet_plickers.pdf",
        "teaching/school_placement/plickers_data/5c_maths_stats.numbers",
        # Fail-closed default for unclassified files:
        "identity/unknown_private_note.txt",
        "random_unclassified.pdf",
    ],
)
def test_zone_b_sensitive_classification(rel_path: str) -> None:
    assert classify_privacy_zone(rel_path) is PrivacyZone.ZONE_B_SENSITIVE
    assert is_zone_a_public(rel_path) is False


def test_zero_raw_text_leakage_for_zone_b_sensitive_files(tmp_path: Path) -> None:
    """Canary PII placed in Zone-B files must NEVER appear anywhere in public or attestation outputs."""
    canaries = {
        "identity/disability/cian_disability_2627.pdf": "CANARY-DISABILITY-MEDICAL-9012",
        "identity/vetting/garda_vetting_roi.pdf": "CANARY-GARDA-PPSN-778899X",
        "identity/politics/fine_gael_member_latest.pdf": "CANARY-POLITICS-MEMBER-4455",
        "identity/lineage/old_passports_dual_citizen_verification_roi_uk.pdf": "CANARY-PASSPORT-IE-UK-3322",
        "identity/lineage/lyons_deacy_birthcert.pdf": "CANARY-BIRTHCERT-GRO-1199",
        "teaching/school_placement/plickers_data/scoresheet_plickers.pdf": "CANARY-PUPIL-SCORES-5C",
    }
    public_files = {
        "README.md": "# Verified Corpus\nPublic academic credentials.",
        "FAMILY_HISTORY.md": "# Déisi & Uí Liatháin -> Dyfed\nLineage narrative.",
        "achievement/2026_2027_msc_in_ai_university_gaillimhe.pdf": "MSc AI Offer",
        "teaching/teaching_registration.pdf": "Teaching Council Registration",
        "identity/lineage/references/clippings/deisi-wikipedia.md": "Déisi Muman -> Dyfed",
    }

    for rel, body in {**canaries, **public_files}.items():
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")

    zone_a_records, zone_b_attestations = scan_split_credentials(base_dir=tmp_path)

    assert len(zone_a_records) == len(public_files)
    assert len(zone_b_attestations) == len(canaries)

    # Verify deterministic SHA-256 evidence_hash on Zone A records
    readme_expected = hashlib.sha256(public_files["README.md"].encode("utf-8")).hexdigest()
    readme_rec = next(r for r in zone_a_records if r["relative_path"] == "README.md")
    assert readme_rec["evidence_hash"] == readme_expected
    assert readme_rec["zone"] == PrivacyZone.ZONE_A_PUBLIC.value

    # Verify Zone B attestations strictly match schema & contain zero forbidden fields or canary text
    for att in zone_b_attestations:
        assert att["verified"] is True
        assert att["zone"] == PrivacyZone.ZONE_B_SENSITIVE.value
        assert att["privacy_tier"] == "vault_zero_egress"
        assert att["inference_route"] == "local_gemma4_8888"
        assert att["egress_allowed"] is False
        assert isinstance(att["claim_id"], str) and att["claim_id"]
        assert isinstance(att["label_en"], str) and att["label_en"]
        assert isinstance(att["label_ga"], str) and att["label_ga"]
        assert isinstance(att["issuer"], str) and att["issuer"]
        assert isinstance(att["doc_sha256_prefix"], str) and len(att["doc_sha256_prefix"]) == 12
        assert ZONE_B_FORBIDDEN_FIELDS.isdisjoint(att.keys())

    # Serialize ALL outputs and confirm ZERO canary strings leaked anywhere
    serialized = json.dumps(
        {"zone_a": zone_a_records, "zone_b": zone_b_attestations},
        ensure_ascii=False,
    )
    for canary in canaries.values():
        assert canary not in serialized

    # Verify DLT resources & source yield identical counts offline
    dlt_public = list(public_credentials_resource(base_dir=tmp_path))
    dlt_redacted = list(redacted_attestations_resource(base_dir=tmp_path))
    assert len(dlt_public) == len(public_files)
    assert len(dlt_redacted) == len(canaries)

    source = croilar_split_credentials_source(base_dir=tmp_path)
    assert "public_credentials" in source.resources
    assert "redacted_attestations" in source.resources


def test_zone_b_enforces_local_tier3_gemma4_routing(tmp_path: Path) -> None:
    assert (
        enforce_local_tier3_route(
            PrivacyZone.ZONE_B_SENSITIVE,
            TIER3_LOCAL_GEMMA4_ENDPOINT,
        )
        == TIER3_LOCAL_GEMMA4_ENDPOINT
    )
    assert (
        enforce_local_tier3_route(
            PrivacyZone.ZONE_B_SENSITIVE,
            "http://localhost:8888/v1",
        )
        == "http://localhost:8888/v1"
    )

    with pytest.raises(ZeroEgressViolationError):
        enforce_local_tier3_route(
            PrivacyZone.ZONE_B_SENSITIVE,
            "https://generativelanguage.googleapis.com/v1beta",
        )

    with pytest.raises(ZeroEgressViolationError):
        enforce_local_tier3_route(
            PrivacyZone.ZONE_B_SENSITIVE,
            "http://127.0.0.1:9999/v1",
        )

    # Also verify build_zone_a_record refuses Zone-B files
    secret_file = tmp_path / "identity/vetting/garda_vetting_roi.pdf"
    secret_file.parent.mkdir(parents=True, exist_ok=True)
    secret_file.write_bytes(b"SECRET")
    with pytest.raises(ZeroEgressViolationError):
        build_zone_a_record(secret_file, tmp_path)


def test_real_corpus_split_scan_smoke() -> None:
    corpus_dir = get_credential_corpus_dir()
    if not corpus_dir.exists():
        pytest.skip("Personal credential corpus directory not present")

    zone_a, zone_b = scan_split_credentials(corpus_dir)
    assert len(zone_a) >= 10
    assert len(zone_b) >= 10
    assert all(r["zone"] == "zone_a_public" and len(r["evidence_hash"]) == 64 for r in zone_a)
    assert all(
        a["zone"] == "zone_b_sensitive"
        and a["verified"] is True
        and a["egress_allowed"] is False
        and ZONE_B_FORBIDDEN_FIELDS.isdisjoint(a.keys())
        for a in zone_b
    )


def test_cocoindex_cv_credentials_app_and_api_scan_clean() -> None:
    from cocoindex_flows.cv import cv_credentials_embedding as mod
    from scripts.lint.cocoindex_api_scan import scan_file

    assert mod.APP_NAME == "CvCredentialsIndex"
    assert mod.LANCEDB_TABLE == "cv_credentials_chunks"
    assert mod.CvCredentialChunk.__coco_memo_type_id__ == "cianfhoghlaim.cv.CvCredentialChunk/v1"
    if mod.COCOINDEX_AVAILABLE:
        assert mod.cv_credentials_app is not None

    flow_path = Path(mod.__file__).resolve()
    findings = scan_file(flow_path)
    assert findings == [], f"Unexpected CocoIndex API findings: {findings}"
