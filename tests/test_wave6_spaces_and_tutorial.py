"""Offline Wave 6 verification tests (Epic-16: HF Spaces CI/CD, Equivalency Bridge, 8-Step Tutorial)."""

from __future__ import annotations

import ast
import importlib.util
import json
import py_compile
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "spaces-sync.yml"
PUBLISH_CLI_PATH = REPO_ROOT / "scripts" / "ci" / "publish_hf_space.py"
EQUIVALENCY_PATH = (
    REPO_ROOT / "sruth" / "gemini_hackathon" / "gemini_hackathon" / "equivalency_bridge.py"
)
TUTORIAL_DIR = REPO_ROOT / "notebooks" / "tutorial"

EXPECTED_TUTORIAL_NOTEBOOKS: tuple[str, ...] = (
    "01_overview_and_architecture.py",
    "02_dlt_cache_first_ingestion.py",
    "03_lazypdf_and_structured_extraction.py",
    "04_cocoindex_1_4_incremental_indexing.py",
    "05_hybrid_rrf_and_leabharlann.py",
    "06_adk_agents_and_orpc_auto_mcp.py",
    "07_a2ui_portfolio_and_soulbound_x402.py",
    "08_pangolin_zero_trust_and_hf_spaces.py",
)


def _load_module(module_name: str, file_path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _write_valid_space(base_dir: Path, sdk: str) -> Path:
    space_dir = base_dir / f"demo_{sdk}"
    space_dir.mkdir(parents=True, exist_ok=True)
    readme = f"---\ntitle: Demo {sdk.title()} Space\nsdk: {sdk}\n---\n\n# Demo\n"
    (space_dir / "README.md").write_text(readme, encoding="utf-8")
    if sdk == "gradio":
        (space_dir / "app.py").write_text("print('hello gradio')\n", encoding="utf-8")
        (space_dir / "requirements.txt").write_text("gradio>=5.0\n", encoding="utf-8")
    elif sdk == "docker":
        (space_dir / "Dockerfile").write_text("FROM python:3.12-slim\n", encoding="utf-8")
    elif sdk == "static":
        (space_dir / "index.html").write_text("<!doctype html><h1>Demo</h1>\n", encoding="utf-8")
    return space_dir


# ---------------------------------------------------------------------------
# 1. Reusable GitHub Actions workflow (.github/workflows/spaces-sync.yml)
# ---------------------------------------------------------------------------


def test_spaces_sync_workflow_yaml_and_sdks() -> None:
    assert WORKFLOW_PATH.is_file(), f"Missing {WORKFLOW_PATH}"
    data = yaml.safe_load(WORKFLOW_PATH.read_text(encoding="utf-8"))
    assert isinstance(data, dict)

    # PyYAML 1.1 parses bare `on:` as boolean True
    triggers = data.get("on", data.get(True))
    assert isinstance(triggers, dict)
    assert "workflow_call" in triggers

    wc = triggers["workflow_call"]
    inputs = wc["inputs"]
    for required_input in ("space_dir", "space_slug", "sdk", "dry_run"):
        assert required_input in inputs

    jobs = data["jobs"]
    for job_name in ("preflight", "sync-gradio", "sync-docker", "sync-static"):
        assert job_name in jobs

    raw_text = WORKFLOW_PATH.read_text(encoding="utf-8")
    assert "scripts/ci/publish_hf_space.py" in raw_text
    assert "gradio" in raw_text and "docker" in raw_text and "static" in raw_text


# ---------------------------------------------------------------------------
# 2. publish_hf_space.py preflight, front-matter, and secret/stedding blocklist
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("sdk", ["gradio", "docker", "static"])
def test_publish_hf_space_dry_run_valid_sdks(tmp_path: Path, sdk: str) -> None:
    pub = _load_module("publish_hf_space_test", PUBLISH_CLI_PATH)
    space_dir = _write_valid_space(tmp_path, sdk)
    # .env.example must be allowed
    (space_dir / ".env.example").write_text("LITELLM_URL=https://ai.cianfhoghlaim.ie\n", encoding="utf-8")

    report = pub.preflight_space(
        space_dir=space_dir,
        space_slug=f"demo-{sdk}",
        sdk=sdk,
        dry_run=True,
    )
    assert report.ok is True, f"Unexpected preflight errors: {report.errors}"
    assert report.blocked_files == []
    assert report.secret_hits == []

    rc = pub.main(
        [
            "--space-dir",
            str(space_dir),
            "--space-slug",
            f"demo-{sdk}",
            "--sdk",
            sdk,
            "--dry-run",
            "--json",
        ]
    )
    assert rc == 0


def test_publish_hf_space_blocks_stedding_and_env_and_secrets(tmp_path: Path) -> None:
    pub = _load_module("publish_hf_space_block_test", PUBLISH_CLI_PATH)

    # Case A: stedding/ directory inside space
    s_stedding = _write_valid_space(tmp_path / "a", "gradio")
    (s_stedding / "stedding" / "identity").mkdir(parents=True)
    (s_stedding / "stedding" / "identity" / "vault.txt").write_text("private", encoding="utf-8")
    rep_stedding = pub.preflight_space(s_stedding, "demo-a", "gradio", dry_run=True)
    assert rep_stedding.ok is False
    assert any("stedding" in item for item in rep_stedding.blocked_files)

    # Case B: .env file inside space
    s_env = _write_valid_space(tmp_path / "b", "gradio")
    (s_env / ".env").write_text("API_KEY=supersecret\n", encoding="utf-8")
    rep_env = pub.preflight_space(s_env, "demo-b", "gradio", dry_run=True)
    assert rep_env.ok is False
    assert any(".env" in item for item in rep_env.blocked_files)

    # Case C: hardcoded Hugging Face token in app.py
    s_tok = _write_valid_space(tmp_path / "c", "gradio")
    (s_tok / "app.py").write_text(
        'TOKEN = "hf_AbCdEfGhIjKlMnOpQrStUvWxYz123456"\n',
        encoding="utf-8",
    )
    rep_tok = pub.preflight_space(s_tok, "demo-c", "gradio", dry_run=True)
    assert rep_tok.ok is False
    assert len(rep_tok.secret_hits) >= 1

    # CLI must exit non-zero when blocked
    rc = pub.main(["--space-dir", str(s_env), "--space-slug", "demo-b", "--sdk", "gradio", "--dry-run"])
    assert rc == 1


def test_publish_hf_space_rejects_mismatched_frontmatter_sdk(tmp_path: Path) -> None:
    pub = _load_module("publish_hf_space_fm_test", PUBLISH_CLI_PATH)
    space_dir = _write_valid_space(tmp_path, "gradio")
    report = pub.preflight_space(space_dir, "demo-mismatch", "docker", dry_run=True)
    assert report.ok is False
    assert any("does not match" in err for err in report.errors)


# ---------------------------------------------------------------------------
# 3. Cross-jurisdiction British Isles Equivalency Bridge + Pedagogy Overlay
# ---------------------------------------------------------------------------


def test_equivalency_bridge_five_jurisdictions_and_pedagogy_overlay() -> None:
    eq = _load_module("equivalency_bridge_test", EQUIVALENCY_PATH)
    graph = eq.build_equivalency_graph()

    jur_codes = {j.code for j in graph.jurisdictions}
    assert jur_codes == {"IE_NCCA", "NI_CCEA", "EN_NCCE", "SC_SQA", "WL_WJEC"}

    node_jurs = {n.jurisdiction for n in graph.nodes}
    assert node_jurs == {"IE_NCCA", "NI_CCEA", "EN_NCCE", "SC_SQA", "WL_WJEC"}
    assert len(graph.edges) >= 8

    # Deterministic JSON serialization
    j1 = graph.to_json()
    j2 = eq.build_equivalency_graph().to_json()
    assert j1 == j2
    parsed = json.loads(j1)
    assert len(parsed["pedagogy_rubric"]) == 5
    assert "aigne_pedagogy_brief.md" in parsed["pedagogy_brief_source"]
    assert len(parsed["pedagogy_overlays"]) == len(graph.nodes)

    # Mermaid output
    mermaid = graph.to_mermaid()
    assert mermaid.startswith("flowchart LR\n")
    for code in jur_codes:
        assert f"subgraph {code}" in mermaid

    # A2UI payload + find_equivalents
    payload = graph.to_a2ui_payload()
    assert payload["component"] == "CurriculumEquivalencyBridge"
    assert payload["jurisdiction_count"] == 5

    equivalents = eq.find_equivalents(graph, "ie_ncca_cs_lc_hl")
    peer_jurs = {item["peer_jurisdiction"] for item in equivalents}
    assert "EN_NCCE" in peer_jurs
    assert "NI_CCEA" in peer_jurs


# ---------------------------------------------------------------------------
# 4. 8-Step Reactive LLM-Zoomcamp Marimo Tutorial Notebooks
# ---------------------------------------------------------------------------


def test_eight_tutorial_notebooks_compile_and_have_marimo_cells() -> None:
    assert TUTORIAL_DIR.is_dir(), f"Missing {TUTORIAL_DIR}"

    for idx, filename in enumerate(EXPECTED_TUTORIAL_NOTEBOOKS, start=1):
        nb_path = TUTORIAL_DIR / filename
        assert nb_path.is_file(), f"Missing tutorial notebook: {nb_path}"

        # 1. Valid Python compilation
        py_compile.compile(str(nb_path), doraise=True)

        source = nb_path.read_text(encoding="utf-8")
        # 2. PEP 723 inline script metadata + marimo app + @app.cell
        assert "# /// script" in source, f"{filename} missing PEP 723 metadata block"
        assert "marimo.App(" in source, f"{filename} missing marimo.App"
        assert "@app.cell" in source, f"{filename} missing @app.cell decorator"

        # 3. Verify AST has >= 3 @app.cell functions and correct chaining metadata
        tree = ast.parse(source, filename=str(nb_path))
        cell_count = sum(
            1
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef)
            and any(
                isinstance(dec, ast.Attribute) and dec.attr == "cell"
                for dec in node.decorator_list
            )
        )
        assert cell_count >= 3, f"{filename} has only {cell_count} @app.cell functions"
        assert f'"step": {idx}' in source, f"{filename} missing TUTORIAL_STEP step={idx}"
        if idx < len(EXPECTED_TUTORIAL_NOTEBOOKS):
            next_name = EXPECTED_TUTORIAL_NOTEBOOKS[idx]
            assert next_name in source, f"{filename} does not chain forward to {next_name}"
