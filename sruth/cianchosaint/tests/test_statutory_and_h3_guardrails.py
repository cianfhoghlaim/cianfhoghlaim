"""Sprint 3 statutory, Zone-B egress, H3-only privacy, HMGCC provenance & licence-lint guardrails."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
CIANCHOSAINT_ROOT = REPO_ROOT / "sruth" / "cianchosaint"


def _load_module(module_name: str, file_path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_security_zone_b_strictly_local_never_cloud_gemini() -> None:
    """Zone B (INTERNAL / RESTRICTED) MUST enforce local Tier-3 Gemma 4 and reject cloud Gemini."""
    sec = _load_module(
        "cianchosaint_security_guardrail_check",
        CIANCHOSAINT_ROOT / "agents" / "cianchosaint" / "security.py",
    )

    for scope in (sec.ClearanceScope.INTERNAL, sec.ClearanceScope.RESTRICTED):
        policy = sec.get_clearance_policy(scope, unsloth_base_url="http://localhost:8888/v1")
        assert policy.allow_cloud_egress is False
        assert "gemini" not in policy.primary_model.lower()
        assert "gemma-4" in policy.primary_model.lower()

        for role in ("default", "strong", "reasoning", "fast", "medium", "edge"):
            resolved = sec.resolve_model_for_clearance(scope, role=role)
            assert "gemini" not in resolved.lower(), f"Cloud model leaked for {scope}/{role}: {resolved}"
            assert "gemma-4" in resolved.lower()

        for cloud_model in (
            "gemini-4-carbon-aistudio",
            "gemini-4-neon-aistudio",
            "gemini-2.5-pro",
            "gemini-2.5-flash",
        ):
            with pytest.raises(sec.ClearanceViolationError):
                sec.validate_model_for_clearance(cloud_model, scope)

        with pytest.raises(sec.ClearanceViolationError):
            sec.get_clearance_policy(scope, unsloth_base_url="https://generativelanguage.googleapis.com/v1beta")


def test_risk_scoring_rejects_pii_and_non_h3_scope() -> None:
    """H3 road-harm scoring MUST reject non-H3 entity scopes and any PII/ANPR keys."""
    risk = _load_module(
        "road_safety_risk_scoring_guardrail_check",
        CIANCHOSAINT_ROOT / "dlt_sources" / "road_safety" / "risk_scoring.py",
    )

    # Clean H3-only payload succeeds
    risk.assert_h3_only_no_pii({"entity_scope": risk.ENTITY_SCOPE_H3, "h3_res9": "89186182c4fffff"})

    # Non-H3 scope fails closed
    for bad_scope in ("INDIVIDUAL", "VEHICLE", "DRIVER", "ADDRESS", ""):
        with pytest.raises(risk.PrivacyBoundaryError):
            risk.assert_h3_only_no_pii({"entity_scope": bad_scope, "h3_res9": "89186182c4fffff"})

    # PII / ANPR keys fail closed
    for bad_key in ("plate", "vrm", "anpr", "driver_name", "ppsn", "nin", "social_handle", "home_address"):
        with pytest.raises(risk.PrivacyBoundaryError):
            risk.assert_h3_only_no_pii(
                {"entity_scope": risk.ENTITY_SCOPE_H3, "h3_res9": "89186182c4fffff", bad_key: "redacted"}
            )


def test_hmgcc_ontology_exports_both_dec17_drive_ids_and_gvirtualxray(monkeypatch: pytest.MonkeyPatch) -> None:
    """HMGCC counterfeit phone ontology exports both Dec 17 Drive IDs and gVirtualXRay licensing row."""
    import types

    existing_dlt = sys.modules.get("dlt")
    if existing_dlt is None or not hasattr(existing_dlt, "source"):
        shim = types.ModuleType("dlt")

        def _identity_decorator(*_args: Any, **kwargs: Any):
            name = kwargs.get("name")

            def _wrap(fn: Any) -> Any:
                if name:
                    fn._dlt_name = name
                return fn

            return _wrap

        shim.source = _identity_decorator  # type: ignore[attr-defined]
        shim.resource = _identity_decorator  # type: ignore[attr-defined]
        monkeypatch.setitem(sys.modules, "dlt", shim)

    ont = _load_module(
        "hmgcc_counterfeit_phone_ontology_guardrail_check",
        CIANCHOSAINT_ROOT / "dlt_sources" / "hardware_forensics" / "hmgcc_counterfeit_phone_ontology.py",
    )

    assert ont.SOURCE_GDRIVE_DOC_ID == "1CxW3pe7JTGS08peUU2dsY7PTasYsx60g2hTEUJR8TC0"
    assert ont.XRAY_DATASETS_GDRIVE_DOC_ID == "1nKW4PiuKyeVYmon61Ym5-noZga2qyJYhegIoULxswCE"
    assert "1pKB6xtnrlLAnuvujBTso1cVhS_3cXzVJyfEsfy--1ro" in ont.SUPERSEDED_XRAY_DOC_IDS

    source = ont.hmgcc_counterfeit_phone_ontology_source()
    if hasattr(source, "resources"):
        licensing_rows = list(source.resources["counterfeit_phone_dataset_licensing"]())
    else:
        licensing_rows = list(source[0]())
    by_id = {row["asset_class_id"]: row for row in licensing_rows}

    assert "gvirtualxray_physics_synthesis" in by_id
    gvx = by_id["gvirtualxray_physics_synthesis"]
    assert gvx["deliverable_to_hmgcc"] is True
    assert gvx["source_gdrive_doc_id"] == ont.XRAY_DATASETS_GDRIVE_DOC_ID

    assert by_id["academic_xray_benchmarks_non_deliverable"]["deliverable_to_hmgcc"] is False


def test_lint_license_flags_at_most_single_intentional_endpoint() -> None:
    """lint_license.py covers road_safety + hardware_forensics and flags at most pipeline.py:361."""
    lint = _load_module(
        "cianchosaint_lint_license_guardrail_check",
        CIANCHOSAINT_ROOT / "scripts" / "lint_license.py",
    )
    allowlist = lint.load_allowlist()
    assert allowlist, "Expected non-empty osint_allowlist.yaml"

    violations: list[str] = []
    for py_path in lint.walk_python_files(
        [lint.DLT_DIR, lint.ROAD_SAFETY_DIR, lint.HARDWARE_FORENSICS_DIR, lint.AGENTS_DIR]
    ):
        violations.extend(lint.lint_file(py_path, allowlist))

    assert len(violations) <= 1, f"Unexpected licence-lint violations: {violations}"
    if violations:
        assert "road_safety/pipeline.py:361" in violations[0]
        assert "generativelanguage.googleapis.com" in violations[0]
