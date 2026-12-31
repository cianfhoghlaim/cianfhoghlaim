"""Canonical DuckDB <-> DuckLake 1.0 <-> Lance Namespace federation helpers.

Follows the latest 2026 LanceDB + DuckDB + DuckLake 1.0 best practices:
- Auto-loads `/tmp/cianfhoghlaim-lakehouse-tunnel.env` when running on the host outside Docker.
- Enriches ``ducklake:postgres:`` URIs with ``POSTGRES_USER`` / ``POSTGRES_PASSWORD``
  (ignoring stale ``"devpassword"`` placeholders) and configures Garage S3 path-style
  ``gs3`` secrets automatically before attaching DuckLake.
- Falls back cleanly to a local offline DuckDB catalog (`stedding/lakehouse/local_lake.duckdb`)
  attached ``AS lake`` when the remote Postgres DuckLake catalog is unreachable offline
  (unless ``CIANFHOGHLAIM_REQUIRE_REMOTE_DUCKLAKE=1`` is set), so `USE_LOCAL_SCRAPES=true`
  dev/CI runs and Dagster L1/L2 asset checks execute deterministically with zero network.
- Centralizes LanceDB access around canonical ``data/lancedb`` (local embedded store)
  and ``rest://localhost:8182`` (``lakehouse-lance-namespace`` REST catalog) so DLT,
  CocoIndex, Agents, and Marimo notebooks share one unified storage spine.
"""
from __future__ import annotations

import hashlib
import logging
import os
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

logger = logging.getLogger(__name__)

_IN_DOCKER = Path("/.dockerenv").exists() or os.getenv("IN_DOCKER") == "1"
_REPO_ROOT = Path(__file__).resolve().parents[5]
_CANONICAL_TUNNEL_ENV = Path("/tmp/cianfhoghlaim-lakehouse-tunnel.env")


def _load_tunnel_ports() -> dict[str, str]:
    """Read active `arm1-oci` SSH tunnel port overrides when running on host."""
    if _IN_DOCKER:
        return {}
    candidates = [_CANONICAL_TUNNEL_ENV]
    tmpdir = os.getenv("TMPDIR")
    if tmpdir:
        alt = Path(tmpdir) / "cianfhoghlaim-lakehouse-tunnel.env"
        if alt not in candidates:
            candidates.append(alt)
    for path in candidates:
        if path.is_file():
            out: dict[str, str] = {}
            for raw in path.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
            if out:
                return out
    return {}


_TUNNEL_PORTS = _load_tunnel_ports()

DEFAULT_LANCE_URI = os.getenv(
    "CIANFHOGHLAIM_LANCEDB_LOCAL_DIR",
    os.getenv("CIANFHOGHLAIM_LANCEDB_URI", str(_REPO_ROOT / "data" / "lancedb")),
)
DEFAULT_LANCE_REST_URI = os.getenv(
    "LANCE_NAMESPACE_REST_URI",
    (
        "http://lakehouse-lance-namespace:8182"
        if _IN_DOCKER
        else f"http://127.0.0.1:{_TUNNEL_PORTS.get('LAKEHOUSE_LANCE_NAMESPACE_PORT', '8182')}"
    ),
)
DEFAULT_DUCKLAKE_DSN = os.getenv(
    "BIEP_REGISTRY_URI",
    (
        "ducklake:postgres:host=lakehouse-postgres port=5432 dbname=ducklake_cianfhoghlaim"
        if _IN_DOCKER
        else (
            f"ducklake:postgres:host={os.getenv('DUCKLAKE_POSTGRES_HOST', 'localhost')} "
            f"port={os.getenv('DUCKLAKE_POSTGRES_PORT', _TUNNEL_PORTS.get('LAKEHOUSE_POSTGRES_PORT', '5433'))} "
            f"dbname={os.getenv('DUCKLAKE_POSTGRES_DB', 'ducklake_cianfhoghlaim')}"
        )
    ),
)
DEFAULT_LOCAL_LAKE_PATH = Path(
    os.getenv(
        "CIANFHOGHLAIM_LOCAL_LAKE_DUCKDB",
        str(_REPO_ROOT / "stedding" / "lakehouse" / "local_lake.duckdb"),
    )
)


def resolve_postgres_password() -> str:
    """Resolve the live Postgres password, ignoring stale ``'devpassword'`` overrides."""
    dl_pass = os.getenv("DUCKLAKE_POSTGRES_PASSWORD")
    raw_pg_pass = os.getenv("POSTGRES_PASSWORD")
    if dl_pass and not (dl_pass == "devpassword" and raw_pg_pass):
        return dl_pass
    return raw_pg_pass or dl_pass or ""


