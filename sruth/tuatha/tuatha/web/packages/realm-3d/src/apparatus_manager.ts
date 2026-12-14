/**
 * ApparatusAssetManager & Interactive 3D Chemistry Titration Bench for `@tuatha/realm-3d`.
 *
 * Modeled on Clockwork Labs' BitCraftPublic `BuildingAssetManager` + `VisibleEntityManager`:
 * - Resolves renderer-agnostic `asset_key` strings (from `asset_manifest_desc`) to
 *   glTF 2.0 `.glb` meshes + Babylon.js PBR materials.
 * - Synchronizes burette liquid level, conical flask volume, stopcock rotation, and
 *   methyl-orange indicator colour transitions directly from SpacetimeDB
 *   `lab_bench_state` & ephemeral `titration_drop_event` callbacks.
 */

import {
  Color3,
  Mesh,
  MeshBuilder,
  PBRMaterial,
  Scene,
  SceneLoader,
  TransformNode,
  Vector3,
} from "@babylonjs/core";

export interface ApparatusManifestEntry {
  assetKey: string;
  gltfUrl: string;
  spriteUrl?: string;
}

export interface ChemistryBenchVisualState {
  buretteVolumeMl: number;
  flaskVolumeMl: number;
  indicatorHex: string;
  stopcockOpen: boolean;
}

export interface ChemistryTitrationBenchHandle {
  root: TransformNode;
  syncState: (state: ChemistryBenchVisualState) => void;
  triggerDropPulse: (indicatorHex: string) => void;
  dispose: () => void;
}

