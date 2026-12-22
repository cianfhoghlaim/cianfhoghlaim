"""Dual-runtime bootstrap, zero-egress guard, 20 TB Drive mounter & PS-5 ledger helper.

Used by all exploratory/explanatory Jupyter notebooks under ``notebooks/colab/*.ipynb``.
Designed with **zero third-party imports at module load time** so it imports cleanly in:
  - Google Colab (AI Ultra GPU/TPU runtimes with ``google.colab.drive`` & ``userdata``)
  - Local macOS (MacBook M4 Max ``bunchloch`` resolving ``~/dev/stedding``)
  - Remote Linux / CI (``arm1-oci`` resolving ``/srv/stedding``)

Hard security invariant:
  Colab is a **Zone-A (`public`) ONLY** cloud execution plane. Any attempt to mount,
  read, or fetch secrets for ``archive-crypt``, ``dlithe_vault`` (`ciandlithe`),
  ``chosaint_vault`` (`cianchosaint`), ``identity``, ``photos_export``,
  ``Photos Library.photoslibrary``, or ``lc_exam_ipad`` raises
  ``ZeroEgressViolationError`` (a ``PermissionError`` subclass).
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from typing import Any, Literal

RuntimeKind = Literal["colab", "local_mac", "oci_remote"]

# Canonical Zone-B / encrypted markers that MUST NEVER enter Google Colab or Modal.
# Kept aligned with `ZERO_EGRESS_VAULT_MARKERS` in
# `agents/adk/tools/infra_and_document_tools.py` plus `archive-crypt` & key material.
COLAB_FORBIDDEN_ZONE_B_MARKERS: tuple[str, ...] = (
    "archive-crypt",
    "dlithe_vault",
    "chosaint_vault",
    "identity",
    "photos_export",
    "photos library.photoslibrary",
    "lc_exam_ipad",
    ".gnupg",
)

ZONE_B_PATH_MARKERS: tuple[str, ...] = (
    "stedding",
    "dlithe_vault",
    "chosaint_vault",
    "identity",
)

COLAB_FORBIDDEN_SECRET_MARKERS: tuple[str, ...] = (
    "crypt_password",
    "crypt_salt",
    "rclone_crypt",
    "archive_crypt",
    "dlithe",
    "chosaint",
    "infisical_token",
    "infisical_client_secret",
)

ALLOWED_COLAB_USERDATA_KEYS: tuple[str, ...] = (
    "PLANETSCALE_POOLER_URL",
    "GEMINI_API_KEY",
    "HF_TOKEN",
)


class ZeroEgressViolationError(PermissionError):
    """Raised when a Zone-B vault, personal archive, or crypt key is accessed in Colab."""

    def __init__(self, message: str) -> None:
        prefix = "ZeroEgressViolationError: "
        full = message if message.startswith(prefix) else f"{prefix}{message}"
        super().__init__(full)


def detect_runtime() -> RuntimeKind:
    """Auto-detect the active execution plane (`"colab" | "local_mac" | "oci_remote"`)."""
    if (
        "google.colab" in sys.modules
        or os.environ.get("COLAB_RELEASE_TAG")
        or os.environ.get("COLAB_GPU") is not None
        or (
            Path("/content").is_dir()
            and importlib.util.find_spec("google.colab") is not None
        )
    ):
        return "colab"
    if sys.platform == "darwin":
        return "local_mac"
    return "oci_remote"


def assert_colab_zone_a_only(path_or_uri: str | os.PathLike[str]) -> str:
    """Raise ``ZeroEgressViolationError`` (`PermissionError`) if ``path_or_uri`` touches Zone-B.

    Enforced unconditionally so both live Google Colab sessions and local CI/smoke tests
    verify that notebook cells never reference encrypted vaults, personal Photos, or
    personal ``lc_exam_ipad`` handwriting slices. Resolves local filesystem symlinks
    via ``Path.expanduser().resolve()`` before matching markers.
    """
    raw = str(path_or_uri)
    lowered = raw.lower()
    norm_segments = {seg for seg in lowered.replace("\\", "/").split("/") if seg}

    resolved_lower = ""
    resolved_segments: set[str] = set()
    if "://" not in raw and not lowered.startswith("archive-crypt:"):
        try:
            resolved = Path(raw).expanduser().resolve(strict=False)
            resolved_lower = str(resolved).lower()
            resolved_segments = {part.lower() for part in resolved.parts if part}
        except OSError:
            pass

    all_segments = norm_segments | resolved_segments

    for marker in COLAB_FORBIDDEN_ZONE_B_MARKERS:
        m_low = marker.lower()
        # Match exact path segment or URI scheme/prefix (`archive-crypt:...`)
        if m_low == "identity":
            hit = (
                "identity" in all_segments
                or "stedding/identity" in lowered
                or "stedding/identity" in resolved_lower
            )
        else:
            hit = m_low in lowered or (bool(resolved_lower) and m_low in resolved_lower)
        if hit:
            raise ZeroEgressViolationError(
                f"Zone-B / encrypted surface {marker!r} detected in {raw!r}. "
                "Google Colab and Modal are restricted strictly to Zone-A (`public`) "
                "artifacts; process vaults, personal Photos, and `lc_exam_ipad` "
                "exclusively on MacBook M4 Max Metal (`127.0.0.1:8888`)."
            )

    if lowered.endswith((".pem", ".key")) or resolved_lower.endswith((".pem", ".key")):
        raise ZeroEgressViolationError(
            f"Private key material ({raw!r}) is forbidden in cloud notebooks."
        )

    return raw


def assert_zone_a_safe_path(path_str: str | os.PathLike[str]) -> Path:
    """Resolve symlinks and strictly block all Zone-B vault paths in Colab/Cloud.

    Raises ``ZeroEgressViolationError`` (a ``PermissionError`` subclass) when the
    raw or symlink-resolved path contains any segment in :data:`ZONE_B_PATH_MARKERS`
    (``stedding``, ``dlithe_vault``, ``chosaint_vault``, ``identity``).
    """
    raw = os.fspath(path_str).strip()
    raw_parts = {p.lower() for p in Path(raw.replace("\\", "/")).parts if p not in ("", ".")}
    resolved = Path(raw).expanduser().resolve(strict=False)
    resolved_parts = {p.lower() for p in resolved.parts if p}
    all_parts = raw_parts | resolved_parts

    for marker in ZONE_B_PATH_MARKERS:
        if marker in all_parts:
            raise ZeroEgressViolationError(
                f"Zone-B path '{resolved}' (matched {marker!r}) cannot be accessed "
                "from Google Colab or cloud System-1 APIs."
            )
    return resolved


def _resolve_local_stedding_root() -> Path:
    """Resolve ``STEDDING_ROOT`` on macOS (`bunchloch`) or Linux (`arm1-oci`)."""
    env_root = os.environ.get("STEDDING_ROOT")
    if env_root:
        return Path(env_root).expanduser()

    here = Path(__file__).resolve()
    # notebooks/colab/_colab_bootstrap.py -> repo root is parents[2]
    repo_root = here.parents[2]
    candidates = (
        repo_root / "stedding",
        repo_root.parent / "stedding",
        Path.home() / "dev" / "stedding",
        Path("/srv/stedding"),
    )
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return Path.home() / "dev" / "stedding"


def mount_archive_drive(
    mount_point: str = "/content/drive",
    raw_subdir: str = "MyDrive/cianfhoghlaim_raw",
    *,
    force_remount: bool = False,
) -> Path:
    """Mount 20 TB Google Drive (`archive-raw`) in Colab, or resolve `STEDDING_ROOT` locally.

    In Google Colab, mounts ``mount_point`` via ``google.colab.drive.mount()`` so
    public shards, datasets, and checkpoints stream directly over Google's internal
    backbone at zero egress cost. Never mounts or decrypts ``archive-crypt``.
    """
    assert_colab_zone_a_only(mount_point)
    assert_colab_zone_a_only(raw_subdir)

    runtime = detect_runtime()
    if runtime == "colab":
        from google.colab import drive  # type: ignore[import-not-found]

        drive.mount(mount_point, force_remount=force_remount)
        target = Path(mount_point) / raw_subdir.lstrip("/")
        assert_colab_zone_a_only(target)
        return target

    stedding_root = _resolve_local_stedding_root()
    return stedding_root


def get_secret(name: str, env_fallback: str | None = None) -> str | None:
    """Read a secret from ``google.colab.userdata`` in Colab or environment/tunnel locally.

    Blocks retrieval of ``archive-crypt`` / vault secrets so decryption keys are
    never loaded into a cloud notebook kernel.
    """
    low_name = name.lower()
    for bad in COLAB_FORBIDDEN_SECRET_MARKERS:
        if bad in low_name:
            raise ZeroEgressViolationError(
                f"Secret {name!r} matches forbidden Zone-B pattern {bad!r} and must "
                "never be provisioned in Google Colab `userdata` or Modal secrets."
            )

    runtime = detect_runtime()
    if runtime == "colab":
        try:
            from google.colab import userdata  # type: ignore[import-not-found]

            val = userdata.get(name)
            if val:
                return str(val)
        except Exception:
            pass
        return os.environ.get(name, env_fallback)

    # Local macOS / OCI fallback: opportunistically populate SSH tunnel env if present
    try:
        from dlt_sources.common.tunnel_env import load_lakehouse_tunnel_env

        load_lakehouse_tunnel_env()
    except Exception:
        pass

    return os.environ.get(name, env_fallback)


_DEMO_SHARDS: tuple[dict[str, Any], ...] = (
    {
        "shard_id": "a1b2c3d4e5f60001track1biepie2026",
        "track_id": "track1_biep",
        "sruth_vertical": "oideachais",
        "sensitivity_tier": "public",
        "execution_target": "modal",
        "stage_status": "PROMOTED",
        "raw_archive_uri": "archive-raw://cianfhoghlaim_raw/public/education/british_isles/ie_lc_2026.tar.zst",
        "staged_shard_uri": "archive-raw://cianfhoghlaim_raw/public/shards/track1_biep/shard_0001.parquet",
        "item_count": 1250,
        "byte_size": 314572800,
        "priority": 10,
    },
    {
        "shard_id": "b2c3d4e5f6a70002track2htrduchas1",
        "track_id": "track2_htr",
        "sruth_vertical": "ciancheiltis",
        "sensitivity_tier": "public",
        "execution_target": "colab",
        "stage_status": "READY_FOR_GPU",
        "raw_archive_uri": "archive-raw://cianfhoghlaim_raw/public/datasets/celtic_htr_v1/duchas_cbes_01.tar.zst",
        "staged_shard_uri": "archive-raw://cianfhoghlaim_raw/public/shards/track2_htr/duchas_lines_01.parquet",
        "item_count": 2000,
        "byte_size": 419430400,
        "priority": 20,
    },
    {
        "shard_id": "c3d4e5f6a7b80003track2htrgd00001",
        "track_id": "track2_htr",
        "sruth_vertical": "ciancheiltis",
        "sensitivity_tier": "public",
        "execution_target": "modal",
        "stage_status": "READY_FOR_GPU",
        "raw_archive_uri": "archive-raw://cianfhoghlaim_raw/public/datasets/celtic_htr_v1/hidden_heritages_gd_01.tar.zst",
        "staged_shard_uri": "archive-raw://cianfhoghlaim_raw/public/shards/track2_htr/gd_lines_01.parquet",
        "item_count": 1800,
        "byte_size": 377487360,
        "priority": 30,
    },
    {
        "shard_id": "d4e5f6a7b8c90004tuathafibopublic",
        "track_id": "tuatha_fibo",
        "sruth_vertical": "tuatha",
        "sensitivity_tier": "public",
        "execution_target": "colab",
        "stage_status": "GPU_COMPLETE",
        "raw_archive_uri": "archive-raw://cianfhoghlaim_raw/public/media/fibo/lc_chemistry_apparatus_prompts.parquet",
        "staged_shard_uri": "archive-raw://cianfhoghlaim_raw/public/shards/tuatha_fibo/batch_04.parquet",
        "item_count": 500,
        "byte_size": 104857600,
        "priority": 50,
    },
    {
        "shard_id": "e5f6a7b8c9da0005opaquevaultmetal",
        "track_id": "track2_htr",
        "sruth_vertical": "opaque_vault",
        "sensitivity_tier": "personal_crypt",
        "execution_target": "bunchloch_metal",
        "stage_status": "READY_FOR_GPU",
        "raw_archive_uri": "archive-crypt://encrypted/9f8e7d6c5b4a3210",
        "staged_shard_uri": None,
        "item_count": 320,
        "byte_size": 67108864,
        "priority": 15,
    },
)


def _seed_duckdb_demo_ledger() -> Any:
    """Build an in-memory DuckDB mirror of ``handoff_ledger.dataset_shards``."""
    import duckdb

    con = duckdb.connect(":memory:")
    con.execute("CREATE SCHEMA IF NOT EXISTS handoff_ledger;")
    con.execute(
        """
        CREATE TABLE handoff_ledger.dataset_shards (
            shard_id         VARCHAR PRIMARY KEY,
            track_id         VARCHAR NOT NULL,
            sruth_vertical   VARCHAR NOT NULL,
            sensitivity_tier VARCHAR NOT NULL,
            execution_target VARCHAR NOT NULL,
            stage_status     VARCHAR NOT NULL,
            raw_archive_uri  VARCHAR NOT NULL,
            staged_shard_uri VARCHAR,
            item_count       INTEGER NOT NULL,
            byte_size        BIGINT NOT NULL,
            priority         SMALLINT NOT NULL
        );
        """
    )
    for row in _DEMO_SHARDS:
        con.execute(
            """
            INSERT INTO handoff_ledger.dataset_shards VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                row["shard_id"],
                row["track_id"],
                row["sruth_vertical"],
                row["sensitivity_tier"],
                row["execution_target"],
                row["stage_status"],
                row["raw_archive_uri"],
                row["staged_shard_uri"],
                row["item_count"],
                row["byte_size"],
                row["priority"],
            ],
        )
    return con


