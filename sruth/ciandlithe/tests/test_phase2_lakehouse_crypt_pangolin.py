"""Unit & config verification tests for Phase 2 (Tasks 3.1–3.4).

Strictly isolated: parses repo YAML/SQL/Python files and mocks `rclone` runner.
NEVER reads or touches anything inside `stedding/`.
"""
from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]
CIANDLITHE_ROOT = REPO_ROOT / "sruth" / "ciandlithe"
LAKEHOUSE_DIR = REPO_ROOT / "bonneagar" / "stacks" / "lakehouse"
WORKBENCH_DIR = REPO_ROOT / "bonneagar" / "stacks" / "ciandlithe-workbench"
GDRIVE_RCLONE_PATH = (
    REPO_ROOT / "dlt_sources" / "common" / "destinations" / "gdrive_rclone.py"
)
PROVISION_GW_PATH = REPO_ROOT / "scripts" / "pangolin" / "provision_ai_gateway.py"
DEPLOYMENT_CHOICE_PATH = REPO_ROOT / "deployment-choice.yaml"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader, f"Cannot load spec for {path}"
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _load_yaml(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), f"Expected YAML mapping in {path}"
    return data


# ---------------------------------------------------------------------------
# Task 3.1: Plane 2 Lakehouse isolation
# ---------------------------------------------------------------------------
class TestTask31LakehouseIsolation:
    def test_lakehouse_blueprint_isolates_s3_and_denies_private_vault(self) -> None:
        bp = _load_yaml(LAKEHOUSE_DIR / "blueprint.yaml")
        public_res = bp.get("public-resources") or {}
        private_res = bp.get("private-resources") or {}

        assert "lakehouse-s3" not in public_res
        assert "ciandlithe-private-vault" not in public_res
        assert "lakehouse-s3" in private_res
        assert private_res["lakehouse-s3"]["full-domain"] == "s3.lakehouse.cianfhoghlaim.ie"

        # Confirm no public resource exposes ciandlithe-private-vault in its domain
        for key, cfg in public_res.items():
            full_domain = str((cfg or {}).get("full-domain", ""))
            assert "ciandlithe-private-vault" not in key
            assert "ciandlithe-private-vault" not in full_domain

        # Confirm explicit edge deny rules exist for both path and host
        deny_rules = bp.get("ingress-deny-rules") or []
        assert len(deny_rules) >= 2
        matches = [r.get("match", {}) for r in deny_rules if r.get("action") == "deny"]
        assert any(
            str(m.get("path-prefix", "")).startswith("/ciandlithe-private-vault")
            for m in matches
        )
        assert any(
            "ciandlithe-private-vault" in str(m.get("host-pattern", ""))
            for m in matches
        )

    def test_garage_init_declares_isolated_buckets_and_keys(self) -> None:
        garage_init = (LAKEHOUSE_DIR / "garage_init.py").read_text(encoding="utf-8")
        assert '"ciandlithe-private-vault"' in garage_init
        assert '"ciandlithe-osint-ni-roi"' in garage_init
        assert '"ciandlithe-vault": ("ciandlithe-private-vault",)' in garage_init
        assert '"ciandlithe-osint": ("ciandlithe-osint-ni-roi",)' in garage_init
        assert "LAKEHOUSE_EXCLUDED_BUCKETS" in garage_init

    def test_db_manifest_and_init_sql_include_private_catalog_no_planetscale(
        self,
    ) -> None:
        manifest = _load_yaml(LAKEHOUSE_DIR / "db_manifest.yaml")
        ducklake_dbs = manifest["databases"]["ducklake"]
        assert "ducklake_ciandlithe_private" in ducklake_dbs
        assert "ducklake_ciandlithe_osint" in ducklake_dbs

        isolation = manifest["catalog_isolation"]
        assert isolation["ducklake_ciandlithe_private"]["planetscale_enabled"] is False
        assert isolation["ducklake_ciandlithe_private"]["planetscale_ps5_access"] is False
        assert isolation["ducklake_ciandlithe_osint"]["planetscale_enabled"] is False

        users = {u["name"]: u for u in manifest["users"]}
        assert "ciandlithe_vault_role" in users
        assert users["ciandlithe_vault_role"]["database"] == "ducklake_ciandlithe_private"
        assert users["ciandlithe_vault_role"]["planetscale_enabled"] is False

        init_sql = (LAKEHOUSE_DIR / "init-db.sql").read_text(encoding="utf-8")
        assert "CREATE DATABASE ducklake_ciandlithe_private;" in init_sql
        assert "CREATE DATABASE ducklake_ciandlithe_osint;" in init_sql
        assert "CREATE ROLE ciandlithe_vault_role LOGIN;" in init_sql
        assert "REVOKE ALL ON DATABASE ducklake_ciandlithe_private FROM PUBLIC;" in init_sql
        assert "REVOKE ALL ON SCHEMA public FROM PUBLIC;" in init_sql
        assert "LAKEKEEPER__OIDC" in init_sql


