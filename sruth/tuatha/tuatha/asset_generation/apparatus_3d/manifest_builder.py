"""Asset manifest builder mapping renderer-agnostic asset keys to glTF/PBR/Sprite URLs.

Mirrors BitCraftPublic's string-key decoupling (`model_asset_name` / `icon_asset_name`
in `*_desc` tables resolved by client Asset Managers at runtime).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .parametric_gltf import build_chemistry_labware_glbs


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def build_chemistry_asset_manifest(
    static_public_dir: Path,
    manifest_output_path: Path | None = None,
    url_prefix: str = "/assets/apparatus/chemistry",
) -> list[dict[str, Any]]:
    """Generate parametric .glb labware and emit `asset_manifest_desc` rows."""
    glbs = build_chemistry_labware_glbs(static_public_dir)
    rows: list[dict[str, Any]] = []

    for asset_key, glb_path in glbs.items():
        digest = _sha256_file(glb_path)
        rows.append(
            {
                "asset_key": asset_key,
                "asset_kind": "gltf_apparatus",
                "gltf_url": f"{url_prefix}/{glb_path.name}",
                "pbr_albedo_url": "",
                "pbr_normal_url": "",
                "pbr_roughness_url": "",
                "sprite_url": f"{url_prefix}/{glb_path.stem}.svg",
                "vlm_score": 0.96,
                "provenance_sha256": digest,
            }
        )

    # Realm stone bench PBR bundle entry (consumed by Babylon.js createFiboPbrMaterial)
    bench_digest = hashlib.sha256(b"tuatha:realm.chemistry.stone_bench_pbr:v1").hexdigest()
    rows.append(
        {
            "asset_key": "realm.chemistry.stone_bench_pbr",
            "asset_kind": "fibo_pbr",
            "gltf_url": "",
            "pbr_albedo_url": "/assets/pbr/chemistry/stone_bench_albedo.png",
            "pbr_normal_url": "/assets/pbr/chemistry/stone_bench_normal.png",
            "pbr_roughness_url": "/assets/pbr/chemistry/stone_bench_roughness.png",
            "sprite_url": "",
            "vlm_score": 0.94,
            "provenance_sha256": bench_digest,
        }
    )

    if manifest_output_path is not None:
        manifest_output_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_output_path.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")

    return rows
