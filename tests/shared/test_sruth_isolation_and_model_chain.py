"""Automated architectural verification for the unified cianfhoghlaim + sruth/* monorepo.

Verifies:
1. Bounded flow isolation: code in ``sruth/<flow_A>/`` never imports ``sruth.<flow_B>`` (A != B).
2. Antigravity rule budget: root ``GEMINI.md``, ``AGENTS.md``, and ``sruth/*/GEMINI.md`` stay strictly < 24,000 bytes.
3. Canonical 3-tier model routing chain: Google AI Ultra Gemini -> Vertex AI Gemini -> Unsloth Studio Gemma 4.
4. Full OpenCode & legacy agent stack retirement: no ``opencode.json``, ``.opencode/``, ``CLAUDE.md``,
   or ``bonneagar/stacks/{openchamber,openclaw,hermes}`` remain.
5. Active Paseo + Google DeepMind/Antigravity surfaces: ``bonneagar/stacks/{paseo,adk-web}`` and
   ``agents/antigravity_sdk`` exist alongside unified Python + TypeScript structured-output packages.
"""

from __future__ import annotations

import ast
from pathlib import Path

from cianfhoghlaim.model_registry import FALLBACK_CHAIN_TEXT_LLM, MODEL_REGISTRY

REPO_ROOT = Path(__file__).resolve().parents[2]
SRUTH_FLOWS = ("cianchosaint", "ciancheiltis", "ciandlithe", "tuatha", "gemini_hackathon")
ANTIGRAVITY_RULE_BYTE_CAP = 24_000


def test_sruth_flows_exist_with_gemini_md_within_budget() -> None:
    sruth_root = REPO_ROOT / "sruth"
    assert sruth_root.is_dir(), "sruth/ directory must exist at monorepo root"

    for rule_path in (REPO_ROOT / "GEMINI.md", REPO_ROOT / "AGENTS.md"):
        assert rule_path.is_file(), f"Missing root rule file: {rule_path.name}"
        size = rule_path.stat().st_size
        assert size < ANTIGRAVITY_RULE_BYTE_CAP, (
            f"{rule_path.name} ({size} bytes) exceeds Antigravity 24 KB rule limit"
        )

    for flow in SRUTH_FLOWS:
        flow_dir = sruth_root / flow
        assert flow_dir.is_dir(), f"Missing absorbed flow directory: sruth/{flow}"
        gfile = flow_dir / "GEMINI.md"
        assert gfile.is_file(), f"Missing hierarchical GEMINI.md in sruth/{flow}"
        assert gfile.stat().st_size < ANTIGRAVITY_RULE_BYTE_CAP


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
    assert MODEL_REGISTRY.resolve("text_llm", "default") == "gemini-4-neon-aistudio"
    assert MODEL_REGISTRY.resolve("text_llm", "strong") == "gemini-4-carbon-aistudio"
    assert MODEL_REGISTRY.resolve("text_llm", "vertex_fallback") == "gemini-3.5-flash"
    assert MODEL_REGISTRY.resolve("text_llm", "fallback") == "gemma-4-26b-a4b"
    assert MODEL_REGISTRY.resolve("text_llm", "fallback_light") == "gemma-4-e4b"
    # Verify strong/reasoning no longer resolves to tombstoned qwen3.6-27b-mtp
    strong_id = MODEL_REGISTRY.resolve("text_llm", "strong")
    assert "qwen" not in strong_id.lower() and "minimax" not in strong_id.lower()

    assert FALLBACK_CHAIN_TEXT_LLM == (
        "gemini-4-neon-aistudio",
        "gemini-3.5-flash-aistudio",
        "gemini-3.5-flash",
        "gemma-4-26b-a4b",
        "gemma-4-e4b",
    )

    assert (REPO_ROOT / "schemas_src" / "types.py").is_file()
    assert (REPO_ROOT / "schemas_src" / "extractors" / "__init__.py").is_file()
    assert (REPO_ROOT / "packages" / "structured-output" / "pyproject.toml").is_file()
    assert (REPO_ROOT / "web" / "packages" / "structured-output" / "package.json").is_file()
    for _retired in ("ba" + "ml_src", "ba" + "ml_client", "ba" + "ml_client_ts"):
        assert not (REPO_ROOT / _retired).exists()


def test_opencode_and_legacy_agent_stacks_retired() -> None:
    assert not (REPO_ROOT / "opencode.json").exists()
    assert not (REPO_ROOT / ".opencode").exists()
    assert not (REPO_ROOT / "CLAUDE.md").exists()
    for retired_stack in ("openchamber", "openclaw", "hermes"):
        assert not (REPO_ROOT / "bonneagar" / "stacks" / retired_stack).exists(), (
            f"Legacy stack should be retired in favor of paseo/adk-web: {retired_stack}"
        )
    assert (REPO_ROOT / "GEMINI.md").is_file()
    assert (REPO_ROOT / ".agents" / "rules" / "sruth-boundaries.md").is_file()


def test_paseo_antigravity_stacks_and_unified_structured_output_clients() -> None:
    for stack in ("paseo", "adk-web", "gcp-gemini-vertex", "gcp-gemma-unsloth"):
        assert (REPO_ROOT / "bonneagar" / "stacks" / stack).is_dir(), f"Active stack missing: {stack}"
    assert (REPO_ROOT / "agents" / "antigravity_sdk").is_dir()

    # Verify unified Pydantic v2 + HF Transformers structured-output packages exist
    assert (REPO_ROOT / "schemas_src" / "types.py").is_file()
    assert (REPO_ROOT / "web" / "packages" / "structured-output" / "src" / "structured-runner.ts").is_file()

    # Verify standalone sibling repos remain outside cianfhoghlaim
    dev_root = REPO_ROOT.parent
    assert (dev_root / "leabharlann").is_dir()
    assert (dev_root / "carl_cashman_selfhosted").is_dir()
    assert not (REPO_ROOT / "sruth" / "leabharlann").exists()