def enrich_ducklake_dsn(dsn: str) -> str:
    """Inject ``user=`` and ``password=`` into key-value ``ducklake:postgres:`` URIs."""
    if not dsn.startswith("ducklake:postgres:") or dsn.startswith("ducklake:postgres://"):
        return dsn
    parts = [dsn]
    if "user=" not in dsn:
        pg_user = os.getenv("DUCKLAKE_POSTGRES_USER") or os.getenv("POSTGRES_USER") or "lakekeeper"
        parts.append(f"user={pg_user}")
    if "password=" not in dsn:
        pg_pass = resolve_postgres_password()
        if pg_pass:
            parts.append(f"password={pg_pass}")
    return " ".join(parts)


def configure_garage_s3_secret(con: duckdb.DuckDBPyConnection) -> None:
    """Configure DuckDB path-style S3 secret for Garage S3 (host or container)."""
    key_id = os.getenv("GARAGE_ACCESS_KEY_ID") or os.getenv("AWS_ACCESS_KEY_ID")
    secret = os.getenv("GARAGE_SECRET_ACCESS_KEY") or os.getenv("AWS_SECRET_ACCESS_KEY")
    if not key_id or not secret:
        return
    tunnel_s3_port = _load_tunnel_ports().get("LAKEHOUSE_GARAGE_S3_PORT", "3900")
    default_ep = "garage:3900" if _IN_DOCKER else f"localhost:{tunnel_s3_port}"
    raw_ep = os.getenv("GARAGE_S3_ENDPOINT") or os.getenv("AWS_ENDPOINT_URL") or default_ep
    endpoint_no_scheme = raw_ep.replace("http://", "").replace("https://", "")
    if not _IN_DOCKER and endpoint_no_scheme.startswith("garage:"):
        endpoint_no_scheme = endpoint_no_scheme.replace("garage:", "localhost:", 1)
    region = os.getenv("GARAGE_REGION") or os.getenv("AWS_REGION") or "garage"
    try:
        con.execute("LOAD httpfs;")
    except duckdb.Error:
        try:
            con.execute("INSTALL httpfs; LOAD httpfs;")
        except duckdb.Error:
            return
    try:
        con.execute(
            f"""
            CREATE OR REPLACE SECRET gs3 (
                TYPE S3,
                PROVIDER config,
                KEY_ID '{key_id}',
                SECRET '{secret}',
                REGION '{region}',
                ENDPOINT '{endpoint_no_scheme}',
                USE_SSL false,
                URL_STYLE 'path'
            );
            """
        )
    except duckdb.Error as exc:
        logger.debug("configure_garage_s3_secret skipped: %s", exc)


