/**
 * @tuatha/realm-3d — Active Babylon.js 3D rendering surface for Tuatha (`epic-06`).
 *
 * Complements `@tuatha/realm-canvas` (PixiJS 2.5D) by rendering full 3D Celtic
 * chambers using FIBO-generated PBR texture sets and `AnamParticle` descriptors
 * bridged from the `celtic-particle-system` / `celtic-shaders` wgpu crates.
 */

import {
  ArcRotateCamera,
  Color3,
  Color4,
  Engine,
  HemisphericLight,
  Mesh,
  MeshBuilder,
  PBRMaterial,
  ParticleSystem,
  Scene,
  Texture,
  Vector3,
} from "@babylonjs/core";
import "@babylonjs/loaders/glTF";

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
  /** Celtic element / pedagogical theme (e.g. "anam", "oisin", "ogham", "boon"). */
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

/**
 * Managed Babylon.js 3D scene for Tuatha chambers.
 *
 * Exposes helpers to mount FIBO PBR materials onto chamber geometry and spawn
 * `AnamParticle` emitters synchronized with SpacetimeDB multiplayer state.
 */
export class TuathaBabylonScene {
  public readonly realmId: string;
  public readonly engine: Engine;
  public readonly scene: Scene;
  public readonly camera: ArcRotateCamera;
  private readonly particleSystems = new Map<string, ParticleSystem>();
  private readonly resizeHandler: () => void;

  constructor(options: TuathaRealm3DOptions) {
    this.realmId = options.realmId;
    this.engine = new Engine(options.canvas, options.antialias ?? true, {
      preserveDrawingBuffer: true,
      stencil: true,
    });
    this.scene = new Scene(this.engine);

    const [r, g, b, a] = options.clearColor ?? [0.05, 0.08, 0.11, 1.0];
    this.scene.clearColor = new Color4(r, g, b, a);

    this.camera = new ArcRotateCamera(
      `tuatha-camera-${this.realmId}`,
      Math.PI / 4,
      Math.PI / 3,
      14,
      Vector3.Zero(),
      this.scene
    );
    this.camera.attachControl(options.canvas, true);
    this.camera.lowerRadiusLimit = 4;
    this.camera.upperRadiusLimit = 48;

    const hemi = new HemisphericLight(
      `tuatha-hemi-${this.realmId}`,
      new Vector3(0, 1, 0.25),
      this.scene
    );
    hemi.intensity = 0.9;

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
      mat.emissiveColor = new Color3(0.4, 0.85, 0.72);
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
      this.scene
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

    const ps = new ParticleSystem(descriptor.id, Math.max(descriptor.emitRate * 2, 100), this.scene);
    if (descriptor.textureUrl) {
      ps.particleTexture = new Texture(descriptor.textureUrl, this.scene);
    }
    ps.emitter = new Vector3(...descriptor.origin);
    ps.emitRate = descriptor.emitRate;
    ps.minLifeTime = descriptor.minLifeTime;
    ps.maxLifeTime = descriptor.maxLifeTime;
    ps.color1 = new Color4(...descriptor.colorStart);
    ps.color2 = new Color4(...descriptor.colorEnd);
    ps.colorDead = new Color4(
      descriptor.colorEnd[0],
      descriptor.colorEnd[1],
      descriptor.colorEnd[2],
      0.0
    );
    ps.start();

    this.particleSystems.set(descriptor.id, ps);
    return ps;
  }

  /** Start the Babylon.js render loop. */
  public start(): void {
    this.engine.runRenderLoop(() => {
      this.scene.render();
    });
  }

  /** Cleanly dispose particle systems, scene, listeners, and engine. */
  public dispose(): void {
    if (typeof window !== "undefined") {
      window.removeEventListener("resize", this.resizeHandler);
    }
    for (const ps of this.particleSystems.values()) {
      ps.dispose();
    }
    this.particleSystems.clear();
    this.scene.dispose();
    this.engine.dispose();
  }
}

export default TuathaBabylonScene;
