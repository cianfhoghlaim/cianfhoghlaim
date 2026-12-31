//! Celtic Particle System
//!
//! GPU-accelerated particle effects:
//! - Fire and smoke
//! - Magic and spells
//! - Nature (leaves, fog, rain)
//! - Celebration effects
//! - Sol / Dust-of-Krypton-inspired ANAM companion swarm kinematics
//!   translated into Tuatha's turquoise & Celtic gold palette.
//!
//! Uses `celtic_shaders::PARTICLE_COMPUTE_SHADER` and `celtic_shaders::PARTICLE_SHADER`
//! for WebGPU compute physics + instanced billboard rendering, with a deterministic
//! CPU simulation fallback (`update_cpu`).

use celtic_shaders::{
    Particle, ParticleSimParams, ParticleUniforms, PARTICLE_COMPUTE_SHADER, PARTICLE_SHADER,
};
use glam::{Mat4, Vec3, Vec4};
use rand::Rng;
use serde::{Deserialize, Serialize};
use thiserror::Error;
use wgpu::util::DeviceExt;

// ============================================================================
// Errors
// ============================================================================

#[derive(Error, Debug)]
pub enum ParticleError {
    #[error("Failed to create particle system: {0}")]
    CreationFailed(String),

    #[error("GPU buffer creation failed")]
    BufferCreationFailed,

    #[error("Shader compilation failed")]
    ShaderCompilationFailed,
}

// ============================================================================
// ANAM Companion Formations & Descriptors
// ============================================================================

/// Kinematic formations for the Sol-inspired ANAM dust companion.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default, Serialize, Deserialize)]
pub enum AnamFormation {
    /// Hovering living-cloak aura around the learner avatar (Level 1 default).
    #[default]
    AmbientCloak,
    /// Defensive hexagonal/circular shield ring during high-difficulty challenges.
    ProtectiveBarrier,
    /// High-velocity orbiting turquoise-gold dust swarm on mastery streaks.
    KineticSwarm,
    /// Suspended linear Ogham glyph projection when inspecting provenance/diagrams.
    OghamGlyphProjection,
    /// Agile forward-drifting wisp guiding toward the next chamber plinth.
    ScoutWisp,
}

impl AnamFormation {
    pub fn as_str(&self) -> &'static str {
        match self {
            Self::AmbientCloak => "AmbientCloak",
            Self::ProtectiveBarrier => "ProtectiveBarrier",
            Self::KineticSwarm => "KineticSwarm",
            Self::OghamGlyphProjection => "OghamGlyphProjection",
            Self::ScoutWisp => "ScoutWisp",
        }
    }

    pub fn from_str_lossy(value: &str) -> Self {
        match value.trim() {
            "ProtectiveBarrier" | "protective_barrier" => Self::ProtectiveBarrier,
            "KineticSwarm" | "kinetic_swarm" => Self::KineticSwarm,
            "OghamGlyphProjection" | "ogham_glyph_projection" => Self::OghamGlyphProjection,
            "ScoutWisp" | "scout_wisp" => Self::ScoutWisp,
            _ => Self::AmbientCloak,
        }
    }
}

/// Serializable ANAM particle configuration bridged from CocoIndex / Pydantic v2 `AnamParticle`
/// and SpacetimeDB `anam_companion_state`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct AnamParticleConfig {
    pub anam_id: String,
    pub celtic_deity: String,
    pub anam_color_hex: String,
    pub accent_gold_hex: Option<String>,
    pub anam_motion: String,
    pub formation: AnamFormation,
    pub position: [f32; 3],
    pub emit_rate: f32,
    pub max_particles: u32,
    /// Applies the 1.5x Native Celtic Vernacular emission boost when true.
    pub celtic_bonus_active: bool,
}

impl Default for AnamParticleConfig {
    fn default() -> Self {
        Self {
            anam_id: "comic:sol_dust:lugh".to_string(),
            celtic_deity: "Lugh".to_string(),
            anam_color_hex: "#2DD4BF".to_string(),
            accent_gold_hex: Some("#F59E0B".to_string()),
            anam_motion: "ambient_cloak_drift".to_string(),
            formation: AnamFormation::AmbientCloak,
            position: [0.0, 1.2, 0.0],
            emit_rate: 160.0,
            max_particles: 4096,
            celtic_bonus_active: false,
        }
    }
}