# ---------------------------------------------------------------------------
# Task 3.2: Plane 3 rclone crypt verification
# ---------------------------------------------------------------------------
class TestTask32RcloneCrypt:
    @pytest.fixture()
    def gdrive_mod(self):
        return _load_module("test_gdrive_rclone_mod", GDRIVE_RCLONE_PATH)

    def test_is_crypt_remote_accepts_crypt_with_filename_encryption(
        self, gdrive_mod
    ) -> None:
        def fake_runner(cmd, **kwargs):
            assert cmd[:3] == ["rclone", "config", "show"]
            return SimpleNamespace(
                returncode=0,
                stdout=(
                    "[dlithe-crypt]\n"
                    "type = crypt\n"
                    "remote = gdrive:ciandlithe-vault\n"
                    "filename_encryption = standard\n"
                    "password = ***redacted***\n"
                ),
                stderr="",
            )

        assert gdrive_mod.is_crypt_remote("dlithe-crypt:", runner=fake_runner) is True
        assert gdrive_mod.is_crypt_remote("dlithe-crypt", runner=fake_runner) is True

    @pytest.mark.parametrize(
        "stdout,returncode",
        [
            ("[gdrive]\ntype = drive\n", 0),
            ("[plain-crypt]\ntype = crypt\nfilename_encryption = off\n", 0),
            ("", 1),
        ],
    )
    def test_is_crypt_remote_rejects_non_crypt_or_filename_off(
        self, gdrive_mod, stdout: str, returncode: int
    ) -> None:
        def fake_runner(cmd, **kwargs):
            return SimpleNamespace(returncode=returncode, stdout=stdout, stderr="err")

        assert gdrive_mod.is_crypt_remote("bad:", runner=fake_runner) is False

    def test_is_crypt_remote_fails_closed_on_os_error(self, gdrive_mod) -> None:
        def failing_runner(cmd, **kwargs):
            raise OSError("rclone not installed")

        assert gdrive_mod.is_crypt_remote("dlithe-crypt:", runner=failing_runner) is False

    def test_require_crypt_for_private_vault(self, gdrive_mod) -> None:
        def crypt_runner(cmd, **kwargs):
            return SimpleNamespace(
                returncode=0,
                stdout="[dlithe-crypt]\ntype = crypt\nfilename_encryption = standard\n",
                stderr="",
            )

        def drive_runner(cmd, **kwargs):
            return SimpleNamespace(
                returncode=0,
                stdout="[gdrive]\ntype = drive\n",
                stderr="",
            )

        assert (
            gdrive_mod.require_crypt_for_private_vault(
                "dlithe-crypt:cases/2026", runner=crypt_runner
            )
            == "dlithe-crypt:cases/2026"
        )
        with pytest.raises(ValueError):
            gdrive_mod.require_crypt_for_private_vault(
                "gdrive:cases/2026", runner=drive_runner
            )
        with pytest.raises(ValueError):
            gdrive_mod.require_crypt_for_private_vault(
                "/local/no-remote-prefix", runner=crypt_runner
            )

    def test_build_cryptcheck_command(self, gdrive_mod) -> None:
        cmd = gdrive_mod.build_cryptcheck_command(
            "/tmp/vault_export", "dlithe-crypt:cases/2026"
        )
        assert cmd == [
            "rclone",
            "cryptcheck",
            "/tmp/vault_export",
            "dlithe-crypt:cases/2026",
            "--one-way",
        ]


