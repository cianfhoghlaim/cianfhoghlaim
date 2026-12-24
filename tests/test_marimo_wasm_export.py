"""Offline unit tests for scripts/marimo_wasm_export.py."""

from __future__ import annotations

import builtins
import json
import subprocess
from pathlib import Path
from typing import Any

from scripts import marimo_wasm_export as exporter


def test_docstring_references_cianfhoghlaim_nua() -> None:
    doc = exporter.__doc__ or ""
    assert "web/apps/cianfhoghlaim-nua/public/notebooks/" in doc
    assert "cianfhoghlaim-web" not in doc


def test_sanitize_guards_canonical_dependencies_without_breaking_runtime(
    monkeypatch: Any,
) -> None:
    source = (
        "from notebooks._shared._pep723_template import CANONICAL_DEPENDENCIES  # template\n"
        "import math\n"
        "VALUE = len(CANONICAL_DEPENDENCIES) + math.floor(3.2)\n"
    )
    sanitized = exporter.sanitize_notebook_for_wasm(source)
    assert "try:" in sanitized
    assert "except ImportError:" in sanitized
    assert "CANONICAL_DEPENDENCIES = []" in sanitized
    assert "# template" in sanitized

    real_import = builtins.__import__

    def _block_notebooks(name: str, *args: Any, **kwargs: Any) -> Any:
        if name == "notebooks" or name.startswith("notebooks."):
            raise ModuleNotFoundError("No module named 'notebooks'")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _block_notebooks)
    ns: dict[str, Any] = {}
    exec(sanitized, ns)
    assert ns["CANONICAL_DEPENDENCIES"] == []
    assert ns["VALUE"] == 3


def test_sanitize_leaves_unrelated_source_unchanged() -> None:
    source = "import marimo\napp = marimo.App()\n"
    assert exporter.sanitize_notebook_for_wasm(source) == source


def test_export_uses_sanitized_temp_copy_and_preserves_source(
    tmp_path: Path,
    monkeypatch: Any,
) -> None:
    original = (
        "from notebooks._shared._pep723_template import CANONICAL_DEPENDENCIES\n"
        "import marimo\n"
        "app = marimo.App()\n"
    )
    nb_path = tmp_path / "sample_dashboard.py"
    nb_path.write_text(original, encoding="utf-8")
    out_root = tmp_path / "out"

    seen: dict[str, Any] = {}

    monkeypatch.setattr(exporter.shutil, "which", lambda _name: "/usr/bin/marimo")

    def _fake_run(cmd: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        passed_path = Path(cmd[3])
        seen["passed_path"] = passed_path
        seen["sanitized_text"] = passed_path.read_text(encoding="utf-8")
        wasm_dir = Path(cmd[5])
        wasm_dir.mkdir(parents=True, exist_ok=True)
        (wasm_dir / "index.html").write_text("<html>ok</html>", encoding="utf-8")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(exporter.subprocess, "run", _fake_run)

    manifest = exporter.export_notebook_to_wasm(nb_path, out_root)

    assert manifest["real_export"] is True
    assert manifest["bundle_size_kb"] > 0
    assert seen["passed_path"] != nb_path
    assert "except ImportError:" in seen["sanitized_text"]
    assert nb_path.read_text(encoding="utf-8") == original
    assert json.loads((out_root / "sample_dashboard" / "manifest.json").read_text())["real_export"] is True
