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
    if not args.dry_run and args.index:
        from . import index as coco_index
        from . import mirror

        pruned = mirror.prune_mirror(load_catalog())
        changed = sorted(set(res.mirror_changed) | set(pruned))
        if changed:
            print(f"indexing {len(changed)} changed mirror doc(s) via CocoIndex component_selector…")
            coco_index.index_docs(changed)
        else:
            print("index: 0 mirror docs changed (nothing to re-index)")
        if res.cloned_repos:
            print(f"indexing {len(res.cloned_repos)} updated upstream repo(s)…")
            coco_index.index_upstream_code()
    return 0


def _cmd_index(args: argparse.Namespace) -> int:
    from . import index as coco_index
    from . import mirror, repos

    catalog = load_catalog()
    if args.live:
        return coco_index.run_live("code" if args.upstream_code else "docs")

    if args.upstream_code:
        if args.clone_missing:
            for s in catalog:
                if s.clone and not (repos.repo_path(s) / ".git").is_dir():
                    print(f"shallow-cloning {s.locator}…")
                    repos.sync_repo(s)
        _, stats = coco_index.index_upstream_code(
            preview=args.preview, full_reprocess=args.full_reprocess
        )
        print(f"upstream_code {'preview' if args.preview else 'index'} complete: {stats}")
        return 0

    hydrated = mirror.hydrate_mirror_from_store(catalog, store.latest_snapshots())
    pruned = mirror.prune_mirror(catalog)
    if hydrated:
        print(f"hydrated {len(hydrated)} mirror file(s) from DuckDB snapshots")
    if pruned:
        print(f"pruned {len(pruned)} removed mirror file(s)")

    sel = None
    if args.id and not args.full:
        selected = select(catalog, ids=args.id)
        sel = [mirror.rel_mirror_path(s) for s in selected if s.is_network and not s.private]
    _, stats = coco_index.index_docs(
        sel,
        full=args.full or sel is None,
        preview=args.preview,
        full_reprocess=args.full_reprocess,
    )
    print(f"docs {'preview' if args.preview else 'index'} complete: {stats}")
    return 0


def _cmd_search(args: argparse.Namespace) -> int:
    from . import index as coco_index

    rows = coco_index.search(
        args.query,
        scope="code" if args.code else "docs",
        domain=args.domain,
        repo_id=args.repo,
        limit=args.limit,
        mode=args.mode,
    )
    if not rows:
        print("no hits")
        return 0
    for i, r in enumerate(rows, 1):
        label = r.get("path") or r.get("title") or r.get("source_id")
        meta = r.get("repo_id") or r.get("domain") or ""
        snippet = (r.get("chunk_text") or "").replace("\n", " ")[:180]
        print(f"{i:>2}. [{meta}] {label} (score={r.get('score', 0):.4f})")
        print(f"    {snippet}")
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


def _cmd_mcp(_: argparse.Namespace) -> int:
    from .mcp_server import run_stdio

    return run_stdio()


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
    sy.add_argument(
        "--index",
        action="store_true",
        help="incrementally index changed mirror docs via CocoIndex component_selector",
    )
    sy.add_argument("--workers", type=int, default=8)
    sy.add_argument("-v", "--verbose", action="store_true")
    sy.set_defaults(fn=_cmd_sync)

    ix = sub.add_parser(
        "index", help="run CocoIndex 1.4 incremental indexing on mirror docs or upstream repos"
    )
    ix.add_argument("--full", action="store_true", help="full catch-up update over all mirror docs")
    ix.add_argument("--id", action="append", help="target specific source id(s) via component_selector")
    ix.add_argument("--preview", action="store_true", help="dry-run preview (CocoIndex 1.3+ preview=True)")
    ix.add_argument("--live", action="store_true", help="debounced live watching (CocoIndex 1.4)")
    ix.add_argument("--full-reprocess", action="store_true", help="bypass memos and reprocess")
    ix.add_argument("--upstream-code", action="store_true", help="index shallow-cloned clone:true repos")
    ix.add_argument("--clone-missing", action="store_true", help="shallow-clone missing clone:true repos first")
    ix.set_defaults(fn=_cmd_index)

    sr = sub.add_parser(
        "search", help="hybrid (vector + FTS RRF) search over indexed docs or upstream code"
    )
    sr.add_argument("query")
    sr.add_argument("--domain", help="filter docs by domain (lineage, software_stack, tuatha_history)")
    sr.add_argument("--code", action="store_true", help="search shallow-cloned upstream repo code")
    sr.add_argument("--repo", help="filter --code results by repo_id")
    sr.add_argument("--mode", choices=["hybrid", "vector", "fts"], default="hybrid")
    sr.add_argument("--limit", type=int, default=8)
    sr.set_defaults(fn=_cmd_search)

    rp = sub.add_parser("report", help="write markdown digest of recent changes")
    rp.add_argument("--days", type=float, default=7)
    rp.add_argument("--stdout", action="store_true")
    rp.set_defaults(fn=_cmd_report)

    df = sub.add_parser("diff", help="show the last recorded diff for a source")
    df.add_argument("id")
    df.set_defaults(fn=_cmd_diff)

    sub.add_parser("mcp", help="run the Códeolas stdio MCP server for Antigravity/Paseo").set_defaults(
        fn=_cmd_mcp
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.fn(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
