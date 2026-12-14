#!/usr/bin/env python3
"""Dry-runnable Hugging Face Space preflight & publisher CLI.

Validates a Space directory against the Cianfhoghlaim `spaces-cicd-pipeline`
contract before uploading to Hugging Face Hub:

1. Validates `README.md` YAML front-matter (`title`, `sdk` in
   `{gradio, docker, static}`, and SDK-specific entrypoints).
2. Blocks any `stedding/` paths, private vault directories, `.env` files
   (excluding `.env.example` / `.env.sample` / `.env.template`), private key
   material, and accidental hardcoded secret tokens from staging.
3. Supports `--dry-run` for 100% offline CI preflight verification and live
   uploads via `huggingface_hub.HfApi.upload_folder` when `--dry-run` is off.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

SUPPORTED_SDKS: frozenset[str] = frozenset({"gradio", "docker", "static"})

BLOCKED_DIR_SEGMENTS: frozenset[str] = frozenset(
    {
        "stedding",
        "dlithe_vault",
        "chosaint_vault",
    }
)

ALLOWED_ENV_EXAMPLES: frozenset[str] = frozenset(
    {
        ".env.example",
        ".env.sample",
        ".env.template",
    }
)

BLOCKED_FILENAMES: frozenset[str] = frozenset(
    {
        "secrets.toml",
        ".secrets.toml",
        "secrets.yaml",
        "secrets.yml",
        "secrets.json",
        "credentials.json",
        "id_rsa",
        "id_ed25519",
        ".netrc",
    }
)

BLOCKED_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".pem",
        ".key",
        ".p12",
        ".pfx",
        ".jks",
    }
)

IGNORED_WALK_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "node_modules",
    }
)

SECRET_CONTENT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("huggingface_token", re.compile(r"\bhf_[A-Za-z0-9]{20,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b")),
    ("openai_or_litellm_key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("github_pat", re.compile(r"\bghp_[A-Za-z0-9]{30,}\b")),
    (
        "private_key_block",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    ),
)

MAX_SECRET_SCAN_BYTES = 1_048_576  # 1 MiB


class PreflightError(RuntimeError):
    """Raised when Space preflight validation fails."""


@dataclass(frozen=True)
class PreflightReport:
    """Structured result of preflighting a Hugging Face Space directory."""

    ok: bool
    space_dir: str
    staging_dir: str
    repo_id: str
    sdk: str
    dry_run: bool
    frontmatter: dict[str, Any] = field(default_factory=dict)
    staged_files: list[str] = field(default_factory=list)
    blocked_files: list[str] = field(default_factory=list)
    secret_hits: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _parse_yaml_mapping(raw_yaml: str) -> dict[str, Any]:
    """Parse YAML front-matter with PyYAML when installed, else stdlib fallback."""
    try:
        import yaml  # type: ignore[import-untyped]

        parsed = yaml.safe_load(raw_yaml)
        if isinstance(parsed, dict):
            return parsed
        return {}
    except ImportError:
        result: dict[str, Any] = {}
        for line in raw_yaml.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or ":" not in stripped:
                continue
            key, value = stripped.split(":", 1)
            result[key.strip()] = value.strip().strip('"').strip("'")
        return result


def parse_readme_frontmatter(readme_path: Path) -> tuple[dict[str, Any], list[str]]:
    """Extract and validate YAML front-matter from a Space README.md."""
    errors: list[str] = []
    if not readme_path.is_file():
        return {}, [f"Missing required Space README.md at {readme_path}"]

    text = readme_path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}, [f"{readme_path} must start with YAML front-matter delimited by '---'"]

    lines = text.splitlines()
    end_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break

    if end_idx is None:
        return {}, [f"{readme_path} has unterminated YAML front-matter (missing closing '---')"]

    frontmatter_raw = "\n".join(lines[1:end_idx])
    frontmatter = _parse_yaml_mapping(frontmatter_raw)
    if not frontmatter:
        errors.append(f"{readme_path} front-matter parsed to an empty mapping")

    return frontmatter, errors


def _is_blocked_env_file(filename: str) -> bool:
    lower = filename.lower()
    if lower in ALLOWED_ENV_EXAMPLES:
        return False
    return lower == ".env" or lower.startswith(".env.")


def _scan_file_for_secrets(file_path: Path, rel_path: str) -> list[str]:
    """Scan a UTF-8 text file for accidental hardcoded secret tokens."""
    try:
        size = file_path.stat().st_size
    except OSError:
        return []
    if size > MAX_SECRET_SCAN_BYTES:
        return []

    try:
        raw = file_path.read_bytes()
    except OSError:
        return []

    if b"\x00" in raw:
        return []

    text = raw.decode("utf-8", errors="ignore")
    hits: list[str] = []
    for label, pattern in SECRET_CONTENT_PATTERNS:
        if pattern.search(text):
            hits.append(f"{rel_path}: matched forbidden secret pattern '{label}'")
    return hits


def scan_space_for_blocked_files(
    staging_root: Path,
) -> tuple[list[str], list[str], list[str]]:
    """Walk `staging_root` and return (staged_files, blocked_files, secret_hits)."""
    staged_files: list[str] = []
    blocked_files: list[str] = []
    secret_hits: list[str] = []

    for root, dirs, files in os.walk(staging_root, followlinks=False):
        root_path = Path(root)
        rel_root = root_path.relative_to(staging_root)

        # Prune safe tooling dirs; keep blocked dirs so we report them explicitly.
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_WALK_DIRS)

        # Check directory segments for stedding / private vaults.
        for segment in rel_root.parts:
            if segment.lower() in BLOCKED_DIR_SEGMENTS:
                blocked_files.append(f"{rel_root.as_posix()}/ (blocked directory '{segment}')")
                dirs[:] = []
                files = []
                break

        for name in sorted(files):
            file_path = root_path / name
            rel_path = (rel_root / name).as_posix()

            # Check symlink targets for stedding escapes.
            if file_path.is_symlink():
                target = str(os.readlink(file_path))
                if any(seg in target.lower() for seg in BLOCKED_DIR_SEGMENTS):
                    blocked_files.append(f"{rel_path} -> {target} (blocked symlink target)")
                    continue

            lower_name = name.lower()
            suffix = file_path.suffix.lower()

            if _is_blocked_env_file(name):
                blocked_files.append(f"{rel_path} (blocked .env file)")
                continue
            if lower_name in BLOCKED_FILENAMES or suffix in BLOCKED_EXTENSIONS:
                blocked_files.append(f"{rel_path} (blocked secret/key artifact)")
                continue

            hits = _scan_file_for_secrets(file_path, rel_path)
            if hits:
                secret_hits.extend(hits)
                blocked_files.append(f"{rel_path} (contains secret token)")
                continue

            staged_files.append(rel_path)

    return staged_files, blocked_files, secret_hits


def preflight_space(
    space_dir: Path,
    space_slug: str,
    sdk: str,
    hf_username: str = "cianfhoghlaim",
    static_subdir: str = "",
    dry_run: bool = True,
) -> PreflightReport:
    """Validate Space structure, front-matter, and zero-secret/stedding policy."""
    errors: list[str] = []
    repo_id = f"{hf_username}/{space_slug}"
    resolved_space_dir = space_dir.resolve()
    staging_root = (
        (resolved_space_dir / static_subdir).resolve()
        if static_subdir
        else resolved_space_dir
    )

    if sdk not in SUPPORTED_SDKS:
        errors.append(
            f"Unsupported sdk '{sdk}'. Must be one of: {', '.join(sorted(SUPPORTED_SDKS))}"
        )

    if not resolved_space_dir.is_dir():
        errors.append(f"Space directory does not exist: {resolved_space_dir}")
        return PreflightReport(
            ok=False,
            space_dir=str(resolved_space_dir),
            staging_dir=str(staging_root),
            repo_id=repo_id,
            sdk=sdk,
            dry_run=dry_run,
            errors=errors,
        )

    if not staging_root.is_dir():
        errors.append(f"Staging directory does not exist: {staging_root}")
        return PreflightReport(
            ok=False,
            space_dir=str(resolved_space_dir),
            staging_dir=str(staging_root),
            repo_id=repo_id,
            sdk=sdk,
            dry_run=dry_run,
            errors=errors,
        )

    # Validate README.md YAML front-matter.
    frontmatter, fm_errors = parse_readme_frontmatter(resolved_space_dir / "README.md")
    errors.extend(fm_errors)

    fm_title = frontmatter.get("title")
    fm_sdk = frontmatter.get("sdk")
    if not fm_title:
        errors.append("README.md front-matter is missing required key 'title'")
    if not fm_sdk:
        errors.append("README.md front-matter is missing required key 'sdk'")
    elif fm_sdk not in SUPPORTED_SDKS:
        errors.append(f"README.md front-matter sdk '{fm_sdk}' is not supported")
    elif sdk in SUPPORTED_SDKS and fm_sdk != sdk:
        errors.append(
            f"README.md front-matter sdk '{fm_sdk}' does not match requested sdk '{sdk}'"
        )

    # SDK-specific entrypoint verification.
    if sdk == "gradio":
        app_file = str(frontmatter.get("app_file", "app.py"))
        if not (resolved_space_dir / app_file).is_file():
            errors.append(f"Gradio Space missing app entrypoint: {app_file}")
    elif sdk == "docker" and not (resolved_space_dir / "Dockerfile").is_file():
        errors.append("Docker Space missing required Dockerfile")
    elif sdk == "static" and not (staging_root / "index.html").is_file():
        errors.append(f"Static Space missing required index.html in {staging_root}")

    # Scan both space_dir and staging_root for blocked paths & secrets.
    staged_files, blocked_files, secret_hits = scan_space_for_blocked_files(staging_root)
    if staging_root != resolved_space_dir:
        _, parent_blocked, parent_hits = scan_space_for_blocked_files(resolved_space_dir)
        for item in parent_blocked:
            if item not in blocked_files:
                blocked_files.append(item)
        for hit in parent_hits:
            if hit not in secret_hits:
                secret_hits.append(hit)

    if blocked_files:
        errors.append(
            f"Blocked {len(blocked_files)} forbidden file(s) from staging: "
            + ", ".join(blocked_files[:5])
        )
    if secret_hits:
        errors.append(f"Detected {len(secret_hits)} potential secret pattern hit(s)")

    return PreflightReport(
        ok=len(errors) == 0,
        space_dir=str(resolved_space_dir),
        staging_dir=str(staging_root),
        repo_id=repo_id,
        sdk=sdk,
        dry_run=dry_run,
        frontmatter=frontmatter,
        staged_files=staged_files,
        blocked_files=blocked_files,
        secret_hits=secret_hits,
        errors=errors,
    )


def publish_space(
    space_dir: Path,
    space_slug: str,
    sdk: str,
    hf_username: str = "cianfhoghlaim",
    static_subdir: str = "",
    dry_run: bool = True,
    token: str | None = None,
) -> PreflightReport:
    """Run preflight checks and optionally upload the Space to Hugging Face Hub."""
    report = preflight_space(
        space_dir=space_dir,
        space_slug=space_slug,
        sdk=sdk,
        hf_username=hf_username,
        static_subdir=static_subdir,
        dry_run=dry_run,
    )
    if not report.ok:
        raise PreflightError("; ".join(report.errors))

    if dry_run:
        return report

    resolved_token = token or os.environ.get("HF_TOKEN", "")
    if not resolved_token:
        raise PreflightError(
            f"Missing HF_TOKEN for live sync to huggingface.co/spaces/{hf_username}/{space_slug}"
        )

    from huggingface_hub import HfApi  # type: ignore[import-untyped]

    api = HfApi(token=resolved_token)
    api.upload_folder(
        folder_path=report.staging_dir,
        repo_id=report.repo_id,
        repo_type="space",
        ignore_patterns=[
            "stedding/**",
            "**/stedding/**",
            ".env",
            ".env.*",
            "*.pem",
            "*.key",
            "__pycache__/**",
            ".git/**",
        ],
    )
    return report


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate and publish a Cianfhoghlaim Hugging Face Space.",
    )
    parser.add_argument("--space-dir", required=True, type=Path, help="Path to Space directory")
    parser.add_argument("--space-slug", required=True, help="Target Hugging Face Space slug")
    parser.add_argument(
        "--sdk",
        required=True,
        choices=sorted(SUPPORTED_SDKS),
        help="Space SDK (gradio, docker, or static)",
    )
    parser.add_argument(
        "--hf-username",
        default="cianfhoghlaim",
        help="Hugging Face org or username (default: cianfhoghlaim)",
    )
    parser.add_argument(
        "--static-subdir",
        default="",
        help="Optional subdirectory for static SDK publishing",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run preflight checks without uploading to Hugging Face Hub",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit machine-readable JSON report to stdout",
    )
    parser.add_argument(
        "--token",
        default=None,
        help="Optional Hugging Face token (defaults to HF_TOKEN env var)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    try:
        report = publish_space(
            space_dir=args.space_dir,
            space_slug=args.space_slug,
            sdk=args.sdk,
            hf_username=args.hf_username,
            static_subdir=args.static_subdir,
            dry_run=args.dry_run,
            token=args.token,
        )
    except PreflightError as exc:
        if args.as_json:
            print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        else:
            print(f"[spaces-sync] PREFLIGHT FAILED: {exc}", file=sys.stderr)
        return 1

    if args.as_json:
        print(json.dumps(report.to_dict(), indent=2, sort_keys=True))
    else:
        mode = "DRY-RUN" if report.dry_run else "PUBLISHED"
        print(
            f"[spaces-sync] {mode} OK: {report.repo_id} "
            f"(sdk={report.sdk}, staged={len(report.staged_files)} files)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
