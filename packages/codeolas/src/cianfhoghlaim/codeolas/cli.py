"""``codeolas`` command line: validate | list | sync | report | diff."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from datetime import UTC, datetime, timedelta

from . import store
from .catalog import CatalogError, load_catalog, select, validate_paths


def _cmd_validate(_: argparse.Namespace) -> int:
    try:
        sources = load_catalog()
    except CatalogError as exc:
        print(f"✗ catalog invalid: {exc}", file=sys.stderr)
        return 1
    problems = validate_paths(sources)
    for p in problems:
        print(f"✗ {p}", file=sys.stderr)
    by = Counter((s.domain, s.kind.value) for s in sources)
    print(f"{'✗' if problems else '✓'} {len(sources)} sources")
    for (domain, kind), n in sorted(by.items()):
        print(f"  {domain:<16} {kind:<15} {n}")
    return 1 if problems else 0


def _cmd_list(args: argparse.Namespace) -> int:
    status = {r["id"]: r for r in store.source_status()}
    for s in select(load_catalog(), domain=args.domain):
        st = status.get(s.id, {})
        ver = st.get("current_version") or ""
        flag = "🔒" if s.private else "  "
        print(f"{flag} {s.id:<48} {s.kind.value:<15} {st.get('last_status') or 'never':<10} {ver}")
    return 0


def _cmd_sync(args: argparse.Namespace) -> int:
    from .report import write_report
    from .sync import run_sync

    sources = select(load_catalog(), domain=args.domain, ids=args.id)
    if args.local_only:
        sources = [s for s in sources if not s.is_network]
    if not sources:
        print("no sources selected", file=sys.stderr)
        return 1
    started = datetime.now(UTC)
    res = run_sync(sources, dry_run=args.dry_run, workers=args.workers)
    kinds = Counter(c.kind.value for c in res.changes)
    print(
        f"checked {res.checked} · new {kinds.get('new', 0)} · updated {kinds.get('updated', 0)} "
        f"· errors {kinds.get('error', 0)}{' (dry run)' if args.dry_run else ''}"
    )
    for c in res.changes:
        if c.kind.value != "new" or args.verbose:
            print(f"  [{c.kind.value}] {c.source_id}: {c.headline}")
    if not args.dry_run and not args.no_report:
        path = write_report(started - timedelta(seconds=1))
        print(f"report → {path}")
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    from .report import build_report, write_report

    since = datetime.now(UTC) - timedelta(days=args.days)
    if args.stdout:
        print(build_report(since))
    else:
        print(f"report → {write_report(since)}")
    return 0


def _cmd_diff(args: argparse.Namespace) -> int:
    rows = [
        c
        for c in store.changes_since(datetime(1970, 1, 1, tzinfo=UTC))
        if c["source_id"] == args.id
    ]
    if not rows:
        print(f"no recorded changes for {args.id}", file=sys.stderr)
        return 1
    last = rows[-1]
    print(f"{last['detected_at']}  [{last['kind']}] {last['headline']}")
    if last.get("diff"):
        print(last["diff"])
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="codeolas", description="Códeolas source catalog + change tracker"
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("validate", help="validate catalog/*.yaml").set_defaults(fn=_cmd_validate)

    ls = sub.add_parser("list", help="list sources with last sync status")
    ls.add_argument("--domain")
    ls.set_defaults(fn=_cmd_list)

    sy = sub.add_parser("sync", help="fetch, diff and load")
    sy.add_argument("--domain")
    sy.add_argument("--id", action="append", help="limit to source id (repeatable)")
    sy.add_argument("--local-only", action="store_true", help="only local_path/media_dir sources")
    sy.add_argument("--dry-run", action="store_true")
    sy.add_argument("--no-report", action="store_true")
    sy.add_argument("--workers", type=int, default=8)
    sy.add_argument("-v", "--verbose", action="store_true")
    sy.set_defaults(fn=_cmd_sync)

    rp = sub.add_parser("report", help="write markdown digest of recent changes")
    rp.add_argument("--days", type=float, default=7)
    rp.add_argument("--stdout", action="store_true")
    rp.set_defaults(fn=_cmd_report)

    df = sub.add_parser("diff", help="show the last recorded diff for a source")
    df.add_argument("id")
    df.set_defaults(fn=_cmd_diff)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.fn(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