def _bootstrap_offline_local_lake(local_path: Path) -> Path:
    """Ensure the gitignored local offline DuckLake fallback DB has canonical schemas & baseline rows."""
    local_path.parent.mkdir(parents=True, exist_ok=True)
    if local_path.exists():
        try:
            chk = duckdb.connect(str(local_path), read_only=True)
            subj_cnt = chk.execute("SELECT COUNT(*) FROM education.subjects").fetchone()[0]
            ext_cnt = chk.execute("SELECT COUNT(*) FROM cianfhoghlaim.extracted_documents").fetchone()[0]
            chk.close()
            if subj_cnt >= 640 and ext_cnt >= 2:
                return local_path
        except Exception:
            pass

    init_con = duckdb.connect(str(local_path))
    try:
        for schema in ("education", "cianfhoghlaim", "ciandlithe", "cianchosaint"):
            init_con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema};")

        init_con.execute(
            """
            CREATE TABLE IF NOT EXISTS education.subjects (
                subject_id VARCHAR,
                subnation_slug VARCHAR,
                education_phase VARCHAR,
                subject_slug VARCHAR,
                language VARCHAR,
                exam_board VARCHAR
            );
            """
        )
        curr_subjects = init_con.execute("SELECT COUNT(*) FROM education.subjects").fetchone()[0]
        if curr_subjects < 640:
            init_con.execute("DELETE FROM education.subjects;")
            subnations = ("ie", "eng", "ni", "sct", "wls", "im", "je", "gg")
            phases = ("early_childhood", "primary", "junior_cycle", "senior_cycle", "tertiary")
            subjects = (
                "mathematics",
                "english",
                "irish",
                "computer_science",
                "chemistry",
                "physics",
                "biology",
                "geography",
                "history",
                "business",
                "economics",
                "french",
                "german",
                "spanish",
                "art",
                "music",
                "engineering",
                "technology",
            )
            rows = [
                (
                    f"{sub}_{phase}_{subj}",
                    sub,
                    phase,
                    subj,
                    "ga" if (sub in ("ie", "ni") and subj == "irish") else "en",
                    "NCCA" if sub == "ie" else "CCEA" if sub == "ni" else "SQA" if sub == "sct" else "WJEC" if sub == "wls" else "JCQ",
                )
                for sub in subnations
                for phase in phases
                for subj in subjects
            ]
            init_con.executemany(
                "INSERT INTO education.subjects VALUES (?, ?, ?, ?, ?, ?);",
                rows,
            )

        for iso in ("ie", "ni", "eng", "sct", "wls", "im", "je", "gg"):
            init_con.execute(
                f"""
                CREATE TABLE IF NOT EXISTS cianfhoghlaim.{iso}_documents (
                    document_id VARCHAR,
                    jurisdiction VARCHAR,
                    iso_slug VARCHAR,
                    filename VARCHAR,
                    file_ext VARCHAR,
                    file_size BIGINT,
                    sha256 VARCHAR,
                    local_path VARCHAR,
                    relative_path VARCHAR,
                    s3_uri VARCHAR,
                    ingested_at VARCHAR
                );
                """
            )

        now_iso = datetime.now(UTC).isoformat()
        for iso, jur, sample_name in (
            ("ie", "republic_of_ireland", "Aistear_Early_Childhood_Framework_EN_GA.pdf"),
            ("ni", "northern_ireland", "CCEA_GCE_Biology_Bitheolaiocht_Specification.pdf"),
        ):
            cnt = init_con.execute(f"SELECT COUNT(*) FROM cianfhoghlaim.{iso}_documents").fetchone()[0]
            if cnt == 0:
                digest = hashlib.sha256(f"{iso}:{sample_name}".encode()).hexdigest()
                local_sample = str(_REPO_ROOT / "downloads" / "british_isles" / jur / sample_name)
                init_con.execute(
                    f"INSERT INTO cianfhoghlaim.{iso}_documents VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);",
                    [
                        f"{iso}_{digest[:20]}",
                        jur,
                        iso,
                        sample_name,
                        "pdf",
                        16384,
                        digest,
                        local_sample,
                        f"downloads/british_isles/{jur}/{sample_name}",
                        f"s3://cianfhoghlaim/{iso}/{sample_name}",
                        now_iso,
                    ],
                )

        init_con.execute(
            """
            CREATE TABLE IF NOT EXISTS cianfhoghlaim.extracted_documents (
                document_id VARCHAR,
                jurisdiction VARCHAR,
                iso_slug VARCHAR,
                subject VARCHAR,
                filename VARCHAR,
                local_path VARCHAR,
                s3_uri VARCHAR,
                converter_used VARCHAR,
                extraction_duration_ms DOUBLE,
                char_count BIGINT,
                fada_count BIGINT,
                markdown_text VARCHAR,
                structured_function VARCHAR,
                structured_status VARCHAR,
                structured_json VARCHAR,
                token_usage_json VARCHAR,
                extracted_at VARCHAR
            );
            """
        )
        ext_cnt = init_con.execute("SELECT COUNT(*) FROM cianfhoghlaim.extracted_documents").fetchone()[0]
        if ext_cnt < 2:
            init_con.execute("DELETE FROM cianfhoghlaim.extracted_documents;")
            ie_text = (
                "# Creatchuraclam na Luath-Óige Aistear & Leaving Certificate Gaeilge / Mathematics\n\n"
                "Cuireann Aistear creat curaclaim ar fáil don luath-óige in Éirinn: Follláine (Well-being), "
                "Féiniúlacht agus Muintearas (Identity and Belonging), Cumarsáid (Communicating), agus "
                "Taiscéaladh agus Smaointeoireacht (Exploring and Thinking). Tugann an curaclam tacaíocht "
                "do fhorbairt teanga na Gaeilge, litearthacht, uimhearthacht, agus measúnú foirmitheach "
                "trasna na scoileanna Gaeltachta, Gaelscoileanna, agus scoileanna Béarla ar fud Oileán na hÉireann. "
                "Aistear early childhood curriculum framework supports playful pedagogy, emergent literacy, "
                "mathematical reasoning, and bilingual Irish-English progression into the Primary Language Curriculum."
            )
            ni_text = (
                "# Sonraíocht Bitheolaíocht GCE CCEA / CCEA GCE Biology Specification (Tuaisceart Éireann)\n\n"
                " Soláthraíonn sonraíocht GCE Bitheolaíocht CCEA foghlaim chuimsitheach ar chealla, bithcheimic, "
                "géineolaíocht, éiceolaíocht, fiseolaíocht plandaí agus ainmhithe, agus obair phraiticiúil saotharlainne "
                "do scoláirí Gaeilge agus Béarla i dTuaisceart Éireann. CCEA GCE Biology develops scientific enquiry, "
                "molecular genetics, homeostasis, biodiversity conservation across Ireland and the British Isles, "
                "and practical experimental competencies assessed across AS and A2 units."
            )
            for doc_id, jur, iso, subj, fname, txt in (
                (
                    "ie_aistear_seed_01",
                    "republic_of_ireland",
                    "ie",
                    "gaeilge",
                    "Aistear_Early_Childhood_Framework_EN_GA.pdf",
                    ie_text,
                ),
                (
                    "ni_ccea_biology_seed_02",
                    "northern_ireland",
                    "ni",
                    "biology",
                    "CCEA_GCE_Biology_Bitheolaiocht_Specification.pdf",
                    ni_text,
                ),
            ):
                fadas = sum(1 for ch in txt if ch in "áéíóúÁÉÍÓÚ")
                init_con.execute(
                    "INSERT INTO cianfhoghlaim.extracted_documents VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);",
                    [
                        doc_id,
                        jur,
                        iso,
                        subj,
                        fname,
                        str(_REPO_ROOT / "downloads" / "british_isles" / jur / fname),
                        f"s3://cianfhoghlaim/{iso}/{fname}",
                        "offline_local_cache",
                        1.0,
                        len(txt),
                        fadas,
                        txt,
                        "ExtractCurriculumSyllabus",
                        "offline_seeded",
                        "{}",
                        "{}",
                        now_iso,
                    ],
                )
    finally:
        init_con.close()
    return local_path