/// Parse `#RRGGBB` or `RRGGBB` into an RGBA `Vec4` with fallback to ANAM turquoise.
pub fn parse_hex_color(hex: &str, alpha: f32) -> Vec4 {
    let cleaned = hex.trim().trim_start_matches('#');
    if cleaned.len() == 6 {
        if let (Ok(r), Ok(g), Ok(b)) = (
            u8::from_str_radix(&cleaned[0..2], 16),
            u8::from_str_radix(&cleaned[2..4], 16),
            u8::from_str_radix(&cleaned[4..6], 16),
        ) {
            return Vec4::new(
                f32::from(r) / 255.0,
                f32::from(g) / 255.0,
                f32::from(b) / 255.0,
                alpha,
            );
        }
    }
    Vec4::new(0.176, 0.831, 0.749, alpha) // #2DD4BF ANAM turquoise fallback
}

// ============================================================================
// Particle System Configuration
// ============================================================================

/// Particle effect presets
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ParticlePreset {
    /// Orange/red fire particles
    Fire,
    /// Blue/white magic sparkles
    Magic,
    /// Gray smoke particles
    Smoke,
    /// Green nature particles (leaves, pollen)
    Nature,
    /// Gold celebration particles
    Celebration,
    /// Sol / Dust-of-Krypton-inspired ANAM turquoise-gold companion swarm
    AnamCompanion,
    /// Custom configuration
    Custom,
}

/// Particle emitter configuration
#[derive(Debug, Clone)]
pub struct EmitterConfig {
    /// Emitter position in world space
    pub position: Vec3,
    /// Emission rate (particles per second)
    pub emit_rate: f32,
    /// Maximum number of particles
    pub max_particles: u32,
    /// Particle lifetime range (min, max)
    pub lifetime: (f32, f32),
    /// Initial velocity range
    pub initial_velocity: (Vec3, Vec3),
    /// Particle size range
    pub size: (f32, f32),
    /// Gravity strength
    pub gravity: f32,
    /// Air damping
    pub damping: f32,
    /// Wind vector
    pub wind: Vec3,
    /// Color gradient (start, end)
    pub color_start: Vec4,
    pub color_end: Vec4,
    /// Effect preset
    pub preset: ParticlePreset,
}

impl Default for EmitterConfig {
    fn default() -> Self {
        Self {
            position: Vec3::ZERO,
            emit_rate: 100.0,
            max_particles: 10000,
            lifetime: (1.0, 3.0),
            initial_velocity: (Vec3::new(-1.0, 1.0, -1.0), Vec3::new(1.0, 3.0, 1.0)),
            size: (0.05, 0.15),
            gravity: 9.8,
            damping: 0.1,
            wind: Vec3::ZERO,
            color_start: Vec4::new(1.0, 0.8, 0.2, 1.0),
            color_end: Vec4::new(1.0, 0.2, 0.0, 0.0),
            preset: ParticlePreset::Fire,
        }
    }
}

impl EmitterConfig {
    /// Create fire effect configuration
    pub fn fire(position: Vec3) -> Self {
        Self {
            position,
            emit_rate: 200.0,
            max_particles: 5000,
            lifetime: (0.5, 2.0),
            initial_velocity: (Vec3::new(-0.5, 2.0, -0.5), Vec3::new(0.5, 4.0, 0.5)),
            size: (0.1, 0.3),
            gravity: -1.0,
            damping: 0.2,
            wind: Vec3::ZERO,
            color_start: Vec4::new(1.0, 0.9, 0.3, 1.0),
            color_end: Vec4::new(1.0, 0.1, 0.0, 0.0),
            preset: ParticlePreset::Fire,
        }
    }

    /// Create magic effect configuration
    pub fn magic(position: Vec3) -> Self {
        Self {
            position,
            emit_rate: 50.0,
            max_particles: 2000,
            lifetime: (1.0, 3.0),
            initial_velocity: (Vec3::new(-2.0, 0.0, -2.0), Vec3::new(2.0, 2.0, 2.0)),
            size: (0.02, 0.08),
            gravity: 0.0,
            damping: 0.05,
            wind: Vec3::ZERO,
            color_start: Vec4::new(0.3, 0.5, 1.0, 1.0),
            color_end: Vec4::new(1.0, 1.0, 1.0, 0.0),
            preset: ParticlePreset::Magic,
        }
    }

    /// Create smoke effect configuration
    pub fn smoke(position: Vec3) -> Self {
        Self {
            position,
            emit_rate: 30.0,
            max_particles: 1000,
            lifetime: (3.0, 6.0),
            initial_velocity: (Vec3::new(-0.3, 0.5, -0.3), Vec3::new(0.3, 1.5, 0.3)),
            size: (0.2, 0.5),
            gravity: -0.5,
            damping: 0.3,
            wind: Vec3::new(1.0, 0.0, 0.0),
            color_start: Vec4::new(0.3, 0.3, 0.3, 0.8),
            color_end: Vec4::new(0.5, 0.5, 0.5, 0.0),
            preset: ParticlePreset::Smoke,
        }
    }

