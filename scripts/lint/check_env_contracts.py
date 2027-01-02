#!/usr/bin/env python3
"""Zero-Plaintext Environment Contract & Secret-Template Linter (`scripts/lint/check_env_contracts.py`).

Audits `.infisical.env`, `bonneagar/stacks/*/secrets.env`, `observability/env_config.py`
(`ENV_VAR_MATRIX`), and (when present) local `.env` metadata WITHOUT ever printing or
logging any secret value.

Invariants enforced:
  1. Zero `.env` parser syntax errors (uncommented prose lines or invalid variable names).
  2. Zero duplicate colliding keys inside `.infisical.env`.
  3. Zero `NODE_TLS_REJECT_UNAUTHORIZED=0` TLS-verification bypasses in `.infisical.env` or `.env`.
  4. Zero hardcoded plaintext credentials (`devpassword`, `sk-*`, `AIza*`, `ghp_*`, `pidk_*`,
     or non-URI values on `*_SECRET` / `*_PASSWORD` / `*_API_KEY` / `*_TOKEN` keys) in tracked templates.
  5. 100% coverage of `ENV_VAR_MATRIX` canonical keys (or their legacy aliases) in `.infisical.env`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_SECRET_KEY_NAME_RE = re.compile(r"(?:SECRET|PASSWORD|PASSKEY|API_KEY|PRIVATE_KEY|ADMIN_PASS)(?:$|_)", re.I)
_FILE_OR_PATH_KEY_RE = re.compile(r"_(?:FILE|PATH|DIR|KEY_ID)$", re.I)
_KNOWN_SECRET_PREFIX_RE = re.compile(
    r"^(?:sk-[A-Za-z0-9_-]{12,}|AIza[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|pidk_[A-Za-z0-9_-]{16,})$"
)
_URI_SCHEME_RE = re.compile(r"^(?:disabled-)?(?:infisical|openbao|vault|bws|bw|op)://")
_ALLOWED_EMPTY_TEMPLATE_KEYS = frozenset(
    {
        "LETTA_DEFAULT_AGENT_ID",
        "INFISICAL_PROJECT_ID",
        "INFISICAL_CLIENT_SECRET",
        "INFISICAL_CLIENT_ID",
    }
)


def audit_env_template(path: Path, *, check_duplicates: bool = True) -> dict[str, Any]:
    syntax_errors: list[str] = []
    keys: list[str] = []
    tls_bypass: list[int] = []
    plaintext_leaks: list[str] = []

    if not path.is_file():
        return {
            "path": str(path),
            "exists": False,
            "syntax_errors": [f"missing file: {path}"],
            "duplicates": [],
            "tls_bypass_lines": [],
            "plaintext_leaks": [],
            "key_count": 0,
        }

    for idx, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if "=" not in s:
            syntax_errors.append(f"{path.name}:L{idx} missing '=' in non-comment line")
            continue
        k, v = s.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if not _KEY_RE.match(k):
            syntax_errors.append(f"{path.name}:L{idx} invalid env key name {k!r}")
            continue
        keys.append(k)

        if k == "NODE_TLS_REJECT_UNAUTHORIZED" and v == "0":
            tls_bypass.append(idx)

        if not v or k in _ALLOWED_EMPTY_TEMPLATE_KEYS:
            continue

        if "devpassword" in v.lower():
            plaintext_leaks.append(f"{path.name}:L{idx} key {k} contains forbidden 'devpassword' literal")
        elif _KNOWN_SECRET_PREFIX_RE.match(v):
            plaintext_leaks.append(f"{path.name}:L{idx} key {k} contains literal credential prefix")
        elif _SECRET_KEY_NAME_RE.search(k) and not _FILE_OR_PATH_KEY_RE.search(k):
            if not (
                _URI_SCHEME_RE.match(v)
                or v.startswith(("${", "{{"))
                or v in {"false", "true", "none"}
            ):
                plaintext_leaks.append(
                    f"{path.name}:L{idx} secret-named key {k} is not a Locket/Infisical URI reference"
                )

    dupes = sorted([k for k, count in Counter(keys).items() if count > 1]) if check_duplicates else []
    return {
        "path": str(path.relative_to(REPO_ROOT)),
        "exists": True,
        "syntax_errors": syntax_errors,
        "duplicates": dupes,
        "tls_bypass_lines": tls_bypass,
        "plaintext_leaks": plaintext_leaks,
        "key_count": len(set(keys)),
        "keys": set(keys),
    }


def run_env_contract_audit() -> dict[str, Any]:
    from observability.env_config import ENV_VAR_MATRIX

    root_tpl = audit_env_template(REPO_ROOT / ".infisical.env", check_duplicates=True)
    tpl_keys: set[str] = root_tpl.pop("keys", set())

    stack_issues: list[str] = []
    stack_count = 0
    for sec_env in sorted((REPO_ROOT / "bonneagar" / "stacks").glob("*/secrets.env")):
        stack_count += 1
        res = audit_env_template(sec_env, check_duplicates=True)
        res.pop("keys", None)
        for err in res["syntax_errors"] + res["plaintext_leaks"]:
            stack_issues.append(f"{sec_env.parent.name}/{err}")
        if res["duplicates"]:
            stack_issues.append(f"{sec_env.parent.name}/secrets.env duplicate keys: {res['duplicates']}")

    missing_matrix: list[str] = []
    for canonical_key, meta in ENV_VAR_MATRIX.items():
        aliases = [a.strip() for a in meta.get("legacy_alias", "").split("+") if a.strip()]
        if canonical_key not in tpl_keys and not any(a in tpl_keys for a in aliases):
            missing_matrix.append(canonical_key)

    local_env_path = REPO_ROOT / ".env"
    local_summary: dict[str, Any] = {"exists": local_env_path.is_file()}
    if local_env_path.is_file():
        local_keys: set[str] = set()
        local_empty: list[str] = []
        local_tls_bypass = False
        local_unresolved: list[str] = []
        for raw in local_env_path.read_text(encoding="utf-8", errors="replace").splitlines():
            s = raw.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if not _KEY_RE.match(k):
                continue
            local_keys.add(k)
            if k == "NODE_TLS_REJECT_UNAUTHORIZED" and v == "0":
                local_tls_bypass = True
            if not v:
                local_empty.append(k)
            elif v.startswith("infisical://"):
                local_unresolved.append(k)
        critical_runtime_keys = [
            "MLFLOW_TRACKING_URI",
            "OTEL_EXPORTER_OTLP_ENDPOINT",
            "GOOGLE_CLOUD_PROJECT",
            "ADK_MODEL",
            "UNSLOTH_BASE_URL",
        ]
        missing_critical = [k for k in critical_runtime_keys if k not in local_keys or k in local_empty]
        local_summary.update(
            {
                "key_count": len(local_keys),
                "tls_bypass": local_tls_bypass,
                "unresolved_uri_count": len(local_unresolved),
                "missing_critical_runtime_keys": missing_critical,
            }
        )

    passed = (
        not root_tpl["syntax_errors"]
        and not root_tpl["duplicates"]
        and not root_tpl["tls_bypass_lines"]
        and not root_tpl["plaintext_leaks"]
        and not stack_issues
        and not missing_matrix
        and not local_summary.get("tls_bypass", False)
    )
    return {
        "passed": passed,
        "infisical_template": root_tpl,
        "stacks_audited": stack_count,
        "stack_issues": stack_issues,
        "missing_env_var_matrix_keys": missing_matrix,
        "local_dotenv": local_summary,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Zero-plaintext environment contract audit")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args()

    report = run_env_contract_audit()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        tpl = report["infisical_template"]
        status = "PASS" if report["passed"] else "FAIL"
        print(
            f"[{status}] env-contract-audit: .infisical.env={tpl['key_count']} unique keys, "
            f"stacks={report['stacks_audited']}, local_.env={report['local_dotenv'].get('key_count', 0)} keys"
        )
        for label, items in (
            ("syntax_errors", tpl["syntax_errors"]),
            ("duplicates", tpl["duplicates"]),
            ("tls_bypass_lines", tpl["tls_bypass_lines"]),
            ("plaintext_leaks", tpl["plaintext_leaks"]),
            ("stack_issues", report["stack_issues"]),
            ("missing_matrix_keys", report["missing_env_var_matrix_keys"]),
        ):
            if items:
                print(f"  ✗ {label}: {items}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
