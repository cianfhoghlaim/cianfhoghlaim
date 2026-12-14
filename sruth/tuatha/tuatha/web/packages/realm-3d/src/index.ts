/**
 * @tuatha/realm-3d — Active Babylon.js 3D rendering surface for Tuatha (`epic-06`).
 *
 * Complements `@tuatha/realm-canvas` (PixiJS 2.5D mobile/Chromebook default) by
 * rendering full 3D Celtic formative chambers using FIBO-generated PBR texture sets,
 * 3D syllabus apparatus/infographic pedestals, and Sol-inspired `ANAM` companion
 * dust swarms bridged from `celtic-particle-system` / SpacetimeDB `tuath-game`.
 */

import {
  ArcRotateCamera,
  Color3,
  Color4,
  Engine,
  HemisphericLight,
  Mesh,
  MeshBuilder,
  type Nullable,
  type Observer,
  PBRMaterial,
  ParticleSystem,
  Scene,
  Texture,
  Vector3,
} from "@babylonjs/core";
import "@babylonjs/loaders/glTF";

export type AnamFormation =
  | "AmbientCloak"
  | "ProtectiveBarrier"
  | "KineticSwarm"
  | "OghamGlyphProjection"
  | "ScoutWisp";

export interface AnamFormationState {
  formation: AnamFormation;
  anamSpiritBalance: number;
  companionLevel: number;
  nativeVernacularStreak: number;
  celticBonusActive: boolean;
  colorHex: string;
  accentGoldHex: string;
  emitRate: number;
  orbitRadius: number;
  orbitSpeedRadPerSec: number;
}

export interface SolCompanionSwarmOptions {
  id?: string;
  origin?: [number, number, number];
  anamSpiritBalance: number;
  nativeVernacularStreak?: number;
  celticBonusActive?: boolean;
  formationOverride?: AnamFormation;
  textureUrl?: string;
}

export interface SyllabusDiagramPedestalHandle {
  pedestalId: string;
  plinthMesh: Mesh;
  panelMesh: Mesh;
  diagramUrl: string;
  caption: string;
  dispose: () => void;
}

export interface FiboPbrTextureSet {
  /** Base colour / albedo texture URL produced by the FIBO pipeline. */
  albedoUrl: string;
  /** Optional tangent-space normal map URL. */
  normalUrl?: string;
  /** Optional packed metallic-roughness texture URL. */
  metallicRoughnessUrl?: string;
  /** Optional emissive glow map URL (e.g. Ogham runes / standing stones). */
  emissiveUrl?: string;
  /** Fallback roughness when no metallic-roughness map is supplied. */
  roughness?: number;
  /** Fallback metallic scalar. */
  metallic?: number;
}

export interface AnamParticle {
  id: string;
  /** Celtic element / pedagogical theme (e.g. "anam", "ogham", "boon", "mist", "ember"). */
  archetype: "anam" | "ogham" | "boon" | "mist" | "ember";
  origin: [number, number, number];
  emitRate: number;
  minLifeTime: number;
  maxLifeTime: number;
  colorStart: [number, number, number, number];
  colorEnd: [number, number, number, number];
  textureUrl?: string;
}

export interface TuathaRealm3DOptions {
  /** Canvas element to bind the Babylon.js Engine to. */
  canvas: HTMLCanvasElement;
  /** Jurisdiction realm identifier (e.g. "conamara_realm", "gwynedd_kingdom"). */
  realmId: string;
  /** Optional clear color RGBA in [0..1]. */
  clearColor?: [number, number, number, number];
  /** Enable antialiasing on the WebGL / WebGPU engine. */
  antialias?: boolean;
}

const FORMATION_PROFILES: Record<
  AnamFormation,
  { baseEmitRate: number; orbitRadius: number; orbitSpeedRadPerSec: number }
> = {
  AmbientCloak: { baseEmitRate: 180, orbitRadius: 1.35, orbitSpeedRadPerSec: 0.75 },
  ScoutWisp: { baseEmitRate: 210, orbitRadius: 2.1, orbitSpeedRadPerSec: 1.3 },
  ProtectiveBarrier: { baseEmitRate: 260, orbitRadius: 1.85, orbitSpeedRadPerSec: 1.75 },
  KineticSwarm: { baseEmitRate: 380, orbitRadius: 2.45, orbitSpeedRadPerSec: 2.85 },
  OghamGlyphProjection: { baseEmitRate: 320, orbitRadius: 1.6, orbitSpeedRadPerSec: 1.1 },
};

