#!/usr/bin/env python3
"""Fail-closed `--zone public|private` promotion helper for Deep Research artifacts.

Promotes cleared, non-sensitive Deep Research exports (or compiled OpenSpec drafts)
from gitignored `stedding/deep_research/` into tracked `docs/research/deep_research/`
or `openspec/changes/` ONLY after passing a strict PII, secret, and vault-boundary audit.

Invariants:
  - Defaults to `zone="private"` and `dry_run=True` (never writes tracked files implicitly).
  - Never echoes matched secret or PII values — only rule names and line numbers.
  - Fails closed (`ok=False`) on ANY secret, PII, hardcoded user path, or restricted-vault finding.
"""
from __future__ import annotations

import re
import shutil
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from cianfhoghlaim.dlt_common.modality_substrate import (
    PRIVATE_PERSONAL_MARKERS_RE,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PUBLIC_DOCS_DIR = REPO_ROOT / "docs" / "research" / "deep_research"
DEFAULT_OPENSPEC_CHANGES_DIR = REPO_ROOT / "openspec" / "changes"
DEFAULT_STEDDING_RESEARCH_DIR = REPO_ROOT / "stedding" / "deep_research"

_BLOCKED_VAULT_SEGMENTS: tuple[str, ...] = (
    "/stedding/dlithe_vault/",
    "/stedding/chosaint_vault/",
    "/stedding/identity/",
    "/stedding/credentials/",
    "/stedding/new_disability_allowance_application/",
    "/cian_mac_an_déisigh_uí_liatháin/",
)

_SECRET_AND_PII_RULES: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    ("google_api_key", "critical", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("google_oauth_token", "critical", re.compile(r"\bya29\.[0-9A-Za-z_-]{15,}\b")),
    ("github_pat", "critical", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[0-9A-Za-z]{20,}\b")),
    ("generic_sk_token", "critical", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("private_key_block", "critical", re.compile(r"BEGIN [A-Z0-9 ]*PRIVATE KEY")),
    ("client_secret_value", "critical", re.compile(r"""client_secret["']?\s*[:=]\s*["']?[A-Za-z0-9_-]{8,}""", re.IGNORECASE)),
    ("email_address", "high", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("irish_ppsn", "critical", re.compile(r"\b\d{7}[A-Za-z]{1,2}\b")),
    ("uk_nino", "critical", re.compile(r"\b[A-CEGHJ-PR-TW-Z]{2}\d{6}[A-D]\b")),
    ("hardcoded_user_home_path", "medium", re.compile(r"/Users/[A-Za-z0-9._-]+/")),
    ("private_vault_reference", "critical", re.compile(r"\b(?:dlithe_vault|chosaint_vault|medical_records|cptsd)\b", re.IGNORECASE)),
)


@dataclass(frozen=True)
class PromotionFinding:
    """One redaction/clearance finding without leaking the matched secret text."""

    rule: str
    severity: str
    line_number: int


@dataclass
class PromotionResult:
    """Structured result returned by `promote_deep_research_doc()`."""

    ok: bool
    zone: str
    target_kind: str
    dry_run: bool
    source_path: str
    destination_path: str = ""
    findings: list[PromotionFinding] = field(default_factory=list)
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "zone": self.zone,
            "target_kind": self.target_kind,
            "dry_run": self.dry_run,
            "source_path": self.source_path,
            "destination_path": self.destination_path,
            "findings": [asdict(f) for f in self.findings],
            "reason": self.reason,
        }


def audit_public_promotion_safety(
    text: str,
    *,
    source_path: Path | None = None,
) -> list[PromotionFinding]:
    """Fail-closed scanner for secrets, PII, personal markers, and private vault paths."""
    findings: list[PromotionFinding] = []

    if source_path is not None:
        norm_path = str(source_path).replace("\\", "/").lower()
        for seg in _BLOCKED_VAULT_SEGMENTS:
            if seg in norm_path:
                findings.append(
                    PromotionFinding(
                        rule=f"blocked_vault_path:{seg.strip('/')}",
                        severity="critical",
                        line_number=0,
                    )
                )
        if PRIVATE_PERSONAL_MARKERS_RE.search(source_path.name):
            findings.append(
                PromotionFinding(
                    rule="private_personal_marker_in_filename",
                    severity="critical",
                    line_number=0,
                )
            )

    for line_no, line in enumerate(text.splitlines(), start=1):
        for rule_name, severity, pattern in _SECRET_AND_PII_RULES:
            if pattern.search(line):
                findings.append(
                    PromotionFinding(
                        rule=rule_name,
                        severity=severity,
                        line_number=line_no,
                    )
                )
        if PRIVATE_PERSONAL_MARKERS_RE.search(line):
            findings.append(
                PromotionFinding(
                    rule="private_personal_marker",
                    severity="critical",
                    line_number=line_no,
                )
            )

    return findings


def _sanitize_public_frontmatter(text: str) -> str:
    """Replace `origin_surface` metadata with `privacy_tier: public_tracked` safely."""
    if not text.startswith("---\n"):
        return text
    end_idx = text.find("\n---\n", 4)
    if end_idx == -1:
        return text
    header_lines = [
        ln
        for ln in text[4:end_idx].splitlines()
        if not ln.strip().startswith("local_stub_path:")
        and not ln.strip().startswith("privacy_tier:")
    ]
    header_lines.append('privacy_tier: "public_tracked"')
    return "---\n" + "\n".join(header_lines) + "\n---\n" + text[end_idx + 5 :]


def _slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:64] or "deep-research-doc"


def promote_deep_research_doc(
    source: str | Path,
    *,
    zone: Literal["public", "private"] = "private",
    target_kind: Literal["docs", "doc", "openspec", "openspec_draft"] = "docs",
    dry_run: bool = True,
    public_docs_dir: Path = DEFAULT_PUBLIC_DOCS_DIR,
    openspec_changes_dir: Path = DEFAULT_OPENSPEC_CHANGES_DIR,
) -> PromotionResult:
    """Promote a Deep Research Markdown file or `openspec_draft/` directory safely."""
    src_path = Path(source)
    if not src_path.exists():
        return PromotionResult(
            ok=False,
            zone=zone,
            target_kind=target_kind,
            dry_run=dry_run,
            source_path=str(src_path),
            reason=f"Source path not found: {src_path}",
        )

    if zone == "private":
        return PromotionResult(
            ok=True,
            zone="private",
            target_kind=target_kind,
            dry_run=dry_run,
            source_path=str(src_path),
            reason="Retained in private zero-egress stedding/ vault; no tracked repo write performed.",
        )

    # zone == "public": run fail-closed clearance/secret/PII audit on every file
    files_to_audit: list[Path] = (
        sorted(p for p in src_path.rglob("*") if p.is_file())
        if src_path.is_dir()
        else [src_path]
    )
    all_findings: list[PromotionFinding] = []
    for fpath in files_to_audit:
        content = fpath.read_text(encoding="utf-8", errors="replace")
        all_findings.extend(audit_public_promotion_safety(content, source_path=fpath))

    if all_findings:
        return PromotionResult(
            ok=False,
            zone="public",
            target_kind=target_kind,
            dry_run=dry_run,
            source_path=str(src_path),
            findings=all_findings,
            reason=f"Blocked by fail-closed public promotion gate ({len(all_findings)} finding(s)).",
        )

    slug = _slugify(src_path.stem if src_path.is_file() else src_path.parent.name)
    is_openspec = target_kind in {"openspec", "openspec_draft"}
    if is_openspec:
        today = datetime.now(UTC).strftime("%Y-%m-%d")
        dest_path = openspec_changes_dir / f"{today}-{slug}"
    else:
        dest_path = public_docs_dir / f"{slug}.md"

    if dry_run:
        return PromotionResult(
            ok=True,
            zone="public",
            target_kind=target_kind,
            dry_run=True,
            source_path=str(src_path),
            destination_path=str(dest_path),
            reason="Dry-run audit passed with 0 findings; pass dry_run=False to write.",
        )

    if is_openspec:
        dest_path.mkdir(parents=True, exist_ok=True)
        for fpath in files_to_audit:
            shutil.copy2(fpath, dest_path / fpath.name)
    else:
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        raw = src_path.read_text(encoding="utf-8", errors="replace")
        dest_path.write_text(_sanitize_public_frontmatter(raw), encoding="utf-8")

    return PromotionResult(
        ok=True,
        zone="public",
        target_kind=target_kind,
        dry_run=False,
        source_path=str(src_path),
        destination_path=str(dest_path),
        reason="Promoted to public tracked destination after passing audit.",
    )


__all__ = [
    "DEFAULT_OPENSPEC_CHANGES_DIR",
    "DEFAULT_PUBLIC_DOCS_DIR",
    "PromotionFinding",
    "PromotionResult",
    "audit_public_promotion_safety",
    "promote_deep_research_doc",
]