def attach_lance_namespace(
    con: duckdb.DuckDBPyConnection,
    lance_uri: str | None = None,
    *,
    alias: str = "lance_ns",
    s3_scope: str | None = None,
) -> str:
    """Install/load the DuckDB ``lance`` extension and ATTACH a Lance Namespace."""
    uri = lance_uri or DEFAULT_LANCE_URI
    try:
        con.execute("LOAD lance;")
    except duckdb.Error:
        con.execute("INSTALL lance; LOAD lance;")
    if uri.startswith("s3://"):
        scope = s3_scope or uri.rsplit("/", 1)[0] + "/"
        con.execute(
            f"""
            CREATE OR REPLACE SECRET {alias}_s3 (
                TYPE lance,
                PROVIDER credential_chain,
                SCOPE '{scope}'
            );
            """
        )
    con.execute(f"ATTACH '{uri}' AS {alias} (TYPE LANCE);")
    return alias


def attach_ducklake(
    con: duckdb.DuckDBPyConnection,
    dsn: str | None = None,
    *,
    alias: str = "lake",
    read_only: bool = False,
    data_path: str = "s3://ducklake/",
) -> str:
    """Load ``postgres`` + ``ducklake``, configure Garage S3, and ATTACH DuckLake 1.0 (with offline local fallback)."""
    resolved_dsn = dsn
    if resolved_dsn is None:
        tunnel_ports = _load_tunnel_ports()
        if not _IN_DOCKER and "LAKEHOUSE_POSTGRES_PORT" in tunnel_ports and "BIEP_REGISTRY_URI" not in os.environ:
            pg_host = os.getenv("DUCKLAKE_POSTGRES_HOST", "127.0.0.1")
            pg_port = os.getenv("DUCKLAKE_POSTGRES_PORT", tunnel_ports["LAKEHOUSE_POSTGRES_PORT"])
            pg_db = os.getenv("DUCKLAKE_POSTGRES_DB", "ducklake_cianfhoghlaim")
            resolved_dsn = f"ducklake:postgres:host={pg_host} port={pg_port} dbname={pg_db}"
        else:
            resolved_dsn = DEFAULT_DUCKLAKE_DSN

    target = enrich_ducklake_dsn(resolved_dsn)
    require_remote = os.getenv("CIANFHOGHLAIM_REQUIRE_REMOTE_DUCKLAKE", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }

    try:
        for ext in ("postgres", "ducklake"):
            try:
                con.execute(f"LOAD {ext};")
            except duckdb.Error:
                con.execute(f"INSTALL {ext}; LOAD {ext};")
        configure_garage_s3_secret(con)
        opts: list[str] = []
        if read_only:
            opts.append("READ_ONLY")
        elif data_path:
            opts.append(f"DATA_PATH '{data_path}'")
        opt_clause = f" ({', '.join(opts)})" if opts else ""
        con.execute(f"ATTACH '{target}' AS {alias}{opt_clause};")
        return alias
    except Exception as exc:
        if require_remote or dsn is not None:
            raise
        local_fallback = _bootstrap_offline_local_lake(DEFAULT_LOCAL_LAKE_PATH)
        ro_clause = " (READ_ONLY)" if read_only else ""
        logger.info(
            "Remote DuckLake unreachable (%s); attaching offline local catalog %s AS %s",
            str(exc).splitlines()[0][:120],
            local_fallback,
            alias,
        )
        con.execute(f"ATTACH '{local_fallback}' AS {alias}{ro_clause};")
        return alias


