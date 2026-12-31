"""Unit tests for UoG Academic Foundations, 8 SE/DB/CAOS Schematics, MCP #9 & Turn-0 FTS5 Recall."""

from __future__ import annotations

import importlib.util
import json
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_module(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_eight_canonical_se_schematics_exist_and_valid_xml() -> None:
    from schemas_src.academic_foundations import CANONICAL_SE_SCHEMATICS

    assert len(CANONICAL_SE_SCHEMATICS) == 8
    for spec in CANONICAL_SE_SCHEMATICS:
        svg_path = REPO_ROOT / spec.svg_path
        assert svg_path.is_file(), f"Missing SVG: {svg_path}"
        ET.parse(svg_path)


def test_academic_catalog_covers_hdip_cs_and_honours_maths() -> None:
    from schemas_src.academic_foundations import (
        ACADEMIC_ABSTRACTION_BRIDGES,
        map_repo_path_to_modules,
        search_academic_catalog,
    )

    codes = {b.module_code for b in ACADEMIC_ABSTRACTION_BRIDGES}
    assert {"CT537", "CT511", "CT861", "CT853", "CS402", "CS4423", "MA378"}.issubset(codes)

    uml_hits = search_academic_catalog("UML state machine EERD")
    assert len(uml_hits["schematics"]) >= 2
    assert any(b["module_code"] == "CT537" for b in uml_hits["module_bridges"])

    crypto_modules = map_repo_path_to_modules("sruth/crypteolas/")
    assert any(m["module_code"] == "CS402" for m in crypto_modules)


def test_mcp_design_system_server_exposes_four_tools() -> None:
    srv = _load_module("design_system_server", "scripts/mcp/design-system-server.py")

    tools_resp = srv._handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    tool_names = {t["name"] for t in tools_resp["result"]["tools"]}
    assert tool_names == {
        "list_design_system_components",
        "list_se_schematics_and_org_models",
        "search_academic_foundations",
        "map_repo_path_to_academic_modules",
    }

    sch_resp = srv._handle_request(
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "list_se_schematics_and_org_models", "arguments": {}},
        }
    )
    payload = json.loads(sch_resp["result"]["content"][0]["text"])
    assert payload["count"] == 8

    map_resp = srv._handle_request(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "map_repo_path_to_academic_modules",
                "arguments": {"repo_path": "bonneagar/"},
            },
        }
    )
    map_payload = json.loads(map_resp["result"]["content"][0]["text"])
    assert any(m["module_code"] == "CT861" for m in map_payload["modules"])


def test_turn0_hook_seeds_and_recalls_academic_lessons(tmp_path: Path) -> None:
    hook = _load_module("antigravity_context_inject", "scripts/hooks/antigravity_context_inject.py")
    db = tmp_path / "test_lessons.db"
    seeded = hook.seed_academic_foundation_lessons(cache_path=db)
    assert seeded >= 19

    res = hook.handle_payload(
        {
            "hookEventName": "PreInvocation",
            "invocationNum": 0,
            "lastUserInput": "Generate UML state machine diagram and EERD for the database",
        },
        cache_path=db,
    )
    assert res["injectSteps"], "Expected Turn-0 auto-recall to inject academic schematic lessons"
    injected_text = res["injectSteps"][0]["systemMessage"]["systemMessage"]
    assert "CT537" in injected_text or "CT511" in injected_text
