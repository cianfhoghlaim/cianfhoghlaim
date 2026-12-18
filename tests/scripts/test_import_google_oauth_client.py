"""Unit tests for scripts/import_google_oauth_client.py and auth_doctor rclone probe."""
from __future__ import annotations

import json
import stat
from pathlib import Path

import pytest

from scripts.deep_research.auth_doctor import _probe_rclone_gdrive_remote
from scripts.import_google_oauth_client import (
    configure_rclone_remote,
    discover_latest_downloaded_oauth_json,
    main,
    parse_google_oauth_json,
    probe_rclone_gdrive_remote,
    write_secure_oauth_file,
)

SAMPLE_DESKTOP_JSON = json.dumps(
    {
        "installed": {
            "client_id": "1234567890-abcdef.apps.googleusercontent.com",
            "project_id": "sample-gcp-project",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "client_secret": "GOCSPX-synthetic-test-secret-value",
        }
    }
)

SAMPLE_WEB_JSON = json.dumps(
    {
        "web": {
            "client_id": "9876543210-zyxwvu.apps.googleusercontent.com",
            "project_id": "sample-web-project",
            "client_secret": "GOCSPX-synthetic-web-secret",
        }
    }
)


def test_parse_desktop_and_web_oauth_json() -> None:
    desktop = parse_google_oauth_json(SAMPLE_DESKTOP_JSON)
    assert desktop.client_type == "installed"
    assert desktop.client_id == "1234567890-abcdef.apps.googleusercontent.com"
    assert desktop.client_secret == "GOCSPX-synthetic-test-secret-value"
    assert desktop.project_id == "sample-gcp-project"

    web = parse_google_oauth_json(SAMPLE_WEB_JSON)
    assert web.client_type == "web"
    assert web.client_id.endswith(".apps.googleusercontent.com")


def test_parse_rejects_invalid_payloads() -> None:
    with pytest.raises(ValueError, match="Invalid JSON"):
        parse_google_oauth_json("not json")
    with pytest.raises(ValueError, match="'installed'"):
        parse_google_oauth_json(json.dumps({"other": {}}))
    with pytest.raises(ValueError, match="client_id"):
        parse_google_oauth_json(json.dumps({"installed": {"client_id": "bad", "client_secret": "x"}}))


def test_write_secure_oauth_file_sets_0600_permissions(tmp_path: Path) -> None:
    dest = tmp_path / "credentials" / "gdrive_oauth_client.json"
    written = write_secure_oauth_file(SAMPLE_DESKTOP_JSON, dest)
    assert written == dest
    mode = stat.S_IMODE(dest.stat().st_mode)
    assert mode == 0o600
    assert json.loads(dest.read_text(encoding="utf-8"))["installed"]["project_id"] == "sample-gcp-project"


def test_discover_latest_downloaded_oauth_json(tmp_path: Path) -> None:
    assert discover_latest_downloaded_oauth_json(tmp_path) is None
    older = tmp_path / "client_secret_old.json"
    newer = tmp_path / "client_secret_new.json"
    older.write_text(SAMPLE_DESKTOP_JSON, encoding="utf-8")
    newer.write_text(SAMPLE_WEB_JSON, encoding="utf-8")
    # Ensure deterministic mtime ordering
    import os

    os.utime(older, (1_700_000_000, 1_700_000_000))
    os.utime(newer, (1_700_000_100, 1_700_000_100))
    assert discover_latest_downloaded_oauth_json(tmp_path) == newer