    /// Create nature effect (leaves/pollen)
    pub fn nature(position: Vec3) -> Self {
        Self {
            position,
            emit_rate: 20.0,
            max_particles: 500,
            lifetime: (4.0, 8.0),
            initial_velocity: (Vec3::new(-1.0, -0.5, -1.0), Vec3::new(1.0, 0.5, 1.0)),
            size: (0.05, 0.15),
            gravity: 2.0,
            damping: 0.5,
            wind: Vec3::new(2.0, 0.0, 0.5),
            color_start: Vec4::new(0.3, 0.7, 0.2, 1.0),
            color_end: Vec4::new(0.6, 0.5, 0.1, 0.5),
            preset: ParticlePreset::Nature,
        }
    }

    /// Create celebration effect (gold sparkles)
    pub fn celebration(position: Vec3) -> Self {
        Self {
            position,
            emit_rate: 100.0,
            max_particles: 3000,
            lifetime: (2.0, 4.0),
            initial_velocity: (Vec3::new(-3.0, 5.0, -3.0), Vec3::new(3.0, 10.0, 3.0)),
            size: (0.03, 0.1),
            gravity: 3.0,
            damping: 0.1,
            wind: Vec3::ZERO,
            color_start: Vec4::new(1.0, 0.85, 0.0, 1.0),
            color_end: Vec4::new(1.0, 0.7, 0.3, 0.0),
            preset: ParticlePreset::Celebration,
        }
    }

    /// Build an `EmitterConfig` inspired by *Absolute Superman*'s Sol / Dust of Krypton
    /// living micro-particle kinematics, re-anchored to Tuatha's turquoise & Celtic gold
    /// `ANAM` palette.
    pub fn sol_krypton_dust_companion(
        position: Vec3,
        formation: AnamFormation,
        celtic_turquoise_tint: bool,
    ) -> Self {
        let (color_start, color_end) = if celtic_turquoise_tint {
            (
                Vec4::new(0.176, 0.831, 0.749, 0.96), // #2DD4BF ANAM turquoise
                Vec4::new(0.961, 0.620, 0.043, 0.0),  // #F59E0B Celtic gold fade
            )
        } else {
            (
                Vec4::new(0.984, 0.749, 0.141, 0.98), // #FBBF24 radiant solar gold
                Vec4::new(0.133, 0.722, 0.686, 0.0),  // deep teal-turquoise trail
            )
        };

        match formation {
            AnamFormation::AmbientCloak => Self {
                position,
                emit_rate: 180.0,
                max_particles: 4096,
                lifetime: (1.8, 3.6),
                initial_velocity: (Vec3::new(-0.6, 0.15, -0.6), Vec3::new(0.6, 1.1, 0.6)),
                size: (0.025, 0.075),
                gravity: -0.25,
                damping: 0.35,
                wind: Vec3::new(0.2, 0.05, 0.0),
                color_start,
                color_end,
                preset: ParticlePreset::AnamCompanion,
            },
            AnamFormation::ProtectiveBarrier => Self {
                position,
                emit_rate: 260.0,
                max_particles: 5120,
                lifetime: (1.2, 2.4),
                initial_velocity: (Vec3::new(-1.8, -0.3, -1.8), Vec3::new(1.8, 0.9, 1.8)),
                size: (0.035, 0.09),
                gravity: 0.0,
                damping: 0.55,
                wind: Vec3::ZERO,
                color_start,
                color_end,
                preset: ParticlePreset::AnamCompanion,
            },
            AnamFormation::KineticSwarm => Self {
                position,
                emit_rate: 380.0,
                max_particles: 6144,
                lifetime: (0.8, 1.9),
                initial_velocity: (Vec3::new(-3.4, 0.8, -3.4), Vec3::new(3.4, 3.8, 3.4)),
                size: (0.02, 0.065),
                gravity: -0.6,
                damping: 0.12,
                wind: Vec3::new(0.8, 0.2, -0.4),
                color_start,
                color_end,
                preset: ParticlePreset::AnamCompanion,
            },
            AnamFormation::OghamGlyphProjection => Self {
                position,
                emit_rate: 220.0,
                max_particles: 4096,
                lifetime: (2.4, 4.5),
                initial_velocity: (Vec3::new(-0.2, 0.4, -0.2), Vec3::new(0.2, 1.6, 0.2)),
                size: (0.03, 0.08),
                gravity: 0.0,
                damping: 0.75,
                wind: Vec3::ZERO,
                color_start,
                color_end,
                preset: ParticlePreset::AnamCompanion,
            },
            AnamFormation::ScoutWisp => Self {
                position,
                emit_rate: 140.0,
                max_particles: 2048,
                lifetime: (1.0, 2.2),
                initial_velocity: (Vec3::new(-0.4, 0.3, 0.8), Vec3::new(0.4, 1.2, 2.6)),
                size: (0.02, 0.06),
                gravity: -0.15,
                damping: 0.2,
                wind: Vec3::new(0.0, 0.1, 1.2),
                color_start,
                color_end,
                preset: ParticlePreset::AnamCompanion,
            },
        }
    }

