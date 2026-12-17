"""Zero-Leak, Quota-Guarded Cloudflare Free-Tier Edge Data Publisher (`scripts/sync_cloudflare_edge_data.py`).

Publishes ONLY verified public blank SEC/NCCA exam booklets and read-only curriculum catalog
metadata to Cloudflare Free-Tier storage:
  - Cloudflare D1 (`cianfhoghlaim-public-catalog`, hard soft-cap 4000 MB / 5 GB free tier)
  - Cloudflare R2 (`cianfhoghlaim-hot-exams`, hard soft-cap 8.5 GB / 10 GB free tier, $0 egress)
  - Cloudflare KV (`SNAPSHOT_KV`, public blank exam JSON index)

Hard Security & Cost Invariants:
  1. Raises `PermissionError` if ANY input path references private vaults or handwritten student
     artefacts (`stedding/artifacts/`, `dlithe_vault`, `chosaint_vault`, `identity/`, `.strokes.json`).
  2. Raises `RuntimeError` if total staged R2 payload exceeds `R2_FREE_TIER_SOFT_CAP_GB` (8.5 GB)
     or D1 SQL export exceeds `D1_FREE_TIER_SOFT_CAP_MB` (4000 MB), guaranteeing $0/month spend.
  3. Defaults to `--dry-run` (writes audited artifacts to `stedding/public_cloudflare_edge/`).

Usage:
    uv run python scripts/sync_cloudflare_edge_data.py --dry-run
    uv run python scripts/sync_cloudflare_edge_data.py --apply-r2 --apply-d1
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from observability.run_lineage import resolve_stedding_root  # noqa: E402

R2_FREE_TIER_SOFT_CAP_GB: float = 8.5
D1_FREE_TIER_SOFT_CAP_MB: float = 4000.0

FORBIDDEN_PRIVATE_MARKERS: tuple[str, ...] = (
    "stedding/artifacts/",
    "/artifacts/education/annotated",
    "dlithe_vault",
    "chosaint_vault",
    "stedding/identity",
    "/identity/",
    ".strokes.json",
    "lc_exam_htr_crops",
    "celtic_htr_v1",
)


def assert_zero_leak_public_path(path: Path | str) -> None:
    """Block any private student script, handwriting crop, or vault file from Cloudflare Edge sync."""
    norm = str(path).replace("\\", "/").lower()
    for marker in FORBIDDEN_PRIVATE_MARKERS:
        if marker in norm:
            raise PermissionError(
                f"Zero-leak guard blocked private path from Cloudflare Edge sync: {path!r} (matched {marker!r})"
            )


def _sql_escape(val: Any) -> str:
    if val is None:
        return "NULL"
    if isinstance(val, bool):
        return "1" if val else "0"
    if isinstance(val, (int, float)):
        return str(val)
    return "'" + str(val).replace("'", "''") + "'"


def build_edge_sync_bundle(
    *,
    db_path: Path | None = None,
    output_dir: Path | None = None,
    r2_soft_cap_gb: float = R2_FREE_TIER_SOFT_CAP_GB,
    d1_soft_cap_mb: float = D1_FREE_TIER_SOFT_CAP_MB,
    extra_public_files: list[Path] | None = None,
) -> dict[str, Any]:
    """Audit public blank exam rows & PDFs, enforce $0 free-tier caps, and emit D1/KV/R2 manifests."""
    stedding = resolve_stedding_root()
    target_db = db_path or (stedding / "lakehouse" / "education_annotated.duckdb")
    out_dir = output_dir or (stedding / "public_cloudflare_edge")
    out_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    if target_db.is_file():
        con = duckdb.connect(str(target_db), read_only=True)
        try:
            tables = {
                r[0]
                for r in con.execute(
                    "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
                ).fetchall()
            }
            if "education_blank_exam_catalog" in tables:
                cols = [
                    "booklet_id",
                    "subject_slug",
                    "exam_year",
                    "level",
                    "language_code",
                    "paper_part",
                    "sec_code",
                    "bilingual_pair_id",
                    "clean_filename",
                    "staged_path",
                    "page_count",
                    "sha256",
                ]
                fetched = con.execute(f"SELECT {', '.join(cols)} FROM education_blank_exam_catalog").fetchall()
                for tup in fetched:
                    rec = dict(zip(cols, tup, strict=True))
                    assert_zero_leak_public_path(rec["staged_path"])
                    r2_key = (
                        f"british_isles/republic_of_ireland/leaving_certificate/"
                        f"{rec['subject_slug']}/{rec['exam_year']}/{rec['clean_filename']}"
                    )
                    rec["r2_key"] = r2_key
                    rec["oci_docs_url"] = f"https://docs.cianfhoghlaim.ie/{r2_key}"
                    rows.append(rec)
        finally:
            con.close()

    for extra in extra_public_files or []:
        assert_zero_leak_public_path(extra)

    # Calculate total R2 payload bytes and enforce hard <= 8.5 GB free-tier circuit breaker
    total_r2_bytes = 0
    r2_manifest: list[dict[str, Any]] = []
    for rec in rows:
        p = Path(rec["staged_path"])
        size_b = p.stat().st_size if p.is_file() else 0
        total_r2_bytes += size_b
        r2_manifest.append(
            {
                "local_path": str(p),
                "r2_key": rec["r2_key"],
                "size_bytes": size_b,
                "sha256": rec["sha256"],
                "content_type": "application/pdf",
                "cache_control": "public, max-age=31536000, immutable",
            }
        )

    total_r2_gb = round(total_r2_bytes / (1024**3), 4)
    if total_r2_gb > r2_soft_cap_gb:
        raise RuntimeError(
            f"Cloudflare R2 Free-Tier circuit breaker triggered: {total_r2_gb} GB > soft cap {r2_soft_cap_gb} GB "
            f"(10 GB free limit). Route overflow PDFs to OCI garage-public instead."
        )

    # Emit D1 SQL migration + upsert batch
    sql_lines = [
        "CREATE TABLE IF NOT EXISTS public_blank_exams (",
        "  booklet_id TEXT PRIMARY KEY,",
        "  subject_slug TEXT NOT NULL,",
        "  exam_year INTEGER NOT NULL,",
        "  level TEXT NOT NULL,",
        "  language_code TEXT NOT NULL,",
        "  paper_part TEXT NOT NULL,",
        "  sec_code TEXT,",
        "  bilingual_pair_id TEXT NOT NULL,",
        "  clean_filename TEXT NOT NULL,",
        "  page_count INTEGER NOT NULL,",
        "  r2_key TEXT NOT NULL,",
        "  oci_docs_url TEXT NOT NULL,",
        "  is_public_blank INTEGER NOT NULL DEFAULT 1",
        ");",
    ]
    for rec in rows:
        sql_lines.append(
            "INSERT OR REPLACE INTO public_blank_exams VALUES ("
            + ", ".join(
                [
                    _sql_escape(rec["booklet_id"]),
                    _sql_escape(rec["subject_slug"]),
                    _sql_escape(int(rec["exam_year"])),
                    _sql_escape(rec["level"]),
                    _sql_escape(rec["language_code"]),
                    _sql_escape(rec["paper_part"]),
                    _sql_escape(rec["sec_code"]),
                    _sql_escape(rec["bilingual_pair_id"]),
                    _sql_escape(rec["clean_filename"]),
                    _sql_escape(int(rec["page_count"])),
                    _sql_escape(rec["r2_key"]),
                    _sql_escape(rec["oci_docs_url"]),
                    "1",
                ]
            )
            + ");"
        )

    d1_sql_path = out_dir / "d1_public_blank_exams.sql"
    d1_sql_text = "\n".join(sql_lines) + "\n"
    d1_size_mb = round(len(d1_sql_text.encode("utf-8")) / (1024**2), 4)
    if d1_size_mb > d1_soft_cap_mb:
        raise RuntimeError(
            f"Cloudflare D1 Free-Tier circuit breaker triggered: {d1_size_mb} MB > soft cap {d1_soft_cap_mb} MB"
        )
    d1_sql_path.write_text(d1_sql_text, encoding="utf-8")

    kv_payload = {
        "source": "cloudflare_kv",
        "generated_at": datetime.now(UTC).isoformat(),
        "count": len(rows),
        "items": [
            {k: v for k, v in rec.items() if k != "staged_path"}
            for rec in rows
        ],
    }
    kv_json_path = out_dir / "kv_public_blank_exams_v1.json"
    kv_json_path.write_text(json.dumps(kv_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    r2_manifest_path = out_dir / "r2_hot_exams_manifest.json"
    r2_manifest_path.write_text(json.dumps(r2_manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "ok": True,
        "vault_leak_check": "PASS (0 private/vault paths)",
        "public_booklets_count": len(rows),
        "r2_total_gb": total_r2_gb,
        "r2_soft_cap_gb": r2_soft_cap_gb,
        "d1_sql_mb": d1_size_mb,
        "d1_soft_cap_mb": d1_soft_cap_mb,
        "d1_sql_path": str(d1_sql_path),
        "kv_json_path": str(kv_json_path),
        "r2_manifest_path": str(r2_manifest_path),
        "manifest_sha256": hashlib.sha256(d1_sql_text.encode("utf-8")).hexdigest()[:16],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Quota-guarded Cloudflare Free-Tier Edge Data Sync")
    parser.add_argument("--dry-run", action="store_true", help="Build & audit manifests without uploading")
    parser.add_argument("--apply-d1", action="store_true", help="Execute D1 SQL batch via wrangler")
    parser.add_argument("--apply-r2", action="store_true", help="Upload hot blank PDFs to R2 via wrangler")
    parser.add_argument("--d1-db", default=os.environ.get("CF_D1_DB_NAME", "cianfhoghlaim-public-catalog"))
    parser.add_argument("--r2-bucket", default=os.environ.get("CF_R2_BUCKET", "cianfhoghlaim-hot-exams"))
    args = parser.parse_args(argv)

    summary = build_edge_sync_bundle()
    if args.apply_d1 and not args.dry_run:
        subprocess.run(
            ["npx", "wrangler", "d1", "execute", args.d1_db, "--remote", f"--file={summary['d1_sql_path']}"],
            check=True,
        )
        summary["d1_applied"] = True
    if args.apply_r2 and not args.dry_run:
        manifest = json.loads(Path(summary["r2_manifest_path"]).read_text(encoding="utf-8"))
        for entry in manifest:
            if Path(entry["local_path"]).is_file():
                subprocess.run(
                    [
                        "npx",
                        "wrangler",
                        "r2",
                        "object",
                        "put",
                        f"{args.r2_bucket}/{entry['r2_key']}",
                        f"--file={entry['local_path']}",
                        "--content-type=application/pdf",
                    ],
                    check=True,
                )
        summary["r2_applied"] = True

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
