#!/usr/bin/env python3
# CIANCHOSAINT — Secure Intranet Air-Gap Bootstrap & Self-Directed Tangent Scaffolder.
#
# Subcommands:
#   verify-airgap          Verify zero-egress env, Bailo v2 local-only policy, CA bundle & GGUF SHA-256s
#   validate-overlay       Validate a private intranet_sources_overlay.yaml outside public osint_allowlist.yaml
#   export-bundle-manifest Emit a JSON/Markdown Bill of Materials for crossing an air-gap / data diode
#   scaffold-tangent       Generate a self-directed agency tangent kit (OpenSpec + Pydantic v2 + DLT + Tool + Test)
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Offline CLI enabling British Isles agencies to clone & extend Cianchosaint on a secure intranet."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

# Resolve sibling packages cleanly whether invoked from repo root or sruth/cianchosaint
_SCRIPT_DIR = Path(__file__).resolve().parent
_SRUTH_ROOT = _SCRIPT_DIR.parent
if str(_SRUTH_ROOT.parent.parent) not in sys.path:
    sys.path.insert(0, str(_SRUTH_ROOT.parent.parent))

try:
    from sruth.cianchosaint.meaisinfhoghlaim.intranet_governance.bailo_gaffer_intranet_gates import (
        BRITISH_ISLES_JURISDICTIONS,
        SOVEREIGN_BAILO_MODELS,
        BailoApprovalWorkflow,
    )
except ImportError:  # pragma: no cover
    from meaisinfhoghlaim.intranet_governance.bailo_gaffer_intranet_gates import (  # type: ignore[no-redef]
        BRITISH_ISLES_JURISDICTIONS,
        SOVEREIGN_BAILO_MODELS,
        BailoApprovalWorkflow,
    )

_SLUG_RE = re.compile(r"^[a-z][a-z0-9_]{1,40}$")
_VALID_CLEARANCES = frozenset({"PUBLIC", "INTERNAL", "RESTRICTED"})


def verify_airgap(
    *,
    wheelhouse_dir: str | None = None,
    models_manifest: str | None = None,
) -> dict[str, Any]:
    """Verify zero-egress intranet readiness without making any outbound network calls."""
    airgap_env = os.environ.get("INTRANET_AIRGAP_MODE", "0").strip() == "1"
    motherduck_unset = not bool(os.environ.get("MOTHERDUCK_TOKEN", "").strip())
    ca_bundle = os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE") or ""
    ca_exists = bool(ca_bundle and Path(ca_bundle).is_file())

    bailo = BailoApprovalWorkflow()
    local_ok = bailo.check_model_allowed(
        "unsloth_studio/gemma-4-26b-a4b-it-gguf",
        clearance_scope="RESTRICTED",
        airgap_mode=True,
    )
    cloud_blocked = not bailo.check_model_allowed(
        "google_ai_ultra/gemini-4-carbon-aistudio",
        clearance_scope="PUBLIC",
        airgap_mode=True,
    )["allowed"]

    wheelhouse_status: dict[str, Any] = {"checked": False, "ok": True}
    if wheelhouse_dir:
        wp = Path(wheelhouse_dir)
        wheels = list(wp.glob("*.whl")) if wp.is_dir() else []
        wheelhouse_status = {"checked": True, "path": str(wp), "wheel_count": len(wheels), "ok": len(wheels) > 0}

    model_hashes: dict[str, Any] = {"checked": False, "ok": True, "verified": [], "mismatched": []}
    if models_manifest:
        mp = Path(models_manifest)
        data = json.loads(mp.read_text(encoding="utf-8"))
        base = mp.parent
        for entry in data.get("models", []):
            fpath = base / entry["filename"]
            expected = str(entry["sha256"]).lower()
            if not fpath.is_file():
                model_hashes["mismatched"].append({"filename": entry["filename"], "reason": "missing"})
                continue
            digest = hashlib.sha256(fpath.read_bytes()).hexdigest().lower()
            if digest == expected:
                model_hashes["verified"].append(entry["filename"])
            else:
                model_hashes["mismatched"].append(
                    {"filename": entry["filename"], "reason": "sha256_mismatch", "expected": expected, "actual": digest}
                )
        model_hashes["checked"] = True
        model_hashes["ok"] = len(model_hashes["mismatched"]) == 0

    checks = {
        "intranet_airgap_mode_env": airgap_env,
        "cloud_motherduck_token_unset": motherduck_unset,
        "bailo_local_gemma4_allowed": bool(local_ok["allowed"]),
        "bailo_cloud_model_blocked_in_airgap": cloud_blocked,
        "enterprise_ca_bundle_present": ca_exists if ca_bundle else None,
        "wheelhouse_ok": wheelhouse_status["ok"],
        "models_sha256_ok": model_hashes["ok"],
    }
    overall_ready = (
        airgap_env
        and motherduck_unset
        and checks["bailo_local_gemma4_allowed"]
        and checks["bailo_cloud_model_blocked_in_airgap"]
        and wheelhouse_status["ok"]
        and model_hashes["ok"]
    )
    return {
        "ready_for_airgap": overall_ready,
        "checks": checks,
        "wheelhouse": wheelhouse_status,
        "model_hashes": model_hashes,
        "checked_at_utc": datetime.now(UTC).isoformat(),
    }


