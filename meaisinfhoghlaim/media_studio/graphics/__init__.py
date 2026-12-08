"""Shared WebGPU / WGSL shader & 2.5D/3D canvas graphics contract registry."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class GraphicsCrateSpec:
    name: str
    kind: str
    relative_path: str
    description: str


REPO_ROOT = Path(__file__).resolve().parents[3]

SHARED_GRAPHICS_CATALOG: tuple[GraphicsCrateSpec, ...] = (
    GraphicsCrateSpec(
        name="celtic-shaders",
        kind="rust-wgpu-wgsl",
        relative_path="sruth/tuatha/rust_crates/wgpu/celtic-shaders",
        description="Procedural Celtic knotwork WGSL shaders (wgpu 23.0)",
    ),
    GraphicsCrateSpec(
        name="particle-system",
        kind="rust-wgpu-compute",
        relative_path="sruth/tuatha/rust_crates/wgpu/particle-system",
        description="GPU compute-shader ANAM particle physics (wgpu 23.0)",
    ),
    GraphicsCrateSpec(
        name="realm-canvas",
        kind="ts-pixijs-v8",
        relative_path="sruth/tuatha/tuatha/web/packages/realm-canvas",
        description="2.5D WebGPU/WebGL2 PixiJS v8 canvas renderer",
    ),
    GraphicsCrateSpec(
        name="realm-3d",
        kind="ts-babylonjs-v7",
        relative_path="sruth/tuatha/tuatha/web/packages/realm-3d",
        description="3D Babylon.js 7.35 PBR + FIBO texture renderer",
    ),
)

__all__ = ["GraphicsCrateSpec", "SHARED_GRAPHICS_CATALOG"]
