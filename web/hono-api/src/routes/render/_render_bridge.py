"""CLI bridge for Hono `/api/render/*` routes -> `observability.document_render_service`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[5]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from observability.document_render_service import (  # noqa: E402
    compute_text_diff,
    inspect_document_meta,
    render_crop_png,
    render_page_png,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Document render & diff bridge")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_page = sub.add_parser("page")
    p_page.add_argument("--path", required=True)
    p_page.add_argument("--page", type=int, default=1)
    p_page.add_argument("--dpi", type=int, default=150)
    p_page.add_argument("--max-width", type=int, default=1400)

    p_crop = sub.add_parser("crop")
    p_crop.add_argument("--path", required=True)
    p_crop.add_argument("--page", type=int, default=1)
    p_crop.add_argument("--bbox", required=True, help="x0,y0,x1,y1")
    p_crop.add_argument("--dpi", type=int, default=220)

    p_meta = sub.add_parser("meta")
    p_meta.add_argument("--path", required=True)
    p_meta.add_argument("--page", type=int, default=0)

    sub.add_parser("diff")

    args = parser.parse_args()
    try:
        if args.cmd == "page":
            png = render_page_png(args.path, page=args.page, dpi=args.dpi, max_width=args.max_width)
            sys.stdout.buffer.write(png)
            return 0
        if args.cmd == "crop":
            parts = [float(x.strip()) for x in args.bbox.split(",")]
            if len(parts) != 4:
                raise ValueError("bbox must be 4 comma-separated floats: x0,y0,x1,y1")
            png = render_crop_png(args.path, bbox=parts, page=args.page, dpi=args.dpi)
            sys.stdout.buffer.write(png)
            return 0
        if args.cmd == "meta":
            meta = inspect_document_meta(args.path, page=(args.page or None))
            print(json.dumps(meta, default=str))
            return 0
        if args.cmd == "diff":
            raw = sys.stdin.read().strip()
            payload = json.loads(raw) if raw else {}
            res = compute_text_diff(str(payload.get("baseline", "")), str(payload.get("edited", "")))
            print(json.dumps(res, default=str))
            return 0
        raise ValueError(f"Unknown command: {args.cmd}")
    except PermissionError as exc:
        print(json.dumps({"ok": False, "error": str(exc), "status": 403}), file=sys.stderr)
        return 3
    except FileNotFoundError as exc:
        print(json.dumps({"ok": False, "error": str(exc), "status": 404}), file=sys.stderr)
        return 4
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "error": str(exc), "status": 400}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
