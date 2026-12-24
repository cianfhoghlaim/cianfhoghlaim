#!/usr/bin/env python3
"""Locket version lint.

Every compose.yaml and sidecar.yaml under bonneagar/stacks/**/ that
references `bpbradley/locket:infisical` MUST be at version >= v0.18.0 OR
substitute the cianfhoghlaim shim image
`${LOCKET_IMAGE:-ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.2}`.

The reason: per the 2026-08-15-bonneagar-infra-remediation-v2 change,
the upstream `locket v0.17.3` image ships snake_case field names while
the Infisical v0.161+ REST API requires camelCase (`projectId`,
`secretPath`, `secretType`); the upstream sidecar 422s on every call.
The workaround is `bonneagar/locket-shim/cianfhoghlaim-locket-shim.py`,
pinned to `infisical-0.2.2` (with watch-mode atomic write & camelCase fixes).

Usage:
    mise run lint:locket-version

Exit codes:
    0 = all locket refs are >= v0.18.0 OR use locket-shim >= 0.2.2
    1 = one or more locket refs are stale
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
STACKS_DIR = REPO_ROOT / "bonneagar" / "stacks"

# Match `image: [ghcr.io/]bpbradley/locket:infisical[:version][@digest]`.
# The shim image and any other locket variant are exempt.
LOCKET_IMAGE_RE = re.compile(
    r"image:\s*['\"]?(?:ghcr\.io/)?bpbradley/locket:infisical(?:-[^\s'\"@]*)?(?:@[\w:.]+)?['\"]?"
)


SHIM_IMAGE_RE = re.compile(
    r"cianfhoghlaim/locket-shim:infisical-(\d+\.\d+\.\d+)"
)
MIN_SHIM_VERSION = (0, 2, 2)


def parse_version_from_tag(tag: str) -> str | None:
    """Extract the version string from a locket image tag.

    Examples:
        'ghcr.io/bpbradley/locket:infisical'          -> 'latest' (unknown)
        'bpbradley/locket:infisical-v0.17.3'          -> 'v0.17.3'
        'ghcr.io/bpbradley/locket:infisical-v0.18.0'  -> 'v0.18.0'
    """
    # Strip any registry prefix + repo name, then strip the leading dash.
    # What's left is the version suffix.
    suffix = re.sub(r"^(?:ghcr\.io/)?bpbradley/locket:infisical", "", tag)
    suffix = suffix.lstrip("-v")
    if not suffix:
        return None
    return "v" + suffix


def is_shim(image_ref: str) -> bool:
    return "cianfhoghlaim/locket-shim" in image_ref


def scan_compose_files() -> tuple[list[tuple[Path, str, str | None]], list[tuple[Path, str]]]:
    """Walk all compose.yaml / sidecar.yaml under bonneagar/stacks/ and extract locket refs.

    Returns (upstream_refs, stale_shim_refs).
    """
    results: list[tuple[Path, str, str | None]] = []
    stale_shims: list[tuple[Path, str]] = []
    yaml_files = sorted(
        list(STACKS_DIR.glob("*/compose.yaml"))
        + list(STACKS_DIR.glob("*/*/compose.yaml"))
        + list(STACKS_DIR.glob("*/sidecar.yaml"))
        + list(STACKS_DIR.glob("*/*/sidecar.yaml"))
    )
    for compose_file in yaml_files:
        if "_archived" in compose_file.parts:
            continue
        text = compose_file.read_text(encoding="utf-8")
        for match in LOCKET_IMAGE_RE.finditer(text):
            image_ref = match.group(0)
            image_ref = re.sub(r"^image:\s*['\"]?", "", image_ref).rstrip("'\"")
            if is_shim(image_ref):
                continue
            version = parse_version_from_tag(image_ref)
            results.append((compose_file, image_ref, version))
        for match in SHIM_IMAGE_RE.finditer(text):
            ver_str = match.group(1)
            parts = tuple(int(x) for x in ver_str.split("."))
            if parts < MIN_SHIM_VERSION:
                stale_shims.append((compose_file, f"locket-shim:infisical-{ver_str} < 0.2.2"))
    return results, stale_shims


def main() -> int:
    refs, stale_shims = scan_compose_files()
    if not refs and not stale_shims:
        print("OK: all locket refs use locket-shim >= infisical-0.2.2 (no legacy bpbradley/locket:infisical refs).")
        return 0

    failures: list[tuple[Path, str]] = list(stale_shims)
    if refs:
        print(f"Found {len(refs)} bpbradley/locket:infisical ref(s):")
        for path, image_ref, version in refs:
            print(f"  - {path.relative_to(REPO_ROOT)}: {image_ref} (version={version})")

        for path, image_ref, version in refs:
            if version is None:
                failures.append((path, f"unknown version for {image_ref}"))
                continue
            try:
                parts = version.lstrip("v").split(".")
                major, minor, patch = int(parts[0]), int(parts[1]), int(parts[2])
            except (ValueError, IndexError):
                failures.append((path, f"could not parse version {version}"))
                continue
            if (major, minor, patch) < (0, 18, 0):
                failures.append((path, f"{image_ref} is < v0.18.0 (camelCase fix)"))

    if failures:
        print(
            f"\nFAIL: {len(failures)} stale locket ref(s) found:",
            file=sys.stderr,
        )
        for path, reason in failures:
            print(f"  - {path.relative_to(REPO_ROOT)}: {reason}", file=sys.stderr)
        print(
            "\nFIX: upgrade to >= v0.18.0 OR substitute the shim image:\n"
            "  image: ${LOCKET_IMAGE:-ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.2}\n"
            "See docs/SECURITY-SECRETS-AND-EDGE.md and\n"
            "  openspec/specs/infrastructure-stacks/spec.md\n"
            "for the camelCase Infisical v0.161+ context.",
            file=sys.stderr,
        )
        return 1

    print("\nOK: all locket refs are >= v0.18.0 or use locket-shim >= infisical-0.2.2.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
