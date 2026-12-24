#!/usr/bin/env python3
"""Register canonical Bonneagar & Codeolas Prompt-as-IaC templates in MLflow 3.18+ Prompt Registry.

Usage:
    # Preview all 6 templates (default, zero network calls):
    .venv/bin/python bonneagar/scripts/register_iac_prompts.py --dry-run

    # Register in MLflow Prompt Registry and promote alias @production:
    .venv/bin/python bonneagar/scripts/register_iac_prompts.py --apply \
        --tracking-uri http://127.0.0.1:5050

Zero secrets, cookies, tokens, or private data are embedded in any template.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from dataclasses import dataclass

DEFAULT_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "https://mlflow.cianfhoghlaim.ie")
DEFAULT_ALIAS = "production"


@dataclass(frozen=True)
class IacPromptSpec:
    """One versioned Prompt-as-IaC definition for MLflow Prompt Registry."""

    name: str
    commit_message: str
    tags: dict[str, str]
    template: str


CANONICAL_PROMPTS: tuple[IacPromptSpec, ...] = (
    IacPromptSpec(
        name="bonneagar-pangolin-private-diag",
        commit_message="Initial Prompt-as-IaC diagnostic for Pangolin private resource & Pocket ID SSO.",
        tags={
            "domain": "bonneagar",
            "component": "pangolin",
            "mode": "read_only_first",
            "tier": "hitl_browser_mcp",
            "schema_version": "v1",
        },
        template=(
            "You are diagnosing a private Pangolin resource (`{{resource_fqdn}}`) in org `{{org_id}}`.\n\n"
            "Rules:\n"
            "- Read-only probes first. Never print or persist secrets, API keys, cookies, or session tokens.\n"
            "- Never bypass MFA, passkeys, OIDC login, or CAPTCHAs; pause for human sign-in when gated.\n\n"
            "Checklist:\n"
            "1. Confirm active Pangolin org is `{{org_id}}` (not default/stale org).\n"
            "2. Check resource definition in `bonneagar/pangolin/private-resources.blueprint.yaml`:\n"
            "   explicit `sites`, `enabled: true`, `ssl: true`, and non-empty `users`/`roles`/`machines`.\n"
            "3. Verify client path: `User Devices` WireGuard vs `olm` machine client and run `scutil --dns`.\n"
            "   Flag Chrome DoH if split-DNS resolution for `{{resource_fqdn}}` is bypassed.\n"
            "4. Verify IdP wiring: global `/admin/idp` (`pocketid`) vs org-scoped IdP.\n"
            "5. Probe `https://{{resource_fqdn}}/health` and record HTTP status + content-type "
            "(HTML auth gate vs backend JSON/OK).\n"
            "6. If drift exists, propose `bash bonneagar/pangolin/apply-blueprint.sh "
            "bonneagar/pangolin/private-resources.blueprint.yaml` (or Komodo procedure "
            "`reconcile-pangolin-private.toml`) for human approval.\n"
        ),
    ),
    IacPromptSpec(
        name="bonneagar-chrome-cdp-preflight",
        commit_message="Initial Prompt-as-IaC preflight for loopback-only Chrome CDP :9222 HITL profile.",
        tags={
            "domain": "bonneagar",
            "component": "browser_mcp",
            "mode": "read_only_first",
            "tier": "hitl_browser_mcp",
            "schema_version": "v1",
        },
        template=(
            "Run a read-only preflight check for the local Chrome CDP HITL debugging endpoint "
            "(`127.0.0.1:{{cdp_port}}`).\n\n"
            "Security invariants:\n"
            "- CDP MUST bind strictly to loopback (`127.0.0.1`, never `0.0.0.0`).\n"
            "- Profile dir MUST live under gitignored `stedding/browser-profiles/admin-sso`.\n"
            "- Never read, log, or export cookies, localStorage tokens, or saved passwords.\n\n"
            "Checklist:\n"
            "1. Check listener ownership on `127.0.0.1:{{cdp_port}}` (`lsof -nP -iTCP:{{cdp_port}} -sTCP:LISTEN`).\n"
            "2. Check for stale `DevToolsActivePort` lock file in the profile directory if connection fails.\n"
            "3. Probe `http://127.0.0.1:{{cdp_port}}/json/version` and verify JSON response.\n"
            "4. Confirm `.gemini/mcp_config.template.json` lists separate `chrome` (unattached) and "
            "`chrome-cdp` (`--browserUrl=http://127.0.0.1:{{cdp_port}}`) entries.\n"
            "5. If stopped, instruct the user to run `mise run browser:admin-sso:up` and sign in manually.\n"
        ),
    ),
    IacPromptSpec(
        name="bonneagar-mlflow-stack-diag",
        commit_message="Initial Prompt-as-IaC diagnostic for MLflow v3.18+ stack on local dev or arm1-oci.",
        tags={
            "domain": "bonneagar",
            "component": "mlflow",
            "mode": "read_only_first",
            "tier": "api_and_docker_probe",
            "schema_version": "v1",
        },
        template=(
            "Diagnose the MLflow `{{target_version}}` stack at `{{tracking_uri}}` "
            "(environment: `{{environment}}`).\n\n"
            "Rules:\n"
            "- Read-only checks first. Redact all DB passwords, S3 keys, and Infisical tokens.\n"
            "- Never modify `leabharlann/` or send `stedding/` vault artifacts to external APIs.\n\n"
            "Checklist:\n"
            "1. Probe `{{tracking_uri}}/health` (expect `OK`) and `{{tracking_uri}}/version` "
            "(expect `{{target_version}}`).\n"
            "2. Verify image alignment across `bonneagar/stacks/mlflow/{Dockerfile.mlflow,compose.yaml,compose.oci.yaml}` "
            "and confirm `psycopg[binary]` is installed for SQLAlchemy 2.x `postgresql://` URIs.\n"
            "3. Check container health and networks: `mlflow`, `lakehouse-postgres` (DB `mlflow`), "
            "`lakehouse-garage` (bucket `mlflow-artifacts`), and `lakehouse_lakehouse` network attachment.\n"
            "4. Validate compose syntax: `docker compose --env-file bonneagar/stacks/mlflow/.env.dev "
            "-f bonneagar/stacks/mlflow/compose.yaml -f bonneagar/stacks/mlflow/sidecar.yaml "
            "-f bonneagar/stacks/mlflow/compose.dev.yaml config --quiet`.\n"
            "5. Check env-var consistency (`POSTGRES_USER`/`POSTGRES_PASSWORD` and "
            "`http://lakehouse-otel-collector:4318/v1/traces`) and note macOS OrbStack `:5000` -> `:5050` override.\n"
            "6. Run read-only `.venv/bin/python` check against `search_experiments()` and "
            "`mlflow.genai.label_schemas.list_label_schemas()` without mutating server state.\n"
        ),
    ),
    IacPromptSpec(
        name="bonneagar-gdrive-rclone-parity",
        commit_message="Initial Prompt-as-IaC parity check for remote Google Drive Photos folder via rclone.",
        tags={
            "domain": "bonneagar",
            "component": "gdrive_rclone",
            "mode": "read_only_first",
            "tier": "rclone_metadata_probe",
            "schema_version": "v1",
        },
        template=(
            "Run a read-only parity and privacy audit between local source `{{local_source_path}}` "
            "and Google Drive folder ID from env var `LEABHARLANN_PHOTOS_GDRIVE_FOLDER_ID` "
            "(remote: `{{rclone_remote}}`).\n\n"
            "Rules:\n"
            "- Metadata only. NEVER copy, upload, delete, or expose private photo contents or filenames.\n"
            "- NEVER print rclone OAuth tokens, `client_secret`, or Infisical credentials.\n"
            "- Enforce `LEABHARLANN_PHOTOS_INCLUDE_GPS=false` unless explicitly opted in.\n\n"
            "Checklist:\n"
            "1. Confirm `LEABHARLANN_PHOTOS_GDRIVE_FOLDER_ID` is set (note: Drive for Desktop `Computers/` "
            "folders sit outside `My Drive` root and require `--drive-root-folder-id` or "
            "`{{rclone_remote}},root_folder_id=<ID>:`).\n"
            "2. Run read-only object/byte count: "
            "`rclone size --drive-root-folder-id \"$LEABHARLANN_PHOTOS_GDRIVE_FOLDER_ID\" {{rclone_remote}}:` "
            "and compare exact file count + byte total against `{{local_source_path}}`.\n"
            "3. Verify folder sharing permissions via Drive metadata API (flag `anyoneWithLink` if present "
            "so the owner can restrict access).\n"
            "4. Confirm vault exclusion patterns (`dlithe_vault`, `chosaint_vault`, `identity`, `.gnupg`, "
            "`*.key`, `*.pem`) remain active in `dlt_sources/common/destinations/gdrive_rclone.py`.\n"
            "5. Report parity delta, sharing status, and whether `dlt_sources.local.library_export.get_photos_rclone_spec()` "
            "resolves cleanly.\n"
        ),
    ),
    IacPromptSpec(
        name="codeolas-deep-research-source-planner",
        commit_message="Add generalised Deep Research -> Codeolas/DLT multi-modal source planner prompt.",
        tags={
            "domain": "codeolas",
            "component": "source_planner",
            "mode": "read_only_first",
            "tier": "prompt_as_iac",
            "schema_version": "v1",
        },
        template=(
            "Convert the provided Deep Research report or URL (`{{research_source}}`) for target vertical "
            "`{{target_vertical}}` (`cianfhoghlaim` | `sruth/ciandlithe` | `sruth/cianchosaint`) into a "
            "structured multi-modal YAML source plan ready for `packages/codeolas/catalog/*.yaml` and `dlt_sources/`.\n\n"
            "Rules:\n"
            "- Prefer cheapest-first deterministic ingestion over heavy browser automation or raw video downloads.\n"
            "- NEVER fabricate YouTube `UC...` channel IDs, API keys, or URLs; mark unverified IDs as TODO.\n"
            "- Respect Zone-B air-gap rules for `sruth/cianchosaint` / `sruth/ciandlithe` vault items.\n\n"
            "Classify every discovered upstream source into one of the 6 canonical modalities:\n"
            "1. `github_repo`: `owner/repo` (add `clone: true` only when upstream code indexing is needed).\n"
            "2. `docs_site`: official `https://` URL (prefer `llms.txt` or sitemap XML).\n"
            "3. `blog_feed` / REST API: RSS 2.0, Atom 1.0, XML sitemap, or documented JSON endpoint (`max_posts`).\n"
            "4. `youtube_channel`: verified `UC...` channel ID using Atom 1.0 discovery + optional `yt-dlp` VTT transcripts (zero MP4 bloat).\n"
            "5. `browser_mcp_visual`: JS-rendered diagrams, carousels, or interactive views requiring Tier-1 Chrome CDP / `browser` subagent + multimodal `read_file`.\n"
            "6. `local_path` / `media_dir`: local PDFs, exports, or screenshots (`private: true` for `stedding/`, `shippable: false` for copyrighted/media captures, offload via `rclone` to Google Drive Plane 3).\n\n"
            "Output:\n"
            "- Valid YAML snippet for `packages/codeolas/catalog/<domain>.yaml`.\n"
            "- Short table listing modality, locator, update cadence, privacy zone (`Zone-A` vs `Zone-B`), and downstream sink (`DuckLake` / `CocoIndex` / `LanceDB`).\n"
        ),
    ),
    IacPromptSpec(
        name="codeolas-visual-browser-capture",
        commit_message="Add generalised Tier-1 browser MCP + multimodal visual capture prompt.",
        tags={
            "domain": "codeolas",
            "component": "browser_mcp_visual",
            "mode": "read_only_first",
            "tier": "hitl_browser_mcp",
            "schema_version": "v1",
        },
        template=(
            "Capture and document a visual web resource (`{{target_url}}`) for vertical `{{target_vertical}}` "
            "(slug: `{{capture_slug}}`) using Tier-1 live Chrome CDP (`127.0.0.1:9222`) or the `browser` subagent "
            "plus multimodal `read_file`.\n\n"
            "Security & compliance rules:\n"
            "- NEVER bypass login walls, MFA, passkeys, paywalls, or CAPTCHAs; pause for human sign-in when gated.\n"
            "- NEVER extract, log, or store cookies, session tokens, or private account data.\n"
            "- Treat captured visuals/screenshots as `shippable: false` (description-only in tracked Markdown; raw images stay in gitignored `stedding/`).\n"
            "- For `Zone-B` vault material, use local Gemma 4 (`:8888`) instead of external cloud VLMs.\n\n"
            "Steps:\n"
            "1. Open `{{target_url}}` in read-only mode; capture clean slide/diagram screenshots into `stedding/lakehouse/{{capture_slug}}/`.\n"
            "2. Inspect each captured image via multimodal `read_file` and transcribe text, architecture boxes, links, and tables verbatim.\n"
            "3. Record provenance metadata: source URL, capture timestamp (UTC), SHA-256 of each image, `shippable: false`, and any linked reference URLs.\n"
            "4. Emit a concise Markdown summary ready for `docs/`, `README.md`, or `dlt_sources/` ingestion without committing raw binary images to Git.\n"
            "5. If archiving long-term, note optional `rclone` offload to Google Drive Plane 3 (MacBook as intermediary scratch).\n"
        ),
    ),
)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Register canonical Bonneagar Prompt-as-IaC templates in MLflow 3.18+ Prompt Registry."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Print all prompt templates and metadata without contacting MLflow (default).",
    )
    mode.add_argument(
        "--apply",
        action="store_true",
        help="Register prompts in MLflow Prompt Registry and set the target alias.",
    )
    parser.add_argument(
        "--tracking-uri",
        default=DEFAULT_TRACKING_URI,
        help="MLflow tracking URI (default: $MLFLOW_TRACKING_URI or https://mlflow.cianfhoghlaim.ie).",
    )
    parser.add_argument(
        "--alias",
        default=DEFAULT_ALIAS,
        help=f"Prompt alias to assign on --apply (default: {DEFAULT_ALIAS}).",
    )
    return parser.parse_args(argv)


def print_dry_run(prompts: Sequence[IacPromptSpec], tracking_uri: str, alias: str) -> None:
    print(f"DRY RUN — {len(prompts)} canonical Prompt-as-IaC templates (no network calls)")
    print(f"Target tracking URI: {tracking_uri}")
    print(f"Target alias: @{alias}")
    print("=" * 72)
    for idx, spec in enumerate(prompts, start=1):
        tag_str = ", ".join(f"{k}={v}" for k, v in sorted(spec.tags.items()))
        print(f"[{idx}/{len(prompts)}] {spec.name}")
        print(f"  commit: {spec.commit_message}")
        print(f"  tags:   {tag_str}")
        print(f"  chars:  {len(spec.template)}")
        first_line = spec.template.splitlines()[0] if spec.template else ""
        print(f"  lead:   {first_line}")
        print("-" * 72)
    print("Run with --apply --tracking-uri <uri> to register in MLflow Prompt Registry.")


def apply_prompts(prompts: Sequence[IacPromptSpec], tracking_uri: str, alias: str) -> int:
    import mlflow
    import mlflow.genai

    mlflow.set_tracking_uri(tracking_uri)
    print(f"Applying {len(prompts)} prompts to MLflow at {tracking_uri} (alias=@{alias})...")
    for spec in prompts:
        prompt_version = mlflow.genai.register_prompt(
            name=spec.name,
            template=spec.template,
            commit_message=spec.commit_message,
            tags=spec.tags,
        )
        mlflow.genai.set_prompt_alias(
            name=spec.name,
            alias=alias,
            version=prompt_version.version,
        )
        print(f"  registered prompts:/{spec.name}@{alias} (version={prompt_version.version})")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    if args.apply:
        return apply_prompts(CANONICAL_PROMPTS, args.tracking_uri, args.alias)
    print_dry_run(CANONICAL_PROMPTS, args.tracking_uri, args.alias)
    return 0


if __name__ == "__main__":
    sys.exit(main())
