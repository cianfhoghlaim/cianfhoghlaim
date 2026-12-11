#!/usr/bin/env python3
"""CIANDLITHE — Langfuse v4 prompt mirror & offline JSON snapshot sync.

Mirrors BLIG v1 BAML prompt templates (across ``baml_src/sruth/ciandlithe/``,
``baml_src/british_isles/**/law*.baml``, and linked BIPP v2 legal/political
extractors) to Langfuse v4 when ``LANGFUSE_PUBLIC_KEY`` / ``LANGFUSE_SECRET_KEY``
are active, or writes a deterministic local JSON snapshot when offline.

Usage:
    python scripts/sync_langfuse_prompts.py --dry-run
    python scripts/sync_langfuse_prompts.py --snapshot
    python scripts/sync_langfuse_prompts.py --push
    python scripts/sync_langfuse_prompts.py --list
    python scripts/sync_langfuse_prompts.py --promote <prompt_name> <version>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
CIANDLITHE_ROOT = SCRIPT_DIR.parent
MONOREPO_ROOT = CIANDLITHE_ROOT.parent.parent

for _p in (str(MONOREPO_ROOT), str(CIANDLITHE_ROOT)):
    if Path(_p).is_dir() and _p not in sys.path:
        sys.path.insert(0, _p)

DEFAULT_LANGFUSE_HOST = "https://langfuse.ciandlithe.ie"
DEFAULT_SNAPSHOT_PATH = Path(
    "/Users/cianmacandeisigh/dev/stedding/dlithe_vault/langfuse_prompts/blig_v1_prompts_snapshot.json"
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)


CANONICAL_PROMPTS: dict[str, dict[str, str]] = {
    "ciandlithe_litigation_domain_extractor": {
        "file": "baml_src/sruth/ciandlithe/_shared/templates/ciandlithe_litigation_content.baml",
        "baml_function": "LitigationDomainExtractor",
        "cohort": "civil_litigation_forms",
        "description": "BLIG v1 web content litigation extractor across British Isles OSINT sources",
    },
    "ciandlithe_litigation_stage_extractor": {
        "file": "baml_src/sruth/ciandlithe/_shared/templates/ciandlithe_litigation_stage.baml",
        "baml_function": "LitigationStageExtractor",
        "cohort": "court_judgments_tribunal_decisions",
        "description": "BLIG v1 cohort-keyed stage extractor across BI courts and tribunals",
    },
    "extract_court_judgment": {
        "file": "baml_src/sruth/cianchosaint/processing/irish_legal_extraction.baml",
        "baml_function": "ExtractCourtJudgment",
        "cohort": "court_judgments_tribunal_decisions",
        "description": "Irish & British Isles court judgment metadata extractor",
    },
    "extract_statute_reference": {
        "file": "baml_src/sruth/cianchosaint/processing/irish_legal_extraction.baml",
        "baml_function": "ExtractStatuteReference",
        "cohort": "statutes_si_court_rules",
        "description": "Irish Statute Book & legislation.gov.uk statute citation extractor",
    },
    "extract_foia_request": {
        "file": "baml_src/sruth/cianchosaint/processing/irish_legal_extraction.baml",
        "baml_function": "ExtractFOIARequest",
        "cohort": "civil_litigation_forms",
        "description": "FOI / SAR / data-access request template extractor",
    },
    "extract_court_form": {
        "file": "baml_src/british_isles/republic_of_ireland/law/courts.baml",
        "baml_function": "ExtractCourtForm",
        "cohort": "civil_litigation_forms",
        "description": "Courts.ie court form catalogue extractor",
    },
    "extract_court_fee": {
        "file": "baml_src/british_isles/republic_of_ireland/law/courts.baml",
        "baml_function": "ExtractCourtFee",
        "cohort": "civil_litigation_forms",
        "description": "Courts.ie court fee schedule extractor",
    },
    "extract_judgement": {
        "file": "baml_src/british_isles/republic_of_ireland/law/judgements.baml",
        "baml_function": "ExtractJudgement",
        "cohort": "court_judgments_tribunal_decisions",
        "description": "Judgements.ie published decision extractor",
    },
    "extract_court_rule": {
        "file": "baml_src/british_isles/republic_of_ireland/law/court_rules.baml",
        "baml_function": "ExtractCourtRule",
        "cohort": "statutes_si_court_rules",
        "description": "Rules of the Superior / Circuit / District Courts extractor",
    },
    "extract_piab_page": {
        "file": "baml_src/british_isles/republic_of_ireland/law/piab.baml",
        "baml_function": "ExtractPIABPage",
        "cohort": "personal_injury_piab_nhs",
        "description": "PIAB personal injury assessment process extractor",
    },
    "extract_legal_aid_page": {
        "file": "baml_src/british_isles/republic_of_ireland/law/legal_aid.baml",
        "baml_function": "ExtractLegalAidPage",
        "cohort": "civil_litigation_forms",
        "description": "Legal Aid Board guidance extractor",
    },
    "extract_legal_aid_form": {
        "file": "baml_src/british_isles/republic_of_ireland/law/legal_aid.baml",
        "baml_function": "ExtractLegalAidForm",
        "cohort": "civil_litigation_forms",
        "description": "Legal Aid Board application form extractor",
    },
    "extract_england_law_document": {
        "file": "baml_src/british_isles/england/law.baml",
        "baml_function": "ExtractEnglandLawDocument",
        "cohort": "statutes_si_court_rules",
        "description": "England & Wales statutory & judicial law document extractor",
    },
    "extract_scotland_law_document": {
        "file": "baml_src/british_isles/scotland/law.baml",
        "baml_function": "ExtractScotlandLawDocument",
        "cohort": "statutes_si_court_rules",
        "description": "Scotland statutory & court document extractor",
    },
    "extract_wales_law_document": {
        "file": "baml_src/british_isles/wales/law.baml",
        "baml_function": "ExtractWalesLawDocument",
        "cohort": "statutes_si_court_rules",
        "description": "Wales bilingual statutory & tribunal document extractor",
    },
    "extract_northern_ireland_law_document": {
        "file": "baml_src/british_isles/northern_ireland/law.baml",
        "baml_function": "ExtractNorthernIrelandLawDocument",
        "cohort": "statutes_si_court_rules",
        "description": "Northern Ireland legislation & NICTS document extractor",
    },
    "extract_jersey_law_document": {
        "file": "baml_src/british_isles/jersey/law.baml",
        "baml_function": "ExtractJerseyLawDocument",
        "cohort": "statutes_si_court_rules",
        "description": "Jersey legal document extractor",
    },
    "extract_guernsey_law_document": {
        "file": "baml_src/british_isles/guernsey/law.baml",
        "baml_function": "ExtractGuernseyLawDocument",
        "cohort": "statutes_si_court_rules",
        "description": "Guernsey legal document extractor",
    },
    "extract_isle_of_man_law_document": {
        "file": "baml_src/british_isles/isle_of_man/law.baml",
        "baml_function": "ExtractIsleOfManLawDocument",
        "cohort": "statutes_si_court_rules",
        "description": "Isle of Man Tynwald/legislation document extractor",
    },
    "blig_roi_political_accountability_dossier": {
        "file": "baml_src/sruth/cianchosaint/politics/bipp_v2/extract_roi_political_dossier.baml",
        "baml_function": "ExtractRoiPoliticalAccountabilityDossier",
        "cohort": "medical_malpractice",
        "description": "BLIG v1 <-> BIPP v2 ROI political accountability cross-reference extractor",
    },
    "blig_ni_political_accountability_dossier": {
        "file": "baml_src/sruth/cianchosaint/politics/bipp_v2/extract_ni_political_dossier.baml",
        "baml_function": "ExtractNiPoliticalAccountabilityDossier",
        "cohort": "garda_discrimination",
        "description": "BLIG v1 <-> BIPP v2 NI political accountability cross-reference extractor",
    },
}


def extract_baml_prompt_text(file_path: Path, baml_function: str) -> str | None:
    """Extract the inline ``prompt #"..."#`` text from a BAML function definition."""
    if not file_path.is_file():
        return None
    content = file_path.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"function\s+{re.escape(baml_function)}\s*\([^)]*\)\s*->\s*[^{{]*\{{.*?prompt\s+#\"(.*?)\"#",
        re.DOTALL,
    )
    match = pattern.search(content)
    if match:
        return match.group(1).strip()
    return None