def connect_coordination_ledger(dsn: str | None = None) -> dict[str, Any]:
    """Connect to PlanetScale `PS-5` (`:6543` TLS) or return an in-memory DuckDB demo mirror.

    Returns a descriptor dict ``{"backend", "is_demo_mirror", "connection", "note"}``
    so exploratory Colab & local cells always execute out-of-the-box without requiring
    live credentials.
    """
    resolved_dsn = (
        dsn
        or get_secret("PLANETSCALE_POOLER_URL")
        or get_secret("PLANETSCALE_PS5_DSN")
    )

    if resolved_dsn:
        if "sslmode=" not in resolved_dsn:
            sep = "&" if "?" in resolved_dsn else "?"
            resolved_dsn = f"{resolved_dsn}{sep}sslmode=verify-full"

        for driver_name in ("psycopg", "psycopg2"):
            if importlib.util.find_spec(driver_name) is not None:
                mod = __import__(driver_name)
                conn = mod.connect(resolved_dsn)
                return {
                    "backend": f"planetscale_ps5_{driver_name}",
                    "is_demo_mirror": False,
                    "connection": conn,
                    "note": "Connected to live PlanetScale PS-5 coordination ledger (TLS enforced).",
                }

    if importlib.util.find_spec("duckdb") is not None:
        con = _seed_duckdb_demo_ledger()
        return {
            "backend": "duckdb_in_memory_demo_mirror",
            "is_demo_mirror": True,
            "connection": con,
            "note": (
                "PLANETSCALE_POOLER_URL not set (or Postgres driver absent) — using "
                "in-memory DuckDB demo mirror of `handoff_ledger.dataset_shards`."
            ),
        }

    return {
        "backend": "python_static_demo_mirror",
        "is_demo_mirror": True,
        "connection": None,
        "note": "Using static Python demo mirror of `handoff_ledger.dataset_shards`.",
    }