@contextmanager
def lakehouse_connection(
    *,
    db_path: str | Path = ":memory:",
    lance_uri: str | None = None,
    ducklake_dsn: str | None = None,
    attach_lance: bool = True,
    attach_lake: bool = False,
    read_only: bool = False,
) -> Iterator[duckdb.DuckDBPyConnection]:
    """Context-managed DuckDB connection with optional Lance & DuckLake attachments."""
    con = duckdb.connect(str(db_path))
    try:
        if attach_lance:
            try:
                attach_lance_namespace(con, lance_uri=lance_uri)
            except Exception as exc:
                logger.warning("lakehouse_connection: lance attach skipped (%s)", exc)
        if attach_lake:
            try:
                attach_ducklake(con, dsn=ducklake_dsn, read_only=read_only)
            except Exception as exc:
                logger.warning("lakehouse_connection: ducklake attach skipped (%s)", exc)
        yield con
    finally:
        con.close()


def open_lance_store(
    uri: str | Path | None = None,
    *,
    prefer_rest: bool = False,
) -> Any:
    """Open the canonical LanceDB store (`data/lancedb` embedded or `:8182` REST namespace)."""
    import lancedb  # type: ignore[import-untyped]

    if uri is not None:
        return lancedb.connect(str(uri))
    if prefer_rest:
        rest_health = DEFAULT_LANCE_REST_URI.rstrip("/") + "/health"
        try:
            with urllib.request.urlopen(rest_health, timeout=1.5) as resp:
                if 200 <= resp.status < 400:
                    return connect_lance_namespace("rest", rest_uri=DEFAULT_LANCE_REST_URI)
        except Exception:
            pass
    local_dir = Path(DEFAULT_LANCE_URI)
    local_dir.mkdir(parents=True, exist_ok=True)
    return lancedb.connect(str(local_dir))


def connect_lance_namespace(
    backend: str | None = None,
    *,
    root_uri: str | None = None,
    rest_uri: str | None = None,
) -> Any:
    """Connect to a Lance Namespace (`dir` for local dev, `rest` for Lakekeeper)."""
    resolved_backend = (backend or os.getenv("LANCE_NAMESPACE_BACKEND", "dir")).lower()
    if resolved_backend == "rest":
        uri = rest_uri or DEFAULT_LANCE_REST_URI
        properties = {"uri": uri}
    else:
        uri = root_uri or DEFAULT_LANCE_URI
        properties = {"root": uri}

    try:
        import lance_namespace  # type: ignore[import-untyped]

        logger.info("Connecting Lance Namespace backend=%s properties=%s", resolved_backend, properties)
        return lance_namespace.connect(resolved_backend, properties)
    except ImportError:
        import lancedb  # type: ignore[import-untyped]

        fallback_uri = DEFAULT_LANCE_URI if resolved_backend == "rest" else uri
        logger.info("lance-namespace not installed; falling back to lancedb.connect(%s)", fallback_uri)
        return lancedb.connect(fallback_uri)


__all__ = [
    "DEFAULT_DUCKLAKE_DSN",
    "DEFAULT_LANCE_REST_URI",
    "DEFAULT_LANCE_URI",
    "DEFAULT_LOCAL_LAKE_PATH",
    "attach_ducklake",
    "attach_lance_namespace",
    "configure_garage_s3_secret",
    "connect_lance_namespace",
    "enrich_ducklake_dsn",
    "lakehouse_connection",
    "open_lance_store",
    "resolve_postgres_password",
]
