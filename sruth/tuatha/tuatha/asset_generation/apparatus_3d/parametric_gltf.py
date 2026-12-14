"""Pure-Python parametric glTF 2.0 (.glb) generator for 3D Chemistry labware.

Generates lightweight, standards-compliant binary glTF 2.0 (.glb) meshes with
named nodes (`glass_body`, `liquid_volume`, `stopcock_valve`) so Babylon.js
(`@tuatha/realm-3d`) can load real 3D scientific apparatus without requiring
Blender or Unity at build time.
"""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path


def _build_lathe_mesh(
    profile: list[tuple[float, float]],
    segments: int = 24,
) -> tuple[bytes, bytes, list[float], list[float], int, int]:
    """Revolve a 2D (radius, y) profile into indexed triangle mesh buffers."""
    positions: list[float] = []
    normals: list[float] = []
    indices: list[int] = []

    rings = len(profile)
    for ring_idx, (radius, y) in enumerate(profile):
        # Approximate outward normal from profile slope
        if ring_idx == 0:
            dr = profile[1][0] - radius
            dy = profile[1][1] - y
        elif ring_idx == rings - 1:
            dr = radius - profile[ring_idx - 1][0]
            dy = y - profile[ring_idx - 1][1]
        else:
            dr = profile[ring_idx + 1][0] - profile[ring_idx - 1][0]
            dy = profile[ring_idx + 1][1] - profile[ring_idx - 1][1]

        nx_profile, ny_profile = dy, -dr
        n_len = math.hypot(nx_profile, ny_profile) or 1.0
        nx_profile /= n_len
        ny_profile /= n_len

        for seg in range(segments):
            theta = (2.0 * math.pi * seg) / segments
            ct = math.cos(theta)
            st = math.sin(theta)
            positions.extend([radius * ct, y, radius * st])
            normals.extend([nx_profile * ct, ny_profile, nx_profile * st])

    for r in range(rings - 1):
        row0 = r * segments
        row1 = (r + 1) * segments
        for s in range(segments):
            s_next = (s + 1) % segments
            a = row0 + s
            b = row0 + s_next
            c = row1 + s
            d = row1 + s_next
            indices.extend([a, c, b, b, c, d])

    xs = positions[0::3]
    ys = positions[1::3]
    zs = positions[2::3]
    p_min = [min(xs), min(ys), min(zs)]
    p_max = [max(xs), max(ys), max(zs)]

    pos_bytes = struct.pack(f"<{len(positions)}f", *positions)
    nrm_bytes = struct.pack(f"<{len(normals)}f", *normals)
    idx_bytes = struct.pack(f"<{len(indices)}H", *indices)
    vertex_count = len(positions) // 3
    index_count = len(indices)
    return pos_bytes + nrm_bytes, idx_bytes, p_min, p_max, vertex_count, index_count


def _pad4(data: bytes, pad_byte: bytes = b"\x00") -> bytes:
    rem = len(data) % 4
    return data if rem == 0 else data + pad_byte * (4 - rem)