# ---------------------------------------------------------------------------
# Task 3.3: 6-file GOLD_STANDARD stack ciandlithe-workbench
# ---------------------------------------------------------------------------
class TestTask33CiandlitheWorkbenchStack:
    GOLD_STANDARD_FILES = (
        "compose.yaml",
        "sidecar.yaml",
        "secrets.env",
        "pangolin.yaml",
        "blueprint.yaml",
        ".env.example",
    )

    def test_all_six_gold_standard_files_exist(self) -> None:
        for fname in self.GOLD_STANDARD_FILES:
            assert (WORKBENCH_DIR / fname).is_file(), f"Missing {fname}"

    def test_yaml_files_parse_cleanly_and_no_public_resources(self) -> None:
        for fname in ("compose.yaml", "sidecar.yaml", "pangolin.yaml", "blueprint.yaml"):
            _load_yaml(WORKBENCH_DIR / fname)

        bp = _load_yaml(WORKBENCH_DIR / "blueprint.yaml")
        assert (bp.get("public-resources") or {}) in ({}, [])
        private_res = bp.get("private-resources") or {}
        assert "ciandlithe-workbench" in private_res
        assert "ciandlithe-notebooks" in private_res
        assert private_res["ciandlithe-workbench"]["full-domain"] == "dlithe.cianfhoghlaim.ie"
        assert private_res["ciandlithe-notebooks"]["full-domain"] == "dlithe-notebooks.cianfhoghlaim.ie"
        for res in private_res.values():
            assert res.get("sso") is True
            assert res.get("public") is False

    def test_secrets_env_uses_infisical_uris_only(self) -> None:
        lines = [
            line.strip()
            for line in (WORKBENCH_DIR / "secrets.env").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        assert len(lines) >= 5
        for line in lines:
            key, val = line.split("=", 1)
            assert key.isupper()
            assert val.startswith("infisical://"), f"Non-Infisical value for {key}"

    def test_env_example_contains_no_real_secrets(self) -> None:
        text = (WORKBENCH_DIR / ".env.example").read_text(encoding="utf-8")
        # Reject common real API key / token prefixes
        assert not re.search(r"\b(sk-|ghp_|xoxb-|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35})", text)

    def test_deployment_choice_enables_ciandlithe_workbench(self) -> None:
        dc = _load_yaml(DEPLOYMENT_CHOICE_PATH)
        assert dc["enabled_stacks"]["ciandlithe_workbench"] is True


# ---------------------------------------------------------------------------
# Task 3.4: Pangolin AI Gateway private-only ai-dlithe-vault
# ---------------------------------------------------------------------------
class TestTask34PangolinAiGateway:
    def test_ai_dlithe_vault_resource_excludes_litellm(self) -> None:
        mod = _load_module("test_provision_ai_gateway_mod", PROVISION_GW_PATH)
        resources = {r["name"]: r for r in mod.RESOURCES}
        assert "ai-dlithe-vault" in resources

        vault_res = resources["ai-dlithe-vault"]
        assert vault_res["fqdn"] == "ai-vault.cianfhoghlaim.ie"
        assert vault_res["auth"] == "client_identity"
        assert "litellm-bunchloch" not in vault_res["providers"]
        assert "unsloth-gemma4-bunchloch" in vault_res["providers"]
        assert "kev-system1-bunchloch" in vault_res["providers"]

        # No overlapping public resource on ai-vault.cianfhoghlaim.ie
        overlapping_public = [
            r
            for r in mod.RESOURCES
            if r["fqdn"] == "ai-vault.cianfhoghlaim.ie" and r["name"] != "ai-dlithe-vault"
        ]
        assert overlapping_public == []

        # Confirm the vault providers point only to local :8888 / :8892
        providers_by_slug = {p["slug"]: p for p in mod.PROVIDERS}
        assert ":8888" in providers_by_slug["unsloth-gemma4-bunchloch"]["api_base"]
        assert ":8892" in providers_by_slug["kev-system1-bunchloch"]["api_base"]
