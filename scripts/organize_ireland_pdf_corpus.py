"""Stage 0 Zero-Network Ireland PDF Corpus Organizer.

Scans `../stedding/downloads/british_isles/republic_of_ireland/pdf_corpus/`
(`curriculumonline.ie`, `examinations.ie`, `ncca.ie`) and creates clean,
non-destructive, idempotent symlinks into:
  - `republic_of_ireland/leaving_certificate/<subject>/<filename>.pdf`
  - `republic_of_ireland/junior_cycle/<subject>/<filename>.pdf`

Uses the canonical SEC numeric exam code & NCCA subject keyword classifier from
`scripts/sync_british_isles_corpus_to_lakehouse.py` — closing Ireland's missing
subject folders with zero network requests and zero duplicated bytes on disk.

Usage:
    uv run python scripts/organize_ireland_pdf_corpus.py --dry-run
    uv run python scripts/organize_ireland_pdf_corpus.py --apply
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from observability.storage_inventory_service import downloads_root  # noqa: E402
from scripts.sync_british_isles_corpus_to_lakehouse import _classify_pdf  # noqa: E402


def organize_ireland_corpus(*, apply: bool = False, root: Path | None = None) -> dict[str, Any]:
    ie_root = (root or downloads_root()) / "republic_of_ireland"
    corpus_dir = ie_root / "pdf_corpus"
    if not corpus_dir.exists():
        return {"ok": False, "error": f"Not found: {corpus_dir}", "linked": 0}

    linked = 0
    skipped_existing = 0
    unclassified = 0
    by_target: dict[str, int] = {}

    for pdf in sorted(corpus_dir.rglob("*.pdf")):
        if not pdf.is_file():
            continue
        rel = pdf.relative_to(ie_root).parts
        qual, subj, _kind = _classify_pdf("ie", rel, pdf.name)
        lower = pdf.name.lower()
        if subj != "general" and qual not in ("leaving_certificate", "junior_cycle"):
            if "junior" in lower or lower.startswith("jc"):
                qual = "junior_cycle"
            else:
                qual = "leaving_certificate"
        if qual not in ("leaving_certificate", "junior_cycle") or subj == "general":
            unclassified += 1
            continue

        dest_dir = ie_root / qual / subj
        dest_link = dest_dir / pdf.name
        key = f"{qual}/{subj}"

        if dest_link.exists() or dest_link.is_symlink():
            skipped_existing += 1
            continue

        if apply:
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest_link.symlink_to(pdf.resolve())
        linked += 1
        by_target[key] = by_target.get(key, 0) + 1

    return {
        "ok": True,
        "apply": apply,
        "linked": linked,
        "skipped_existing": skipped_existing,
        "unclassified": unclassified,
        "by_target": dict(sorted(by_target.items())),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Non-destructively bucket Ireland pdf_corpus PDFs via symlinks")
    parser.add_argument("--apply", action="store_true", help="Create symlinks (default: dry-run)")
    parser.add_argument("--dry-run", action="store_true", help="Report counts without creating symlinks")
    args = parser.parse_args()
    res = organize_ireland_corpus(apply=bool(args.apply and not args.dry_run))
    print(json.dumps(res, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
