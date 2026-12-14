"""Foundry (``forge test``) runner wrapper for Soulbound credential contracts."""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
from typing import Any

from pydantic import BaseModel, Field


class FoundryTestResult(BaseModel):
    """Structured output from executing ``forge test``."""

    forge_available: bool
    command: list[str]
    contracts_dir: str
    return_code: int
    passed: bool
    passed_count: int = 0
    failed_count: int = 0
    stdout: str = ""
    stderr: str = ""
    raw_json: dict[str, Any] | None = None
    notes: list[str] = Field(default_factory=list)


def find_forge_binary(explicit_path: str | None = None) -> str | None:
    """Locate the Foundry ``forge`` binary on ``PATH`` or ``~/.foundry/bin``."""
    if explicit_path:
        candidate = pathlib.Path(explicit_path).expanduser()
        return str(candidate) if candidate.is_file() else None

    found = shutil.which("forge")
    if found:
        return found

    default_home = pathlib.Path.home() / ".foundry" / "bin" / "forge"
    if default_home.is_file():
        return str(default_home)
    return None


def _build_forge_command(
    forge_bin: str,
    *,
    match_contract: str | None = None,
    match_test: str | None = None,
    json_output: bool = True,
) -> list[str]:
    cmd = [forge_bin, "test"]
    if json_output:
        cmd.append("--json")
    if match_contract:
        cmd.extend(["--match-contract", match_contract])
    if match_test:
        cmd.extend(["--match-test", match_test])
    return cmd


def _count_forge_json_results(payload: dict[str, Any]) -> tuple[int, int]:
    passed = 0
    failed = 0
    for suite in payload.values():
        if not isinstance(suite, dict):
            continue
        test_results = suite.get("test_results")
        if not isinstance(test_results, dict):
            continue
        for entry in test_results.values():
            if not isinstance(entry, dict):
                continue
            status = str(entry.get("status", "")).lower()
            if status == "success":
                passed += 1
            elif status:
                failed += 1
    return passed, failed


def run_foundry_tests(
    contracts_dir: str | pathlib.Path,
    *,
    match_contract: str | None = None,
    match_test: str | None = None,
    timeout_seconds: int = 120,
    forge_bin: str | None = None,
    dry_run: bool = False,
) -> FoundryTestResult:
    """Run ``forge test`` in ``contracts_dir`` and return a structured result.

    If ``forge`` is not installed on the host, returns ``forge_available=False``
    with actionable install guidance instead of raising ``FileNotFoundError``.
    """
    root = pathlib.Path(contracts_dir).expanduser().resolve()
    resolved_forge = find_forge_binary(forge_bin)
    cmd = _build_forge_command(
        resolved_forge or "forge",
        match_contract=match_contract,
        match_test=match_test,
        json_output=True,
    )

    if not root.exists():
        return FoundryTestResult(
            forge_available=resolved_forge is not None,
            command=cmd,
            contracts_dir=str(root),
            return_code=2,
            passed=False,
            notes=[f"contracts_dir does not exist: {root}"],
        )

    if dry_run:
        return FoundryTestResult(
            forge_available=resolved_forge is not None,
            command=cmd,
            contracts_dir=str(root),
            return_code=0,
            passed=True,
            notes=["dry_run=True; forge command constructed without executing"],
        )

    if resolved_forge is None:
        return FoundryTestResult(
            forge_available=False,
            command=cmd,
            contracts_dir=str(root),
            return_code=127,
            passed=False,
            notes=[
                "Foundry `forge` binary not found on PATH or ~/.foundry/bin/forge. "
                "Install via `curl -L https://foundry.paradigm.xyz | bash && foundryup`."
            ],
        )

    proc = subprocess.run(
        cmd,
        cwd=str(root),
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
        check=False,
    )

    raw_json: dict[str, Any] | None = None
    passed_count = 0
    failed_count = 0
    if proc.stdout.strip():
        try:
            parsed = json.loads(proc.stdout)
            if isinstance(parsed, dict):
                raw_json = parsed
                passed_count, failed_count = _count_forge_json_results(parsed)
        except json.JSONDecodeError:
            raw_json = None

    return FoundryTestResult(
        forge_available=True,
        command=cmd,
        contracts_dir=str(root),
        return_code=proc.returncode,
        passed=proc.returncode == 0 and failed_count == 0,
        passed_count=passed_count,
        failed_count=failed_count,
        stdout=proc.stdout,
        stderr=proc.stderr,
        raw_json=raw_json,
    )