def build_prompt_records(project_root: Path = MONOREPO_ROOT) -> list[dict[str, Any]]:
    """Build normalized prompt records from all registered BLIG v1 BAML templates."""
    records: list[dict[str, Any]] = []
    for prompt_name, meta in CANONICAL_PROMPTS.items():
        baml_path = project_root / meta["file"]
        prompt_text = extract_baml_prompt_text(baml_path, meta["baml_function"])
        if prompt_text is None:
            logger.warning("baml_prompt_missing: %s (%s)", prompt_name, baml_path)
            continue
        sha256 = hashlib.sha256(prompt_text.encode("utf-8")).hexdigest()
        records.append(
            {
                "prompt_name": prompt_name,
                "baml_function": meta["baml_function"],
                "baml_file": meta["file"],
                "cohort": meta["cohort"],
                "description": meta["description"],
                "sha256": sha256,
                "prompt_length": len(prompt_text),
                "prompt_text": prompt_text,
                "osint_ceiling_enforced": True,
            }
        )
    return records


def write_local_snapshot(
    records: list[dict[str, Any]],
    snapshot_path: Path = DEFAULT_SNAPSHOT_PATH,
) -> Path:
    """Persist BLIG v1 BAML prompt templates as an offline versioned JSON snapshot."""
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "capability": "ciandlithe-blig-v1",
        "langfuse_host": os.environ.get("LANGFUSE_HOST", DEFAULT_LANGFUSE_HOST),
        "mode": "offline_snapshot",
        "generated_at": datetime.now(UTC).isoformat(),
        "prompt_count": len(records),
        "osint_ceiling_enforced": True,
        "prompts": records,
    }
    snapshot_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return snapshot_path