    /// Convert a serialized `AnamParticleConfig` into a live `EmitterConfig`.
    pub fn from_anam_particle(cfg: &AnamParticleConfig) -> Self {
        let pos = Vec3::from_array(cfg.position);
        let mut base = Self::sol_krypton_dust_companion(pos, cfg.formation, true);

        let bonus_multiplier = if cfg.celtic_bonus_active { 1.5 } else { 1.0 };
        base.emit_rate = cfg.emit_rate.max(1.0) * bonus_multiplier;
        base.max_particles = cfg.max_particles.max(64);
        base.color_start = parse_hex_color(&cfg.anam_color_hex, 0.96);
        base.color_end = parse_hex_color(
            cfg.accent_gold_hex.as_deref().unwrap_or("#F59E0B"),
            0.0,
        );
        base
    }
}

// ============================================================================
// Particle System
// ============================================================================

/// GPU + CPU-fallback particle system
pub struct ParticleSystem {
    config: EmitterConfig,
    particles: Vec<Particle>,
    time: f32,

    // GPU resources (populated by `init_gpu` / `init_gpu_with_format`)
    particle_buffer: Option<wgpu::Buffer>,
    uniform_buffer: Option<wgpu::Buffer>,
    sim_params_buffer: Option<wgpu::Buffer>,
    compute_bind_group_layout: Option<wgpu::BindGroupLayout>,
    render_bind_group_layout: Option<wgpu::BindGroupLayout>,
    compute_bind_group: Option<wgpu::BindGroup>,
    bind_group: Option<wgpu::BindGroup>,
    compute_pipeline: Option<wgpu::ComputePipeline>,
    render_pipeline: Option<wgpu::RenderPipeline>,
}

impl ParticleSystem {
    /// Create a new particle system
    pub fn new(config: EmitterConfig) -> Self {
        let max_particles = config.max_particles as usize;
        let mut rng = rand::thread_rng();

        let particles: Vec<Particle> = (0..max_particles)
            .map(|_| {
                let lifetime = rng.gen_range(config.lifetime.0..config.lifetime.1);
                Particle {
                    position: config.position.to_array(),
                    _pad_pos: 0.0,
                    velocity: [
                        rng.gen_range(config.initial_velocity.0.x..config.initial_velocity.1.x),
                        rng.gen_range(config.initial_velocity.0.y..config.initial_velocity.1.y),
                        rng.gen_range(config.initial_velocity.0.z..config.initial_velocity.1.z),
                    ],
                    _pad_vel: 0.0,
                    color: config.color_start.to_array(),
                    size: rng.gen_range(config.size.0..config.size.1),
                    life: rng.gen_range(0.0..lifetime),
                    max_life: lifetime,
                    _padding: 0.0,
                }
            })
            .collect();

        Self {
            config,
            particles,
            time: 0.0,
            particle_buffer: None,
            uniform_buffer: None,
            sim_params_buffer: None,
            compute_bind_group_layout: None,
            render_bind_group_layout: None,
            compute_bind_group: None,
            bind_group: None,
            compute_pipeline: None,
            render_pipeline: None,
        }
    }

    /// Create directly from an `AnamParticleConfig`
    pub fn from_anam_config(cfg: &AnamParticleConfig) -> Self {
        Self::new(EmitterConfig::from_anam_particle(cfg))
    }

    /// Create with preset
    pub fn with_preset(preset: ParticlePreset, position: Vec3) -> Self {
        let config = match preset {
            ParticlePreset::Fire => EmitterConfig::fire(position),
            ParticlePreset::Magic => EmitterConfig::magic(position),
            ParticlePreset::Smoke => EmitterConfig::smoke(position),
            ParticlePreset::Nature => EmitterConfig::nature(position),
            ParticlePreset::Celebration => EmitterConfig::celebration(position),
            ParticlePreset::AnamCompanion => {
                EmitterConfig::sol_krypton_dust_companion(position, AnamFormation::AmbientCloak, true)
            }
            ParticlePreset::Custom => EmitterConfig::default(),
        };
        Self::new(config)
    }

    /// Initialize GPU buffers, bind group layouts, bind groups, compute pipeline, and render pipeline
    /// using the default `Bgra8UnormSrgb` surface format.
    pub fn init_gpu(&mut self, device: &wgpu::Device) -> Result<(), ParticleError> {
        self.init_gpu_with_format(device, wgpu::TextureFormat::Bgra8UnormSrgb)
    }

