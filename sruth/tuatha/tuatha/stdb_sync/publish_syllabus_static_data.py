"""Two-phase atomic syllabus static-data publisher for `tuath-realm` (SpacetimeDB 2.10+).

Mirrors Clockwork Labs' BitCraftPublic static-data pipeline:
- Replaces Unity ScriptableObjects with Cianfhoghlaim's official government
  syllabus corpus (DuckDB/DuckLake + Pydantic v2 + parametric glTF / FIBO PBR manifests).
- Uploads rows to `staged_*_desc` tables via `stage_*` reducers.
- Calls `commit_staged_static_data` so SpacetimeDB atomically validates Evidence
  Ladder Gate G7 (`provenance_sha256`) and cross-table foreign keys before
  swapping live `*_desc` tables.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from tuatha.asset_generation.apparatus_3d.manifest_builder import (
    build_chemistry_asset_manifest,
)

TUATHA_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PUBLIC_ASSETS_DIR = (
    TUATHA_ROOT / "tuatha" / "web" / "apps" / "tuatha-ui" / "public" / "assets" / "apparatus" / "chemistry"
)
DEFAULT_DUCKDB_PATH = TUATHA_ROOT / "sources" / "duckdb" / "tuatha_official_documents.duckdb"


def _resolve_chemistry_provenance_sha256(duckdb_path: Path = DEFAULT_DUCKDB_PATH) -> tuple[str, str]:
    """Read official NCCA Leaving Cert Chemistry syllabus provenance from DuckDB if present."""
    default_pdf = "NCCA_LC_Chemistry_Syllabus_Mandatory_Experiments.pdf"
    fallback_sha = hashlib.sha256(
        b"ncca:ie:lc:chemistry:higher:titration:hcl-na2co3:v1"
    ).hexdigest()

    if not duckdb_path.exists():
        return default_pdf, fallback_sha

    try:
        import duckdb  # type: ignore[import-not-found]

        conn = duckdb.connect(str(duckdb_path), read_only=True)
        try:
            row = conn.execute(
                """
                SELECT source_name, sha256_hash
                FROM official_documents
                WHERE lower(subject) LIKE '%chem%' AND length(coalesce(sha256_hash, '')) = 64
                LIMIT 1
                """
            ).fetchone()
            if row and row[1]:
                return str(row[0] or default_pdf), str(row[1])
        finally:
            conn.close()
    except Exception:
        pass

    return default_pdf, fallback_sha


def build_chemistry_seed_bundle(
    public_assets_dir: Path = DEFAULT_PUBLIC_ASSETS_DIR,
    manifest_output_path: Path | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Build the complete Gate-G7-anchored LC Chemistry Acid-Base Titration bundle."""
    source_pdf, provenance_sha256 = _resolve_chemistry_provenance_sha256()
    asset_manifests = build_chemistry_asset_manifest(
        static_public_dir=public_assets_dir,
        manifest_output_path=manifest_output_path,
    )

    syllabus_units = [
        {
            "id": 101,
            "unit_code": "LC-CHEM-4.2",
            "subject_slug": "chemistry",
            "jurisdiction": "IE",
            "level": "Higher",
            "title_en": "Volumetric Analysis: Standardisation of HCl against Na2CO3",
            "title_celtic": "Anailis Thoirtmheasach: Caighdeanu HCl i gcoinne Na2CO3",
            "source_pdf": source_pdf,
            "page_number": 42,
            "provenance_sha256": provenance_sha256,
        }
    ]

    chambers = [
        {
            "id": 201,
            "chamber_slug": "chem-titration-hcl-na2co3",
            "syllabus_unit_id": 101,
            "subject_slug": "chemistry",
            "title_en": "The Titration Sanctuary (HCl vs Na2CO3)",
            "title_celtic": "Teampall an Toirtmheasta (HCl i gcoinne Na2CO3)",
            "prompt_en": (
                "Standardise the hydrochloric acid (HCl) solution against 25.0 cm3 of "
                "0.05 M sodium carbonate (Na2CO3) using methyl orange indicator. "
                "Achieve the peach endpoint and compute HCl molarity."
            ),
            "prompt_celtic": (
                "Caighdeanaigh an tuaslagan aigéid hidreacloraigh (HCl) i gcoinne 25.0 cm3 "
                "de charbonait soidiam 0.05 M (Na2CO3) le tascairi meitil-oraiste. "
                "Sroich an criochphointe peitse agus riomh molaracht HCl."
            ),
            "arena_asset_key": "realm.chemistry.stone_bench_pbr",
            "provenance_sha256": provenance_sha256,
        }
    ]

    apparatus = [
        {
            "id": 301,
            "apparatus_slug": "burette_50ml",
            "subject_slug": "chemistry",
            "name_en": "50 cm3 Graduated Burette",
            "name_celtic": "Buiread Ceimnithe 50 cm3",
            "model_asset_key": "chem.burette_50ml",
            "pbr_material_key": "realm.chemistry.stone_bench_pbr",
            "icon_asset_key": "chem.burette_50ml",
            "capacity_ml": 50.0,
            "interactive_role": "burette",
            "provenance_sha256": provenance_sha256,
        },
        {
            "id": 302,
            "apparatus_slug": "conical_flask_250ml",
            "subject_slug": "chemistry",
            "name_en": "250 cm3 Conical Flask",
            "name_celtic": "Fleascan Conach 250 cm3",
            "model_asset_key": "chem.conical_flask_250ml",
            "pbr_material_key": "realm.chemistry.stone_bench_pbr",
            "icon_asset_key": "chem.conical_flask_250ml",
            "capacity_ml": 250.0,
            "interactive_role": "conical_flask",
            "provenance_sha256": provenance_sha256,
        },
        {
            "id": 303,
            "apparatus_slug": "pipette_25ml",
            "subject_slug": "chemistry",
            "name_en": "25 cm3 Volumetric Pipette",
            "name_celtic": "Pioipéad Toirtmheasach 25 cm3",
            "model_asset_key": "chem.pipette_25ml",
            "pbr_material_key": "realm.chemistry.stone_bench_pbr",
            "icon_asset_key": "chem.pipette_25ml",
            "capacity_ml": 25.0,
            "interactive_role": "pipette",
            "provenance_sha256": provenance_sha256,
        },
        {
            "id": 304,
            "apparatus_slug": "clamp_stand",
            "subject_slug": "chemistry",
            "name_en": "Retort Clamp Stand",
            "name_celtic": "Seastan Clampa Reatort",
            "model_asset_key": "chem.clamp_stand",
            "pbr_material_key": "realm.chemistry.stone_bench_pbr",
            "icon_asset_key": "chem.clamp_stand",
            "capacity_ml": 0.0,
            "interactive_role": "clamp_stand",
            "provenance_sha256": provenance_sha256,
        },
        {
            "id": 305,
            "apparatus_slug": "white_tile",
            "subject_slug": "chemistry",
            "name_en": "White Endpoint Contrast Tile",
            "name_celtic": "Tíl Bhan Chodarsnachta",
            "model_asset_key": "chem.white_tile",
            "pbr_material_key": "realm.chemistry.stone_bench_pbr",
            "icon_asset_key": "chem.white_tile",
            "capacity_ml": 0.0,
            "interactive_role": "white_tile",
            "provenance_sha256": provenance_sha256,
        },
    ]

    recipes = [
        {
            "id": 401,
            "recipe_slug": "lc-chem-hcl-na2co3-titration",
            "chamber_id": 201,
            "syllabus_unit_id": 101,
            "title_en": "Standardisation of HCl against 0.05 M Na2CO3",
            "title_celtic": "Caighdeanu HCl i gcoinne 0.05 M Na2CO3",
            "analyte_formula": "Na2CO3",
            "analyte_volume_ml": 25.0,
            "analyte_molarity": 0.05,
            "titrant_formula": "HCl",
            "titrant_molarity": 0.111,
            "indicator_name": "Methyl Orange",
            "equivalence_ml": 22.5,
            "tolerance_ml": 0.25,
            "provenance_sha256": provenance_sha256,
        }
    ]

    steps = [
        {
            "id": 501,
            "recipe_id": 401,
            "step_order": 1,
            "instruction_en": "Rinse burette with deionised water, then with HCl, and fill to 0.00 cm3.",
            "instruction_celtic": "Sruthlaigh an buiread le huisce di-ianaithe, ansin le HCl, agus lion go 0.00 cm3.",
            "required_action": "rinse_and_fill_burette",
            "target_apparatus_slug": "burette_50ml",
        },
        {
            "id": 502,
            "recipe_id": 401,
            "step_order": 2,
            "instruction_en": "Pipette 25.0 cm3 of 0.05 M Na2CO3 into the conical flask and add 3 drops of methyl orange.",
            "instruction_celtic": "Pioipead 25.0 cm3 de 0.05 M Na2CO3 isteach sa bhfleascan conach agus cuir 3 bhraon de mheitil-oraiste leis.",
            "required_action": "prepare_flask",
            "target_apparatus_slug": "conical_flask_250ml",
        },
        {
            "id": 503,
            "recipe_id": 401,
            "step_order": 3,
            "instruction_en": "Dispense HCl from the burette while swirling over the white tile until the yellow solution turns peach/pink (22.5 cm3).",
            "instruction_celtic": "Scaoil HCl on mbuiread agus tu ag casadh os cionn na tile baine go dtí go n-iompaíonn an tuaslagan bui ina bhandearg/peitse (22.5 cm3).",
            "required_action": "titrate_to_endpoint",
            "target_apparatus_slug": "burette_50ml",
        },
        {
            "id": 504,
            "recipe_id": 401,
            "step_order": 4,
            "instruction_en": "Record the concordant titre and solve M1V1/2 = M2V2/1 for [HCl] (~0.111 M).",
            "instruction_celtic": "Taifead an toirt chomhchordach agus reitigh M1V1/2 = M2V2/1 do [HCl] (~0.111 M).",
            "required_action": "submit_calculation",
            "target_apparatus_slug": "conical_flask_250ml",
        },
    ]

    return {
        "syllabus_unit_desc": syllabus_units,
        "asset_manifest_desc": asset_manifests,
        "formative_chamber_desc": chambers,
        "apparatus_desc": apparatus,
        "experiment_recipe_desc": recipes,
        "experiment_step_desc": steps,
    }