export function hexToRgbaTuple(hex: string, alpha = 1.0): [number, number, number, number] {
  const cleaned = hex.trim().replace(/^#/, "");
  if (cleaned.length === 6) {
    const r = Number.parseInt(cleaned.slice(0, 2), 16);
    const g = Number.parseInt(cleaned.slice(2, 4), 16);
    const b = Number.parseInt(cleaned.slice(4, 6), 16);
    if (!Number.isNaN(r) && !Number.isNaN(g) && !Number.isNaN(b)) {
      return [r / 255, g / 255, b / 255, alpha];
    }
  }
  return [0.176, 0.831, 0.749, alpha];
}

/**
 * Pure deterministic solver matching `tuath-game/src/lib.rs` and `spacetimedb_client.py` 1-to-1.
 */
export function resolveAnamFormationState(
  anamSpiritBalance: number,
  nativeVernacularStreak = 0,
  celticBonusActive = false,
  formationOverride?: AnamFormation,
): AnamFormationState {
  let companionLevel = 1;
  let formation: AnamFormation = "AmbientCloak";
  let colorHex = "#2DD4BF";

  if (anamSpiritBalance >= 1200 || nativeVernacularStreak >= 5) {
    companionLevel = 5;
    formation = "OghamGlyphProjection";
    colorHex = "#F59E0B";
  } else if (anamSpiritBalance >= 700 || nativeVernacularStreak >= 4) {
    companionLevel = 4;
    formation = "KineticSwarm";
    colorHex = "#FBBF24";
  } else if (anamSpiritBalance >= 350 || nativeVernacularStreak >= 3) {
    companionLevel = 3;
    formation = "ProtectiveBarrier";
    colorHex = "#34D399";
  } else if (anamSpiritBalance >= 150 || nativeVernacularStreak >= 2) {
    companionLevel = 2;
    formation = "ScoutWisp";
    colorHex = "#38BDF8";
  }

  if (formationOverride) {
    formation = formationOverride;
  }

  const profile = FORMATION_PROFILES[formation];
  const bonusMultiplier = celticBonusActive ? 1.5 : 1.0;
  const streakBoost = 1 + Math.min(nativeVernacularStreak, 6) * 0.08;

  return {
    formation,
    anamSpiritBalance,
    companionLevel,
    nativeVernacularStreak,
    celticBonusActive,
    colorHex,
    accentGoldHex: "#F59E0B",
    emitRate: Math.round(profile.baseEmitRate * bonusMultiplier * streakBoost),
    orbitRadius: profile.orbitRadius,
    orbitSpeedRadPerSec: Number((profile.orbitSpeedRadPerSec * (celticBonusActive ? 1.25 : 1)).toFixed(3)),
  };
}

/**
 * Managed Babylon.js 3D scene for Tuatha chambers.
 */
export class TuathaBabylonScene {
  public readonly realmId: string;
  public readonly engine: Engine;
  public readonly scene: Scene;
  public readonly camera: ArcRotateCamera;
  private readonly particleSystems = new Map<string, ParticleSystem>();
  private readonly swarmObservers = new Map<string, Nullable<Observer<Scene>>>();
  private readonly pedestals = new Map<string, SyllabusDiagramPedestalHandle>();
  private readonly resizeHandler: () => void;

  constructor(options: TuathaRealm3DOptions) {
    this.realmId = options.realmId;
    this.engine = new Engine(options.canvas, options.antialias ?? true, {
      preserveDrawingBuffer: true,
      stencil: true,
    });
    this.scene = new Scene(this.engine);

    const [r, g, b, a] = options.clearColor ?? [0.04, 0.08, 0.12, 1.0];
    this.scene.clearColor = new Color4(r, g, b, a);

    this.camera = new ArcRotateCamera(
      `tuatha-camera-${this.realmId}`,
      Math.PI / 4,
      Math.PI / 3,
      14,
      Vector3.Zero(),
      this.scene,
    );
    this.camera.attachControl(options.canvas, true);
    this.camera.lowerRadiusLimit = 4;
    this.camera.upperRadiusLimit = 48;

    const hemi = new HemisphericLight(
      `tuatha-hemi-${this.realmId}`,
      new Vector3(0, 1, 0.25),
      this.scene,
    );
    hemi.intensity = 0.92;

    this.resizeHandler = () => this.engine.resize();
    if (typeof window !== "undefined") {
      window.addEventListener("resize", this.resizeHandler);
    }
  }

  /**
   * Create a Babylon.js `PBRMaterial` hydrated from a FIBO texture bundle.
   */
  public createFiboPbrMaterial(name: string, textures: FiboPbrTextureSet): PBRMaterial {
    const mat = new PBRMaterial(name, this.scene);
    mat.albedoTexture = new Texture(textures.albedoUrl, this.scene);
    if (textures.normalUrl) {
      mat.bumpTexture = new Texture(textures.normalUrl, this.scene);
    }
    if (textures.metallicRoughnessUrl) {
      mat.metallicTexture = new Texture(textures.metallicRoughnessUrl, this.scene);
      mat.useRoughnessFromMetallicTextureAlpha = false;
      mat.useRoughnessFromMetallicTextureGreen = true;
      mat.useMetallnessFromMetallicTextureBlue = true;
    } else {
      mat.roughness = textures.roughness ?? 0.65;
      mat.metallic = textures.metallic ?? 0.15;
    }
    if (textures.emissiveUrl) {
      mat.emissiveTexture = new Texture(textures.emissiveUrl, this.scene);
      mat.emissiveColor = new Color3(0.18, 0.83, 0.75);
    }
    return mat;
  }

  /**
   * Build the default chamber plinth / standing-stone arena with FIBO PBR material.
   */
  public mountChamberArena(textures: FiboPbrTextureSet, diameter = 12): Mesh {
    const ground = MeshBuilder.CreateDisc(
      `chamber-floor-${this.realmId}`,
      { radius: diameter / 2, tessellation: 48 },
      this.scene,
    );
    ground.rotation.x = Math.PI / 2;
    ground.material = this.createFiboPbrMaterial(`fibo-floor-${this.realmId}`, textures);
    return ground;
  }

  /**
   * Spawn or update an `AnamParticle` emitter in the 3D scene.
   */
  public spawnAnamParticle(descriptor: AnamParticle): ParticleSystem {
    const existing = this.particleSystems.get(descriptor.id);
    if (existing) {
      existing.dispose();
    }

    const ps = new ParticleSystem(descriptor.id, Math.max(descriptor.emitRate * 3, 256), this.scene);
    if (descriptor.textureUrl) {
      ps.particleTexture = new Texture(descriptor.textureUrl, this.scene);
    }
    ps.emitter = new Vector3(...descriptor.origin);
    ps.emitRate = descriptor.emitRate;
    ps.minLifeTime = descriptor.minLifeTime;
    ps.maxLifeTime = descriptor.maxLifeTime;
    ps.minSize = 0.05;
    ps.maxSize = 0.16;
    ps.color1 = new Color4(...descriptor.colorStart);
    ps.color2 = new Color4(...descriptor.colorEnd);
    ps.colorDead = new Color4(
      descriptor.colorEnd[0],
      descriptor.colorEnd[1],
      descriptor.colorEnd[2],
      0.0,
    );
    ps.start();

    this.particleSystems.set(descriptor.id, ps);
    return ps;
  }

  /**
   * Spawn or upgrade the orbiting Sol-inspired `ANAM` companion swarm.
   * Shifts formation, orbit radius, angular velocity, and 1.5x emission rate on Celtic streaks.
   */
  public spawnSolCompanionSwarm(options: SolCompanionSwarmOptions): {
    particleSystem: ParticleSystem;
    state: AnamFormationState;
  } {
    const swarmId = options.id ?? `sol-anam-companion-${this.realmId}`;
    const prevObserver = this.swarmObservers.get(swarmId);
    if (prevObserver) {
      this.scene.onBeforeRenderObservable.remove(prevObserver);
      this.swarmObservers.delete(swarmId);
    }

    const state = resolveAnamFormationState(
      options.anamSpiritBalance,
      options.nativeVernacularStreak ?? 0,
      options.celticBonusActive ?? false,
      options.formationOverride,
    );

    const center = options.origin ?? [0, 1.35, 0];
    const ps = this.spawnAnamParticle({
      id: swarmId,
      archetype: state.formation === "OghamGlyphProjection" ? "ogham" : "anam",
      origin: [center[0] + state.orbitRadius, center[1], center[2]],
      emitRate: state.emitRate,
      minLifeTime: 0.7,
      maxLifeTime: 2.1,
      colorStart: hexToRgbaTuple(state.colorHex, 0.96),
      colorEnd: hexToRgbaTuple(state.accentGoldHex, 0.12),
      textureUrl: options.textureUrl,
    });

    let angle = 0;
    const observer = this.scene.onBeforeRenderObservable.add(() => {
      const dtSec = Math.min(this.engine.getDeltaTime() / 1000, 0.1);
      angle += state.orbitSpeedRadPerSec * dtSec;
      const verticalBob =
        state.formation === "OghamGlyphProjection"
          ? Math.sin(angle * 2) * 0.45
          : Math.sin(angle * 1.5) * 0.2;
      ps.emitter = new Vector3(
        center[0] + Math.cos(angle) * state.orbitRadius,
        center[1] + verticalBob,
        center[2] + Math.sin(angle) * state.orbitRadius,
      );
    });
    this.swarmObservers.set(swarmId, observer);

    return { particleSystem: ps, state };
  }

  /**
   * Mount a 3D standing-stone inspection pedestal + emissive syllabus diagram panel
   * for interactive 3D apparatus / infographic inspection.
   */
  public mountSyllabusDiagramPedestal(
    diagramUrl: string,
    caption: string,
    pedestalId = `syllabus-pedestal-${this.realmId}`,
  ): SyllabusDiagramPedestalHandle {
    const existing = this.pedestals.get(pedestalId);
    if (existing) {
      existing.dispose();
    }

    const plinthMesh = MeshBuilder.CreateCylinder(
      `${pedestalId}-plinth`,
      { height: 1.1, diameterTop: 1.35, diameterBottom: 1.65, tessellation: 24 },
      this.scene,
    );
    plinthMesh.position = new Vector3(0, 0.55, 0);
    const plinthMat = new PBRMaterial(`${pedestalId}-plinth-mat`, this.scene);
    plinthMat.albedoColor = new Color3(0.11, 0.16, 0.22);
    plinthMat.metallic = 0.25;
    plinthMat.roughness = 0.7;
    plinthMat.emissiveColor = new Color3(0.05, 0.24, 0.22);
    plinthMesh.material = plinthMat;

    const panelMesh = MeshBuilder.CreatePlane(
      `${pedestalId}-diagram-panel`,
      { width: 2.8, height: 2.0, sideOrientation: Mesh.DOUBLESIDE },
      this.scene,
    );
    panelMesh.position = new Vector3(0, 2.25, 0);
    panelMesh.metadata = { caption, diagramUrl, kind: "syllabus_diagram_pedestal" };

    const panelMat = new PBRMaterial(`${pedestalId}-panel-mat`, this.scene);
    if (diagramUrl) {
      const tex = new Texture(diagramUrl, this.scene);
      panelMat.albedoTexture = tex;
      panelMat.emissiveTexture = tex;
    }
    panelMat.emissiveColor = new Color3(0.82, 0.96, 0.94);
    panelMat.roughness = 0.35;
    panelMat.metallic = 0.05;
    panelMesh.material = panelMat;

    const handle: SyllabusDiagramPedestalHandle = {
      pedestalId,
      plinthMesh,
      panelMesh,
      diagramUrl,
      caption,
      dispose: () => {
        panelMesh.dispose();
        plinthMesh.dispose();
        panelMat.dispose();
        plinthMat.dispose();
        this.pedestals.delete(pedestalId);
      },
    };
    this.pedestals.set(pedestalId, handle);
    return handle;
  }

  /** Start the Babylon.js render loop. */
  public start(): void {
    this.engine.runRenderLoop(() => {
      this.scene.render();
    });
  }

  /** Cleanly dispose pedestals, swarm observers, particle systems, scene, listeners, and engine. */
  public dispose(): void {
    if (typeof window !== "undefined") {
      window.removeEventListener("resize", this.resizeHandler);
    }
    for (const obs of this.swarmObservers.values()) {
      if (obs) {
        this.scene.onBeforeRenderObservable.remove(obs);
      }
    }
    this.swarmObservers.clear();
    for (const pedestal of this.pedestals.values()) {
      pedestal.dispose();
    }
    this.pedestals.clear();
    for (const ps of this.particleSystems.values()) {
      ps.dispose();
    }
    this.particleSystems.clear();
    this.scene.dispose();
    this.engine.dispose();
  }
}

/** Convenience functional wrapper around `scene.spawnSolCompanionSwarm(options)`. */
export function spawnSolCompanionSwarm(
  scene: TuathaBabylonScene,
  options: SolCompanionSwarmOptions,
): { particleSystem: ParticleSystem; state: AnamFormationState } {
  return scene.spawnSolCompanionSwarm(options);
}

/** Convenience functional wrapper around `scene.mountSyllabusDiagramPedestal(diagramUrl, caption)`. */
export function mountSyllabusDiagramPedestal(
  scene: TuathaBabylonScene,
  diagramUrl: string,
  caption: string,
): SyllabusDiagramPedestalHandle {
  return scene.mountSyllabusDiagramPedestal(diagramUrl, caption);
}

export * from "./apparatus_manager";
export default TuathaBabylonScene;