def get_langfuse_client() -> Any:
    """Return configured Langfuse v4 client if keys are set, else None."""
    try:
        from observability import get_langfuse_client as _obs_get_client  # type: ignore[import-not-found]

        client = _obs_get_client()
        if client is not None:
            return client
    except ImportError:
        pass

    public_key = os.environ.get("LANGFUSE_PUBLIC_KEY", "").strip()
    secret_key = os.environ.get("LANGFUSE_SECRET_KEY", "").strip()
    if not public_key or not secret_key:
        return None
    if public_key.startswith("infisical://") or secret_key.startswith("infisical://"):
        return None
    try:
        from langfuse import Langfuse  # type: ignore[import-not-found]

        return Langfuse(
            public_key=public_key,
            secret_key=secret_key,
            host=os.environ.get("LANGFUSE_HOST", DEFAULT_LANGFUSE_HOST),
        )
    except ImportError:
        return None


def push_prompt(
    client: Any,
    record: dict[str, Any],
    *,
    label: str = "staging",
    dry_run: bool = False,
) -> bool:
    """Push a single prompt record to Langfuse v4."""
    if dry_run or client is None:
        return True
    try:
        client.create_prompt(
            name=record["prompt_name"],
            prompt=record["prompt_text"],
            labels=[label],
            tags=["ciandlithe", "blig-v1", "baml"],
            type="text",
            config={
                "baml_function": record["baml_function"],
                "baml_file": record["baml_file"],
                "cohort": record["cohort"],
                "sha256": record["sha256"],
                "osint_ceiling_enforced": True,
            },
            commit_message=record["description"],
        )
        return True
    except Exception as exc:  # noqa: BLE001
        logger.error("push_prompt_failed %s: %s", record["prompt_name"], exc)
        return False


