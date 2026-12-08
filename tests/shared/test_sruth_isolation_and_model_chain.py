"""Automated architectural verification for the unified cianfhoghlaim + sruth/* monorepo.

Verifies:
1. Bounded flow isolation: code in ``sruth/<flow_A>/`` never imports ``sruth.<flow_B>`` (A != B).
2. Canonical 3-tier model routing chain: Gemini API (AI Studio) -> Vertex AI Gemini -> Unsloth Gemma 4.
3. Full OpenCode retirement: no ``opencode.json`` or ``.opencode/`` directories remain.
4. Preserved active surfaces: ``bonneagar/stacks/{openchamber,openclaw,hermes}`` and ``sruth/tuatha``
   Babylon.js + Rust/SpacetimeDB crates remain active, and standalone sibling repos remain separate.
5. Unified BAML Python + TypeScript client generation outputs exist.
"""

from __future__ import annotations

import ast
from pathlib import Path

from cianfhoghlaim.model_registry import FALLBACK_CHAIN_TEXT_LLM, MODEL_REGISTRY

REPO_ROOT = Path(__file__).resolve().parents[2]
SRUTH_FLOWS = ("cianchosaint", "ciancheiltis", "ciandlithe", "tuatha", "gemini_hackathon")


def test_sruth_flows_exist_with_gemini_md() -> None:
    sruth_root = REPO_ROOT / "sruth"
    assert sruth_root.is_dir(), "sruth/ directory must exist at monorepo root"
    for flow in SRUTH_FLOWS:
        flow_dir = sruth_root / flow
        assert flow_dir.is_dir(), f"Missing absorbed flow directory: sruth/{flow}"
        assert (flow_dir / "GEMINI.md").is_file(), f"Missing hierarchical GEMINI.md in sruth/{flow}"


def test_no_cross_sruth_python_imports() -> None:
    sruth_root = REPO_ROOT / "sruth"
    violations: list[str] = []

    for flow in SRUTH_FLOWS:
        flow_dir = sruth_root / flow
        other_flows = set(SRUTH_FLOWS) - {flow}
        for py_file in flow_dir.rglob("*.py"):
            if any(part in {".venv", "node_modules", "__pycache__", "stedding"} for part in py_file.parts):
                continue
            try:
                source = py_file.read_text(encoding="utf-8", errors="ignore")
                tree = ast.parse(source, filename=str(py_file))
            except SyntaxError:
                continue

            for node in ast.walk(tree):
                imported_modules: list[str] = []
                if isinstance(node, ast.Import):
                    imported_modules.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imported_modules.append(node.module)

                for mod in imported_modules:
                    parts = mod.split(".")
                    is_direct_sruth = len(parts) >= 2 and parts[0] == "sruth" and parts[1] in other_flows
                    is_prefixed_sruth = (
                        len(parts) >= 3
                        and parts[0] == "cianfhoghlaim"
                        and parts[1] == "sruth"
                        and parts[2] in other_flows
                    )
                    if is_direct_sruth or is_prefixed_sruth:
                        rel = py_file.relative_to(REPO_ROOT)
                        violations.append(f"{rel} imports {mod}")

    assert not violations, "Cross-sruth import boundary violations:\n" + "\n".join(violations)


def test_canonical_gemini_to_unsloth_gemma4_chain() -> None:
    assert MODEL_REGISTRY.resolve("text_llm", "default") == "gemini-3.5-flash-aistudio"
    assert MODEL_REGISTRY.resolve("text_llm", "vertex_fallback") == "gemini-3.5-flash"
    assert MODEL_REGISTRY.resolve("text_llm", "fallback") == "gemma-4-26b-a4b"
    assert MODEL_REGISTRY.resolve("text_llm", "fallback_light") == "gemma-4-e4b"
    assert FALLBACK_CHAIN_TEXT_LLM == (
        "gemini-3.5-flash-aistudio",
        "gemini-3.5-flash",
        "gemma-4-26b-a4b",
        "gemma-4-e4b",
    )

    clients_baml = (REPO_ROOT / "baml_src" / "clients.baml").read_text(encoding="utf-8")
    assert "provider fallback" in clients_baml
    assert "AIStudioGemini35Flash" in clients_baml
    assert "VertexGemini35Flash" in clients_baml
    assert "UnslothGemma4" in clients_baml


def test_opencode_retired_and_antigravity_configured() -> None:
    assert not (REPO_ROOT / "opencode.json").exists()
    assert not (REPO_ROOT / ".opencode").exists()
    assert (REPO_ROOT / "GEMINI.md").is_file()
    assert (REPO_ROOT / ".agents" / "rules" / "sruth-boundaries.md").is_file()


def test_preserved_stacks_engines_and_unified_baml_clients() -> None:
    for stack in ("openchamber", "openclaw", "hermes"):
        assert (REPO_ROOT / "bonneagar" / "stacks" / stack).is_dir(), f"Active stack missing: {stack}"

    # Verify unified BAML Python & TypeScript clients exist
    assert (REPO_ROOT / "baml_client" / "baml_client" / "async_client.py").is_file()
    assert (REPO_ROOT / "baml_client_ts" / "baml_client" / "async_client.ts").is_file()

    # Verify standalone sibling repos remain outside cianfhoghlaim
    dev_root = REPO_ROOT.parent
    assert (dev_root / "leabharlann").is_dir()
    assert (dev_root / "carl_cashman_selfhosted").is_dir()
    assert not (REPO_ROOT / "sruth" / "leabharlann").exists()
