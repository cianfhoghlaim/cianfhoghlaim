"""Centralized Tri-Jurisdictional Political DuckDB/DuckLake Hydrator.

Idempotently adds and refreshes 4 normalized tables inside `cianchosaint_politics.*`
in `stedding/lakehouse/british_isles_politics.duckdb` WITHOUT modifying or dropping
any of the 6 existing populated tables (`political_parties_master`,
`political_people_roles`, `official_jurisdiction_portals`,
`political_social_media_timeline`, `electoral_atlas_units`,
`statistical_unit_crosswalk`):

  1. `political_document_provenance` — read-only index of all files in
     `leabharlann/gemini_deep_research/politics/` + political Drive exports in
     `stedding/deep_research/gdrive_exports/.gdrive_manifest.json`.
  2. `political_advisors` — the 4 statutory SpAd/advisor registers from
     `advisors/_registry.py`.
  3. `political_funders_and_interests` — the 9 statutory funder & register of
     interests surfaces from `funders/_registry.py`.
  4. `political_events_and_elections` — structured IE/NI/ENG election, by-election,
     referendum, and governance events cross-linked to `doc_id`s in
     `political_document_provenance`.

STRICT INVARIANTS:
  - Read-only access to `/Users/cianmacandeisigh/dev/leabharlann/` (zero mutations).
  - Zero partisan scores, ratings, or rankings — pure provenance & neutral metadata.

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_POLITICS_DUCKDB = REPO_ROOT / "stedding" / "lakehouse" / "british_isles_politics.duckdb"
DEFAULT_LEABHARLANN_POLITICS_DIR = REPO_ROOT.parent / "leabharlann" / "gemini_deep_research" / "politics"
DEFAULT_GDRIVE_MANIFEST_PATH = (
    REPO_ROOT / "stedding" / "deep_research" / "gdrive_exports" / ".gdrive_manifest.json"
)
SCHEMA_NAME = "cianchosaint_politics"

_JUR_NORMALIZE_MAP: dict[str, str] = {
    "roi_dail": "IE",
    "ni_assembly": "NI",
    "uk_hoc": "ENG",
    "holyrood": "SC",
    "senedd": "WL",
}

_ENTITY_LEXICON: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Alliance Party", ("alliance", "naomi_long", "andrew_muir", "lough_neagh")),
    ("DUP", ("dup", "gavin_robinson", "arlene_foster")),
    ("Sinn Féin", ("sinn_f", "sinn fein", "sinn féin", "farrell")),
    ("Fine Gael", ("fine_gael", "varadkar")),
    ("Fianna Fáil", ("fianna",)),
    ("Galway West", ("galway", "noel_thomas")),
    ("Reform UK", ("reform", "farage", "clacton", "tice")),
    ("Labour", ("starmer", "streeting", "burnham", "labour")),
    ("Conservative", ("johnson", "truss", "tory", "conservative")),
    ("Liberal Democrats", ("lib_dem", "liberal_democrat", "maynard")),
    ("SNP", ("sturgeon", "snp", "scottish")),
    ("Unionism / Loyalist Context", ("unionist", "orange_order", "bryson", "garvaghy")),
    ("Kneecap", ("kneecap",)),
    ("Stormont / NI Executive", ("stormont", "consociational", "northern_ireland", "fiscal_devolution", "fiscal_stasis")),
)

_POLITICAL_DRIVE_KEYWORDS: tuple[str, ...] = (
    "political",
    "politics",
    "dup",
    "alliance",
    "sinn",
    "unionist",
    "stormont",
    "northern ireland",
    "galway",
    "fine gael",
    "fianna",
    "reform uk",
    "farage",
    "liberal democrat",
    "clacton",
    "group violence and hate",
    "advisor",
    "collusion",
    "devolution",
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _human_title(stem: str) -> str:
    cleaned = re.sub(r"%20", " ", stem)
    cleaned = re.sub(r"\.pdf$", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.replace("_", " ").strip()
    return re.sub(r"\s+", " ", cleaned)[:200]


def infer_political_jurisdiction(text: str) -> str:
    """Classify a document into `IE`, `NI`, `ENG`, `SC`, `WL`, or `BI_SHARED`."""
    n = text.lower()
    if any(k in n for k in ("british_isles", "british isles", "uk_ireland", "uk_vs_ireland", "russia_us", "us_tech")):
        return "BI_SHARED"
    ni = any(
        k in n
        for k in (
            "dup", "alliance", "sdlp", "uup", "stormont", "belfast", "foster",
            "muir", "lough_neagh", "unionist", "northern_ireland", "northern ireland",
            "kneecap", "paramilitary", "psni", "consociational", "garvaghy",
            "bryson", "orange_order", "stv_election",
        )
    )
    ie = any(
        k in n
        for k in (
            "ireland", "irish", "fine_gael", "fine gael", "fianna", "varadkar",
            "galway", "noel_thomas", "oireachtas", "dail", "dublin", "garda",
            "sinn_f", "euro_coin", "dual_nationality", "church_abuse", "mark_lohan",
        )
    )
    sc = any(k in n for k in ("sturgeon", "scottish", "scotland", "snp", "holyrood"))
    wl = any(k in n for k in ("wales", "welsh", "senedd", "plaid"))
    eng = any(
        k in n
        for k in (
            "farage", "reform", "clacton", "starmer", "streeting", "burnham",
            "johnson", "truss", "conservative", "labour", "lib_dem",
            "liberal_democrat", "maynard", "royal", "westminster", "uk_",
            "brexit", "england", "london", "lime_bike", "russell_group", "dockless",
        )
    )
    hits = sum((ni, ie, sc, wl, eng))
    if hits >= 2:
        # Preserve specific IE/NI primary docs where "sinn_f" or "uk" overlaps weakly
        if ni and not ie and not sc:
            return "NI"
        return "BI_SHARED"
    if ni:
        return "NI"
    if ie:
        return "IE"
    if sc:
        return "SC"
    if wl:
        return "WL"
    if eng:
        return "ENG"
    return "BI_SHARED"


def _extract_entities(text: str) -> list[str]:
    low = text.lower()
    return [label for label, terms in _ENTITY_LEXICON if any(t in low for t in terms)]


def collect_document_provenance_rows(
    *,
    leabharlann_dir: Path = DEFAULT_LEABHARLANN_POLITICS_DIR,
    gdrive_manifest_path: Path = DEFAULT_GDRIVE_MANIFEST_PATH,
) -> list[dict[str, Any]]:
    """Build read-only provenance rows from `leabharlann/` + political Drive exports."""
    now = datetime.now(UTC).isoformat()
    rows: list[dict[str, Any]] = []

    if leabharlann_dir.is_dir():
        for path in sorted(leabharlann_dir.iterdir()):
            if not path.is_file() or path.name == ".DS_Store":
                continue
            stat = path.stat()
            year = datetime.fromtimestamp(stat.st_mtime, tz=UTC).year
            sha = _sha256_file(path)
            doc_id = f"pol_lb_{sha[:14]}"
            title = _human_title(path.stem)
            jur = infer_political_jurisdiction(f"{path.name} {title}")
            entities = _extract_entities(f"{path.name} {title}")
            rows.append(
                {
                    "doc_id": doc_id,
                    "title": title,
                    "relative_path": f"leabharlann/gemini_deep_research/politics/{path.name}",
                    "format": path.suffix.lower().lstrip("."),
                    "size_bytes": int(stat.st_size),
                    "sha256": sha,
                    "year": year,
                    "jurisdiction": jur,
                    "entities_json": json.dumps(entities),
                    "origin_surface": "leabharlann_politics_archive",
                    "source_url_or_path": str(path),
                    "ingested_at": now,
                }
            )

    if gdrive_manifest_path.is_file():
        try:
            manifest = json.loads(gdrive_manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            manifest = {}
        docs = manifest.get("docs") if isinstance(manifest, dict) else {}
        if isinstance(docs, dict):
            for gd_id, meta in sorted(docs.items()):
                if not isinstance(meta, dict):
                    continue
                title = str(meta.get("title") or gd_id)
                low_title = title.lower()
                if not any(kw in low_title for kw in _POLITICAL_DRIVE_KEYWORDS):
                    continue
                mod_time = str(meta.get("modified_time") or "")
                try:
                    year = int(mod_time[:4])
                except ValueError:
                    year = datetime.now(UTC).year
                jur = infer_political_jurisdiction(title)
                entities = _extract_entities(title)
                local_path = str(meta.get("local_path") or "")
                fmt = Path(local_path).suffix.lower().lstrip(".") if local_path else "md"
                size_bytes = Path(local_path).stat().st_size if local_path and Path(local_path).is_file() else 0
                rows.append(
                    {
                        "doc_id": f"pol_gd_{gd_id[:12]}",
                        "title": title[:200],
                        "relative_path": f"stedding/deep_research/gdrive_exports/{Path(local_path).name}" if local_path else "",
                        "format": fmt,
                        "size_bytes": int(size_bytes),
                        "sha256": str(meta.get("sha256") or ""),
                        "year": year,
                        "jurisdiction": jur,
                        "entities_json": json.dumps(entities),
                        "origin_surface": "gdrive_deep_research_export",
                        "source_url_or_path": str(meta.get("web_view_link") or f"https://docs.google.com/document/d/{gd_id}/edit"),
                        "ingested_at": now,
                    }
                )

    return rows


def collect_advisor_rows() -> list[dict[str, Any]]:
    """Read statutory SpAd/advisor register cohorts from `advisors._registry`."""
    from .advisors._registry import ADVISOR_REGISTRY

    now = datetime.now(UTC).isoformat()
    rows: list[dict[str, Any]] = []
    for cohort in ADVISOR_REGISTRY():
        rows.append(
            {
                "advisor_source_id": cohort.source_id,
                "source_name": cohort.source_name,
                "jurisdiction": _JUR_NORMALIZE_MAP.get(cohort.jurisdiction, "BI_SHARED"),
                "registry_jurisdiction": cohort.jurisdiction,
                "source_url": cohort.source_url,
                "source_urls_json": json.dumps(list(cohort.source_urls)),
                "hydrator_status": "registry_metadata_ready",
                "ingested_at": now,
            }
        )
    return rows


def collect_funder_rows() -> list[dict[str, Any]]:
    """Read statutory funder & register-of-interests surfaces from `funders._registry`."""
    from .funders._registry import FUNDER_REGISTRY

    now = datetime.now(UTC).isoformat()
    rows: list[dict[str, Any]] = []
    for f in FUNDER_REGISTRY():
        rows.append(
            {
                "funder_source_id": f.source_id,
                "source_name": f.source_name,
                "jurisdiction": _JUR_NORMALIZE_MAP.get(f.jurisdiction, "BI_SHARED"),
                "registry_jurisdiction": f.jurisdiction,
                "source_type": f.source_type,
                "source_url": f.source_url,
                "hydrator_status": "registry_metadata_ready",
                "ingested_at": now,
            }
        )
    return rows


def build_political_events_rows(doc_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build structured IE/NI/ENG election/referendum/governance events cross-linked to `doc_id`s."""
    now = datetime.now(UTC).isoformat()

    def _match_docs(*terms: str) -> list[str]:
        matched: list[str] = []
        for d in doc_rows:
            hay = f"{d['title']} {d['relative_path']}".lower()
            if any(t in hay for t in terms):
                matched.append(d["doc_id"])
        return sorted(set(matched))

    definitions = [
        ("evt_ie_galway_west_byelection", "Galway West By-Election & Local Analysis", "IE", "by_election", "2025-2026", "Galway West", ("galway", "noel_thomas")),
        ("evt_ie_fine_gael_coalition", "ROI Coalition & Party Strategy Tracking", "IE", "party_governance", "2025-2029", "National (Oireachtas)", ("fine_gael", "fine gael", "varadkar")),
        ("evt_ie_referendums_sovereignty", "ROI Constitutional / EU / Unity Debate Corpus", "IE", "referendum_policy", "2026-2029", "National (ROI)", ("lisbon", "unity", "neutrality", "monetary")),
        ("evt_ni_assembly_2027", "NI Assembly Election Cycle (2027)", "NI", "assembly_election", "2027", "Northern Ireland (18 constituencies)", ("dup", "naomi_long", "arlene_foster", "stv_election", "unionist_party")),
        ("evt_ni_fiscal_devolution", "NI Fiscal Devolution & Consociational Governance", "NI", "governance_review", "2026", "Stormont / NI Executive", ("fiscal", "consociational", "northern_ireland_governance")),
        ("evt_ni_lough_neagh_governance", "Lough Neagh Environmental Governance Review", "NI", "policy_review", "2026", "Lough Neagh / DAERA", ("lough_neagh", "andrew_muir")),
        ("evt_ni_language_politics", "NI Irish Language & Identity Policy", "NI", "policy_review", "2026", "Northern Ireland", ("language politics", "protestant irish", "kneecap")),
        ("evt_eng_clacton_reform_uk", "Clacton Constituency & Reform UK Accountability", "ENG", "constituency_oversight", "2024-2029", "Clacton / UK Parliament", ("clacton", "farage", "reform")),
        ("evt_eng_westminster_general_2029", "UK General Election Cycle (by 2029)", "ENG", "general_election", "2029", "Westminster / England & UK", ("uk_political_landscape", "uk_political_networks", "lib_dem", "liberal democrat", "starmer", "johnson")),
        ("evt_bi_devolution_crossborder", "British Isles Devolution & Shared Data Archives", "BI_SHARED", "cross_border_review", "2026-2029", "IE / NI / GB", ("devolution", "british_isles_political_datasets", "github political pdfs")),
        ("evt_1973_joint_eec_weighted_votes", "1973 Simultaneous UK & Ireland EEC Accession & Council Weighted Votes (13/58)", "BI_SHARED", "treaty_accession", "1972-1992", "EEC Council of Ministers / CTA", ("eec", "european", "british_isles", "treaty")),
        ("evt_2008_2009_roi_lisbon_guarantees", "2008-2009 ROI Lisbon I & II Referendums & Binding EU Legal Protocol", "IE", "constitutional_referendum", "2008-2013", "National (ROI / EU Council)", ("lisbon", "neutrality", "ireland")),
        ("evt_2011_uk_cameron_psn_vpn", "2011-2012 Cameron Cabinet Office Public Services Network (PSN / PSN-P VPN)", "ENG", "digital_state_infrastructure", "2011-2026", "Whitehall / Councils / NICS / Policing", ("uk_political", "cyber", "network", "westminster")),
        ("evt_2016_brexit_ni_liverpool_remain", "2016 EU Referendum (UK 51.9% Leave vs NI 55.8% & Liverpool 58.2% Remain)", "BI_SHARED", "constitutional_referendum", "2016-2020", "UK / Northern Ireland / Liverpool / ROI", ("brexit", "northern_ireland", "devolution")),
        ("evt_2023_windsor_framework", "2023-2024 Windsor Framework, Stormont Brake & Executive Restoration", "NI", "constitutional_settlement", "2020-2027", "Northern Ireland / UK-EU Joint Committee", ("stormont", "dup", "unionist", "northern_ireland")),
        ("evt_2023_2026_public_order_inquiries", "2023-2026 Parliamentary & Policing Public-Order / Riot Inquiries", "BI_SHARED", "public_order_inquiry", "2023-2026", "Dublin / Merseyside / Belfast / England", ("violence", "garda", "psni", "westminster")),
        ("evt_2026_galway_roi_cni_ransom_resilience", "Galway & All-Island Critical-Infrastructure Extortion, Ransomware & Disruption Resilience", "IE", "cni_resilience_and_law", "2021-2027", "Galway / ROI Grid, Water, 5G & Data Centres", ("galway", "ireland", "infrastructure")),
        ("evt_2027_liverpool_council_election", "Liverpool City Council All-Out Election (64 Wards / 85 Seats)", "ENG", "local_council_election", "2027", "Liverpool City Council (64 LGBCE Wards)", ("liverpool", "labour", "lib_dem", "liberal democrat")),
    ]
    rows: list[dict[str, Any]] = []
    for event_id, title, jur, event_type, cycle, constituency, terms in definitions:
        linked = _match_docs(*terms)
        rows.append(
            {
                "event_id": event_id,
                "title": title,
                "jurisdiction": jur,
                "event_type": event_type,
                "cycle_window": cycle,
                "constituency_or_scope": constituency,
                "linked_doc_ids_json": json.dumps(linked),
                "linked_doc_count": len(linked),
                "ingested_at": now,
            }
        )
    return rows


