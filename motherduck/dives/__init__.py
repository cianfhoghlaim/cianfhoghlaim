"""MotherDuck Dives for the Cianfhoghlaim lakehouse.

Dynamically discovers and registers all active BIEP Dive modules under
`motherduck/dives/` (cleanly deduplicating v1 stubs against their v2/v3
successors), exposes the canonical `BIEP_DIVES`, `ALL_DIVES`, `DiveSpec`,
`DiveRegistry`, and `save_dive` surfaces, and implements real artifact export
to `stedding/motherduck_dives/` (or a configured `output_dir`) plus optional
MotherDuck SQL sync in `DiveRegistry.save_all()`.
"""
from __future__ import annotations

import importlib
import json
import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger("motherduck.dives")

_DIVES_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _DIVES_DIR.parents[1]


@dataclass
class DiveSpec:
    """Canonical MotherDuck Dive specification."""

    name: str
    description: str
    sql: str
    charts: list[dict[str, Any]] = field(default_factory=list)
    filters: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serialise to a JSON-friendly dict (for `save_dive` MCP / file export)."""
        return {
            "name": self.name,
            "description": self.description,
            "sql": self.sql,
            "charts": list(self.charts),
            "filters": list(self.filters),
        }


_SAVED_DIVES_BUFFER: dict[str, DiveSpec] = {}


def save_dive(
    name: str,
    sql: str,
    description: str = "",
    charts: list[dict[str, Any]] | None = None,
    filters: list[dict[str, Any]] | None = None,
) -> DiveSpec:
    """Helper invoked by lightweight `build_*_dive()` modules to register a Dive."""
    spec = DiveSpec(
        name=name.strip(),
        description=description.strip() or f"MotherDuck Dive: {name.strip()}",
        sql=sql.strip(),
        charts=list(charts or []),
        filters=list(filters or []),
    )
    _SAVED_DIVES_BUFFER[spec.name] = spec
    return spec


# Canonical BIEP v1 4 Dives (explicitly re-exported for backward compatibility)
from .gov_circulars_archive import GOV_CIRCULARS_ARCHIVE_DIVE  # noqa: E402
from .lc_exam_difficulty import LC_EXAM_DIFFICULTY_DIVE  # noqa: E402
from .lc_marking_complexity import LC_MARKING_COMPLEXITY_DIVE  # noqa: E402
from .lc_syllabus_topics import LC_SYLLABUS_TOPICS_DIVE  # noqa: E402

# Legacy v1 stub module stems superseded by richer v2/v3 DiveSpec modules
_SUPERSEDED_V1_MODULES: frozenset[str] = frozenset(
    {
        "en_curriculum_dive",  # superseded by england_gcse_* & england_a_level_*
        "guernsey_curriculum_dive",  # superseded by guernsey_curriculum_dive_v2
        "isle_of_man_curriculum_dive",  # superseded by isle_of_man_curriculum_dive_v2
        "jersey_curriculum_dive",  # superseded by jersey_curriculum_dive_v2
        "ni_curriculum_dive",  # superseded by northern_ireland_exam_paper_dive
        "sct_curriculum_dive",  # superseded by scotland_curriculum_dive
        "wls_curriculum_dive",  # superseded by wales_curriculum_dive
    }
)


def _coerce_dive_spec(obj: Any, fallback_name: str = "") -> DiveSpec | None:
    if isinstance(obj, DiveSpec):
        return obj
    if hasattr(obj, "name") and hasattr(obj, "sql"):
        return DiveSpec(
            name=str(getattr(obj, "name")),
            description=str(getattr(obj, "description", "")),
            sql=str(getattr(obj, "sql")),
            charts=list(getattr(obj, "charts", []) or []),
            filters=list(getattr(obj, "filters", []) or []),
        )
    if isinstance(obj, dict) and ("sql" in obj or "query" in obj):
        name = str(obj.get("name") or fallback_name)
        if not name:
            return None
        return DiveSpec(
            name=name,
            description=str(obj.get("description", "")),
            sql=str(obj.get("sql") or obj.get("query") or ""),
            charts=list(obj.get("charts", []) or []),
            filters=list(obj.get("filters", []) or []),
        )
    return None


def _discover_all_dives() -> tuple[DiveSpec, ...]:
    """Dynamically import all active Dive modules under `motherduck/dives/` and deduplicate."""
    by_name: dict[str, DiveSpec] = {}

    # Seed with the 4 canonical BIEP v1 Dives first so ordering starts predictably.
    for core in (
        LC_SYLLABUS_TOPICS_DIVE,
        LC_EXAM_DIFFICULTY_DIVE,
        LC_MARKING_COMPLEXITY_DIVE,
        GOV_CIRCULARS_ARCHIVE_DIVE,
    ):
        coerced = _coerce_dive_spec(core)
        if coerced is not None:
            by_name[coerced.name] = coerced

    # Sort so v2/v3 modules run after v1 modules and win any name collision.
    module_paths = sorted(
        p
        for p in _DIVES_DIR.glob("*.py")
        if p.name != "__init__.py" and not p.stem.startswith("_")
    )

    for py_path in module_paths:
        stem = py_path.stem
        if stem in _SUPERSEDED_V1_MODULES:
            continue
        try:
            mod = importlib.import_module(f"{__name__}.{stem}")
        except Exception as exc:  # pragma: no cover
            logger.warning("dive_module_import_failed: %s — %s", stem, exc)
            continue

        found_in_module = False

        # 1. Explicit `*_DIVE` DiveSpec instances
        for attr_name, val in vars(mod).items():
            if attr_name.endswith("_DIVE"):
                spec = _coerce_dive_spec(val, fallback_name=stem)
                if spec is not None and spec.sql.strip():
                    by_name[spec.name] = spec
                    found_in_module = True

        if found_in_module:
            continue

        # 2. `get_dive_definition()` factory
        get_def = getattr(mod, "get_dive_definition", None)
        if callable(get_def):
            try:
                spec = _coerce_dive_spec(get_def(), fallback_name=stem)
                if spec is not None and spec.sql.strip():
                    by_name[spec.name] = spec
                    continue
            except Exception as exc:
                logger.warning("dive_get_definition_failed: %s — %s", stem, exc)

        # 3. `build_*_dive()` builders (either returning SQL string or calling `save_dive`)
        builder_fns = [
            val
            for name, val in vars(mod).items()
            if callable(val) and name.startswith("build_") and name.endswith("_dive")
        ]
        for fn in builder_fns:
            before_keys = set(_SAVED_DIVES_BUFFER.keys())
            try:
                res = fn()
            except TypeError:
                continue
            except Exception as exc:
                logger.warning("dive_builder_failed: %s.%s — %s", stem, fn.__name__, exc)
                continue

            new_keys = set(_SAVED_DIVES_BUFFER.keys()) - before_keys
            if new_keys:
                for k in new_keys:
                    spec = _SAVED_DIVES_BUFFER[k]
                    if hasattr(mod, "DIVE_DESCRIPTION") and getattr(mod, "DIVE_DESCRIPTION"):
                        spec.description = str(getattr(mod, "DIVE_DESCRIPTION"))
                    by_name[spec.name] = spec
                found_in_module = True
            elif isinstance(res, str) and res.strip():
                dive_name = str(getattr(mod, "DIVE_NAME", stem))
                dive_desc = str(
                    getattr(mod, "DIVE_DESCRIPTION", "")
                    or (mod.__doc__ or "").strip().splitlines()[0]
                    if (mod.__doc__ or "").strip()
                    else f"MotherDuck Dive: {dive_name}"
                )
                kpi_charts: list[dict[str, Any]] = []
                for k_attr, k_val in vars(mod).items():
                    if k_attr.endswith("_KPI_QUERIES") and isinstance(k_val, dict):
                        for kpi_name, kpi_sql in k_val.items():
                            kpi_charts.append(
                                {"id": str(kpi_name), "type": "table", "sql": str(kpi_sql).strip()}
                            )
                by_name[dive_name] = DiveSpec(
                    name=dive_name,
                    description=dive_desc,
                    sql=res.strip(),
                    charts=kpi_charts,
                )
                found_in_module = True

    return tuple(by_name.values())


ALL_DIVES: tuple[DiveSpec, ...] = _discover_all_dives()
BIEP_DIVES: tuple[DiveSpec, ...] = ALL_DIVES


class DiveRegistry:
    """Aggregate registry of all active BIEP Dives with file export & optional MotherDuck sync."""

    def __init__(
        self,
        dives: tuple[DiveSpec, ...] | None = None,
        output_dir: Path | str | None = None,
    ) -> None:
        self.dives: tuple[DiveSpec, ...] = dives if dives is not None else BIEP_DIVES
        default_out = os.getenv(
            "CIANFHOGHLAIM_DIVES_OUTPUT_DIR",
            str(_REPO_ROOT / "stedding" / "motherduck_dives"),
        )
        self.output_dir: Path = Path(output_dir) if output_dir is not None else Path(default_out)

    def save_all(
        self,
        output_dir: Path | str | None = None,
        *,
        sync_motherduck: bool | None = None,
    ) -> int:
        """Export every registered Dive to disk (`.dive.json` + `.sql` + manifest) and optionally sync to MotherDuck."""
        target_dir = Path(output_dir) if output_dir is not None else self.output_dir
        target_dir.mkdir(parents=True, exist_ok=True)

        saved = 0
        manifest_entries: list[dict[str, Any]] = []

        for dive in self.dives:
            try:
                payload = dive.to_dict()
                safe_slug = "".join(
                    ch if (ch.isalnum() or ch in ("_", "-")) else "_"
                    for ch in payload["name"]
                ).strip("_") or f"dive_{saved}"

                json_path = target_dir / f"{safe_slug}.dive.json"
                sql_path = target_dir / f"{safe_slug}.sql"

                json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
                sql_path.write_text(str(payload["sql"]).rstrip() + "\n", encoding="utf-8")

                manifest_entries.append(
                    {
                        "name": payload["name"],
                        "description": payload["description"],
                        "json_file": json_path.name,
                        "sql_file": sql_path.name,
                        "chart_count": len(payload["charts"]),
                        "filter_count": len(payload["filters"]),
                    }
                )
                logger.info(
                    "dive_exported: %s -> %s (%d charts, %d filters)",
                    payload["name"],
                    json_path,
                    len(payload["charts"]),
                    len(payload["filters"]),
                )
                saved += 1
            except Exception as exc:  # pragma: no cover
                logger.warning("dive_export_failed: %s — %s", getattr(dive, "name", "?"), exc)

        manifest_path = target_dir / "dives_manifest.json"
        manifest_path.write_text(
            json.dumps(
                {
                    "total_dives": saved,
                    "output_dir": str(target_dir),
                    "dives": manifest_entries,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        should_sync = (
            sync_motherduck
            if sync_motherduck is not None
            else os.getenv("MOTHERDUCK_SYNC_ON_SAVE", "").lower() in ("1", "true", "yes")
        )
        if should_sync:
            self._sync_to_motherduck()

        return saved

    def _sync_to_motherduck(self) -> int:
        """Best-effort sync of Dive definitions to `md:cianfhoghlaim` when token is configured."""
        token = os.getenv("CIANFHOGHLAIM_MOTHERDUCK_TOKEN") or os.getenv("MOTHERDUCK_TOKEN")
        if not token or token == "fixture-only":
            logger.info("motherduck_dive_sync_skipped: no live MOTHERDUCK_TOKEN configured")
            return 0
        try:
            import duckdb

            db_uri = os.getenv("CIANFHOGHLAIM_MOTHERDUCK_DB", "md:cianfhoghlaim")
            con = duckdb.connect(f"{db_uri}?motherduck_token={token}")
            con.execute("CREATE SCHEMA IF NOT EXISTS dives;")
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS dives.dive_registry (
                    name VARCHAR PRIMARY KEY,
                    description VARCHAR,
                    sql VARCHAR,
                    payload_json VARCHAR,
                    updated_at TIMESTAMPTZ DEFAULT now()
                );
                """
            )
            synced = 0
            for dive in self.dives:
                payload = dive.to_dict()
                con.execute(
                    """
                    INSERT OR REPLACE INTO dives.dive_registry (name, description, sql, payload_json, updated_at)
                    VALUES (?, ?, ?, ?, now());
                    """,
                    [payload["name"], payload["description"], payload["sql"], json.dumps(payload)],
                )
                synced += 1
            con.close()
            return synced
        except Exception as exc:  # pragma: no cover
            logger.warning("motherduck_dive_sync_failed: %s", exc)
            return 0

    def to_json(self) -> str:
        """Return all Dives as a single JSON document."""
        return json.dumps([d.to_dict() for d in self.dives], indent=2)


__all__ = [
    "ALL_DIVES",
    "BIEP_DIVES",
    "DiveRegistry",
    "DiveSpec",
    "GOV_CIRCULARS_ARCHIVE_DIVE",
    "LC_EXAM_DIFFICULTY_DIVE",
    "LC_MARKING_COMPLEXITY_DIVE",
    "LC_SYLLABUS_TOPICS_DIVE",
    "save_dive",
]
