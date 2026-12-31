"""Unit tests for Cianfhoghlaim Multi-Provider Locket Shim v0.4.0.

Verifies scheme-routed parsing, rendering, ordered failover (`infisical -> openbao`),
and zero-plaintext provider diagnostics across all 5 Locket backends:
  1. Infisical (`infisical://`)
  2. OpenBao / HashiCorp Vault (`openbao://`, `vault://`)
  3. Bitwarden Secrets Manager (`bws://`, `bw://`)
  4. 1Password Connect (`op://` via REST API)
  5. 1Password Service Accounts (`op://` via `op read` subprocess)
"""

from __future__ import annotations

import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SHIM_PATH = REPO_ROOT / "bonneagar" / "locket-shim" / "cianfhoghlaim-locket-shim.py"


def _load_shim():
    spec = importlib.util.spec_from_file_location("cianfhoghlaim_locket_shim", SHIM_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    import sys

    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class _MockMultiVaultHandler(BaseHTTPRequestHandler):
    """In-memory mock server speaking Infisical v4, OpenBao KV v2 + AppRole, Bitwarden SM bridge, and 1Password Connect."""

    fail_infisical: bool = False

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _send_json(self, code: int, payload: Any) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self) -> None:  # noqa: N802
        if self.path == "/api/v1/auth/universal-auth/login":
            if self.fail_infisical:
                self._send_json(503, {"error": "maintenance"})
                return
            self._send_json(200, {"accessToken": "inf-tok-123"})
            return
        if self.path == "/v1/auth/approle/login":
            self._send_json(200, {"auth": {"client_token": "bao-tok-456"}})
            return
        if self.path == "/v1/auth/jwt/login":
            self._send_json(200, {"auth": {"client_token": "bao-jwt-789"}})
            return
        self._send_json(404, {})

    def do_GET(self) -> None:  # noqa: N802
        # 1. Infisical v4
        if self.path.startswith("/api/v4/secrets/"):
            if self.fail_infisical:
                self._send_json(503, {"error": "down"})
                return
            key_part = self.path.split("/api/v4/secrets/", 1)[1].split("?", 1)[0]
            self._send_json(200, {"secret": {"secretValue": f"infisical-val-{key_part}"}})
            return

        # 2. OpenBao KV v2
        if self.path.startswith("/v1/secret/data/"):
            path_part = self.path.split("/v1/secret/data/", 1)[1]
            self._send_json(
                200,
                {
                    "data": {
                        "data": {
                            "transit_key": f"openbao-transit-{path_part}",
                            "server_secret": f"openbao-failover-{path_part}",
                        }
                    }
                },
            )
            return

        # 3. Bitwarden SM HTTP bridge
        if self.path == "/v1/projects/partner-proj/secrets/webhook_hmac":
            self._send_json(200, {"key": "webhook_hmac", "value": "bws-hmac-verified"})
            return

        # 4. 1Password Connect REST API
        if self.path == "/v1/vaults":
            self._send_json(200, [{"id": "vlt-001", "name": "SharedInfra"}])
            return
        if self.path.startswith("/v1/vaults/vlt-001/items?filter="):
            self._send_json(200, [{"id": "itm-001", "title": "PangolinEdge"}])
            return
        if self.path == "/v1/vaults/vlt-001/items/itm-001":
            self._send_json(
                200,
                {
                    "id": "itm-001",
                    "fields": [{"id": "fld-1", "label": "mtls_pin", "value": "op-connect-pin-99"}],
                },
            )
            return

        self._send_json(404, {})