def hydrate_politics_lakehouse(
    *,
    duckdb_path: Path = DEFAULT_POLITICS_DUCKDB,
    leabharlann_dir: Path = DEFAULT_LEABHARLANN_POLITICS_DIR,
    gdrive_manifest_path: Path = DEFAULT_GDRIVE_MANIFEST_PATH,
    schema_name: str = SCHEMA_NAME,
) -> dict[str, Any]:
    """Idempotently hydrate the 4 new `cianchosaint_politics.*` tables in DuckDB."""
    duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    doc_rows = collect_document_provenance_rows(
        leabharlann_dir=leabharlann_dir,
        gdrive_manifest_path=gdrive_manifest_path,
    )
    advisor_rows = collect_advisor_rows()
    funder_rows = collect_funder_rows()
    event_rows = build_political_events_rows(doc_rows)

    with duckdb.connect(str(duckdb_path)) as con:
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema_name}")

        con.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {schema_name}.political_document_provenance (
                doc_id VARCHAR PRIMARY KEY,
                title VARCHAR NOT NULL,
                relative_path VARCHAR NOT NULL,
                format VARCHAR NOT NULL,
                size_bytes BIGINT NOT NULL,
                sha256 VARCHAR NOT NULL,
                year INTEGER NOT NULL,
                jurisdiction VARCHAR NOT NULL,
                entities_json VARCHAR NOT NULL,
                origin_surface VARCHAR NOT NULL,
                source_url_or_path VARCHAR NOT NULL,
                ingested_at VARCHAR NOT NULL
            )
            """
        )
        con.execute(f"DELETE FROM {schema_name}.political_document_provenance")
        if doc_rows:
            con.executemany(
                f"INSERT INTO {schema_name}.political_document_provenance VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                [
                    (
                        r["doc_id"], r["title"], r["relative_path"], r["format"],
                        r["size_bytes"], r["sha256"], r["year"], r["jurisdiction"],
                        r["entities_json"], r["origin_surface"], r["source_url_or_path"],
                        r["ingested_at"],
                    )
                    for r in doc_rows
                ],
            )

        con.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {schema_name}.political_advisors (
                advisor_source_id VARCHAR PRIMARY KEY,
                source_name VARCHAR NOT NULL,
                jurisdiction VARCHAR NOT NULL,
                registry_jurisdiction VARCHAR NOT NULL,
                source_url VARCHAR NOT NULL,
                source_urls_json VARCHAR NOT NULL,
                hydrator_status VARCHAR NOT NULL,
                ingested_at VARCHAR NOT NULL
            )
            """
        )
        con.execute(f"DELETE FROM {schema_name}.political_advisors")
        if advisor_rows:
            con.executemany(
                f"INSERT INTO {schema_name}.political_advisors VALUES (?,?,?,?,?,?,?,?)",
                [
                    (
                        r["advisor_source_id"], r["source_name"], r["jurisdiction"],
                        r["registry_jurisdiction"], r["source_url"], r["source_urls_json"],
                        r["hydrator_status"], r["ingested_at"],
                    )
                    for r in advisor_rows
                ],
            )

        con.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {schema_name}.political_funders_and_interests (
                funder_source_id VARCHAR PRIMARY KEY,
                source_name VARCHAR NOT NULL,
                jurisdiction VARCHAR NOT NULL,
                registry_jurisdiction VARCHAR NOT NULL,
                source_type VARCHAR NOT NULL,
                source_url VARCHAR NOT NULL,
                hydrator_status VARCHAR NOT NULL,
                ingested_at VARCHAR NOT NULL
            )
            """
        )
        con.execute(f"DELETE FROM {schema_name}.political_funders_and_interests")
        if funder_rows:
            con.executemany(
                f"INSERT INTO {schema_name}.political_funders_and_interests VALUES (?,?,?,?,?,?,?,?)",
                [
                    (
                        r["funder_source_id"], r["source_name"], r["jurisdiction"],
                        r["registry_jurisdiction"], r["source_type"], r["source_url"],
                        r["hydrator_status"], r["ingested_at"],
                    )
                    for r in funder_rows
                ],
            )

        con.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {schema_name}.political_events_and_elections (
                event_id VARCHAR PRIMARY KEY,
                title VARCHAR NOT NULL,
                jurisdiction VARCHAR NOT NULL,
                event_type VARCHAR NOT NULL,
                cycle_window VARCHAR NOT NULL,
                constituency_or_scope VARCHAR NOT NULL,
                linked_doc_ids_json VARCHAR NOT NULL,
                linked_doc_count INTEGER NOT NULL,
                ingested_at VARCHAR NOT NULL
            )
            """
        )
        con.execute(f"DELETE FROM {schema_name}.political_events_and_elections")
        if event_rows:
            con.executemany(
                f"INSERT INTO {schema_name}.political_events_and_elections VALUES (?,?,?,?,?,?,?,?,?)",
                [
                    (
                        r["event_id"], r["title"], r["jurisdiction"], r["event_type"],
                        r["cycle_window"], r["constituency_or_scope"],
                        r["linked_doc_ids_json"], r["linked_doc_count"], r["ingested_at"],
                    )
                    for r in event_rows
                ],
            )

        table_names = [
            r[0]
            for r in con.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = ? AND table_name NOT LIKE '_dlt_%'
                ORDER BY table_name
                """,
                [schema_name],
            ).fetchall()
        ]
        counts = {
            tbl: con.execute(f'SELECT COUNT(*) FROM "{schema_name}"."{tbl}"').fetchone()[0]
            for tbl in table_names
        }

    return {
        "duckdb_path": str(duckdb_path),
        "schema_name": schema_name,
        "counts": counts,
    }


__all__ = [
    "DEFAULT_GDRIVE_MANIFEST_PATH",
    "DEFAULT_LEABHARLANN_POLITICS_DIR",
    "DEFAULT_POLITICS_DUCKDB",
    "SCHEMA_NAME",
    "build_political_events_rows",
    "collect_advisor_rows",
    "collect_document_provenance_rows",
    "collect_funder_rows",
    "hydrate_politics_lakehouse",
    "infer_political_jurisdiction",
]


if __name__ == "__main__":
    print(json.dumps(hydrate_politics_lakehouse(), indent=2))