def validate_overlay(overlay_path: str | Path) -> dict[str, Any]:
    """Validate an agency-private `intranet_sources_overlay.yaml` file."""
    path = Path(overlay_path)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return {"valid": False, "errors": ["Overlay root must be a YAML mapping."]}

    errors: list[str] = []
    if data.get("licence_posture") != "BUSL-1.1-v2-british-isles":
        errors.append("licence_posture must be 'BUSL-1.1-v2-british-isles'.")
    agency = str(data.get("agency_slug", "")).strip()
    if not _SLUG_RE.match(agency):
        errors.append(f"Invalid agency_slug={agency!r}; expected lowercase slug matching ^[a-z][a-z0-9_]{{1,40}}$.")
    if data.get("external_egress_allowed") is not False:
        errors.append("external_egress_allowed must be strictly false for intranet overlays.")

    sources = data.get("internal_sources")
    if not isinstance(sources, list) or not sources:
        errors.append("internal_sources must be a non-empty list.")
        sources = []

    for idx, src in enumerate(sources):
        if not isinstance(src, dict):
            errors.append(f"internal_sources[{idx}] must be a mapping.")
            continue
        for req in ("source_id", "endpoint_url", "jurisdiction", "clearance_scope", "dpia_ref"):
            if not str(src.get(req, "")).strip():
                errors.append(f"internal_sources[{idx}] missing required field '{req}'.")
        jur = str(src.get("jurisdiction", "")).upper()
        if jur and jur not in BRITISH_ISLES_JURISDICTIONS:
            errors.append(f"internal_sources[{idx}] jurisdiction={jur!r} outside British Isles BUSL-1.1 scope.")
        scope = str(src.get("clearance_scope", "")).upper()
        if scope and scope not in _VALID_CLEARANCES:
            errors.append(f"internal_sources[{idx}] invalid clearance_scope={scope!r}.")
        url = str(src.get("endpoint_url", ""))
        if url and not (url.startswith("https://") or url.startswith("http://localhost") or url.startswith("http://127.0.0.1")):
            errors.append(f"internal_sources[{idx}] endpoint_url must use https:// (or localhost/127.0.0.1).")

    return {
        "valid": len(errors) == 0,
        "agency_slug": agency,
        "source_count": len(sources),
        "errors": errors,
        "note": "Keep this overlay gitignored inside the agency intranet — never merge into public osint_allowlist.yaml.",
    }