function hexToColor3(hex: string): Color3 {
  const clean = hex.replace(/^#/, "");
  if (clean.length !== 6) return new Color3(0.98, 0.8, 0.08);
  const r = parseInt(clean.slice(0, 2), 16) / 255;
  const g = parseInt(clean.slice(2, 4), 16) / 255;
  const b = parseInt(clean.slice(4, 6), 16) / 255;
  return new Color3(r, g, b);
}

/**
 * Caches renderer-agnostic `asset_key -> manifest` mappings hydrated from
 * SpacetimeDB `asset_manifest_desc` and mounts 3D apparatus onto a Babylon.js scene.
 */
export class ApparatusAssetManager {
  private readonly scene: Scene;
  private readonly manifest = new Map<string, ApparatusManifestEntry>();

  constructor(scene: Scene) {
    this.scene = scene;
  }

  public registerManifest(entries: readonly ApparatusManifestEntry[]): void {
    for (const entry of entries) {
      this.manifest.set(entry.assetKey, entry);
    }
  }

  public getManifestEntry(assetKey: string): ApparatusManifestEntry | undefined {
    return this.manifest.get(assetKey);
  }

  /**
   * Mount the Leaving Certificate Chemistry Acid-Base Titration bench
   * (burette + clamp stand + white tile + conical flask + dynamic liquid meshes).
   */
  public mountChemistryTitrationBench(
    position: Vector3 = new Vector3(2.4, 0, 0.3),
  ): ChemistryTitrationBenchHandle {
    const root = new TransformNode("chem_titration_bench_root", this.scene);
    root.position = position;

    const glassMat = new PBRMaterial("chem_glass_mat", this.scene);
    glassMat.albedoColor = new Color3(0.84, 0.95, 1.0);
    glassMat.metallic = 0.05;
    glassMat.roughness = 0.1;
    glassMat.alpha = 0.36;

    const metalMat = new PBRMaterial("chem_stand_mat", this.scene);
    metalMat.albedoColor = new Color3(0.32, 0.38, 0.46);
    metalMat.metallic = 0.8;
    metalMat.roughness = 0.35;

    const tileMat = new PBRMaterial("chem_tile_mat", this.scene);
    tileMat.albedoColor = new Color3(0.96, 0.97, 0.98);
    tileMat.metallic = 0.02;
    tileMat.roughness = 0.25;

    const buretteLiquidMat = new PBRMaterial("chem_burette_liquid_mat", this.scene);
    buretteLiquidMat.albedoColor = new Color3(0.74, 0.92, 0.99);
    buretteLiquidMat.metallic = 0.0;
    buretteLiquidMat.roughness = 0.15;
    buretteLiquidMat.alpha = 0.72;

    const flaskLiquidMat = new PBRMaterial("chem_flask_liquid_mat", this.scene);
    flaskLiquidMat.albedoColor = hexToColor3("#FACC15");
    flaskLiquidMat.emissiveColor = hexToColor3("#FACC15").scale(0.25);
    flaskLiquidMat.metallic = 0.0;
    flaskLiquidMat.roughness = 0.18;
    flaskLiquidMat.alpha = 0.85;

    // White endpoint contrast tile
    const whiteTile = MeshBuilder.CreateBox(
      "chem_white_tile",
      { width: 0.7, height: 0.04, depth: 0.7 },
      this.scene,
    );
    whiteTile.position = new Vector3(0, 0.02, 0);
    whiteTile.material = tileMat;
    whiteTile.parent = root;

    // Retort clamp stand
    const standRod = MeshBuilder.CreateCylinder(
      "chem_clamp_stand_rod",
      { height: 2.3, diameter: 0.05, tessellation: 16 },
      this.scene,
    );
    standRod.position = new Vector3(-0.36, 1.15, -0.1);
    standRod.material = metalMat;
    standRod.parent = root;

    const clampArm = MeshBuilder.CreateBox(
      "chem_clamp_arm",
      { width: 0.4, height: 0.04, depth: 0.06 },
      this.scene,
    );
    clampArm.position = new Vector3(-0.18, 1.6, -0.05);
    clampArm.material = metalMat;
    clampArm.parent = root;

    // 50 cm3 Burette glass tube + inner dynamic HCl liquid column + stopcock
    const buretteGlass = MeshBuilder.CreateCylinder(
      "chem_burette_glass",
      { height: 1.35, diameter: 0.085, tessellation: 20 },
      this.scene,
    );
    buretteGlass.position = new Vector3(0, 1.55, 0);
    buretteGlass.material = glassMat;
    buretteGlass.parent = root;

    const buretteLiquid = MeshBuilder.CreateCylinder(
      "chem_burette_liquid",
      { height: 1.15, diameter: 0.064, tessellation: 18 },
      this.scene,
    );
    buretteLiquid.position = new Vector3(0, 1.52, 0);
    buretteLiquid.material = buretteLiquidMat;
    buretteLiquid.parent = root;

    const stopcock = MeshBuilder.CreateBox(
      "chem_burette_stopcock",
      { width: 0.14, height: 0.035, depth: 0.035 },
      this.scene,
    );
    stopcock.position = new Vector3(0.06, 0.94, 0);
    stopcock.material = metalMat;
    stopcock.parent = root;

    // 250 cm3 Conical Flask + dynamic Na2CO3 + methyl-orange liquid cone
    const flaskGlass = MeshBuilder.CreateCylinder(
      "chem_conical_flask_glass",
      { height: 0.56, diameterTop: 0.14, diameterBottom: 0.42, tessellation: 24 },
      this.scene,
    );
    flaskGlass.position = new Vector3(0, 0.32, 0);
    flaskGlass.material = glassMat;
    flaskGlass.parent = root;

    const flaskLiquid = MeshBuilder.CreateCylinder(
      "chem_conical_flask_liquid",
      { height: 0.24, diameterTop: 0.28, diameterBottom: 0.39, tessellation: 24 },
      this.scene,
    );
    flaskLiquid.position = new Vector3(0, 0.17, 0);
    flaskLiquid.material = flaskLiquidMat;
    flaskLiquid.parent = root;

    // Droplet indicator mesh toggled on ephemeral titration_drop_event
    const droplet = MeshBuilder.CreateSphere(
      "chem_titration_droplet",
      { diameter: 0.045, segments: 12 },
      this.scene,
    );
    droplet.position = new Vector3(0, 0.72, 0);
    droplet.material = buretteLiquidMat;
    droplet.isVisible = false;
    droplet.parent = root;

    // Best-effort async glTF overlay load if browser serves generated .glb files
    const buretteEntry = this.manifest.get("chem.burette_50ml");
    if (buretteEntry?.gltfUrl && typeof window !== "undefined") {
      SceneLoader.ImportMeshAsync("", buretteEntry.gltfUrl, "", this.scene)
        .then((res) => {
          for (const m of res.meshes) {
            m.parent = root;
            m.position = new Vector3(0.85, 0.04, 0);
            m.isVisible = true;
          }
        })
        .catch(() => {
          // Offline / headless fallback keeps parametric meshes active
        });
    }

    const meshes: Mesh[] = [
      whiteTile,
      standRod,
      clampArm,
      buretteGlass,
      buretteLiquid,
      stopcock,
      flaskGlass,
      flaskLiquid,
      droplet,
    ];

    const syncState = (state: ChemistryBenchVisualState): void => {
      const buretteRatio = Math.min(Math.max(state.buretteVolumeMl / 50.0, 0.02), 1.0);
      buretteLiquid.scaling.y = buretteRatio;
      buretteLiquid.position.y = 0.96 + (1.15 * buretteRatio) / 2;

      const flaskRatio = Math.min(Math.max(state.flaskVolumeMl / 75.0, 0.25), 1.35);
      flaskLiquid.scaling.y = flaskRatio;
      flaskLiquid.position.y = 0.06 + (0.24 * flaskRatio) / 2;

      const c = hexToColor3(state.indicatorHex);
      flaskLiquidMat.albedoColor = c;
      flaskLiquidMat.emissiveColor = c.scale(0.28);

      stopcock.rotation.z = state.stopcockOpen ? Math.PI / 2 : 0;
    };

    const triggerDropPulse = (indicatorHex: string): void => {
      const c = hexToColor3(indicatorHex);
      flaskLiquidMat.albedoColor = c;
      flaskLiquidMat.emissiveColor = c.scale(0.35);
      droplet.isVisible = true;
      droplet.position.y = 0.82;
      if (typeof window !== "undefined") {
        window.setTimeout(() => {
          droplet.isVisible = false;
        }, 260);
      }
    };

    return {
      root,
      syncState,
      triggerDropPulse,
      dispose: () => {
        for (const m of meshes) m.dispose();
        glassMat.dispose();
        metalMat.dispose();
        tileMat.dispose();
        buretteLiquidMat.dispose();
        flaskLiquidMat.dispose();
        root.dispose();
      },
    };
  }
}