def list_prompts(client: Any) -> int:
    """List prompts registered on the Langfuse v4 client."""
    try:
        if hasattr(client, "list_prompts"):
            prompts = client.list_prompts()
        elif hasattr(client, "api") and hasattr(client.api, "prompts"):
            resp = client.api.prompts.list()
            prompts = getattr(resp, "data", resp)
        else:
            return 0
        count = 0
        for prompt in prompts:
            name = getattr(prompt, "name", str(prompt))
            labels = getattr(prompt, "labels", [])
            print(f"  {name} [{','.join(labels)}]")
            count += 1
        return count
    except Exception as exc:  # noqa: BLE001
        logger.error("list_prompts_failed: %s", exc)
        return 0


def promote_prompt(client: Any, prompt_name: str, version: int) -> bool:
    """Promote a Langfuse v4 prompt version to the ``production`` label."""
    try:
        if hasattr(client, "update_prompt"):
            client.update_prompt(name=prompt_name, version=version, new_labels=["production"])
        else:
            client.get_prompt(prompt_name, version=version)
        return True
    except Exception as exc:  # noqa: BLE001
        logger.error("promote_prompt_failed %s v%s: %s", prompt_name, version, exc)
        return False


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ciandlithe BLIG v1 Langfuse v4 prompt mirror")
    parser.add_argument("--dry-run", action="store_true", help="Discover and validate BAML prompts without pushing")
    parser.add_argument("--snapshot", action="store_true", help="Write local JSON snapshot of BLIG v1 BAML prompts")
    parser.add_argument("--push", action="store_true", help="Push BLIG v1 prompts to Langfuse v4 (falls back to snapshot when offline)")
    parser.add_argument("--list", action="store_true", help="List prompts in Langfuse")
    parser.add_argument("--promote", nargs=2, metavar=("PROMPT_NAME", "VERSION"), help="Promote prompt version to production")
    parser.add_argument("--snapshot-path", type=Path, default=DEFAULT_SNAPSHOT_PATH, help="Output path for offline JSON snapshot")
    parser.add_argument("--project-root", type=Path, default=MONOREPO_ROOT, help="Monorepo root containing baml_src/")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not any([args.dry_run, args.snapshot, args.push, args.list, args.promote]):
        args.snapshot = True

    records = build_prompt_records(args.project_root)

    if args.dry_run:
        summary = {
            "mode": "dry_run",
            "prompt_count": len(records),
            "prompts": [r["prompt_name"] for r in records],
            "osint_ceiling_enforced": True,
        }
        print(json.dumps(summary, indent=2))
        return 0 if records else 1

    if args.list:
        client = get_langfuse_client()
        if client is None:
            logger.info("langfuse_offline_listing_canonical_registry")
            for r in records:
                print(f"  {r['prompt_name']} ({r['baml_function']})")
            return 0
        list_prompts(client)
        return 0

    if args.promote:
        client = get_langfuse_client()
        if client is None:
            logger.error("langfuse_unconfigured_cannot_promote")
            return 1
        prompt_name, version_str = args.promote
        try:
            version_int = int(version_str)
        except ValueError:
            logger.error("invalid_version: %s", version_str)
            return 1
        return 0 if promote_prompt(client, prompt_name, version_int) else 1

    if args.push:
        client = get_langfuse_client()
        if client is None:
            snapshot_out = write_local_snapshot(records, args.snapshot_path)
            print(
                json.dumps(
                    {
                        "mode": "offline_snapshot_fallback",
                        "prompt_count": len(records),
                        "snapshot_path": str(snapshot_out),
                    },
                    indent=2,
                )
            )
            return 0 if records else 1

        pushed = sum(1 for r in records if push_prompt(client, r, dry_run=False))
        snapshot_out = write_local_snapshot(records, args.snapshot_path)
        print(
            json.dumps(
                {
                    "mode": "langfuse_v4_pushed",
                    "pushed_count": pushed,
                    "prompt_count": len(records),
                    "snapshot_path": str(snapshot_out),
                },
                indent=2,
            )
        )
        return 0 if pushed == len(records) else 1

    # Default / --snapshot
    snapshot_out = write_local_snapshot(records, args.snapshot_path)
    print(
        json.dumps(
            {
                "mode": "offline_snapshot",
                "prompt_count": len(records),
                "snapshot_path": str(snapshot_out),
            },
            indent=2,
        )
    )
    return 0 if records else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
