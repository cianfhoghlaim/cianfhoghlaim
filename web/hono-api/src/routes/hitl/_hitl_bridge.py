"""Python JSON bridge for Hono `/api/hitl/*` and `/api/ops/*` routes.

Invoked via `uv run python web/hono-api/src/routes/hitl/_hitl_bridge.py <cmd>`
to avoid Node/Bun native DuckDB ABI issues while sharing 100% of business logic
with `observability/hitl_ops_service.py` and the Marimo workbenches.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[5]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from observability.hitl_ops_service import (  # noqa: E402
    HitlReviewStore,
    compute_anam_delta_e,
    get_architecture_topology_and_explanations,
    get_bonneagar_and_lakehouse_status,
    get_hitl_queue,
    get_lakehouse_and_observability_snapshot,
    plan_or_execute_ops_action,
    preview_caighdean_normalization,
    revalidate_ipad_response,
    seed_hitl_demo_workspace,
)
from observability.storage_inventory_service import (  # noqa: E402
    get_storage_and_lakehouse_map,
)
from observability.syllabus_provenance_service import (  # noqa: E402
    get_british_isles_subject_catalog,
    get_syllabus_provenance,
    list_provenance_subjects,
)


def _read_stdin_json() -> dict[str, Any]:
    raw = sys.stdin.read().strip()
    if not raw:
        return {}
    data = json.loads(raw)
    return data if isinstance(data, dict) else {}


def main() -> int:
    parser = argparse.ArgumentParser(description="Hono HITL & Ops Python Bridge")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("seed-demo")

    p_q = sub.add_parser("queue")
    p_q.add_argument("--domain", required=True)
    p_q.add_argument("--limit", type=int, default=20)

    sub.add_parser("validate")
    sub.add_parser("approve")
    sub.add_parser("export-qlora")
    sub.add_parser("save-region")
    sub.add_parser("save-comparison")
    sub.add_parser("save-photo-route")
    sub.add_parser("save-deep-research")
    p_exp = sub.add_parser("export-gold")
    p_exp.add_argument("--domain", required=True)
    sub.add_parser("architecture")

    p_st = sub.add_parser("stacks")
    p_st.add_argument("--live-docker", action="store_true")

    sub.add_parser("ops-action")
    sub.add_parser("observability")
    sub.add_parser("storage-map")
    sub.add_parser("provenance-subjects")
    sub.add_parser("provenance-catalog")
    p_prov = sub.add_parser("provenance-syllabus")
    p_prov.add_argument("--subject", required=True)
    p_prov.add_argument("--subnation", default="ie")
    p_prov.add_argument("--qualification", default="leaving_certificate")

    args = parser.parse_args()
    try:
        if args.cmd == "seed-demo":
            out = seed_hitl_demo_workspace()
        elif args.cmd == "queue":
            out = get_hitl_queue(args.domain, limit=args.limit)
        elif args.cmd == "validate":
            payload = _read_stdin_json()
            domain = str(payload.get("domain", "ipad_exams"))
            if domain == "ipad_exams":
                out = revalidate_ipad_response(
                    subject_slug=str(payload.get("subject_slug", "mathematics")),
                    transcript=str(payload.get("transcript", "")),
                    latex_steps=list(payload.get("latex_steps") or []),
                    chemical_equations=list(payload.get("chemical_equations") or []),
                    code_blocks=list(payload.get("code_blocks") or []),
                    language_code=str(payload.get("language_code", "ga")),
                )
            elif domain == "heritage_htr":
                out = preview_caighdean_normalization(str(payload.get("diplomatic_text", "")))
            elif domain == "media_intel":
                out = compute_anam_delta_e(list(payload.get("palette_hex") or []))
            else:
                raise ValueError(f"Unsupported validation domain: {domain}")
        elif args.cmd == "approve":
            payload = _read_stdin_json()
            domain = str(payload.get("domain", ""))
            store = HitlReviewStore()
            if domain == "syllabus_provenance":
                out = store.approve_syllabus_provenance(payload)
            elif domain == "zotero":
                out = store.approve_zotero(payload)
            elif domain == "ipad_exams":
                out = store.approve_ipad_exam(payload)
            elif domain == "heritage_htr":
                out = store.approve_heritage_htr(payload)
            elif domain == "media_intel":
                out = store.approve_media_descriptor(payload)
            else:
                raise ValueError(f"Unsupported approval domain: {domain}")
            out["hitl_counts"] = store.summary_counts()
        elif args.cmd == "export-qlora":
            out = HitlReviewStore().export_approved_heritage_qlora_jsonl()
        elif args.cmd == "save-region":
            store = HitlReviewStore()
            out = store.save_region_annotation(_read_stdin_json())
            out["hitl_counts"] = store.summary_counts()
        elif args.cmd == "save-comparison":
            store = HitlReviewStore()
            out = store.save_model_comparison(_read_stdin_json())
            out["hitl_counts"] = store.summary_counts()
        elif args.cmd == "save-photo-route":
            store = HitlReviewStore()
            out = store.save_photo_routing_decision(_read_stdin_json())
            out["hitl_counts"] = store.summary_counts()
        elif args.cmd == "save-deep-research":
            store = HitlReviewStore()
            out = store.save_deep_research_verification(_read_stdin_json())
            out["hitl_counts"] = store.summary_counts()
        elif args.cmd == "export-gold":
            out = HitlReviewStore().export_gold_dataset(args.domain)
        elif args.cmd == "architecture":
            out = get_architecture_topology_and_explanations()
        elif args.cmd == "stacks":
            out = get_bonneagar_and_lakehouse_status(include_live_docker=bool(args.live_docker))
        elif args.cmd == "ops-action":
            payload = _read_stdin_json()
            out = plan_or_execute_ops_action(
                action_kind=str(payload.get("actionKind") or payload.get("action_kind") or ""),
                target_id=str(payload.get("targetId") or payload.get("target_id") or ""),
                dry_run=bool(payload.get("dryRun", payload.get("dry_run", True))),
            )
        elif args.cmd == "observability":
            out = get_lakehouse_and_observability_snapshot()
        elif args.cmd == "storage-map":
            out = get_storage_and_lakehouse_map(include_live_docker=True)
        elif args.cmd == "provenance-subjects":
            out = {"subjects": list_provenance_subjects()}
        elif args.cmd == "provenance-catalog":
            out = get_british_isles_subject_catalog()
        elif args.cmd == "provenance-syllabus":
            out = get_syllabus_provenance(
                args.subject,
                subnation=args.subnation,
                qualification=args.qualification,
            )
        else:
            raise ValueError(f"Unknown command: {args.cmd}")

        print(json.dumps(out, default=str))
        return 0
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