    /// Initialize GPU pipelines targeting an explicit render `target_format`.
    pub fn init_gpu_with_format(
        &mut self,
        device: &wgpu::Device,
        target_format: wgpu::TextureFormat,
    ) -> Result<(), ParticleError> {
        let particle_buffer = device.create_buffer_init(&wgpu::util::BufferInitDescriptor {
            label: Some("Particle Storage Buffer"),
            contents: bytemuck::cast_slice(&self.particles),
            usage: wgpu::BufferUsages::STORAGE
                | wgpu::BufferUsages::VERTEX
                | wgpu::BufferUsages::COPY_DST,
        });

        let uniforms = ParticleUniforms {
            view_proj: Mat4::IDENTITY.to_cols_array_2d(),
            camera_right: [1.0, 0.0, 0.0],
            _p0: 0.0,
            camera_up: [0.0, 1.0, 0.0],
            time: self.time,
        };
        let uniform_buffer = device.create_buffer_init(&wgpu::util::BufferInitDescriptor {
            label: Some("Particle Render Uniforms"),
            contents: bytemuck::bytes_of(&uniforms),
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
        });

        let sim_params = ParticleSimParams {
            delta_time: 1.0 / 60.0,
            gravity: self.config.gravity,
            damping: self.config.damping,
            wind_strength: self.config.wind.length(),
            wind_direction: self.config.wind.normalize_or_zero().to_array(),
            time: self.time,
            emitter_position: self.config.position.to_array(),
            emit_rate: self.config.emit_rate,
        };
        let sim_params_buffer = device.create_buffer_init(&wgpu::util::BufferInitDescriptor {
            label: Some("Particle Sim Params"),
            contents: bytemuck::bytes_of(&sim_params),
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
        });

        // Compile WGSL compute & render shaders from `celtic_shaders`
        let compute_shader = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("Celtic Particle Compute Shader"),
            source: wgpu::ShaderSource::Wgsl(PARTICLE_COMPUTE_SHADER.into()),
        });
        let render_shader = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("Celtic Particle Render Shader"),
            source: wgpu::ShaderSource::Wgsl(PARTICLE_SHADER.into()),
        });

        // Compute BindGroupLayout (@group(0) @binding(0) uniform SimParams, @binding(1) storage read_write)
        let compute_bgl = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("Particle Compute BindGroupLayout"),
            entries: &[
                wgpu::BindGroupLayoutEntry {
                    binding: 0,
                    visibility: wgpu::ShaderStages::COMPUTE,
                    ty: wgpu::BindingType::Buffer {
                        ty: wgpu::BufferBindingType::Uniform,
                        has_dynamic_offset: false,
                        min_binding_size: None,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 1,
                    visibility: wgpu::ShaderStages::COMPUTE,
                    ty: wgpu::BindingType::Buffer {
                        ty: wgpu::BufferBindingType::Storage { read_only: false },
                        has_dynamic_offset: false,
                        min_binding_size: None,
                    },
                    count: None,
                },
            ],
        });

        let compute_bind_group = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("Particle Compute BindGroup"),
            layout: &compute_bgl,
            entries: &[
                wgpu::BindGroupEntry {
                    binding: 0,
                    resource: sim_params_buffer.as_entire_binding(),
                },
                wgpu::BindGroupEntry {
                    binding: 1,
                    resource: particle_buffer.as_entire_binding(),
                },
            ],
        });

        let compute_pipeline_layout =
            device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
                label: Some("Particle Compute PipelineLayout"),
                bind_group_layouts: &[&compute_bgl],
                push_constant_ranges: &[],
            });

        let compute_pipeline = device.create_compute_pipeline(&wgpu::ComputePipelineDescriptor {
            label: Some("Celtic Particle Compute Pipeline"),
            layout: Some(&compute_pipeline_layout),
            module: &compute_shader,
            entry_point: Some("cs_main"),
            compilation_options: wgpu::PipelineCompilationOptions::default(),
            cache: None,
        });

        // Render BindGroupLayout (@group(0) @binding(0) uniform Uniforms, @binding(1) storage read)
        let render_bgl = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("Particle Render BindGroupLayout"),
            entries: &[
                wgpu::BindGroupLayoutEntry {
                    binding: 0,
                    visibility: wgpu::ShaderStages::VERTEX | wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Buffer {
                        ty: wgpu::BufferBindingType::Uniform,
                        has_dynamic_offset: false,
                        min_binding_size: None,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 1,
                    visibility: wgpu::ShaderStages::VERTEX,
                    ty: wgpu::BindingType::Buffer {
                        ty: wgpu::BufferBindingType::Storage { read_only: true },
                        has_dynamic_offset: false,
                        min_binding_size: None,
                    },
                    count: None,
                },
            ],
        });

        let render_bind_group = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("Particle Render BindGroup"),
            layout: &render_bgl,
            entries: &[
                wgpu::BindGroupEntry {
                    binding: 0,
                    resource: uniform_buffer.as_entire_binding(),
                },
                wgpu::BindGroupEntry {
                    binding: 1,
                    resource: particle_buffer.as_entire_binding(),
                },
            ],
        });

        let render_pipeline_layout =
            device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
                label: Some("Particle Render PipelineLayout"),
                bind_group_layouts: &[&render_bgl],
                push_constant_ranges: &[],
            });

        let render_pipeline = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("Celtic Particle Render Pipeline"),
            layout: Some(&render_pipeline_layout),
            vertex: wgpu::VertexState {
                module: &render_shader,
                entry_point: Some("vs_main"),
                compilation_options: wgpu::PipelineCompilationOptions::default(),
                buffers: &[],
            },
            fragment: Some(wgpu::FragmentState {
                module: &render_shader,
                entry_point: Some("fs_main"),
                compilation_options: wgpu::PipelineCompilationOptions::default(),
                targets: &[Some(wgpu::ColorTargetState {
                    format: target_format,
                    blend: Some(wgpu::BlendState::ALPHA_BLENDING),
                    write_mask: wgpu::ColorWrites::ALL,
                })],
            }),
            primitive: wgpu::PrimitiveState {
                topology: wgpu::PrimitiveTopology::TriangleList,
                strip_index_format: None,
                front_face: wgpu::FrontFace::Ccw,
                cull_mode: None,
                unclipped_depth: false,
                polygon_mode: wgpu::PolygonMode::Fill,
                conservative: false,
            },
            depth_stencil: None,
            multisample: wgpu::MultisampleState::default(),
            multiview: None,
            cache: None,
        });

        self.particle_buffer = Some(particle_buffer);
        self.uniform_buffer = Some(uniform_buffer);
        self.sim_params_buffer = Some(sim_params_buffer);
        self.compute_bind_group_layout = Some(compute_bgl);
        self.render_bind_group_layout = Some(render_bgl);
        self.compute_bind_group = Some(compute_bind_group);
        self.bind_group = Some(render_bind_group);
        self.compute_pipeline = Some(compute_pipeline);
        self.render_pipeline = Some(render_pipeline);

        Ok(())
    }

    /// Return true when WebGPU compute & render pipelines have been initialized.
    pub fn is_gpu_initialized(&self) -> bool {
        self.compute_pipeline.is_some()
            && self.render_pipeline.is_some()
            && self.compute_bind_group.is_some()
            && self.bind_group.is_some()
            && self.compute_bind_group_layout.is_some()
            && self.render_bind_group_layout.is_some()
    }

    /// Dispatch a GPU compute simulation step (`@workgroup_size(256)`).
    pub fn dispatch_compute(&self, encoder: &mut wgpu::CommandEncoder) {
        if let (Some(pipeline), Some(bind_group)) =
            (&self.compute_pipeline, &self.compute_bind_group)
        {
            let mut cpass = encoder.begin_compute_pass(&wgpu::ComputePassDescriptor {
                label: Some("Celtic Particle Compute Pass"),
                timestamp_writes: None,
            });
            cpass.set_pipeline(pipeline);
            cpass.set_bind_group(0, bind_group, &[]);
            let workgroups = self.config.max_particles.div_ceil(256);
            cpass.dispatch_workgroups(workgroups, 1, 1);
        }
    }

    /// Record instanced billboard quad draw calls (6 vertices per particle instance).
    pub fn render<'a>(&'a self, pass: &mut wgpu::RenderPass<'a>) {
        if let (Some(pipeline), Some(bind_group)) = (&self.render_pipeline, &self.bind_group) {
            pass.set_pipeline(pipeline);
            pass.set_bind_group(0, bind_group, &[]);
            pass.draw(0..6, 0..self.config.max_particles);
        }
    }

    /// Update simulation (CPU fallback)
    pub fn update_cpu(&mut self, delta_time: f32) {
        self.time += delta_time;
        let mut rng = rand::thread_rng();

        for particle in &mut self.particles {
            particle.life -= delta_time;

            if particle.life <= 0.0 {
                let lifetime = rng.gen_range(self.config.lifetime.0..self.config.lifetime.1);
                particle.position = self.config.position.to_array();
                particle.velocity = [
                    rng.gen_range(self.config.initial_velocity.0.x..self.config.initial_velocity.1.x),
                    rng.gen_range(self.config.initial_velocity.0.y..self.config.initial_velocity.1.y),
                    rng.gen_range(self.config.initial_velocity.0.z..self.config.initial_velocity.1.z),
                ];
                particle.life = lifetime;
                particle.max_life = lifetime;
                particle.size = rng.gen_range(self.config.size.0..self.config.size.1);
            } else {
                particle.velocity[1] -= self.config.gravity * delta_time;

                for v in &mut particle.velocity {
                    *v *= 1.0 - self.config.damping * delta_time;
                }

                particle.velocity[0] += self.config.wind.x * delta_time;
                particle.velocity[1] += self.config.wind.y * delta_time;
                particle.velocity[2] += self.config.wind.z * delta_time;

                particle.position[0] += particle.velocity[0] * delta_time;
                particle.position[1] += particle.velocity[1] * delta_time;
                particle.position[2] += particle.velocity[2] * delta_time;

                let t = 1.0 - particle.life / particle.max_life;
                particle.color = [
                    self.config.color_start.x
                        + (self.config.color_end.x - self.config.color_start.x) * t,
                    self.config.color_start.y
                        + (self.config.color_end.y - self.config.color_start.y) * t,
                    self.config.color_start.z
                        + (self.config.color_end.z - self.config.color_start.z) * t,
                    self.config.color_start.w
                        + (self.config.color_end.w - self.config.color_start.w) * t,
                ];
            }
        }
    }

    /// Inspect emitter configuration
    pub fn config(&self) -> &EmitterConfig {
        &self.config
    }

    /// Get particle count
    pub fn particle_count(&self) -> usize {
        self.particles.len()
    }

    /// Get active particle count
    pub fn active_count(&self) -> usize {
        self.particles.iter().filter(|p| p.life > 0.0).count()
    }

    /// Get particle data for rendering
    pub fn get_particles(&self) -> &[Particle] {
        &self.particles
    }

    /// Set emitter position
    pub fn set_position(&mut self, position: Vec3) {
        self.config.position = position;
    }

    /// Set emission rate
    pub fn set_emit_rate(&mut self, rate: f32) {
        self.config.emit_rate = rate;
    }

    /// Set wind
    pub fn set_wind(&mut self, wind: Vec3) {
        self.config.wind = wind;
    }

    /// Get current time
    pub fn time(&self) -> f32 {
        self.time
    }
}