def export_bundle_manifest(output_path: str | Path) -> dict[str, Any]:
    """Emit a deterministic transfer Bill of Materials for crossing an air-gap data diode."""
    local_models = [m for m in SOVEREIGN_BAILO_MODELS if m.get("egress") == "local_only"]
    manifest = {
        "manifest_version": "1.0",
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "licence_posture": "BUSL-1.1-v2-british-isles",
        "airgap_steps": [
            "git bundle create cianchosaint-intranet.bundle main",
            "uv export --no-hashes -o requirements-airgap.txt && pip download -r requirements-airgap.txt -d ./wheelhouse",
            "Mirror 9 air-gap stacks (drop SaaS motherduck; use local DuckDB/DuckLake + Garage S3 + Unsloth Gemma 4 + Bailo + Gaffer + Stroom)",
            "Transfer bundle + wheelhouse + GGUF weights + SHA-256 manifest across accredited data diode",
            "Run: python3 sruth/cianchosaint/scripts/intranet_airgap_bootstrap.py verify-airgap --wheelhouse ./wheelhouse",
        ],
        "sovereign_local_models": local_models,
        "airgap_compose_stacks": [
            "infisical",
            "lakehouse-garage",
            "unsloth-serve-gemma4",
            "litellm-local-only",
            "bailo",
            "gaffer",
            "stroom",
            "crawl4ai-intranet",
            "pangolin-internal",
        ],
        "excluded_cloud_saas": ["motherduck", "github-actions-hosted", "external-gemini-api", "external-pypi"],
    }
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def scaffold_tangent(
    *,
    agency: str,
    tangent_name: str,
    jurisdiction: str,
    clearance: str,
    output_dir: str | Path,
) -> dict[str, Any]:
    """Scaffold a self-directed agency tangent kit on a private intranet clone."""
    ag = agency.strip().lower()
    tn = tangent_name.strip().lower()
    jur = jurisdiction.strip().upper()
    clr = clearance.strip().upper()

    if not _SLUG_RE.match(ag):
        raise ValueError(f"Invalid agency slug: {ag!r}")
    if not _SLUG_RE.match(tn):
        raise ValueError(f"Invalid tangent slug: {tn!r}")
    if jur not in BRITISH_ISLES_JURISDICTIONS:
        raise ValueError(f"Jurisdiction {jur!r} outside British Isles BUSL-1.1 grant.")
    if clr not in _VALID_CLEARANCES:
        raise ValueError(f"Invalid clearance={clr!r}; expected one of {sorted(_VALID_CLEARANCES)}")

    date_tag = datetime.now(UTC).strftime("%Y-%m-%d")
    change_id = f"{date_tag}-{ag}-{tn}-v1"
    root = Path(output_dir)
    created: list[str] = []

    files: dict[str, str] = {
        f"openspec/changes/{change_id}/proposal.md": (
            f"# Change: {ag.upper()} Intranet Tangent — {tn}\n\n"
            f"- **Jurisdiction:** `{jur}`\n"
            f"- **Clearance:** `{clr}` (local Unsloth Gemma 4 only; zero cloud egress)\n"
            f"- **Licence:** `BUSL-1.1-v2-british-isles`\n\n"
            "## Why\nDescribe the agency-specific operational workflow improved by this tangent.\n"
        ),
        f"openspec/changes/{change_id}/tasks.md": (
            f"# Tasks: {change_id}\n\n"
            "- [ ] 1.1 Populate local `intranet_sources_overlay.yaml` with internal CA-pinned endpoints\n"
            "- [ ] 1.2 Define Pydantic v2 extraction fields using local `UnslothGemma4`\n"
            "- [ ] 1.3 Wire offline DLT loader & HITL-gated tool\n"
            "- [ ] 1.4 Run pytest and Bailo/Gaffer compliance checks\n"
        ),
        f"openspec/changes/{change_id}/specs/{tn}/spec.md": (
            f"# Spec Delta: {ag}_{tn}\n\n"
            "## ADDED Requirements\n\n"
            "### Requirement: Zero-Egress Intranet Execution\n"
            f"The `{ag}_{tn}` tangent SHALL execute exclusively on local Sovereign Gemma 4 models under `{clr}` clearance.\n"
        ),
        f"schemas_src/{tn}_extraction.py": (
            f"// Intranet tangent Pydantic v2 schema for {ag.upper()} ({jur}, {clr})\n"
            f"class {''.join(p.title() for p in tn.split('_'))}Record {{\n"
            "  case_ref string\n"
            "  nim_grade string\n"
            "  summary string\n"
            "  analyst_review_required bool\n"
            "}\n\n"
            f"function Extract{''.join(p.title() for p in tn.split('_'))}(text: string) -> {''.join(p.title() for p in tn.split('_'))}Record {{\n"
            "  client UnslothGemma4\n"
            '  prompt #"\n    Extract structured fields strictly offline. Mark analyst_review_required = true.\n    {{ text }}\n  "#\n'
            "}\n"
        ),
        f"dlt_sources/{ag}_{tn}.py": (
            f'"""Offline-first intranet DLT source for {ag.upper()} tangent `{tn}`."""\n\n'
            "from __future__ import annotations\n\n"
            "from collections.abc import Iterator\n"
            "from pathlib import Path\n"
            "from typing import Any\n\n"
            "import yaml\n\n\n"
            f"def load_{ag}_{tn}_rows(overlay_path: Path, *, use_local_scrapes: bool = True) -> Iterator[dict[str, Any]]:\n"
            '    """Load agency-private records using intranet_sources_overlay.yaml (never public osint_allowlist.yaml)."""\n'
            "    _ = use_local_scrapes\n"
            '    cfg = yaml.safe_load(overlay_path.read_text(encoding="utf-8"))\n'
            '    for src in cfg.get("internal_sources", []):\n'
            "        yield {\n"
            f'            "agency": "{ag}",\n'
            f'            "tangent": "{tn}",\n'
            '            "source_id": src["source_id"],\n'
            f'            "jurisdiction": src.get("jurisdiction", "{jur}"),\n'
            f'            "clearance_scope": src.get("clearance_scope", "{clr}"),\n'
            '            "dpia_ref": src["dpia_ref"],\n'
            "        }\n"
        ),
        f"tools/{ag}_{tn}_tool.py": (
            f'"""HITL-gated intranet tool for {ag.upper()} tangent `{tn}`."""\n\n'
            "from __future__ import annotations\n\n"
            "from typing import Any\n\n\n"
            f"def run_{ag}_{tn}_triage(case_ref: str, summary: str, nim_grade: str = 'B23') -> dict[str, Any]:\n"
            '    """Local-only triage stub; replace with agency logic and DurableIntranetCaseStore."""\n'
            "    return {\n"
            '        "case_ref": case_ref,\n'
            f'        "agency": "{ag}",\n'
            f'        "tangent": "{tn}",\n'
            f'        "jurisdiction": "{jur}",\n'
            f'        "clearance_scope": "{clr}",\n'
            '        "nim_grade": nim_grade,\n'
            '        "summary": summary,\n'
            '        "auto_submitted": False,\n'
            '        "human_review_required": True,\n'
            '        "allow_cloud_egress": False,\n'
            "    }\n"
        ),
        f"tests/test_{ag}_{tn}.py": (
            "from __future__ import annotations\n\n"
            f"from tools.{ag}_{tn}_tool import run_{ag}_{tn}_triage\n\n\n"
            f"def test_{ag}_{tn}_enforces_no_auto_submit_and_no_egress() -> None:\n"
            f'    res = run_{ag}_{tn}_triage("CASE-001", "Offline smoke check")\n'
            '    assert res["auto_submitted"] is False\n'
            '    assert res["human_review_required"] is True\n'
            '    assert res["allow_cloud_egress"] is False\n'
        ),
        "intranet_sources_overlay.example.yaml": yaml.safe_dump(
            {
                "licence_posture": "BUSL-1.1-v2-british-isles",
                "agency_slug": ag,
                "external_egress_allowed": False,
                "internal_sources": [
                    {
                        "source_id": f"{ag}_{tn}_internal_feed",
                        "endpoint_url": f"https://{tn}.{ag}.internal.local/api/v1/items",
                        "jurisdiction": jur,
                        "clearance_scope": clr,
                        "dpia_ref": f"DPIA-{ag.upper()}-2026-001",
                    }
                ],
            },
            sort_keys=False,
        ),
    }

    for rel, content in files.items():
        fp = root / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(content, encoding="utf-8")
        created.append(str(fp))

    return {"change_id": change_id, "output_dir": str(root), "files_created": created}


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Cianchosaint Secure Intranet Bootstrap & Tangent Scaffolder")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ver = sub.add_parser("verify-airgap", help="Verify zero-egress intranet readiness")
    p_ver.add_argument("--wheelhouse", default=None)
    p_ver.add_argument("--models-manifest", default=None)

    p_ov = sub.add_parser("validate-overlay", help="Validate private intranet_sources_overlay.yaml")
    p_ov.add_argument("--overlay", required=True)

    p_exp = sub.add_parser("export-bundle-manifest", help="Emit data-diode transfer BoM JSON")
    p_exp.add_argument("--output", required=True)

    p_sc = sub.add_parser("scaffold-tangent", help="Generate self-directed agency tangent kit")
    p_sc.add_argument("--agency", required=True)
    p_sc.add_argument("--tangent-name", required=True)
    p_sc.add_argument("--jurisdiction", required=True)
    p_sc.add_argument("--clearance", default="INTERNAL")
    p_sc.add_argument("--output-dir", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.cmd == "verify-airgap":
        res = verify_airgap(wheelhouse_dir=args.wheelhouse, models_manifest=args.models_manifest)
        print(json.dumps(res, indent=2))
        return 0 if res["ready_for_airgap"] else 1
    if args.cmd == "validate-overlay":
        res = validate_overlay(args.overlay)
        print(json.dumps(res, indent=2))
        return 0 if res["valid"] else 1
    if args.cmd == "export-bundle-manifest":
        res = export_bundle_manifest(args.output)
        print(json.dumps(res, indent=2))
        return 0
    if args.cmd == "scaffold-tangent":
        res = scaffold_tangent(
            agency=args.agency,
            tangent_name=args.tangent_name,
            jurisdiction=args.jurisdiction,
            clearance=args.clearance,
            output_dir=args.output_dir,
        )
        print(json.dumps(res, indent=2))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
