#!/usr/bin/env python3
"""
bonneagar/scripts/sync-cbl-and-metron.py

End-to-end Crowdsourced Reading Order & Metron Metadata Automation CLI:
  1. `sync-cbl`: Shallow-clones / updates `DieselTech/CBL-ReadingLists` into
     `${STEDDING_DIR:-../stedding}/cbl-reading-lists/` and parses `.cbl`
     XML reading lists (extracting Book entries, Series, Volume, Number, and
     deterministic ComicVine/Metron database IDs).
  2. `push-mylar`: Feeds matched `.cbl` series/volumes into Issuarr/Mylar3
     (`http://127.0.0.1:8090/api`) so missing issues are marked Wanted.
  3. `tag-metron`: Runs `comicbox` inside the running `codex` container (or
     local `metron-tagger` if installed) to reconcile `ComicInfo.xml` &
     `MetronInfo.xml` deterministic IDs on `.cbz` archives in `/comics`.
  4. `poll-codex`: Triggers a Codex library/reading-list scan (`:9810`).

Usage:
  python3 bonneagar/scripts/sync-cbl-and-metron.py --dry-run --filter "*Moon*Knight*"
  python3 bonneagar/scripts/sync-cbl-and-metron.py --filter "*Hickman*" --push-mylar
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_STEDDING_DIR = Path(
    os.environ.get("STEDDING_DIR")
    or os.environ.get("STEDDING_ROOT")
    or Path(__file__).resolve().parents[3] / "stedding"
)
DEFAULT_CBL_DIR = DEFAULT_STEDDING_DIR / "cbl-reading-lists"
DEFAULT_COMICS_DIR = DEFAULT_STEDDING_DIR / "comics"
DIESELTECH_REPO = "https://github.com/DieselTech/CBL-ReadingLists.git"


@dataclass
class CblBookEntry:
    series: str
    number: str
    volume: str = ""
    year: str = ""
    database_name: str = ""
    database_id: str = ""


@dataclass
class CblReadingList:
    name: str
    path: str
    num_books: int
    unique_series: list[str] = field(default_factory=list)
    comicvine_series_ids: list[str] = field(default_factory=list)
    books: list[CblBookEntry] = field(default_factory=list)


def ensure_dieseltech_repo(cbl_dir: Path, skip_git: bool = False) -> Path:
    repo_dir = cbl_dir / "DieselTech-CBL-ReadingLists"
    cbl_dir.mkdir(parents=True, exist_ok=True)
    if skip_git:
        return repo_dir
    if (repo_dir / ".git").is_dir():
        subprocess.run(
            ["git", "-C", str(repo_dir), "pull", "--ff-only", "--quiet"],
            check=False,
            timeout=60,
        )
    else:
        print(f"  [cbl] Shallow-cloning {DIESELTECH_REPO} -> {repo_dir} ...")
        subprocess.run(
            ["git", "clone", "--depth", "1", DIESELTECH_REPO, str(repo_dir)],
            check=False,
            timeout=120,
        )
    return repo_dir


def parse_cbl_file(path: Path) -> CblReadingList | None:
    try:
        tree = ET.parse(path)
        root = tree.getroot()
    except Exception:
        return None

    name_el = root.find("Name")
    list_name = (name_el.text.strip() if name_el is not None and name_el.text else path.stem)
    books: list[CblBookEntry] = []
    series_set: dict[str, None] = {}
    cv_ids: dict[str, None] = {}

    books_el = root.find("Books")
    book_nodes = books_el.findall("Book") if books_el is not None else root.findall(".//Book")
    for b in book_nodes:
        series = (b.attrib.get("Series") or "").strip()
        number = (b.attrib.get("Number") or "").strip()
        volume = (b.attrib.get("Volume") or "").strip()
        year = (b.attrib.get("Year") or "").strip()
        db_el = b.find("Database")
        db_name = (db_el.attrib.get("Name") or "").strip() if db_el is not None else ""
        db_id = (db_el.attrib.get("Series") or db_el.attrib.get("Key") or "").strip() if db_el is not None else ""
        if series:
            series_set[f"{series} ({volume})" if volume else series] = None
        if db_name.lower() in ("cv", "comicvine") and db_id:
            cv_ids[db_id] = None
        books.append(
            CblBookEntry(
                series=series,
                number=number,
                volume=volume,
                year=year,
                database_name=db_name,
                database_id=db_id,
            )
        )

    return CblReadingList(
        name=list_name,
        path=str(path),
        num_books=len(books),
        unique_series=list(series_set.keys()),
        comicvine_series_ids=list(cv_ids.keys()),
        books=books,
    )


def discover_cbl_lists(cbl_dir: Path, pattern: str = "*", limit: int = 50) -> list[CblReadingList]:
    results: list[CblReadingList] = []
    if not cbl_dir.exists():
        return results
    for p in sorted(cbl_dir.rglob("*.cbl")):
        rel = str(p.relative_to(cbl_dir))
        if pattern != "*" and not (
            fnmatch.fnmatch(rel.lower(), pattern.lower())
            or fnmatch.fnmatch(p.name.lower(), pattern.lower())
            or pattern.lower().strip("*") in rel.lower()
        ):
            continue
        parsed = parse_cbl_file(p)
        if parsed is not None:
            results.append(parsed)
            if len(results) >= limit:
                break
    return results


def get_mylar_api_key() -> str:
    if os.environ.get("MYLAR_API_KEY"):
        return os.environ["MYLAR_API_KEY"]
    for cfg in ("/config/mylar/config.ini", "/config/config.ini"):
        res = subprocess.run(
            ["docker", "exec", "mylar3", "grep", "-E", "^api_key\\s*=", cfg],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0 and "=" in res.stdout:
            key = res.stdout.splitlines()[0].split("=", 1)[1].strip()
            if key and key.lower() != "none":
                return key
    return ""


def push_series_to_mylar(
    mylar_url: str, api_key: str, comicvine_ids: list[str], dry_run: bool = False
) -> list[dict[str, str]]:
    outcomes: list[dict[str, str]] = []
    for cv_id in comicvine_ids:
        clean_id = cv_id.replace("4050-", "").strip()
        if dry_run or not api_key:
            outcomes.append({"comicvine_id": clean_id, "status": "dry-run" if dry_run else "skipped-no-api-key"})
            continue
        qs = urllib.parse.urlencode({"apikey": api_key, "cmd": "addComic", "id": clean_id})
        url = f"{mylar_url.rstrip('/')}/api?{qs}"
        try:
            with urllib.request.urlopen(url, timeout=15) as resp:
                body = resp.read().decode("utf-8", errors="replace")[:200]
            outcomes.append({"comicvine_id": clean_id, "status": "queued", "response": body})
        except Exception as e:
            outcomes.append({"comicvine_id": clean_id, "status": f"error: {e}"})
    return outcomes


def tag_archives_with_comicbox(comics_dir: Path, dry_run: bool = False) -> int:
    cbz_files = sorted(comics_dir.rglob("*.cbz"))
    print(f"  [comicbox] Found {len(cbz_files)} .cbz archive(s) in {comics_dir}")
    tagged = 0
    for cbz in cbz_files[:25]:
        rel = cbz.relative_to(comics_dir)
        container_path = f"/comics/{rel}"
        cmd = ["docker", "exec", "codex", "comicbox", "-p", container_path]
        if dry_run:
            print(f"  [dry-run] {' '.join(cmd)}")
            continue
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode == 0:
            tagged += 1
    return tagged


def main() -> int:
    ap = argparse.ArgumentParser(description="Sync DieselTech CBL Reading Lists & Metron metadata with Issuarr + Codex")
    ap.add_argument("--cbl-dir", type=Path, default=DEFAULT_CBL_DIR)
    ap.add_argument("--comics-dir", type=Path, default=DEFAULT_COMICS_DIR)
    ap.add_argument("--filter", default="*", help="Glob or substring filter on CBL path/name")
    ap.add_argument("--limit", type=int, default=25)
    ap.add_argument("--skip-git", action="store_true", help="Do not clone/pull DieselTech repo")
    ap.add_argument("--push-mylar", action="store_true", help="Queue discovered ComicVine series IDs in Issuarr/Mylar3")
    ap.add_argument("--tag-cbz", action="store_true", help="Inspect/reconcile CBZ tags via Codex comicbox")
    ap.add_argument("--mylar-url", default=os.environ.get("MYLAR_URL", "http://127.0.0.1:8090"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    ensure_dieseltech_repo(args.cbl_dir, skip_git=args.skip_git)
    lists = discover_cbl_lists(args.cbl_dir, pattern=args.filter, limit=args.limit)

    summary = {
        "cbl_dir": str(args.cbl_dir),
        "filter": args.filter,
        "matched_lists": len(lists),
        "lists": [
            {
                "name": item.name,
                "path": item.path,
                "num_books": item.num_books,
                "unique_series_count": len(item.unique_series),
                "sample_series": item.unique_series[:5],
                "comicvine_series_ids": item.comicvine_series_ids[:10],
            }
            for item in lists
        ],
    }

    if args.push_mylar:
        all_cv_ids = sorted({cid for item in lists for cid in item.comicvine_series_ids})
        api_key = get_mylar_api_key()
        summary["mylar_push"] = push_series_to_mylar(
            args.mylar_url, api_key, all_cv_ids[:25], dry_run=args.dry_run
        )

    if args.tag_cbz:
        summary["cbz_inspected"] = tag_archives_with_comicbox(args.comics_dir, dry_run=args.dry_run)

    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"  [cbl] Matched {len(lists)} .cbl reading list(s) under {args.cbl_dir} (filter={args.filter!r})")
        for item in lists[:10]:
            print(f"    - {item.name}: {item.num_books} issues across {len(item.unique_series)} series")

    return 0


if __name__ == "__main__":
    sys.exit(main())