// ============================================================================
// Particle Effect Manager
// ============================================================================

/// Manages multiple particle effects
pub struct ParticleEffectManager {
    effects: Vec<ParticleSystem>,
    max_effects: usize,
}

impl ParticleEffectManager {
    /// Create a new manager
    pub fn new(max_effects: usize) -> Self {
        Self {
            effects: Vec::with_capacity(max_effects),
            max_effects,
        }
    }

    /// Add a particle effect
    pub fn add_effect(&mut self, effect: ParticleSystem) -> Option<usize> {
        if self.effects.len() >= self.max_effects {
            return None;
        }
        let idx = self.effects.len();
        self.effects.push(effect);
        Some(idx)
    }

    /// Spawn effect at position with preset
    pub fn spawn(&mut self, preset: ParticlePreset, position: Vec3) -> Option<usize> {
        self.add_effect(ParticleSystem::with_preset(preset, position))
    }

    /// Update all effects
    pub fn update(&mut self, delta_time: f32) {
        for effect in &mut self.effects {
            effect.update_cpu(delta_time);
        }
    }

    /// Remove effect by index
    pub fn remove(&mut self, index: usize) {
        if index < self.effects.len() {
            self.effects.swap_remove(index);
        }
    }

    /// Get effect count
    pub fn count(&self) -> usize {
        self.effects.len()
    }

