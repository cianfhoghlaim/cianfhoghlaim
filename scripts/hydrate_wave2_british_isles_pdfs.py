"""Wave 2 Polite Multi-Subnation English-Medium PDF Hydrator.

Hydrates official English-medium syllabus specifications, past papers, and government
circulars into `../stedding/downloads/british_isles/<subnation>/<qualification>/<subject>/`
for:
  - Tier 1 Gaps: England (AQA GCSE/A-Level + DfE National Curriculum) & NI (CCEA/DENI Circulars + missing subjects)
  - Tier 2 Transfer: Scotland (SQA N5/Higher), Wales (WJEC GCSE/A-Level), Isle of Man (DESC gov.im)

Safety invariants:
  - Strictly validates `%PDF-` magic bytes before writing any file.
  - Polite rate-limiting (0.4s delay), 20s timeout, never bypasses CAPTCHAs or anti-bot gates.
  - Idempotent: skips files already downloaded on disk.
  - Records every run into `stedding/lakehouse/observability_lineage.duckdb`.

Usage:
    uv run python scripts/hydrate_wave2_british_isles_pdfs.py --subnation all --dry-run
    uv run python scripts/hydrate_wave2_british_isles_pdfs.py --subnation all --limit-per-subnation 4
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from observability.run_lineage import RunLineageRecorder  # noqa: E402
from observability.storage_inventory_service import downloads_root  # noqa: E402

USER_AGENT = "CianfhoghlaimEducationResearchBot/1.0 (+https://cianfhoghlaim.ie; educational syllabus indexing)"


@dataclass(frozen=True)
class SeedTarget:
    subnation: str
    subnation_dir: str
    qualification: str
    subject: str
    url: str
    kind: str  # "direct_pdf" | "discover_pdfs"
    allowed_domains: tuple[str, ...]


WAVE2_SEEDS: tuple[SeedTarget, ...] = (
    # --- England (Tier 1 Gap: DfE + AQA GCSE/A-Level) ---
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gov_policies",
        subject="dfe_national_curriculum",
        url="https://assets.publishing.service.gov.uk/media/5a80597640f0b62302692fa1/SECONDARY_national_curriculum.pdf",
        kind="direct_pdf",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="chemistry",
        url="https://www.aqa.org.uk/subjects/science/gcse/chemistry-8462/specification-at-a-glance",
        kind="discover_pdfs",
        allowed_domains=("aqa.org.uk", "cdn.sanity.io"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="chemistry",
        url="https://www.aqa.org.uk/subjects/science/as-and-a-level/chemistry-7405/specification-at-a-glance",
        kind="discover_pdfs",
        allowed_domains=("aqa.org.uk", "cdn.sanity.io"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="mathematics",
        url="https://www.aqa.org.uk/subjects/mathematics/gcse/mathematics-8300/specification-at-a-glance",
        kind="discover_pdfs",
        allowed_domains=("aqa.org.uk", "cdn.sanity.io"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="computer_science",
        url="https://www.aqa.org.uk/subjects/computer-science/gcse/computer-science-8525/specification-at-a-glance",
        kind="discover_pdfs",
        allowed_domains=("aqa.org.uk", "cdn.sanity.io"),
    ),
    # --- Northern Ireland (Tier 1 Gap: CCEA/DENI Circulars + Missing Subjects) ---
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="deni_circulars",
        subject="ccea_circulars",
        url="https://ccea.org.uk/downloads/docs/Circulars/S/2026/March/S-IF-17-26-March.pdf",
        kind="direct_pdf",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="deni_circulars",
        subject="ccea_circulars",
        url="https://ccea.org.uk/downloads/docs/Circulars/S/2026/January/S-IF-1-26-January_0.pdf",
        kind="direct_pdf",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="art_and_design",
        url="https://ccea.org.uk/downloads/docs/Specifications/GCSE/GCSE%20Art%20and%20Design%20%282017%29/GCSE%20Art%20and%20Design%20%282017%29-specification-Standard_1.pdf",
        kind="direct_pdf",
        allowed_domains=("ccea.org.uk",),
    ),
    # --- Scotland (Tier 2 Transfer: SQA N5 & Higher) ---
    SeedTarget(
        subnation="sc",
        subnation_dir="scotland",
        qualification="higher",
        subject="chemistry",
        url="https://www.sqa.org.uk/sqa/47913.html",
        kind="discover_pdfs",
        allowed_domains=("sqa.org.uk",),
    ),
    SeedTarget(
        subnation="sc",
        subnation_dir="scotland",
        qualification="national_5",
        subject="mathematics",
        url="https://www.sqa.org.uk/sqa/47419.html",
        kind="discover_pdfs",
        allowed_domains=("sqa.org.uk",),
    ),
    SeedTarget(
        subnation="sc",
        subnation_dir="scotland",
        qualification="higher",
        subject="computing_science",
        url="https://www.sqa.org.uk/sqa/47927.html",
        kind="discover_pdfs",
        allowed_domains=("sqa.org.uk",),
    ),
    # --- Wales (Tier 2 Transfer: Curriculum for Wales GOV.WALES + WJEC GCSE & A-Level) ---
    SeedTarget(
        subnation="wl",
        subnation_dir="wales",
        qualification="gov_policies",
        subject="curriculum_for_wales",
        url="https://www.gov.wales/statements-what-matters-code",
        kind="discover_pdfs",
        allowed_domains=("gov.wales",),
    ),
    SeedTarget(
        subnation="wl",
        subnation_dir="wales",
        qualification="gov_policies",
        subject="curriculum_for_wales",
        url="https://www.gov.wales/progression-code",
        kind="discover_pdfs",
        allowed_domains=("gov.wales",),
    ),
    SeedTarget(
        subnation="wl",
        subnation_dir="wales",
        qualification="gcse",
        subject="chemistry",
        url="https://www.wjec.co.uk/qualifications/chemistry-gcse/",
        kind="discover_pdfs",
        allowed_domains=("wjec.co.uk",),
    ),
    SeedTarget(
        subnation="wl",
        subnation_dir="wales",
        qualification="a_level",
        subject="chemistry",
        url="https://www.wjec.co.uk/qualifications/chemistry-as-a-level/",
        kind="discover_pdfs",
        allowed_domains=("wjec.co.uk",),
    ),
    SeedTarget(
        subnation="wl",
        subnation_dir="wales",
        qualification="gcse",
        subject="mathematics",
        url="https://www.wjec.co.uk/qualifications/mathematics-gcse/",
        kind="discover_pdfs",
        allowed_domains=("wjec.co.uk",),
    ),
    # --- Isle of Man (Tier 2 Transfer: DESC gov.im) ---
    SeedTarget(
        subnation="im",
        subnation_dir="isle_of_man",
        qualification="gov_policies",
        subject="desc_curriculum_essentials",
        url="https://www.gov.im/categories/education-training-and-careers/schools-and-colleges/curriculum-and-assessment/",
        kind="discover_pdfs",
        allowed_domains=("gov.im",),
    ),
)


def _safe_filename(url: str, fallback: str) -> str:
    parsed = urlparse(url)
    name = Path(parsed.path).name or fallback
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_")
    if not name.lower().endswith(".pdf"):
        name = f"{name}.pdf"
    return name[:120]


def _extract_pdf_links(html: str, base_url: str, allowed_domains: tuple[str, ...]) -> list[str]:
    links: list[str] = []
    seen: set[str] = set()
    for href in re.findall(r'href=["\']([^"\']+\.pdf(?:\?[^"\']*)?)["\']', html, flags=re.I):
        full = urljoin(base_url, href)
        host = (urlparse(full).hostname or "").lower()
        if allowed_domains and not any(host.endswith(d) for d in allowed_domains):
            continue
        if full not in seen:
            seen.add(full)
            links.append(full)
    return links


def hydrate_wave2(
    *,
    subnation: str = "all",
    limit_per_subnation: int = 4,
    dry_run: bool = False,
    root: Path | None = None,
    client: httpx.Client | None = None,
) -> dict[str, Any]:
    base = root or downloads_root()
    targets = [t for t in WAVE2_SEEDS if subnation == "all" or t.subnation == subnation]
    results: list[dict[str, Any]] = []
    counts_by_sub: dict[str, int] = {}

    if dry_run:
        return {
            "dry_run": True,
            "subnation": subnation,
            "planned_targets": [
                {
                    "subnation": t.subnation,
                    "qualification": t.qualification,
                    "subject": t.subject,
                    "kind": t.kind,
                    "url": t.url,
                }
                for t in targets
            ],
            "count": len(targets),
        }

    own_client = client is None
    http = client or httpx.Client(
        follow_redirects=True,
        timeout=20.0,
        headers={"User-Agent": USER_AGENT},
    )

    try:
        for t in targets:
            if counts_by_sub.get(t.subnation, 0) >= limit_per_subnation:
                continue
            dest_dir = base / t.subnation_dir / t.qualification / t.subject
            dest_dir.mkdir(parents=True, exist_ok=True)

            pdf_urls: list[str] = []
            if t.kind == "direct_pdf":
                pdf_urls = [t.url]
            else:
                try:
                    resp = http.get(t.url)
                    if resp.status_code == 200:
                        pdf_urls = _extract_pdf_links(resp.text, str(resp.url), t.allowed_domains)[:2]
                    else:
                        results.append({"subnation": t.subnation, "url": t.url, "status": f"http_{resp.status_code}"})
                except Exception as exc:  # noqa: BLE001
                    results.append({"subnation": t.subnation, "url": t.url, "status": f"error:{type(exc).__name__}"})

            for purl in pdf_urls:
                if counts_by_sub.get(t.subnation, 0) >= limit_per_subnation:
                    break
                fname = _safe_filename(purl, f"{t.subject}_spec.pdf")
                out_path = dest_dir / fname
                if out_path.exists() and out_path.stat().st_size > 1000:
                    counts_by_sub[t.subnation] = counts_by_sub.get(t.subnation, 0) + 1
                    results.append({"subnation": t.subnation, "path": str(out_path), "status": "already_exists"})
                    continue
                try:
                    r = http.get(purl)
                    if r.status_code == 200 and r.content[:5] == b"%PDF-":
                        out_path.write_bytes(r.content)
                        counts_by_sub[t.subnation] = counts_by_sub.get(t.subnation, 0) + 1
                        results.append(
                            {
                                "subnation": t.subnation,
                                "subject": t.subject,
                                "path": str(out_path),
                                "bytes": len(r.content),
                                "status": "downloaded",
                            }
                        )
                    else:
                        results.append({"subnation": t.subnation, "url": purl, "status": f"non_pdf_or_{r.status_code}"})
                except Exception as exc:  # noqa: BLE001
                    results.append({"subnation": t.subnation, "url": purl, "status": f"error:{type(exc).__name__}"})
                time.sleep(0.35)
    finally:
        if own_client:
            http.close()

    downloaded = [r for r in results if r.get("status") in ("downloaded", "already_exists")]
    try:
        RunLineageRecorder().record_file_processing_run(
            pipeline_stage="wave2_british_isles_pdf_hydration",
            source_path=str(base),
            output_path=str(base),
            row_count=len(downloaded),
            status="completed",
            metadata={"subnation": subnation, "counts_by_subnation": counts_by_sub},
        )
    except Exception:  # noqa: BLE001
        pass

    return {
        "dry_run": False,
        "subnation": subnation,
        "counts_by_subnation": counts_by_sub,
        "downloaded_or_present": len(downloaded),
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Wave 2 British Isles English-medium PDF hydrator")
    parser.add_argument("--subnation", default="all", help="all | en | ni | sc | wl | im")
    parser.add_argument("--limit-per-subnation", type=int, default=4)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    out = hydrate_wave2(
        subnation=args.subnation,
        limit_per_subnation=args.limit_per_subnation,
        dry_run=args.dry_run,
    )
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