def preview_handoff_shards(
    limit: int = 10,
    *,
    execution_target: str | None = None,
    dsn: str | None = None,
) -> dict[str, Any]:
    """Query ``handoff_ledger.dataset_shards`` (live PS-5 or demo mirror) for exploration."""
    handle = connect_coordination_ledger(dsn=dsn)
    backend = handle["backend"]
    is_demo = bool(handle["is_demo_mirror"])
    conn = handle["connection"]

    # In Colab runtime, filter strictly to Zone-A public shards even on demo mirrors
    colab_only_public = detect_runtime() == "colab"

    if conn is not None and backend == "duckdb_in_memory_demo_mirror":
        clauses: list[str] = []
        params: list[Any] = []
        if colab_only_public:
            clauses.append("sensitivity_tier = 'public'")
        if execution_target:
            clauses.append("execution_target = ?")
            params.append(execution_target)
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(int(limit))
        cur = conn.execute(
            f"""
            SELECT shard_id, track_id, sruth_vertical, sensitivity_tier,
                   execution_target, stage_status, raw_archive_uri,
                   item_count, byte_size, priority
              FROM handoff_ledger.dataset_shards
              {where_sql}
             ORDER BY priority ASC, shard_id ASC
             LIMIT ?
            """,
            params,
        )
        cols = [d[0] for d in cur.description]
        rows = [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]
        conn.close()
        return {
            "backend": backend,
            "is_demo_mirror": is_demo,
            "note": handle["note"],
            "row_count": len(rows),
            "rows": rows,
        }

    if conn is not None and backend.startswith("planetscale_ps5_"):
        try:
            with conn.cursor() as cur:
                clauses = ["sensitivity_tier = 'public'"] if colab_only_public else []
                params = []
                if execution_target:
                    clauses.append("execution_target = %s")
                    params.append(execution_target)
                where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
                params.append(int(limit))
                cur.execute(
                    f"""
                    SELECT shard_id, track_id, sruth_vertical, sensitivity_tier,
                           execution_target, stage_status, raw_archive_uri,
                           item_count, byte_size, priority
                      FROM handoff_ledger.dataset_shards
                      {where_sql}
                     ORDER BY priority ASC, created_at ASC
                     LIMIT %s
                    """,
                    params,
                )
                cols = [d[0] for d in cur.description]
                rows = [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]
            return {
                "backend": backend,
                "is_demo_mirror": False,
                "note": handle["note"],
                "row_count": len(rows),
                "rows": rows,
            }
        finally:
            conn.close()

    rows = [
        dict(r)
        for r in _DEMO_SHARDS
        if (not colab_only_public or r["sensitivity_tier"] == "public")
        and (execution_target is None or r["execution_target"] == execution_target)
    ][: int(limit)]
    return {
        "backend": backend,
        "is_demo_mirror": True,
        "note": handle["note"],
        "row_count": len(rows),
        "rows": rows,
    }


__all__ = [
    "ALLOWED_COLAB_USERDATA_KEYS",
    "COLAB_FORBIDDEN_SECRET_MARKERS",
    "COLAB_FORBIDDEN_ZONE_B_MARKERS",
    "ZONE_B_PATH_MARKERS",
    "RuntimeKind",
    "ZeroEgressViolationError",
    "assert_colab_zone_a_only",
    "assert_zone_a_safe_path",
    "connect_coordination_ledger",
    "detect_runtime",
    "get_secret",
    "mount_archive_drive",
    "preview_handoff_shards",
]
