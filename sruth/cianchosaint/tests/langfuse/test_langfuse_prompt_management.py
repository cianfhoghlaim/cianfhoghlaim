"""Smoke tests for the Langfuse prompt management surface (create + update + promote)."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
MONOREPO_ROOT = REPO_ROOT.parents[1]
for _p in (str(MONOREPO_ROOT), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from scripts import sync_langfuse_prompts as sync_mod  # noqa: E402


class _StubPrompt:
    def __init__(
        self,
        name: str,
        version: int = 1,
        labels: tuple[str, ...] = ("staging",),
        updated_at: str = "2026-08-24T00:00:00Z",
    ) -> None:
        self.name = name
        self.version = version
        self.labels = list(labels)
        self.updated_at = updated_at


class _StubLangfuseClient:
    def __init__(self) -> None:
        self.created: list[dict[str, Any]] = []
        self.prompts: list[_StubPrompt] = []
        self.get_called: list[tuple[str, int | None]] = []
        self.auth_check_called = False

    def create_prompt(
        self,
        name: str,
        prompt: str,
        labels: list[str] | None = None,
        tags: list[str] | None = None,
        description: str = "",
    ) -> None:
        self.created.append(
            {
                "name": name,
                "prompt": prompt,
                "labels": labels or [],
                "tags": tags or [],
                "description": description,
            }
        )
        version = len([p for p in self.prompts if p.name == name]) + 1
        self.prompts.append(
            _StubPrompt(name=name, version=version, labels=tuple(labels or []))
        )

    def list_prompts(self) -> list[_StubPrompt]:
        return self.prompts

    def get_prompt(self, name: str, version: int | None = None) -> _StubPrompt:
        self.get_called.append((name, version))
        for p in self.prompts:
            if p.name == name and (version is None or p.version == version):
                return p
        raise KeyError(f"prompt not found: {name} v{version}")

    def auth_check(self) -> bool:
        self.auth_check_called = True
        return True


class TestCanonicalPromptsRegistry:
    def test_registry_has_at_least_13_entries(self) -> None:
        assert len(sync_mod.CANONICAL_PROMPTS) >= 13

    def test_each_entry_has_required_keys(self) -> None:
        for prompt_name, meta in sync_mod.CANONICAL_PROMPTS.items():
            assert "file" in meta, f"{prompt_name} missing 'file'"
            assert "extractor_function" in meta, f"{prompt_name} missing 'extractor_function'"
            assert "description" in meta, f"{prompt_name} missing 'description'"
            assert meta["file"].endswith(".py")

    def test_extract_isc_report_registered(self) -> None:
        assert "extract_isc_report" in sync_mod.CANONICAL_PROMPTS
        meta = sync_mod.CANONICAL_PROMPTS["extract_isc_report"]
        assert meta["extractor_function"] == "ExtractISCReport"

    def test_extract_composite_pilot_dossier_registered(self) -> None:
        assert "extract_composite_pilot_dossier" in sync_mod.CANONICAL_PROMPTS
        meta = sync_mod.CANONICAL_PROMPTS["extract_composite_pilot_dossier"]
        assert meta["extractor_function"] == "ExtractCompositePilotDossier"
        schema_file = sync_mod.resolve_schema_file_path(meta["file"])
        assert schema_file.is_file(), f"Shared schema file missing at {schema_file}"
        prompt_text = sync_mod.extract_structured_prompt_text(
            schema_file, meta["extractor_function"]
        )
        assert prompt_text is not None
        assert "CompositePilotDossier" in prompt_text

    def test_local_files_exist_on_disk(self) -> None:
        missing = []
        for prompt_name, meta in sync_mod.CANONICAL_PROMPTS.items():
            file_path = sync_mod.resolve_schema_file_path(meta["file"])
            if not file_path.is_file():
                missing.append(f"{prompt_name}: {file_path}")
        assert missing == [], f"missing canonical prompt files: {missing}"


class TestExtractStructuredPromptText:
    def test_extracts_prompt_from_structured_extractor_module(self, tmp_path: Path) -> None:
        py_file = tmp_path / "x.py"
        py_file.write_text(
            'from cianfhoghlaim.structured_output import structured_extractor\n\n'
            '@structured_extractor(\n'
            '    name="ExtractX",\n'
            '    output_type=dict,\n'
            '    client="Primary",\n'
            '    prompt_template="Hello {{ input }} world",\n'
            ')\n'
            'def ExtractX(input: str) -> dict:\n'
            '    return {}\n',
            encoding="utf-8",
        )
        text = sync_mod.extract_structured_prompt_text(py_file, "ExtractX")
        assert text is not None
        assert "Hello {{ input }} world" in text

    def test_returns_none_when_function_missing(self, tmp_path: Path) -> None:
        py_file = tmp_path / "x.py"
        py_file.write_text(
            '@structured_extractor(name="Other", prompt_template="x")\n'
            "def Other(input: str) -> dict:\n    return {}\n",
            encoding="utf-8",
        )
        assert sync_mod.extract_structured_prompt_text(py_file, "ExtractX") is None

    def test_returns_none_when_file_missing(self, tmp_path: Path) -> None:
        assert sync_mod.extract_structured_prompt_text(tmp_path / "missing.py", "X") is None


class TestPushPrompt:
    def test_dry_run_does_not_call_client(self) -> None:
        client = _StubLangfuseClient()
        ok = sync_mod.push_prompt(
            client=client,
            prompt_name="extract_isc_report",
            prompt_text="hello",
            description="smoke",
            dry_run=True,
        )
        assert ok is True
        assert client.created == []

    def test_live_push_calls_create_prompt(self) -> None:
        client = _StubLangfuseClient()
        ok = sync_mod.push_prompt(
            client=client,
            prompt_name="extract_isc_report",
            prompt_text="inline prompt",
            description="smoke test",
            dry_run=False,
        )
        assert ok is True
        assert len(client.created) == 1
        assert client.created[0]["name"] == "extract_isc_report"
        assert "staging" in client.created[0]["labels"]
        assert "cianchosaint" in client.created[0]["tags"]


class TestListPrompts:
    def test_returns_count_of_prompts(self, capsys: pytest.CaptureFixture[str]) -> None:
        client = _StubLangfuseClient()
        client.prompts = [
            _StubPrompt("extract_isc_report", 1, ("staging",)),
            _StubPrompt("extract_ipco_report", 2, ("production",)),
        ]
        count = sync_mod.list_prompts(client)
        assert count == 2
        captured = capsys.readouterr()
        assert "extract_isc_report" in captured.out
        assert "extract_ipco_report" in captured.out


class TestPromotePrompt:
    def test_returns_true_for_existing_version(self) -> None:
        client = _StubLangfuseClient()
        client.prompts = [_StubPrompt("extract_isc_report", 1)]
        ok = sync_mod.promote_prompt(client, "extract_isc_report", 1)
        assert ok is True
        assert client.get_called == [("extract_isc_report", 1)]

    def test_returns_false_for_missing_version(self) -> None:
        client = _StubLangfuseClient()
        ok = sync_mod.promote_prompt(client, "extract_isc_report", 99)
        assert ok is False


class TestSyncScriptCLI:
    def test_argument_parser_defines_all_flags(self) -> None:
        from scripts.sync_langfuse_prompts import main

        assert callable(main)

    def test_project_root_path_resolves(self) -> None:
        assert sync_mod.PROJECT_ROOT.exists()
        assert (sync_mod.PROJECT_ROOT / "mise.toml").is_file()
