"""agents/adk/tools/infra_and_document_tools.py — Google ADK tools for the Centralised
Infrastructure Catalog & Cross-Domain iPad/Apple Pencil Document Workflows.

Generalises the `comic_stack_tools.py` pattern across:
  - Infrastructure (`bonneagar/stacks/*` + `deployment-choice.yaml` + `codeolas`)
  - Education (`cianfhoghlaim/` — LC, JC, A-Level, GCSE blank papers -> iPad Apple Pencil -> writeback)
  - Legal / Courts / Policing / Defence (`sruth/ciandlithe`, `sruth/cianchosaint` -> DocuSeal one-button
    forms -> strict ZERO-EGRESS Local Gemma 4 `:8888` private vault)
"""
from __future__ import annotations

import hashlib
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dlt_sources.infrastructure.infra_catalog import (
    collect_document_workflows,
    collect_infra_sources,
    collect_infra_stacks,
    collect_reconciliation_drift,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
STEDDING_ROOT = Path(os.environ.get("STEDDING_DIR", str(REPO_ROOT.parent / "stedding")))
LOCAL_GEMMA4_ENDPOINT = os.environ.get("LOCAL_GEMMA4_URL", "http://127.0.0.1:8888/v1")

ZERO_EGRESS_VAULT_MARKERS = (
    "dlithe_vault",
    "chosaint_vault",
    "stedding/identity",
    "photos_export",
    "Photos Library.photoslibrary",
    "lc_exam_ipad",
)


class ZeroEgressViolationError(PermissionError):
    """Raised if any caller attempts to route a zero-egress vault artefact to a cloud LLM."""


def enforce_zero_egress_llm_route(
    file_path: str | Path,
    privacy_tier: str,
    requested_endpoint: str = "",
) -> str:
    """Enforce GEMINI.md Rule #2: vault artefacts MUST use Tier-3 Local Gemma 4 (:8888) only."""
    norm = str(file_path).replace("\\", "/")
    is_vault_path = any(marker in norm for marker in ZERO_EGRESS_VAULT_MARKERS)
    requires_local = privacy_tier == "zero_egress_vault" or is_vault_path

    if not requires_local:
        return requested_endpoint or "tier1_gemini_neon"

    if requested_endpoint and not (
        requested_endpoint.startswith("http://127.0.0.1:")
        or requested_endpoint.startswith("http://localhost:")
        or requested_endpoint.startswith("local/")
    ):
        raise ZeroEgressViolationError(
            f"Zero-egress violation: artefact '{norm}' (privacy_tier={privacy_tier!r}) "
            f"cannot be routed to external endpoint '{requested_endpoint}'. "
            f"Use Tier-3 local Unsloth Gemma 4 ({LOCAL_GEMMA4_ENDPOINT})."
        )
    return LOCAL_GEMMA4_ENDPOINT


def query_infra_catalog(
    status: str = "",
    search: str = "",
    include_live_docker: bool = False,
) -> dict[str, Any]:
    """Query deployed, planned, documented, or archived stacks and workflows."""
    stacks = collect_infra_stacks(include_live_docker=include_live_docker)
    if status:
        stacks = [s for s in stacks if s["status"] == status]
    if search:
        q = search.lower()
        stacks = [
            s
            for s in stacks
            if q in s["stack_name"].lower() or q in s.get("pangolin_domain", "").lower()
        ]

    workflows = collect_document_workflows()
    if search:
        q = search.lower()
        workflows = [
            w
            for w in workflows
            if q in w["workflow_id"].lower()
            or q in w["domain"].lower()
            or q in w["title"].lower()
        ]

    return {
        "stacks_count": len(stacks),
        "stacks": stacks[:50],
        "workflows_count": len(workflows),
        "workflows": workflows,
    }


def query_documented_sources(origin: str = "", search: str = "") -> dict[str, Any]:
    """Search upstream sources registered in packages/codeolas and dlt_sources/."""
    sources = collect_infra_sources()
    if origin:
        sources = [s for s in sources if s["origin"] == origin]
    if search:
        q = search.lower()
        sources = [
            s
            for s in sources
            if q in s["source_id"].lower() or q in s.get("url", "").lower()
        ]
    return {"sources_count": len(sources), "sources": sources[:50]}


def stage_education_paper_for_ipad(
    source_pdf_path: str,
    jurisdiction: str = "ie",
    exam: str = "leaving_cert",
    subject: str = "mathematics",
    year: int = 2025,
) -> dict[str, Any]:
    """Copy a blank exam/syllabus PDF into the WebDAV iPad Apple Pencil inbox and return its Pangolin URL."""
    src = Path(source_pdf_path)
    if not src.is_file():
        return {"status": "not_found", "error": f"Source PDF not found: {src}"}

    dest_dir = STEDDING_ROOT / "education" / jurisdiction / exam / subject / str(year)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / src.name
    if src.resolve() != dest.resolve():
        shutil.copy2(src, dest)

    sha256 = hashlib.sha256(dest.read_bytes()).hexdigest()
    webdav_base = os.environ.get("IPAD_WEBDAV_URL", "https://files.cianfhoghlaim.ie").rstrip("/")
    rel_url = f"{webdav_base}/education/{jurisdiction}/{exam}/{subject}/{year}/{src.name}"

    return {
        "status": "staged",
        "local_path": str(dest),
        "ipad_webdav_url": rel_url,
        "sha256": sha256,
        "writeback_dir": str(STEDDING_ROOT / "artifacts" / "education" / "annotated"),
        "staged_at": datetime.now(timezone.utc).isoformat(),
    }


def launch_fillable_form(template_slug: str, domain: str = "legal_courts") -> dict[str, Any]:
    """Return the one-button DocuSeal iPad fill/sign URL & zero-egress writeback target for a form."""
    docuseal_base = os.environ.get("DOCUSEAL_URL", "https://forms.cianfhoghlaim.ie").rstrip("/")
    privacy_tier = "zero_egress_vault" if domain in ("legal_courts", "policing_defence") else "team_education"
    vault_dir = (
        STEDDING_ROOT / "dlithe_vault" / "submitted" / template_slug
        if domain == "legal_courts"
        else STEDDING_ROOT / "chosaint_vault" / "submitted" / template_slug
        if domain == "policing_defence"
        else STEDDING_ROOT / "artifacts" / "education" / "submitted" / template_slug
    )
    llm_route = enforce_zero_egress_llm_route(vault_dir, privacy_tier)

    return {
        "status": "ready",
        "template_slug": template_slug,
        "domain": domain,
        "privacy_tier": privacy_tier,
        "llm_route": llm_route,
        "ipad_form_url": f"{docuseal_base}/d/{template_slug}",
        "writeback_dir": str(vault_dir),
    }


def ingest_annotated_artefact(
    file_path: str,
    domain: str,
    privacy_tier: str = "team_education",
    requested_llm_endpoint: str = "",
) -> dict[str, Any]:
    """Validate privacy routing and register an Apple Pencil annotated PDF for Lakehouse ingestion."""
    llm_route = enforce_zero_egress_llm_route(
        file_path=file_path,
        privacy_tier=privacy_tier,
        requested_endpoint=requested_llm_endpoint,
    )
    target = Path(file_path)
    if not target.is_file():
        return {
            "status": "not_found",
            "file_path": str(target),
            "llm_route": llm_route,
        }

    sha256 = hashlib.sha256(target.read_bytes()).hexdigest()
    return {
        "status": "queued_for_lakehouse",
        "artefact_id": sha256[:16],
        "sha256": sha256,
        "file_path": str(target),
        "domain": domain,
        "privacy_tier": privacy_tier,
        "llm_route": llm_route,
        "ingested_at": datetime.now(timezone.utc).isoformat(),
    }


def query_deployment_drift(
    include_live_docker: bool = True,
    include_live_pangolin: bool = True,
) -> dict[str, Any]:
    """Query 5-plane drift across deployment-choice.yaml, Komodo TOMLs, Docker, Pangolin, and Cloudflare."""
    drift = collect_reconciliation_drift(
        include_live_docker=include_live_docker,
        include_live_pangolin=include_live_pangolin,
    )
    return {
        "drift_count": len(drift),
        "drifted_stacks": drift,
    }


def query_two_zone_edge_and_pangolin_posture() -> dict[str, Any]:
    """Return unified Cloudflare Free-Tier Edge + Pangolin Private Resources & AI Gateway posture."""
    from dlt_sources.infrastructure.infra_catalog import (
        collect_cloudflare_free_tier_posture,
        collect_pangolin_observability_and_ai_gateway,
    )

    checks, gateways = collect_pangolin_observability_and_ai_gateway()
    cf_posture = collect_cloudflare_free_tier_posture()
    return {
        "cloudflare_free_tier": cf_posture[0] if cf_posture else {},
        "pangolin_health_checks_count": len(checks),
        "pangolin_health_checks": checks,
        "pangolin_ai_gateways": gateways,
    }


def reconcile_expected_deployments(
    dry_run: bool = True,
    only_stacks: str = "",
) -> dict[str, Any]:
    """Invoke `bun run iac/cli.ts reconcile` safely from ADK (defaults to dry_run=True)."""
    import subprocess

    cmd = ["bun", "run", "iac/cli.ts", "reconcile"]
    if dry_run:
        cmd.append("--dry-run")
    if only_stacks:
        cmd.append(f"--only={only_stacks}")
    res = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT / "bonneagar"),
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    return {
        "exit_code": res.returncode,
        "dry_run": dry_run,
        "only_stacks": only_stacks,
        "stdout": res.stdout[-2500:],
        "stderr": res.stderr[-1000:],
    }


INFRA_AND_DOCUMENT_TOOLS = [
    query_infra_catalog,
    query_documented_sources,
    query_deployment_drift,
    reconcile_expected_deployments,
    stage_education_paper_for_ipad,
    launch_fillable_form,
    ingest_annotated_artefact,
]