@pytest.fixture()
def mock_vault_url():
    _MockMultiVaultHandler.fail_infisical = False
    srv = HTTPServer(("127.0.0.1", 0), _MockMultiVaultHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        srv.shutdown()
        srv.server_close()


def test_parse_multi_refs_all_five_schemes():
    shim = _load_shim()
    tpl = "\n".join(
        [
            "# Commented out op://Ignored/Item/Field",
            "A=infisical://dev-baile/pangolin/server_secret",
            "B=openbao://secret/bonneagar/step-ca#transit_key",
            "C=vault://secret/data/komodo#webhook",
            "D=bws://partner-proj/webhook_hmac",
            "E=op://SharedInfra/PangolinEdge/mtls_pin",
            "F={{ op://Mordin/TestKey/private key }}",
        ]
    )
    refs = shim.parse_multi_refs(tpl)
    assert [r.scheme for r in refs] == ["infisical", "openbao", "vault", "bws", "op", "op"]
    assert refs[0].folder_path == "/pangolin"
    assert refs[0].leaf_key == "server_secret"
    assert refs[1].leaf_key == "transit_key"
    assert refs[5].leaf_key == "private key"


def test_end_to_end_multiprovider_resolution_and_0400_tmpfs(tmp_path: Path, mock_vault_url: str):
    shim = _load_shim()
    tpl_file = tmp_path / "secrets.env"
    out_dir = tmp_path / "out"
    tpl_file.write_text(
        "\n".join(
            [
                "PANGOLIN_SECRET=infisical://dev-baile/pangolin/server_secret",
                "OPENBAO_TRANSIT=openbao://secret/step-ca#transit_key",
                "PARTNER_HMAC=bws://partner-proj/webhook_hmac",
                "EDGE_MTLS_PIN=op://SharedInfra/PangolinEdge/mtls_pin",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    sec_inf = tmp_path / "inf_secret"
    sec_inf.write_text("inf-client-secret", encoding="utf-8")
    sec_bao = tmp_path / "bao_secret_id"
    sec_bao.write_text("bao-secret-id", encoding="utf-8")
    sec_bws = tmp_path / "bws_tok"
    sec_bws.write_text("bws-machine-tok", encoding="utf-8")
    sec_opc = tmp_path / "opc_tok"
    sec_opc.write_text("op-connect-tok", encoding="utf-8")

    rc = shim.main(
        [
            "--mode=one-shot",
            f"--src={tpl_file}",
            f"--dst={out_dir}",
            f"--infisical-url={mock_vault_url}",
            "--infisical-client-id=cid-1",
            f"--infisical-client-secret=file:{sec_inf}",
            "--infisical-default-project-id=proj-1",
            f"--openbao-url={mock_vault_url}",
            "--openbao-role-id=role-1",
            f"--openbao-secret-id-file=file:{sec_bao}",
            f"--bws-api-url={mock_vault_url}",
            f"--bws-token-file=file:{sec_bws}",
            f"--op-connect-host={mock_vault_url}",
            f"--op-connect-token-file=file:{sec_opc}",
        ]
    )
    assert rc == 0
    rendered_path = out_dir / "secrets.env"
    assert rendered_path.is_file()
    assert (rendered_path.stat().st_mode & 0o777) == 0o400
    rendered = rendered_path.read_text(encoding="utf-8")
    assert "PANGOLIN_SECRET=infisical-val-server_secret" in rendered
    assert "OPENBAO_TRANSIT=openbao-transit-step-ca" in rendered
    assert "PARTNER_HMAC=bws-hmac-verified" in rendered
    assert "EDGE_MTLS_PIN=op-connect-pin-99" in rendered


def test_ordered_failover_from_infisical_to_openbao(tmp_path: Path, mock_vault_url: str):
    shim = _load_shim()
    _MockMultiVaultHandler.fail_infisical = True

    tpl_file = tmp_path / "secrets.env"
    out_dir = tmp_path / "out"
    tpl_file.write_text(
        "PANGOLIN_SECRET=infisical://dev-baile/pangolin/server_secret\n",
        encoding="utf-8",
    )
    sec_inf = tmp_path / "inf_secret"
    sec_inf.write_text("inf-client-secret", encoding="utf-8")
    sec_bao = tmp_path / "bao_secret_id"
    sec_bao.write_text("bao-secret-id", encoding="utf-8")

    rc = shim.main(
        [
            "--mode=one-shot",
            "--failover-providers=infisical,openbao",
            f"--src={tpl_file}",
            f"--dst={out_dir}",
            f"--infisical-url={mock_vault_url}",
            "--infisical-client-id=cid-1",
            f"--infisical-client-secret=file:{sec_inf}",
            "--infisical-default-project-id=proj-1",
            f"--openbao-url={mock_vault_url}",
            "--openbao-role-id=role-1",
            f"--openbao-secret-id-file=file:{sec_bao}",
        ]
    )
    assert rc == 0
    rendered = (out_dir / "secrets.env").read_text(encoding="utf-8")
    assert "PANGOLIN_SECRET=openbao-failover-pangolin" in rendered


def test_onepassword_service_account_cli_env_injection(tmp_path: Path):
    shim = _load_shim()
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    fake_op = fake_bin / "op"
    # Fake `op` verifies token arrives in env (NEVER argv)
    fake_op.write_text(
        "#!/bin/sh\n"
        'if [ -z "$OP_SERVICE_ACCOUNT_TOKEN" ]; then exit 2; fi\n'
        'printf "sa-resolved-%s" "$OP_SERVICE_ACCOUNT_TOKEN"\n',
        encoding="utf-8",
    )
    fake_op.chmod(0o755)

    old_path = shim.os.environ.get("PATH", "")
    shim.os.environ["PATH"] = f"{fake_bin}:{old_path}"
    try:
        val = shim.fetch_onepassword_service_account(
            service_account_token="tok77",
            vault_ref="EdgeVault",
            item_ref="Cert",
            field_ref="key",
        )
        assert val == "sa-resolved-tok77"
    finally:
        shim.os.environ["PATH"] = old_path


def test_providers_diagnostic_never_leaks_secrets(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    shim = _load_shim()
    super_secret = "SUPER_SECRET_NEVER_PRINT_ME_987654"
    sec_file = tmp_path / "inf_sec"
    sec_file.write_text(super_secret, encoding="utf-8")

    rc = shim.main(
        [
            "providers",
            "--infisical-client-id=cid-test",
            f"--infisical-client-secret=file:{sec_file}",
            "--infisical-default-project-id=proj-test",
        ]
    )
    assert rc == 0
    out = capsys.readouterr().out
    assert super_secret not in out
    parsed = json.loads(out)
    assert parsed["version"] == "0.4.0"
    assert len(parsed["providers"]) == 5
    assert parsed["providers"][0]["configured"] is True
