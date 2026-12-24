"""dlt_sources/infrastructure/infra_catalog.py — Centralised Lakehouse Catalog for bonneagar/,
upstream sources, and cross-domain iPad/Apple Pencil document workflows.

Produces 3 DuckLake / DuckDB tables under schema `infra`:
  1. `infra_stacks`             — every stack in `bonneagar/stacks/*` with status
                                  (`deployed` | `planned` | `documented` | `archived`),
                                  GOLD_STANDARD 6-file compliance, image tags, Pangolin FQDN,
                                  and live Docker status.
  2. `infra_sources`            — unified upstream source catalog from `packages/codeolas/catalog`
                                  and `dlt_sources/` manifests.
  3. `infra_document_workflows` — canonical registry of the 6-stage
                                  Acquire -> Enrich -> Store -> Serve (iPad/Team) -> Writeback -> ADK
                                  pipelines across Comics, Education, Courts/Legal, and Policing/Defence.

Usage:
    uv run python -m dlt_sources.infrastructure.infra_catalog --dry-run
    uv run python -m dlt_sources.infrastructure.infra_catalog --write-duckdb
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import urllib.request
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

try:
    import dlt
except ImportError:  # pragma: no cover - allow pure-Python dry-run without dlt
    dlt = None  # type: ignore[assignment]

REPO_ROOT = Path(__file__).resolve().parents[2]
STACKS_DIR = REPO_ROOT / "bonneagar" / "stacks"
KOMODO_STACKS_DIR = REPO_ROOT / "bonneagar" / "komodo" / "stacks"
DEPLOYMENT_CHOICE_PATH = REPO_ROOT / "deployment-choice.yaml"
CODEOLAS_CATALOG_DIR = REPO_ROOT / "packages" / "codeolas" / "catalog"
DEFAULT_DUCKDB_PATH = REPO_ROOT / "stedding" / "lakehouse" / "infra_catalog.duckdb"

GOLD_STANDARD_FILES = (
    "compose.yaml",
    "sidecar.yaml",
    "secrets.env",
    "pangolin.yaml",
    "blueprint.yaml",
    ".env.example",
)

# Canonical cross-domain document workflow registry (Comics, Education, Courts/Legal, Policing/Defence)
DOCUMENT_WORKFLOWS: list[dict[str, Any]] = [
    {
        "workflow_id": "comics_tuatha",
        "domain": "media_comics",
        "title": "Comic Acquisition, Reading & Scholarship Pipeline",
        "privacy_tier": "public_media",
        "llm_tier": "tier1_gemini_neon",
        "acquire_tool": "mylar3 (Issuarr :8090) + DieselTech CBL",
        "enrich_tool": "comicbox + scripts/comic_intel_hydrate.py (VLM)",
        "storage_root": "stedding/comics",
        "serving_tools": ["codex", "komga"],
        "pangolin_urls": [
            "https://codex.cianfhoghlaim.ie",
            "https://komga.cianfhoghlaim.ie",
            "https://mylar3.cianfhoghlaim.ie",
        ],
        "ipad_clients": ["Codex Web PWA", "Panels (Komga/OPDS)", "Aidoku"],
        "pocketid_groups": ["admins"],
        "adk_tools": "agents.adk.tools.comic_stack_tools",
        "status": "deployed",
    },
    {
        "workflow_id": "education_ie_lc_jc",
        "domain": "education",
        "title": "Irish Leaving Cert & Junior Cycle Exam / Syllabus Apple Pencil -> Celtic HTR Pipeline",
        "privacy_tier": "zero_egress_student_scripts",
        "llm_tier": "tier3_local_gemma4_8888",
        "acquire_tool": "sec_exam_booklet_stager.py + dlt_sources/british_isles/republic_of_ireland",
        "enrich_tool": "annotated_pdf_layer_separator.py + ipad_exam_processor.py + Local Gemma 4 (:8888) + celtic_exam_htr_dataset.py",
        "storage_root": "stedding/education/ie",
        "serving_tools": ["cianfhoghlaim-nua", "webdav-ipad", "stirling-pdf", "paperless-ngx"],
        "pangolin_urls": [
            "https://app.cianfhoghlaim.ie/ipad-exams",
            "https://files.cianfhoghlaim.ie/education/ie",
            "https://stirling.cianfhoghlaim.ie",
            "https://ai.cianfhoghlaim.ie",
        ],
        "cloudflare_public_urls": [
            "https://app.cianfhoghlaim.ie/api/edge/blank-exams",
            "https://docs.cianfhoghlaim.ie/british_isles/republic_of_ireland/",
        ],
        "ipad_clients": [
            "cianfhoghlaim-nua (/ipad-exams Apple Pencil Canvas)",
            "iPadOS Files.app (Apple Pencil Markup over WebDAV)",
            "Saber OSS (WebDAV)",
        ],
        "pocketid_groups": ["admins", "teachers", "students"],
        "adk_tools": "agents.adk.tools.infra_and_document_tools",
        "status": "deployed",
    },
    {
        "workflow_id": "education_uk_alevel_gcse",
        "domain": "education",
        "title": "UK A-Level & GCSE Exam / Mark Scheme Apple Pencil Pipeline",
        "privacy_tier": "team_education",
        "llm_tier": "tier1_gemini_neon",
        "acquire_tool": "dlt_sources/british_isles/{england,wales,scotland,northern_ireland}",
        "enrich_tool": "meaisinfhoghlaim/document_factory/pdf_factory.py + BAML",
        "storage_root": "stedding/education/uk",
        "serving_tools": ["webdav-ipad", "paperless-ngx", "stirling-pdf"],
        "pangolin_urls": [
            "https://files.cianfhoghlaim.ie/education/uk",
            "https://paperless.cianfhoghlaim.ie",
        ],
        "ipad_clients": ["iPadOS Files.app (Apple Pencil Markup)", "GoodNotes (WebDAV)", "Paperless-ngx PWA"],
        "pocketid_groups": ["admins", "teachers", "students"],
        "adk_tools": "agents.adk.tools.infra_and_document_tools",
        "status": "planned",
    },
    {
        "workflow_id": "ciandlithe_court_forms",
        "domain": "legal_courts",
        "title": "Irish Courts Service One-Button Fillable Form & Zero-Egress Vault Pipeline",
        "privacy_tier": "zero_egress_vault",
        "llm_tier": "tier3_local_gemma4_8888",
        "acquire_tool": "sruth/ciandlithe/dlt_sources/court_forms_source.py",
        "enrich_tool": "stirling-pdf + pdf_factory.py + Local Unsloth Gemma 4 (:8888) ONLY",
        "storage_root": "stedding/dlithe_vault/submitted",
        "serving_tools": ["docuseal", "stirling-pdf", "paperless-ngx"],
        "pangolin_urls": [
            "https://forms.cianfhoghlaim.ie",
            "https://stirling.cianfhoghlaim.ie",
        ],
        "ipad_clients": ["DocuSeal Safari PWA (Apple Pencil Fill & Sign)", "Paperless-ngx"],
        "pocketid_groups": ["admins"],
        "adk_tools": "agents.adk.tools.infra_and_document_tools",
        "status": "planned",
    },
    {
        "workflow_id": "cianchosaint_policy_docs",
        "domain": "policing_defence",
        "title": "Policing & Defence Policy PDF Ingestion & Zero-Egress Vault Pipeline",
        "privacy_tier": "zero_egress_vault",
        "llm_tier": "tier3_local_gemma4_8888",
        "acquire_tool": "sruth/cianchosaint/dlt_sources",
        "enrich_tool": "pdf_factory.py + Local Unsloth Gemma 4 (:8888) ONLY",
        "storage_root": "stedding/chosaint_vault",
        "serving_tools": ["paperless-ngx", "stirling-pdf", "docuseal"],
        "pangolin_urls": [
            "https://paperless.cianfhoghlaim.ie",
            "https://forms.cianfhoghlaim.ie",
        ],
        "ipad_clients": ["Paperless-ngx PWA", "DocuSeal Safari PWA"],
        "pocketid_groups": ["admins"],
        "adk_tools": "agents.adk.tools.infra_and_document_tools",
        "status": "planned",
    },
]


def _running_docker_containers() -> set[str]:
    """Return running container names on the local Docker daemon (best-effort)."""
    try:
        res = subprocess.run(
            ["docker", "ps", "--format", "{{.Names}}"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if res.returncode == 0:
            return {line.strip() for line in res.stdout.splitlines() if line.strip()}
    except Exception:
        pass
    return set()


def _load_enabled_stacks() -> dict[str, bool]:
    if not DEPLOYMENT_CHOICE_PATH.is_file():
        return {}
    raw = yaml.safe_load(DEPLOYMENT_CHOICE_PATH.read_text(encoding="utf-8")) or {}
    enabled = raw.get("enabled_stacks") or {}
    return {str(k).replace("_", "-"): bool(v) for k, v in enabled.items()}


def _extract_pangolin_domain(stack_dir: Path) -> str:
    for fname in ("blueprint.yaml", "pangolin.yaml"):
        fp = stack_dir / fname
        if not fp.is_file():
            continue
        try:
            doc = yaml.safe_load(fp.read_text(encoding="utf-8")) or {}
        except Exception:
            continue
        # blueprint.yaml format: private-resources.<name>.full-domain
        for section in ("private-resources", "client-resources"):
            sec = doc.get(section)
            if isinstance(sec, dict):
                for item in sec.values():
                    if isinstance(item, dict) and item.get("full-domain"):
                        return str(item["full-domain"])
        # pangolin.yaml format: pangolin.private-resources.<name>.full-domain
        p = doc.get("pangolin")
        if isinstance(p, dict):
            pr = p.get("private-resources")
            if isinstance(pr, dict):
                for item in pr.values():
                    if isinstance(item, dict) and item.get("full-domain"):
                        return str(item["full-domain"])
    return ""


def _extract_compose_images(stack_dir: Path) -> list[str]:
    for fname in ("compose.yaml", "docker-compose.yaml"):
        fp = stack_dir / fname
        if not fp.is_file():
            continue
        try:
            doc = yaml.safe_load(fp.read_text(encoding="utf-8")) or {}
        except Exception:
            continue
        services = doc.get("services")
        if isinstance(services, dict):
            return [
                str(svc["image"])
                for svc in services.values()
                if isinstance(svc, dict) and svc.get("image")
            ]
    return []


def collect_infra_stacks(
    stacks_dir: Path = STACKS_DIR,
    include_live_docker: bool = True,
) -> list[dict[str, Any]]:
    """Scan bonneagar/stacks/* and classify every stack as deployed, planned, documented, or archived."""
    now = datetime.now(UTC).isoformat()
    enabled_map = _load_enabled_stacks()
    running = _running_docker_containers() if include_live_docker else set()
    rows: list[dict[str, Any]] = []

    if not stacks_dir.is_dir():
        return rows

    for child in sorted(stacks_dir.iterdir()):
        if not child.is_dir() or child.name.startswith("."):
            continue
        if child.name == "_archived":
            for arch in sorted(child.iterdir()):
                if arch.is_dir():
                    rows.append(
                        {
                            "stack_name": arch.name,
                            "path": str(arch.relative_to(REPO_ROOT)),
                            "status": "archived",
                            "enabled_in_deployment_choice": False,
                            "running_locally": False,
                            "gold_standard_score": 0,
                            "missing_gold_files": [],
                            "pangolin_domain": "",
                            "images": _extract_compose_images(arch),
                            "scanned_at": now,
                        }
                    )
            continue

        present = [f for f in GOLD_STANDARD_FILES if (child / f).is_file()]
        missing = [f for f in GOLD_STANDARD_FILES if f not in present]
        is_running = any(
            c == child.name or c.startswith(f"{child.name}-") or c.startswith(f"{child.name}_")
            for c in running
        )
        is_enabled = enabled_map.get(child.name, False)

        if is_running:
            status = "deployed"
        elif is_enabled:
            status = "planned"
        else:
            status = "documented"

        has_komodo_toml = (
            (KOMODO_STACKS_DIR / f"{child.name}-bunchloch.toml").is_file()
            or (KOMODO_STACKS_DIR / f"{child.name}-arm1-oci.toml").is_file()
            or (KOMODO_STACKS_DIR / f"{child.name}.toml").is_file()
        )

        rows.append(
            {
                "stack_name": child.name,
                "path": str(child.relative_to(REPO_ROOT)),
                "status": status,
                "enabled_in_deployment_choice": is_enabled,
                "running_locally": is_running,
                "has_komodo_toml": has_komodo_toml,
                "gold_standard_score": len(present),
                "missing_gold_files": missing,
                "pangolin_domain": _extract_pangolin_domain(child),
                "images": _extract_compose_images(child),
                "scanned_at": now,
            }
        )
    return rows


def collect_infra_sources() -> list[dict[str, Any]]:
    """Collect documented upstream sources from packages/codeolas/catalog and dlt_sources/."""
    now = datetime.now(UTC).isoformat()
    rows: list[dict[str, Any]] = []

    if CODEOLAS_CATALOG_DIR.is_dir():
        for fp in sorted(CODEOLAS_CATALOG_DIR.rglob("*.yaml")):
            try:
                doc = yaml.safe_load(fp.read_text(encoding="utf-8")) or {}
            except Exception:
                continue
            entries = doc.get("sources") if isinstance(doc, dict) else None
            if isinstance(entries, list):
                for item in entries:
                    if not isinstance(item, dict):
                        continue
                    rows.append(
                        {
                            "source_id": str(item.get("id") or item.get("name") or fp.stem),
                            "origin": "codeolas",
                            "kind": str(item.get("kind") or "unknown"),
                            "url": str(item.get("url") or ""),
                            "catalog_file": str(fp.relative_to(REPO_ROOT)),
                            "scanned_at": now,
                        }
                    )

    for dlt_root, origin in (
        (REPO_ROOT / "dlt_sources", "cianfhoghlaim_dlt"),
        (REPO_ROOT / "sruth" / "ciandlithe" / "dlt_sources", "ciandlithe_dlt"),
        (REPO_ROOT / "sruth" / "cianchosaint" / "dlt_sources", "cianchosaint_dlt"),
    ):
        if not dlt_root.is_dir():
            continue
        for fp in sorted(dlt_root.rglob("source.yaml")):
            try:
                doc = yaml.safe_load(fp.read_text(encoding="utf-8")) or {}
            except Exception:
                doc = {}
            rows.append(
                {
                    "source_id": str(doc.get("name") or fp.parent.name),
                    "origin": origin,
                    "kind": str(doc.get("kind") or "dlt_source"),
                    "url": str(doc.get("url") or doc.get("base_url") or ""),
                    "catalog_file": str(fp.relative_to(REPO_ROOT)),
                    "scanned_at": now,
                }
            )
    return rows


def _load_env_var(key: str, default: str = "") -> str:
    if os.environ.get(key):
        return os.environ[key]
    env_file = REPO_ROOT / ".env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == key:
                return v.strip().strip("\"'")
    return default


def _pangolin_get(path: str) -> dict[str, Any] | None:
    api_key = _load_env_var("PANGOLIN_API_KEY")
    if not api_key:
        return None
    base = _load_env_var("PANGOLIN_API", "https://pangolin.cianfhoghlaim.ie/v1").rstrip("/")
    req = urllib.request.Request(
        f"{base}{path}",
        headers={"Authorization": f"Bearer {api_key}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def collect_pangolin_live_state() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Fetch live sites & private resources from Pangolin 1.28.3 Integrations API."""
    now = datetime.now(UTC).isoformat()
    org = _load_env_var("PANGOLIN_ORG_ID", "cianfhoghlaim")
    sites_payload = _pangolin_get(f"/org/{org}/sites") or {}
    raw_sites = (sites_payload.get("data") or {}).get("sites") or []
    sites = [
        {
            "site_id": s.get("siteId") or s.get("id") or 0,
            "nice_id": str(s.get("niceId") or ""),
            "name": str(s.get("name") or ""),
            "online": bool(s.get("online")),
            "type": str(s.get("type") or ""),
            "scanned_at": now,
        }
        for s in raw_sites
        if isinstance(s, dict)
    ]

    res_payload = _pangolin_get(f"/org/{org}/resources") or _pangolin_get(f"/org/{org}/site-resources") or {}
    res_data = res_payload.get("data") or {}
    raw_res = res_data.get("resources") or res_data.get("siteResources") or []
    resources = [
        {
            "resource_id": r.get("siteResourceId") or r.get("resourceId") or 0,
            "nice_id": str(r.get("niceId") or ""),
            "name": str(r.get("name") or ""),
            "full_domain": str(r.get("fullDomain") or ""),
            "destination": str(r.get("destination") or ""),
            "destination_port": int(r.get("destinationPort") or 0),
            "enabled": bool(r.get("enabled", True)),
            "scanned_at": now,
        }
        for r in raw_res
        if isinstance(r, dict)
    ]
    return sites, resources


def collect_reconciliation_drift(
    stacks: list[dict[str, Any]] | None = None,
    pangolin_sites: list[dict[str, Any]] | None = None,
    pangolin_resources: list[dict[str, Any]] | None = None,
    include_live_docker: bool = True,
    include_live_pangolin: bool = True,
) -> list[dict[str, Any]]:
    """Compute 4-plane drift across deployment-choice.yaml, Komodo TOMLs, Docker, and Pangolin."""
    now = datetime.now(UTC).isoformat()
    stacks = stacks if stacks is not None else collect_infra_stacks(include_live_docker=include_live_docker)
    if include_live_pangolin and (pangolin_sites is None or pangolin_resources is None):
        live_sites, live_res = collect_pangolin_live_state()
        pangolin_sites = live_sites if pangolin_sites is None else pangolin_sites
        pangolin_resources = live_res if pangolin_resources is None else pangolin_resources
    else:
        pangolin_sites = pangolin_sites or []
        pangolin_resources = pangolin_resources or []

    routed_domains = {r["full_domain"].lower() for r in pangolin_resources if r.get("full_domain")}
    routed_nice_ids = {r["nice_id"].lower() for r in pangolin_resources if r.get("nice_id")}
    macbook_online = any(s["name"] in ("macbook", "bunchloch") and s["online"] for s in pangolin_sites)

    drift_rows: list[dict[str, Any]] = []
    for s in stacks:
        if not s.get("enabled_in_deployment_choice"):
            continue
        name = s["stack_name"]
        domain = (s.get("pangolin_domain") or "").lower()
        kinds: list[str] = []

        if not s.get("has_komodo_toml"):
            kinds.append("missing_komodo_toml")
        if include_live_docker and not s.get("running_locally"):
            kinds.append("not_running")
        if (
            include_live_pangolin
            and pangolin_resources
            and domain
            and domain not in routed_domains
            and name.lower() not in routed_nice_ids
        ):
            kinds.append("missing_pangolin_route")
        if include_live_pangolin and pangolin_sites and domain and not macbook_online:
            kinds.append("site_offline")

        if kinds:
            drift_rows.append(
                {
                    "stack_name": name,
                    "pangolin_domain": s.get("pangolin_domain") or "",
                    "drift_kinds": kinds,
                    "running_locally": bool(s.get("running_locally")),
                    "has_komodo_toml": bool(s.get("has_komodo_toml")),
                    "remediation_cmd": f"mise run devops:reconcile -- --only={name} --write-lakehouse",
                    "scanned_at": now,
                }
            )
    return drift_rows


from .interactive_workflows import collect_interactive_workflows  # noqa: E402


def collect_pangolin_observability_and_ai_gateway() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Collect Pangolin 1.18+ standalone health checks and AI Gateway providers/resources."""
    now = datetime.now(UTC).isoformat()
    health_yaml = REPO_ROOT / "bonneagar" / "pangolin" / "health-and-alerts.yaml"
    checks: list[dict[str, Any]] = []
    if health_yaml.is_file():
        doc = yaml.safe_load(health_yaml.read_text(encoding="utf-8")) or {}
        for item in doc.get("health-checks") or []:
            if not isinstance(item, dict):
                continue
            checks.append(
                {
                    "check_name": str(item.get("name") or ""),
                    "check_type": str(item.get("type") or "http"),
                    "target": str(item.get("target") or ""),
                    "interval_secs": int(item.get("intervalSecs") or 30),
                    "failure_threshold": int(item.get("failureThreshold") or 3),
                    "source": "declarative_manifest",
                    "scanned_at": now,
                }
            )

    ai_gateways: list[dict[str, Any]] = [
        {
            "gateway_id": "ai-private",
            "fqdn": "ai.cianfhoghlaim.ie",
            "auth_mode": "client_identity",
            "providers": ["unsloth-gemma4-bunchloch", "litellm-bunchloch"],
            "daily_budget_usd": 0.0,
            "zone": "pangolin_private_100_96",
            "scanned_at": now,
        },
        {
            "gateway_id": "ai-public",
            "fqdn": "ai.cianfhoghlaim.ie",
            "auth_mode": "virtual_api_key",
            "providers": ["litellm-bunchloch"],
            "daily_budget_usd": 50.0,
            "zone": "public_key_gated",
            "scanned_at": now,
        },
    ]
    return checks, ai_gateways


def collect_cloudflare_free_tier_posture() -> list[dict[str, Any]]:
    """Audit Cloudflare Free-Tier declarative IaC & Wrangler bindings (5th reconciliation plane)."""
    now = datetime.now(UTC).isoformat()
    cf_pulumi = REPO_ROOT / "bonneagar" / "iac" / "pulumi" / "cloudflare" / "index.ts"
    wrangler_path = REPO_ROOT / "web" / "apps" / "cianfhoghlaim-nua" / "wrangler.toml"

    src = cf_pulumi.read_text(encoding="utf-8") if cf_pulumi.is_file() else ""
    w_src = wrangler_path.read_text(encoding="utf-8") if wrangler_path.is_file() else ""

    waf_slots = len([m for m in src.splitlines() if "Slot " in m and "/5:" in m])
    return [
        {
            "plane_id": "cloudflare_free_tier_zone",
            "domain": "cianfhoghlaim.ie",
            "waf_custom_rules_used": waf_slots,
            "waf_custom_rules_limit": 5,
            "rate_limit_rule_configured": 'phase: "http_ratelimit"' in src,
            "pdf_cache_rule_configured": 'phase: "http_request_cache_settings"' in src,
            "cors_transform_configured": 'phase: "http_response_headers_transform"' in src,
            "ai_crawl_control_enabled": "GPTBot" in src and "ClaudeBot" in src,
            "private_surface_edge_shield": "/api/ipad-exams/" in src and "/api/hitl/" in src,
            "declarative_cloudflared_tunnel": "ZeroTrustTunnelCloudflared" in src,
            "edge_worker_configured": "edge-worker.ts" in w_src,
            "r2_soft_cap_gb": 8.5,
            "r2_free_limit_gb": 10.0,
            "d1_soft_cap_mb": 4000,
            "d1_free_limit_mb": 5120,
            "free_tier_compliant": waf_slots <= 5,
            "scanned_at": now,
        }
    ]


def collect_document_workflows() -> list[dict[str, Any]]:
    """Return the canonical cross-domain document workflow registry."""
    now = datetime.now(UTC).isoformat()
    return [{**wf, "scanned_at": now} for wf in DOCUMENT_WORKFLOWS]


if dlt is not None:

    @dlt.source(name="infra_catalog")
    def infra_catalog_source(
        include_live_docker: bool = True,
        include_live_pangolin: bool = True,
    ) -> Iterator[Any]:
        stacks = collect_infra_stacks(include_live_docker=include_live_docker)
        live_sites, live_res = collect_pangolin_live_state() if include_live_pangolin else ([], [])
        drift = collect_reconciliation_drift(
            stacks=stacks,
            pangolin_sites=live_sites,
            pangolin_resources=live_res,
            include_live_docker=include_live_docker,
            include_live_pangolin=include_live_pangolin,
        )

        @dlt.resource(name="infra_stacks", write_disposition="merge", primary_key="stack_name")
        def infra_stacks() -> Iterator[dict[str, Any]]:
            yield from stacks

        @dlt.resource(name="infra_sources", write_disposition="merge", primary_key="source_id")
        def infra_sources() -> Iterator[dict[str, Any]]:
            yield from collect_infra_sources()

        @dlt.resource(
            name="infra_document_workflows",
            write_disposition="merge",
            primary_key="workflow_id",
        )
        def infra_document_workflows() -> Iterator[dict[str, Any]]:
            yield from collect_document_workflows()

        @dlt.resource(name="infra_pangolin_sites", write_disposition="merge", primary_key="nice_id")
        def infra_pangolin_sites() -> Iterator[dict[str, Any]]:
            yield from live_sites

        @dlt.resource(name="infra_pangolin_resources", write_disposition="merge", primary_key="nice_id")
        def infra_pangolin_resources() -> Iterator[dict[str, Any]]:
            yield from live_res

        @dlt.resource(name="infra_reconciliation_drift", write_disposition="merge", primary_key="stack_name")
        def infra_reconciliation_drift() -> Iterator[dict[str, Any]]:
            yield from drift

        health_checks, ai_gateways = collect_pangolin_observability_and_ai_gateway()
        cf_posture = collect_cloudflare_free_tier_posture()

        @dlt.resource(
            name="infra_interactive_workflows",
            write_disposition="merge",
            primary_key="workflow_id",
        )
        def infra_interactive_workflows() -> Iterator[dict[str, Any]]:
            yield from collect_interactive_workflows(check_services=False)

        @dlt.resource(
            name="infra_pangolin_health_checks",
            write_disposition="merge",
            primary_key="check_name",
        )
        def infra_pangolin_health_checks() -> Iterator[dict[str, Any]]:
            yield from health_checks

        @dlt.resource(
            name="infra_pangolin_ai_gateways",
            write_disposition="merge",
            primary_key="gateway_id",
        )
        def infra_pangolin_ai_gateways() -> Iterator[dict[str, Any]]:
            yield from ai_gateways

        @dlt.resource(
            name="infra_cloudflare_edge",
            write_disposition="merge",
            primary_key="plane_id",
        )
        def infra_cloudflare_edge() -> Iterator[dict[str, Any]]:
            yield from cf_posture

        yield infra_stacks
        yield infra_sources
        yield infra_document_workflows
        yield infra_interactive_workflows
        yield infra_pangolin_sites
        yield infra_pangolin_resources
        yield infra_pangolin_health_checks
        yield infra_pangolin_ai_gateways
        yield infra_cloudflare_edge
        yield infra_reconciliation_drift

else:  # pragma: no cover

    def infra_catalog_source(include_live_docker: bool = True) -> dict[str, list[dict[str, Any]]]:
        return {
            "infra_stacks": collect_infra_stacks(include_live_docker=include_live_docker),
            "infra_sources": collect_infra_sources(),
            "infra_document_workflows": collect_document_workflows(),
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cianfhoghlaim Infrastructure & Document Workflow Catalog")
    parser.add_argument("--dry-run", action="store_true", help="Print summary JSON without writing to DuckDB")
    parser.add_argument("--write-duckdb", action="store_true", help="Load into local DuckDB lakehouse")
    parser.add_argument("--no-docker", action="store_true", help="Skip live docker ps check")
    args = parser.parse_args(argv)

    stacks = collect_infra_stacks(include_live_docker=not args.no_docker)
    sources = collect_infra_sources()
    workflows = collect_document_workflows()
    live_sites, live_res = collect_pangolin_live_state()
    drift = collect_reconciliation_drift(
        stacks=stacks,
        pangolin_sites=live_sites,
        pangolin_resources=live_res,
        include_live_docker=not args.no_docker,
        include_live_pangolin=True,
    )

    by_status: dict[str, int] = {}
    for s in stacks:
        by_status[s["status"]] = by_status.get(s["status"], 0) + 1

    summary = {
        "stacks_total": len(stacks),
        "stacks_by_status": by_status,
        "sources_total": len(sources),
        "document_workflows_total": len(workflows),
        "interactive_workflows_total": len(collect_interactive_workflows(check_services=False)),
        "pangolin_sites_online": sum(1 for s in live_sites if s["online"]),
        "pangolin_resources_live": len(live_res),
        "reconciliation_drift_count": len(drift),
        "deployed_stacks": [s["stack_name"] for s in stacks if s["status"] == "deployed"],
    }

    if args.write_duckdb and dlt is not None:
        DEFAULT_DUCKDB_PATH.parent.mkdir(parents=True, exist_ok=True)
        if os.environ.get("DUCKLAKE_DESTINATION") or os.environ.get("CIANFHOGHLAIM_DUCKDB_PATH"):
            from dlt_sources.common.destinations.destinations import get_destination

            destination = get_destination()
        else:
            destination = dlt.destinations.duckdb(str(DEFAULT_DUCKDB_PATH))
        pipeline = dlt.pipeline(
            pipeline_name="infra_catalog",
            destination=destination,
            dataset_name="infra",
        )
        info = pipeline.run(infra_catalog_source(include_live_docker=not args.no_docker))
        summary["duckdb_path"] = str(DEFAULT_DUCKDB_PATH)
        summary["load_id"] = str(info.loads_ids[0]) if info.loads_ids else ""

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
