"""meaisinfhoghlaim.cli — Operational CLI for model registry, OCR, alignment & media studio."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter


def cmd_audit_registry(as_json: bool = False) -> int:
    from cianfhoghlaim.model_registry import (
        EMBEDDING_GEMMA_2_SPEC,
        MODEL_REGISTRY,
        TEANGA_VERNACULAR_MODELS,
    )

    entries = list(MODEL_REGISTRY._entries.values()) if hasattr(MODEL_REGISTRY, "_entries") else []
    by_family = Counter(getattr(e, "family", "unknown") for e in entries)
    payload = {
        "total_entries": len(entries),
        "by_family": dict(by_family),
        "default_embedder": MODEL_REGISTRY.resolve("embedder", "default"),
        "celtic_fallback_embedder": MODEL_REGISTRY.resolve("embedder", "celtic_fallback"),
        "embeddinggemma_2_dims": EMBEDDING_GEMMA_2_SPEC["dims"],
        "vernacular_languages": sorted(TEANGA_VERNACULAR_MODELS.keys()),
    }
    if as_json:
        print(json.dumps(payload, indent=2))
    else:
        print(f"MODEL_REGISTRY: {payload['total_entries']} entries across {len(by_family)} families")
        for fam, cnt in sorted(by_family.items()):
            print(f"  - {fam}: {cnt}")
        print(f"Default embedder: {payload['default_embedder']} ({payload['embeddinggemma_2_dims']}d)")
        print(f"Celtic fallback:  {payload['celtic_fallback_embedder']}")
        print(f"Vernaculars:      {', '.join(payload['vernacular_languages'])}")
    return 0


def cmd_media_studio() -> int:
    from meaisinfhoghlaim.media_studio.graphics import SHARED_GRAPHICS_CATALOG

    print("meaisinfhoghlaim.media_studio graphics catalog:")
    for item in SHARED_GRAPHICS_CATALOG:
        print(f"  - {item.name} [{item.kind}]: {item.description} ({item.relative_path})")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="meaisinfhoghlaim", description="Meaisinfhoghlaim ML & Media Studio CLI")
    sub = parser.add_subparsers(dest="cmd")

    p_audit = sub.add_parser("audit-registry", help="Audit the unified MODEL_REGISTRY")
    p_audit.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    sub.add_parser("media-studio", help="List promoted graphics & media studio modules")

    args = parser.parse_args(argv)
    if args.cmd == "audit-registry":
        return cmd_audit_registry(as_json=args.as_json)
    if args.cmd == "media-studio":
        return cmd_media_studio()
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