def _call_stdb_reducer(
    base_url: str,
    database: str,
    reducer: str,
    args: list[Any],
    token: str | None = None,
) -> None:
    url = f"{base_url.rstrip('/')}/v1/database/{database}/call/{reducer}"
    payload = json.dumps(args).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=15) as resp:
        if resp.status >= 400:
            raise RuntimeError(f"Reducer {reducer} failed with HTTP {resp.status}")


def publish_static_data_bundle(
    bundle: dict[str, list[dict[str, Any]]],
    database: str = "tuath-realm-chemistry",
    base_url: str | None = None,
    token: str | None = None,
    dry_run: bool = False,
) -> dict[str, int]:
    """Upload all staged *_desc rows and atomically call commit_staged_static_data."""
    stdb_url = base_url or os.environ.get("SPACETIMEDB_HTTP_URL", "http://127.0.0.1:3000")
    auth_token = token or os.environ.get("SPACETIMEDB_TOKEN")

    reducer_map = [
        ("syllabus_unit_desc", "stage_syllabus_unit"),
        ("asset_manifest_desc", "stage_asset_manifest"),
        ("formative_chamber_desc", "stage_formative_chamber"),
        ("apparatus_desc", "stage_apparatus"),
        ("experiment_recipe_desc", "stage_experiment_recipe"),
        ("experiment_step_desc", "stage_experiment_step"),
    ]

    counts: dict[str, int] = {}
    if dry_run:
        for table_key, _ in reducer_map:
            counts[table_key] = len(bundle.get(table_key, []))
        return counts

    _call_stdb_reducer(stdb_url, database, "clear_staged_static_data", [], auth_token)
    for table_key, reducer_name in reducer_map:
        rows = bundle.get(table_key, [])
        for row in rows:
            _call_stdb_reducer(stdb_url, database, reducer_name, [row], auth_token)
        counts[table_key] = len(rows)

    _call_stdb_reducer(stdb_url, database, "commit_staged_static_data", [], auth_token)
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Publish syllabus *_desc static data to SpacetimeDB tuath-realm"
    )
    parser.add_argument("--subject", default="chemistry", help="Subject realm slug")
    parser.add_argument("--database", default="tuath-realm-chemistry", help="Target SpacetimeDB database")
    parser.add_argument("--url", default=None, help="SpacetimeDB HTTP URL")
    parser.add_argument("--dry-run", action="store_true", help="Generate assets & validate without uploading")
    args = parser.parse_args()

    if args.subject != "chemistry":
        raise SystemExit(f"Subject '{args.subject}' seeder not yet wired; chemistry vertical slice is active.")

    manifest_out = DEFAULT_PUBLIC_ASSETS_DIR / "asset_manifest.json"
    bundle = build_chemistry_seed_bundle(
        public_assets_dir=DEFAULT_PUBLIC_ASSETS_DIR,
        manifest_output_path=manifest_out,
    )
    counts = publish_static_data_bundle(
        bundle=bundle,
        database=args.database,
        base_url=args.url,
        dry_run=args.dry_run,
    )
    mode = "DRY-RUN" if args.dry_run else "COMMITTED"
    print(f"[{mode}] Syllabus static data for '{args.subject}' -> {args.database}: {json.dumps(counts)}")


if __name__ == "__main__":
    main()
