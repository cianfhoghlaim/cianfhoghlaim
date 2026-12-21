"""DuckLake + MotherDuck + Local DuckDB destinations for the
secondary/tertiary pipelines.

Reference: openspec/changes/2026-08-23-uog-official-docs-and-nui-superset-v1/
            specs/cianfhoghlaim-ducklake-tertiary/spec.md
            specs/cianfhoghlaim-uog-official-docs/design/stages-vocabulary.md

The 3 destinations here are the canonical "Stage 3" sinks (per the
stages vocabulary). Every new DLT source in this change accepts
`destination: Literal["local","motherduck","bonneagar"]` and the
factory turns the keyword into a concrete `dlt.Destination` via
`destination_class().dlt_target()`.

Priority:
  - `local`  — `./stedding/lakehouse/cianfhoghlaim.duckdb` (overridable via `CIANFHOGHLAIM_DUCKDB_PATH`). No network.
  - `motherduck` — Production DuckDB-via-MotherDuck via `dlt_sources.destinations.get_motherduck_destination()`. Requires
    `MOTHERDUCK_TOKEN` resolved via the Infisical→.env→op chain.
  - `bonneagar` — Full DuckLake stack (Garage S3 + Lakekeeper
    Postgres) via `dlt_sources.destinations.get_ducklake_destination()`. Requires `BONNEAGAR_LAKEHOUSE_URI` +
    `DUCKLAKE_POSTGRES_PASSWORD`.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import structlog

try:
    from sruth_browser.core.secrets import (
        SecretsResolver,
        get_default_secrets_resolver,
    )
    _SRUTH_BROWSER_AVAILABLE = True
except ImportError:
    SecretsResolver = None  # type: ignore[assignment,misc]
    get_default_secrets_resolver = None  # type: ignore[assignment,misc]
    _SRUTH_BROWSER_AVAILABLE = False

logger = structlog.get_logger(__name__)


class LakehouseConnectionError(RuntimeError):
    """The configured Lakehouse destination could not be reached.

    Raised when a non-`local` destination is requested but its
    required secret is missing or placeholder-valued.
    """


# --------------------------------------------------------------------------- #
# Local DuckDB
# --------------------------------------------------------------------------- #


DEFAULT_LOCAL_DUCKDB_PATH = "./stedding/lakehouse/cianfhoghlaim.duckdb"


def _resolve_local_duckdb_path() -> str:
    """Resolve local DuckDB path via CIANFHOGHLAIM_DUCKDB_PATH (then OOG_LOCAL_DUCKDB_PATH)."""
    return (
        os.environ.get("CIANFHOGHLAIM_DUCKDB_PATH")
        or os.environ.get("OOG_LOCAL_DUCKDB_PATH")
        or DEFAULT_LOCAL_DUCKDB_PATH
    )


def _to_postgres_catalog_uri(uri: str, password: str) -> str | None:
    """Convert a Bonneagar ducklake/postgres URI into a Postgres catalog URI."""
    if uri.startswith(("postgres://", "postgresql://")):
        return uri
    if not uri.startswith("ducklake:postgres:"):
        return None
    kv: dict[str, str] = {}
    for token in uri.removeprefix("ducklake:postgres:").split():
        if "=" in token:
            k, v = token.split("=", 1)
            kv[k.strip()] = v.strip()
    if "host" not in kv and "dbname" not in kv:
        return None
    host = kv.get("host", "lakehouse-postgres")
    port = kv.get("port", "5432")
    dbname = kv.get("dbname", "ducklake_cianfhoghlaim")
    user = kv.get("user", "lakekeeper")
    pw = kv.get("password") or password
    auth = f"{user}:{pw}" if pw else user
    return f"postgres://{auth}@{host}:{port}/{dbname}"


@dataclass
class LocalDuckLakeDestination:
    """Write to a local DuckDB file (no network, no external service).

    Backward-compatible class wrapper; defaults to `OOG_LOCAL_DUCKDB_PATH`
    (`/tmp/cianfhoghlaim.duckdb`) when instantiated directly, while
    `get_destination("local")` uses `CIANFHOGHLAIM_DUCKDB_PATH` defaulting to
    `./stedding/lakehouse/cianfhoghlaim.duckdb`.
    """

    path: Path | None = None

    def __post_init__(self) -> None:
        if self.path is None:
            self.path = Path(
                os.environ.get(
                    "OOG_LOCAL_DUCKDB_PATH", "/tmp/cianfhoghlaim.duckdb"
                )
            )
        self.path = Path(self.path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def dlt_target(self) -> Any:
        """Return the canonical `dlt.destinations.duckdb(...)` wrapper."""
        from dlt_sources.destinations import get_duckdb_destination

        try:
            return get_duckdb_destination(database=str(self.path))
        except Exception as exc:  # pragma: no cover
            raise LakehouseConnectionError(
                f"Local DuckDB destination init failed: {exc}"
            ) from exc

    def __str__(self) -> str:
        return f"local:{self.path}"


# --------------------------------------------------------------------------- #
# MotherDuck
# --------------------------------------------------------------------------- #


@dataclass
class MotherDuckLakeDestination:
    """Write to MotherDuck via `dlt_sources.destinations.get_motherduck_destination()`.

    Requires `MOTHERDUCK_TOKEN` (or `CIANFHOGHLAIM_MOTHERDUCK_TOKEN`). The
    connection string defaults to `md:cianfhoghlaim`.
    """

    uri: str = "md:cianfhoghlaim"
    mtoken_secret: str = "MOTHERDUCK_TOKEN"
    resolver: SecretsResolver | None = None

    def _token(self) -> str:
        r = self.resolver or (
            get_default_secrets_resolver()
            if callable(get_default_secrets_resolver)
            else None
        )
        token = (
            r.get(self.mtoken_secret)
            if r is not None
            else (
                os.environ.get("CIANFHOGHLAIM_MOTHERDUCK_TOKEN")
                or os.environ.get(self.mtoken_secret)
            )
        )
        if not token or token == "fixture-only":
            raise LakehouseConnectionError(
                f"{self.mtoken_secret} is a placeholder; set INFISICAL_TOKEN "
                "or .env to a real MotherDuck token before materialising "
                "the official-docs assets."
            )
        return token

    def dlt_target(self) -> Any:
        token = self._token()
        return _attach_to_dlt(uri=self.uri, kind="motherduck", token=token)

    def __str__(self) -> str:
        return f"motherduck:{self.uri}"


# --------------------------------------------------------------------------- #
# Bonneagar Lakehouse (Garage + Lakekeeper + Postgres)
# --------------------------------------------------------------------------- #


@dataclass
class BonneagarLakehouseDestination:
    """Write to the full DuckLake stack via `dlt_sources.destinations.get_ducklake_destination()`.

    Password is read via `SecretsResolver` so the same
    Infisical → .env → op priority chain applies.
    """

    uri: str | None = None
    uri_secret: str = "BONNEAGAR_LAKEHOUSE_URI"
    password_secret: str = "DUCKLAKE_POSTGRES_PASSWORD"
    resolver: SecretsResolver | None = None

    DEFAULT_URI: str = (
        "ducklake:postgres:host=lakehouse-postgres port=5432 "
        "dbname=ducklake_cianfhoghlaim user=lakekeeper"
    )

    def _uri(self) -> str:
        if self.uri is not None:
            return self.uri
        r = self.resolver or (
            get_default_secrets_resolver()
            if callable(get_default_secrets_resolver)
            else None
        )
        value = r.get(self.uri_secret) if r is not None else os.environ.get(self.uri_secret)
        if value:
            return value
        return os.environ.get("BONNEAGAR_LAKEHOUSE_URI", self.DEFAULT_URI)

    def _password(self) -> str:
        r = self.resolver or (
            get_default_secrets_resolver()
            if callable(get_default_secrets_resolver)
            else None
        )
        pw = r.get(self.password_secret) if r is not None else os.environ.get(self.password_secret)
        if not pw or pw == "fixture-only":
            raise LakehouseConnectionError(
                f"{self.password_secret} is a placeholder; set "
                "INFISICAL_TOKEN or .env to a real Lakekeeper password."
            )
        return pw

    def dlt_target(self) -> Any:
        uri = self._uri()
        pw = self._password()
        return _attach_to_dlt(uri=uri, kind="ducklake", password=pw)

    def __str__(self) -> str:
        return f"bonneagar:{(self.uri or self.DEFAULT_URI)[:60]}..."


# --------------------------------------------------------------------------- #
# Destination dispatch
# --------------------------------------------------------------------------- #


DestinationChoice = Literal["local", "motherduck", "bonneagar"]
DESTINATION_CHOICES: tuple[DestinationChoice, ...] = ("local", "motherduck", "bonneagar")


def get_destination(name: str | None = None) -> Any:
    """Resolve a string destination to its `dlt_target()`.

    `name` MUST be one of `"local"`, `"motherduck"`, or
    `"bonneagar"`. When `name` is `None` or empty, the
    `DUCKLAKE_DESTINATION` env var is consulted (default `local`).
    """
    if not name:
        name = os.environ.get("DUCKLAKE_DESTINATION", "local")
    if name not in DESTINATION_CHOICES:
        raise ValueError(
            f"Unknown destination {name!r}; expected one of "
            f"{DESTINATION_CHOICES}"
        )
    if name == "local":
        return _attach_to_dlt(uri=_resolve_local_duckdb_path(), kind="local")
    if name == "motherduck":
        return MotherDuckLakeDestination().dlt_target()
    if name == "bonneagar":
        return BonneagarLakehouseDestination().dlt_target()
    # Unreachable.
    raise ValueError(name)  # pragma: no cover


def _attach_to_dlt(
    uri: str,
    kind: str,
    *,
    token: str | None = None,
    password: str | None = None,
) -> Any:
    """Route a destination URI + kind to the canonical ``dlt_sources.destinations`` target."""
    from dlt_sources.destinations import (
        get_duckdb_destination,
        get_motherduck_destination,
    )
    from dlt_sources.destinations import (
        get_ducklake_destination as _get_ducklake_dest,
    )

    if kind in ("motherduck", "md") or uri == "motherduck" or uri.startswith("md:"):
        db_uri = uri if uri.startswith("md:") else None
        try:
            return get_motherduck_destination(database=db_uri, token=token)
        except LakehouseConnectionError:
            raise
        except Exception as exc:
            raise LakehouseConnectionError(f"MotherDuck destination failed: {exc}") from exc

    if (
        kind in ("ducklake", "bonneagar")
        or uri == "lakehouse"
        or uri.startswith(("ducklake:", "postgres://", "postgresql://"))
    ):
        catalog_uri = _to_postgres_catalog_uri(uri, password or "")
        try:
            return _get_ducklake_dest(catalog=catalog_uri)
        except LakehouseConnectionError:
            raise
        except Exception as exc:
            raise LakehouseConnectionError(f"Bonneagar DuckLake destination failed: {exc}") from exc

    db_path = (
        uri
        if uri and uri not in ("local", "duckdb")
        else _resolve_local_duckdb_path()
    )
    if db_path != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return get_duckdb_destination(database=db_path)


__all__ = [
    "DESTINATION_CHOICES",
    "BonneagarLakehouseDestination",
    "DestinationChoice",
    "LakehouseConnectionError",
    "LocalDuckLakeDestination",
    "MotherDuckLakeDestination",
    "get_destination",
]


# === Wave 4 (2026-08-24-wave-4-ducklake-v1-hardening-v1) re-export ===
# Re-exports from the canonical `dlt_sources.destinations` package.
from dlt_sources.destinations import (  # noqa: E402,F401
    DESTINATIONS,
    named_destinations,
)
from dlt_sources.destinations.ducklake import (  # noqa: E402,F401
    DEFAULT_GARAGE_S3_STORAGE,
    DEFAULT_POSTGRES_CATALOG,
    DUCKLAKE_NAME,
    apply_bucket_partitioning_to_table,
    apply_data_inlining_to_table,
    apply_sort_to_table,
    ducklake_cianfhoghlaim_at_timestamp,
    ducklake_cianfhoghlaim_at_version,
    ducklake_cianfhoghlaim_table_changes,
    get_ducklake_destination,
)