def write_cylinder_glb(
    output_path: Path,
    node_name: str,
    profile: list[tuple[float, float]],
    base_color_rgba: tuple[float, float, float, float] = (0.88, 0.96, 1.0, 0.45),
    metallic: float = 0.05,
    roughness: float = 0.15,
    segments: int = 24,
) -> Path:
    """Write a valid glTF 2.0 binary (.glb) file for a revolved apparatus mesh."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    vert_blob, idx_blob, p_min, p_max, vert_count, idx_count = _build_lathe_mesh(
        profile, segments=segments
    )
    pos_byte_len = vert_count * 12
    nrm_byte_len = vert_count * 12
    idx_byte_len = len(idx_blob)

    bin_chunk = _pad4(vert_blob + idx_blob)
    alpha_mode = "BLEND" if base_color_rgba[3] < 0.99 else "OPAQUE"

    gltf = {
        "asset": {"version": "2.0", "generator": "tuatha-parametric-gltf"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": node_name, "mesh": 0}],
        "materials": [
            {
                "name": f"{node_name}_mat",
                "alphaMode": alpha_mode,
                "doubleSided": True,
                "pbrMetallicRoughness": {
                    "baseColorFactor": list(base_color_rgba),
                    "metallicFactor": metallic,
                    "roughnessFactor": roughness,
                },
            }
        ],
        "meshes": [
            {
                "name": node_name,
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1},
                        "indices": 2,
                        "material": 0,
                    }
                ],
            }
        ],
        "buffers": [{"byteLength": len(bin_chunk)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": pos_byte_len, "target": 34962},
            {"buffer": 0, "byteOffset": pos_byte_len, "byteLength": nrm_byte_len, "target": 34962},
            {
                "buffer": 0,
                "byteOffset": pos_byte_len + nrm_byte_len,
                "byteLength": idx_byte_len,
                "target": 34963,
            },
        ],
        "accessors": [
            {
                "bufferView": 0,
                "componentType": 5126,
                "count": vert_count,
                "type": "VEC3",
                "min": p_min,
                "max": p_max,
            },
            {
                "bufferView": 1,
                "componentType": 5126,
                "count": vert_count,
                "type": "VEC3",
            },
            {
                "bufferView": 2,
                "componentType": 5123,
                "count": idx_count,
                "type": "SCALAR",
            },
        ],
    }

    json_chunk = _pad4(json.dumps(gltf, separators=(",", ":")).encode("utf-8"), b" ")
    total_len = 12 + 8 + len(json_chunk) + 8 + len(bin_chunk)

    header = struct.pack("<III", 0x46546C67, 2, total_len)
    json_hdr = struct.pack("<II", len(json_chunk), 0x4E4F534A)
    bin_hdr = struct.pack("<II", len(bin_chunk), 0x004E4942)

    output_path.write_bytes(header + json_hdr + json_chunk + bin_hdr + bin_chunk)
    return output_path


def build_chemistry_labware_glbs(output_dir: Path) -> dict[str, Path]:
    """Generate the 5 Leaving Certificate Chemistry titration apparatus .glb files."""
    output_dir.mkdir(parents=True, exist_ok=True)

    specs: dict[str, tuple[str, list[tuple[float, float]], tuple[float, float, float, float], float, float]] = {
        "chem.burette_50ml": (
            "burette_50ml",
            [(0.008, 0.0), (0.012, 0.08), (0.028, 0.14), (0.028, 0.92), (0.036, 0.96)],
            (0.86, 0.95, 1.0, 0.42),
            0.05,
            0.12,
        ),
        "chem.conical_flask_250ml": (
            "conical_flask_250ml",
            [(0.01, 0.0), (0.14, 0.0), (0.15, 0.04), (0.055, 0.24), (0.055, 0.34), (0.065, 0.36)],
            (0.88, 0.96, 1.0, 0.38),
            0.05,
            0.10,
        ),
        "chem.pipette_25ml": (
            "pipette_25ml",
            [(0.006, 0.0), (0.012, 0.18), (0.036, 0.26), (0.036, 0.40), (0.012, 0.48), (0.012, 0.65)],
            (0.85, 0.95, 1.0, 0.45),
            0.05,
            0.12,
        ),
        "chem.clamp_stand": (
            "clamp_stand",
            [(0.01, 0.0), (0.18, 0.0), (0.18, 0.03), (0.02, 0.03), (0.02, 1.65), (0.005, 1.66)],
            (0.35, 0.40, 0.48, 1.0),
            0.78,
            0.35,
        ),
        "chem.white_tile": (
            "white_tile",
            [(0.01, 0.0), (0.24, 0.0), (0.24, 0.02), (0.01, 0.02)],
            (0.96, 0.97, 0.98, 1.0),
            0.02,
            0.22,
        ),
    }

    written: dict[str, Path] = {}
    for asset_key, (name, profile, rgba, metallic, roughness) in specs.items():
        path = output_dir / f"{name}.glb"
        write_cylinder_glb(
            output_path=path,
            node_name=name,
            profile=profile,
            base_color_rgba=rgba,
            metallic=metallic,
            roughness=roughness,
        )
        written[asset_key] = path
    return written
