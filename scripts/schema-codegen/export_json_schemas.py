"""Export Pydantic v2 JSON Schemas from `schemas_src.types` for `pydantic-to-zod.ts`."""
from __future__ import annotations

import inspect
import json
import sys
from pathlib import Path
from typing import Any

from pydantic import BaseModel

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = REPO_ROOT / "web" / "packages" / "contracts" / "src" / "generated" / "pydantic-schemas.json"


def main() -> int:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    pkg_src = REPO_ROOT / "packages" / "structured-output" / "src"
    if str(pkg_src) not in sys.path:
        sys.path.insert(0, str(pkg_src))

    from schemas_src import extractors, types

    models: dict[str, Any] = {}
    enums: dict[str, list[str]] = {}
    for name in sorted(dir(types)):
        if name.startswith("_"):
            continue
        obj = getattr(types, name, None)
        if not inspect.isclass(obj):
            continue
        if issubclass(obj, BaseModel) and obj not in (BaseModel,) and name not in ("Check", "Checked"):
            try:
                models[name] = obj.model_json_schema()
            except Exception:
                continue
        elif hasattr(obj, "__members__"):
            enums[name] = [str(m.value) for m in obj.__members__.values()]

    payload = {
        "source": "schemas_src.types",
        "runtime": "pydantic-v2+transformers-4.4",
        "model_count": len(models),
        "enum_count": len(enums),
        "extractor_count": len(extractors.EXTRACTORS),
        "enums": enums,
        "models": models,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Exported {len(models)} models, {len(enums)} enums -> {OUT_PATH.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
