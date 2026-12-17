"""Tests for Pangolin dual-site blueprint rendering, preflight-blueprint.py, and GEMINI/AGENTS budgets."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
BLUEPRINT_PATH = REPO_ROOT / "bonneagar" / "pangolin" / "private-resources.blueprint.yaml"
PREFLIGHT_SCRIPT = REPO_ROOT / "bonneagar" / "pangolin" / "preflight-blueprint.py"


def test_private_resources_blueprint_has_no_nested_placeholders_and_parses() -> None:
    raw = BLUEPRINT_PATH.read_text(encoding="utf-8")
    assert not re.search(r"\$\{[^}]*\$\{", raw), "Nested ${A:-${B}} placeholders break apply-blueprint.sh"
    doc = yaml.safe_load(raw)
    resources = doc.get("private-resources") or {}
    for key in ("paseo", "paseo-mac", "forgejo", "infisical"):
        assert key in resources, f"Missing expected private resource: {key}"


def test_preflight_blueprint_rejects_unexpanded_placeholders_and_passes_valid_dual_site(
    tmp_path: Path,
) -> None:
    sites_json = json.dumps(
        {
            "data": {
                "sites": [
                    {"siteId": 6, "name": "macbook", "niceId": "mac-wolf", "online": True},
                    {"siteId": 9, "name": "arm1-oci", "niceId": "oci-hawk", "online": True},
                ]
            }
        }
    )
    clients_json = json.dumps({"data": {"clients": []}})
    users_json = json.dumps({"data": {"users": [{"email": "admin@cianfhoghlaim.ie"}]}})

    bad_bp = tmp_path / "bad.yaml"
    bad_bp.write_text(
        """private-resources:
  paseo:
    name: Paseo
    mode: http
    sites: ["oci-hawk}"]
    destination: paseo
    destination-port: 6767
    full-domain: paseo.cianfhoghlaim.ie
    users: ["admin@cianfhoghlaim.ie"]
""",
        encoding="utf-8",
    )
    bad_res = subprocess.run(
        [sys.executable, str(PREFLIGHT_SCRIPT), str(bad_bp), sites_json, clients_json, users_json],
        capture_output=True,
        text=True,
        check=False,
    )
    assert bad_res.returncode == 1
    assert "unexpanded placeholder syntax" in (bad_res.stdout + bad_res.stderr)

    good_bp = tmp_path / "good.yaml"
    good_bp.write_text(
        """private-resources:
  paseo:
    name: Paseo (arm1-oci)
    mode: http
    sites: ["oci-hawk"]
    destination: paseo
    destination-port: 6767
    full-domain: paseo.cianfhoghlaim.ie
    users: ["admin@cianfhoghlaim.ie"]
  paseo-mac:
    name: Paseo (MacBook)
    mode: http
    sites: ["mac-wolf"]
    destination: host.docker.internal
    destination-port: 6767
    full-domain: paseo-mac.cianfhoghlaim.ie
    users: ["admin@cianfhoghlaim.ie"]
""",
        encoding="utf-8",
    )
    good_res = subprocess.run(
        [sys.executable, str(PREFLIGHT_SCRIPT), str(good_bp), sites_json, clients_json, users_json],
        capture_output=True,
        text=True,
        check=False,
    )
    assert good_res.returncode == 0, good_res.stdout + good_res.stderr


def test_governance_docs_stay_under_24kb_and_document_4_gate_contract() -> None:
    gemini_md = REPO_ROOT / "GEMINI.md"
    agents_md = REPO_ROOT / "AGENTS.md"
    assert gemini_md.stat().st_size < 24_576
    assert agents_md.stat().st_size < 24_576
    assert "newt_default" in gemini_md.read_text(encoding="utf-8")
    assert "apply-blueprint.sh" in agents_md.read_text(encoding="utf-8")
    assert (REPO_ROOT / "bonneagar" / "stacks" / "paseo" / "compose.oci.yaml").is_file()
    assert (REPO_ROOT / "bonneagar" / "stacks" / "forgejo" / "compose.oci.yaml").is_file()