def test_import_cli_never_leaks_client_secret(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    src = tmp_path / "client_secret_test.json"
    src.write_text(SAMPLE_DESKTOP_JSON, encoding="utf-8")
    dest = tmp_path / "out" / "gdrive_oauth_client.json"

    rc = main(["import", "--json-path", str(src), "--dest", str(dest), "--skip-infisical"])
    assert rc == 0
    captured = capsys.readouterr()
    assert "GOCSPX-synthetic-test-secret-value" not in captured.out
    assert "GOCSPX-synthetic-test-secret-value" not in captured.err
    payload = json.loads(captured.out)
    assert payload["ok"] is True
    assert payload["mode_octal"] == "0o600"
    assert payload["client_secret_len"] == len("GOCSPX-synthetic-test-secret-value")


def test_show_local_refuses_non_tty(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    dest = tmp_path / "gdrive_oauth_client.json"
    dest.write_text(SAMPLE_DESKTOP_JSON, encoding="utf-8")
    monkeypatch.setattr("sys.stdout.isatty", lambda: False)

    rc = main(["show-local", "--dest", str(dest)])
    assert rc == 2
    captured = capsys.readouterr()
    assert "GOCSPX-synthetic-test-secret-value" not in captured.out
    assert "GOCSPX-synthetic-test-secret-value" not in captured.err
    assert "Refusing to print raw OAuth secrets" in captured.err


def test_probe_rclone_gdrive_remote(tmp_path: Path) -> None:
    missing = tmp_path / "rclone.conf"
    res_missing = probe_rclone_gdrive_remote(missing)
    assert res_missing["config_exists"] is False
    assert res_missing["remote_configured"] is False

    conf_default = tmp_path / "rclone_default.conf"
    conf_default.write_text("[gdrive]\ntype = drive\nscope = drive\n", encoding="utf-8")
    res_default = _probe_rclone_gdrive_remote(conf_default)
    assert res_default["remote_configured"] is True
    assert res_default["has_custom_client_id"] is False

    conf_custom = tmp_path / "rclone_custom.conf"
    conf_custom.write_text(
        "[gdrive]\ntype = drive\nclient_id = 123.apps.googleusercontent.com\nclient_secret = GOCSPX-xyz\n",
        encoding="utf-8",
    )
    res_custom = _probe_rclone_gdrive_remote(conf_custom)
    assert res_custom["remote_configured"] is True
    assert res_custom["has_custom_client_id"] is True
    assert res_custom["has_custom_client_secret"] is True
    assert "GOCSPX-xyz" not in json.dumps(res_custom)


def test_configure_rclone_remote_idempotent_and_zero_leak(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    parsed = parse_google_oauth_json(SAMPLE_DESKTOP_JSON)
    rclone_conf = tmp_path / "rclone" / "rclone.conf"
    calls: list[list[str]] = []

    class FakeProc:
        def __init__(self, returncode: int, stdout: str = "", stderr: str = "") -> None:
            self.returncode = returncode
            self.stdout = stdout
            self.stderr = stderr

    def fake_run(cmd: list[str], **_kwargs: object) -> FakeProc:
        calls.append(cmd)
        if cmd[1:3] == ["config", "create"]:
            rclone_conf.parent.mkdir(parents=True, exist_ok=True)
            rclone_conf.write_text(
                f"[gdrive]\ntype = drive\nclient_id = {parsed.client_id}\n"
                f"client_secret = {parsed.client_secret}\nscope = drive\n",
                encoding="utf-8",
            )
            # Simulate rclone printing sensitive config block to stdout
            return FakeProc(0, stdout=f"client_secret = {parsed.client_secret}\ntoken = secret-token\n")
        if cmd[1] == "about":
            return FakeProc(0, stdout=json.dumps({"total": 20_000_000_000_000, "used": 1_000}))
        return FakeProc(0)

    monkeypatch.setattr("shutil.which", lambda name: "/opt/homebrew/bin/rclone" if name == "rclone" else None)
    monkeypatch.setattr("subprocess.run", fake_run)

    res = configure_rclone_remote(parsed, rclone_conf_path=rclone_conf)
    assert res["ok"] is True
    assert res["action"] == "create"
    assert res["config_mode_octal"] == "0o600"
    assert res["rclone"]["has_custom_client_id"] is True
    assert res["quota_bytes"]["total"] == 20_000_000_000_000
    serialized = json.dumps(res)
    assert parsed.client_secret not in serialized
    assert "secret-token" not in serialized

    # Second call should take the idempotent 'update' path
    res2 = configure_rclone_remote(parsed, rclone_conf_path=rclone_conf)
    assert res2["ok"] is True
    assert res2["action"] == "update"