    /// Get total particle count
    pub fn total_particles(&self) -> usize {
        self.effects.iter().map(|e| e.particle_count()).sum()
    }

    /// Get all effects
    pub fn effects(&self) -> &[ParticleSystem] {
        &self.effects
    }

    /// Get mutable effects
    pub fn effects_mut(&mut self) -> &mut [ParticleSystem] {
        &mut self.effects
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_particle_system_creation() {
        let system = ParticleSystem::with_preset(ParticlePreset::Fire, Vec3::ZERO);
        assert!(system.particle_count() > 0);
    }

    #[test]
    fn test_particle_update() {
        let mut system = ParticleSystem::new(EmitterConfig {
            max_particles: 100,
            ..Default::default()
        });

        system.update_cpu(1.0 / 60.0);
        assert!(system.time() > 0.0);
    }

    #[test]
    fn test_effect_manager() {
        let mut manager = ParticleEffectManager::new(10);

        manager.spawn(ParticlePreset::Fire, Vec3::ZERO);
        manager.spawn(ParticlePreset::Magic, Vec3::new(10.0, 0.0, 0.0));

        assert_eq!(manager.count(), 2);

        manager.update(1.0 / 60.0);
        assert!(manager.total_particles() > 0);
    }

    #[test]
    fn test_presets() {
        let presets = [
            ParticlePreset::Fire,
            ParticlePreset::Magic,
            ParticlePreset::Smoke,
            ParticlePreset::Nature,
            ParticlePreset::Celebration,
            ParticlePreset::AnamCompanion,
        ];

        for preset in presets {
            let system = ParticleSystem::with_preset(preset, Vec3::ZERO);
            assert!(system.particle_count() > 0);
        }
    }

    #[test]
    fn test_anam_particle_config_serde_and_conversion() {
        let cfg = AnamParticleConfig {
            anam_id: "comic:absolute-superman-001:lugh".to_string(),
            celtic_deity: "Lugh".to_string(),
            anam_color_hex: "#00CED1".to_string(),
            accent_gold_hex: Some("#FBBF24".to_string()),
            anam_motion: "sol_swarm_orbit".to_string(),
            formation: AnamFormation::KineticSwarm,
            position: [1.5, 2.0, -0.5],
            emit_rate: 200.0,
            max_particles: 512,
            celtic_bonus_active: true,
        };

        let json = serde_json::to_string(&cfg).expect("serialize AnamParticleConfig");
        let decoded: AnamParticleConfig =
            serde_json::from_str(&json).expect("deserialize AnamParticleConfig");
        assert_eq!(decoded, cfg);

        let emitter = EmitterConfig::from_anam_particle(&decoded);
        assert_eq!(emitter.preset, ParticlePreset::AnamCompanion);
        // 200.0 * 1.5x Celtic vernacular bonus = 300.0
        assert!((emitter.emit_rate - 300.0).abs() < 1e-4);
        assert_eq!(emitter.max_particles, 512);
        assert!((emitter.position - Vec3::new(1.5, 2.0, -0.5)).length() < 1e-4);
        // #00CED1 has R=0, G=206/255 (~0.8078), B=209/255 (~0.8196)
        assert!(emitter.color_start.x < 0.01);
        assert!(emitter.color_start.y > 0.80);
        assert!(emitter.color_start.z > 0.81);
    }

    #[test]
    fn test_sol_krypton_dust_companion_formations_and_cpu_steps() {
        let formations = [
            AnamFormation::AmbientCloak,
            AnamFormation::ProtectiveBarrier,
            AnamFormation::KineticSwarm,
            AnamFormation::OghamGlyphProjection,
            AnamFormation::ScoutWisp,
        ];

        for formation in formations {
            assert_eq!(AnamFormation::from_str_lossy(formation.as_str()), formation);
            let mut cfg =
                EmitterConfig::sol_krypton_dust_companion(Vec3::new(0.0, 1.5, 0.0), formation, true);
            cfg.max_particles = 128;

            let mut sys = ParticleSystem::new(cfg);
            assert_eq!(sys.particle_count(), 128);
            for _ in 0..10 {
                sys.update_cpu(1.0 / 60.0);
            }
            assert!(sys.time() > 0.15);
            assert!(sys.active_count() > 0);
        }
    }

    #[test]
    fn test_gpu_pipeline_initialization_when_adapter_present() {
        let instance = wgpu::Instance::default();
        let adapter_opt = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions {
            power_preference: wgpu::PowerPreference::LowPower,
            compatible_surface: None,
            force_fallback_adapter: false,
        }));
        let Some(adapter) = adapter_opt else {
            return;
        };
        let Ok((device, queue)) = pollster::block_on(adapter.request_device(
            &wgpu::DeviceDescriptor {
                label: Some("ParticleSystem Test Device"),
                required_features: wgpu::Features::empty(),
                required_limits: wgpu::Limits::downlevel_defaults(),
                memory_hints: wgpu::MemoryHints::Performance,
            },
            None,
        )) else {
            return;
        };

        let mut cfg = EmitterConfig::sol_krypton_dust_companion(
            Vec3::ZERO,
            AnamFormation::KineticSwarm,
            true,
        );
        cfg.max_particles = 256;
        let mut system = ParticleSystem::new(cfg);
        system.init_gpu(&device).expect("init_gpu succeeds");
        assert!(system.is_gpu_initialized());

        let mut encoder = device.create_command_encoder(&wgpu::CommandEncoderDescriptor {
            label: Some("Test Compute Encoder"),
        });
        system.dispatch_compute(&mut encoder);
        queue.submit(Some(encoder.finish()));
    }
}
