//! `tuath-realm` — Per-Subject / Per-School Realm SpacetimeDB 2.10+ Module.
//!
//! Directly adopts Clockwork Labs' BitCraftPublic patterns:
//! 1. Single WASM binary published per subject realm or school cohort shard
//!    (e.g. `tuath-realm-chemistry`, `tuath-realm-mathematics`).
//! 2. `CaseConversionPolicy::None` for predictable Rust/TS/SQL identifiers.
//! 3. `#[static_data_staging_table(...)]` pairing every syllabus `*_desc` table
//!    with a `staged_*_desc` shadow table + atomic `commit_staged_static_data`
//!    enforcing Evidence Ladder Gate G7 (`provenance_sha256`) and referential
//!    integrity.
//! 4. Renderer-agnostic string asset keys (`model_asset_key`, `pbr_material_key`,
//!    `icon_asset_key`) decoupled from Babylon.js / PixiJS clients.
//! 5. ECS spatial tables indexed by high-cardinality `chunk_index` (no
//!    low-cardinality dimension B-tree indexes) + `#[repr(C)]` alignment.
//! 6. SpacetimeDB 2.x ephemeral `event` tables (`public, event`) for live
//!    multiplayer 3D Chemistry titration droplets & ANAM companion pulses.
//! 7. Guarded scheduled cleanup agent behind `realm_config.agents_enabled`.

use spacetimedb::{
    log, CaseConversionPolicy, ReducerContext, ScheduleAt, Table, Timestamp,
};
use std::collections::HashSet;
use std::time::Duration;
use tuath_macro::static_data_staging_table;

#[spacetimedb::settings]
const CASE_CONVERSION_POLICY: CaseConversionPolicy = CaseConversionPolicy::None;

/// Native Celtic vernacular language codes earning the 1.5x ANAM Spirit bonus.
pub const NATIVE_CELTIC_CODES: &[&str] = &["ga", "gd", "cy", "gv", "kw", "br", "sco", "nrf"];

pub fn is_valid_provenance_sha256(hash: &str) -> bool {
    let trimmed = hash.trim();
    trimmed.len() == 64 && trimmed.bytes().all(|b| b.is_ascii_hexdigit())
}

/// Compute server-authoritative titration pH and methyl-orange indicator state
/// for strong acid (HCl) titrated into weak base (Na2CO3, 25.0 cm3).
///
/// Methyl orange transition range: pH 3.1 (red) – 4.4 (yellow), peach/orange
/// endpoint centred near equivalence volume (`equivalence_ml`).
pub fn compute_titration_chemistry(
    dispensed_ml: f32,
    equivalence_ml: f32,
    tolerance_ml: f32,
) -> (f32, &'static str, &'static str) {
    let eq = equivalence_ml.max(0.1);
    let diff = dispensed_ml - eq;

    // Smooth pedagogical titration curve for Na2CO3 (pH ~11.2) + HCl -> pH ~1.8
    let ph = if diff < -tolerance_ml {
        let ratio = (dispensed_ml / eq).clamp(0.0, 0.99);
        11.2 - (ratio * 5.2)
    } else if diff.abs() <= tolerance_ml {
        // Sharp inflection through methyl orange endpoint (pH 3.8)
        3.8 - (diff / tolerance_ml.max(0.05)) * 0.6
    } else {
        let excess = (diff - tolerance_ml).clamp(0.0, 25.0);
        (2.8 - (excess * 0.06)).clamp(1.2, 2.8)
    };

    let (indicator_state, indicator_hex) = if ph >= 4.4 {
        ("alkaline_yellow", "#FACC15")
    } else if ph >= 3.1 {
        ("endpoint_peach", "#FDBA74")
    } else {
        ("overshoot_red", "#EF4444")
    };

    ((ph * 100.0).round() / 100.0, indicator_state, indicator_hex)
}

// =============================================================================
// Realm Config & Scheduled Agent Guard
// =============================================================================

#[spacetimedb::table(accessor = realm_config, public)]
#[derive(Clone, Debug)]
pub struct RealmConfig {
    #[primary_key]
    pub version: u32,
    pub realm_id: String,
    pub subject_slug: String,
    pub agents_enabled: bool,
}

#[spacetimedb::table(
    accessor = lab_session_cleanup_timer,
    scheduled(lab_session_cleanup_loop, at = scheduled_at)
)]
#[derive(Clone, Debug)]
pub struct LabSessionCleanupTimer {
    #[primary_key]
    #[auto_inc]
    pub scheduled_id: u64,
    pub scheduled_at: ScheduleAt,
}

// =============================================================================
// Staged Static Syllabus Tables (*_desc + staged_*_desc via tuath-macro)
// =============================================================================

#[static_data_staging_table(syllabus_unit_desc)]
#[spacetimedb::table(accessor = syllabus_unit_desc, public)]
#[derive(Clone, Debug)]
pub struct SyllabusUnitDesc {
    #[primary_key]
    pub id: u32,
    pub unit_code: String,
    pub subject_slug: String,
    pub jurisdiction: String,
    pub level: String,
    pub title_en: String,
    pub title_celtic: String,
    pub source_pdf: String,
    pub page_number: u32,
    pub provenance_sha256: String,
}

#[static_data_staging_table(formative_chamber_desc)]
#[spacetimedb::table(accessor = formative_chamber_desc, public)]
#[derive(Clone, Debug)]
pub struct FormativeChamberDesc {
    #[primary_key]
    pub id: u32,
    pub chamber_slug: String,
    pub syllabus_unit_id: u32,
    pub subject_slug: String,
    pub title_en: String,
    pub title_celtic: String,
    pub prompt_en: String,
    pub prompt_celtic: String,
    pub arena_asset_key: String,
    pub provenance_sha256: String,
}

#[static_data_staging_table(apparatus_desc)]
#[spacetimedb::table(accessor = apparatus_desc, public)]
#[derive(Clone, Debug)]
pub struct ApparatusDesc {
    #[primary_key]
    pub id: u32,
    pub apparatus_slug: String,
    pub subject_slug: String,
    pub name_en: String,
    pub name_celtic: String,
    /// Renderer-agnostic string keys resolved by Babylon.js / PixiJS Asset Managers
    pub model_asset_key: String,
    pub pbr_material_key: String,
    pub icon_asset_key: String,
    pub capacity_ml: f32,
    /// "burette" | "conical_flask" | "pipette" | "clamp_stand" | "white_tile"
    pub interactive_role: String,
    pub provenance_sha256: String,
}

#[static_data_staging_table(experiment_recipe_desc)]
#[spacetimedb::table(accessor = experiment_recipe_desc, public)]
#[derive(Clone, Debug)]
pub struct ExperimentRecipeDesc {
    #[primary_key]
    pub id: u32,
    pub recipe_slug: String,
    pub chamber_id: u32,
    pub syllabus_unit_id: u32,
    pub title_en: String,
    pub title_celtic: String,
    pub analyte_formula: String,
    pub analyte_volume_ml: f32,
    pub analyte_molarity: f32,
    pub titrant_formula: String,
    pub titrant_molarity: f32,
    pub indicator_name: String,
    pub equivalence_ml: f32,
    pub tolerance_ml: f32,
    pub provenance_sha256: String,
}

#[static_data_staging_table(experiment_step_desc)]
#[spacetimedb::table(accessor = experiment_step_desc, public)]
#[derive(Clone, Debug)]
pub struct ExperimentStepDesc {
    #[primary_key]
    pub id: u32,
    #[index(btree)]
    pub recipe_id: u32,
    pub step_order: u8,
    pub instruction_en: String,
    pub instruction_celtic: String,
    pub required_action: String,
    pub target_apparatus_slug: String,
}

#[static_data_staging_table(asset_manifest_desc)]
#[spacetimedb::table(accessor = asset_manifest_desc, public)]
#[derive(Clone, Debug)]
pub struct AssetManifestDesc {
    #[primary_key]
    pub asset_key: String,
    /// "gltf_apparatus" | "fibo_pbr" | "pixi_sprite" | "diagram_svg"
    pub asset_kind: String,
    pub gltf_url: String,
    pub pbr_albedo_url: String,
    pub pbr_normal_url: String,
    pub pbr_roughness_url: String,
    pub sprite_url: String,
    pub vlm_score: f32,
    pub provenance_sha256: String,
}

// =============================================================================
// Spatial ECS & Interactive 3D Lab State Tables
// =============================================================================

/// Hot spatial table following BitCraftPublic's #[repr(C)] alignment + size assert
/// and high-cardinality `chunk_index` B-tree index.
#[repr(C)]
#[spacetimedb::table(accessor = location_state, public)]
#[derive(Clone, Copy, Debug)]
pub struct LocationState {
    #[primary_key]
    pub entity_id: u64,
    #[index(btree)]
    pub chunk_index: u64,
    pub x: f32,
    pub y: f32,
    pub z: f32,
    pub rotation_y: f32,
}
const _: () = assert!(std::mem::size_of::<LocationState>() == 32);

#[spacetimedb::table(accessor = mobile_entity_state, public)]
#[derive(Clone, Debug)]
pub struct MobileEntityState {
    #[primary_key]
    pub entity_id: u64,
    pub student_id: String,
    #[index(btree)]
    pub chunk_index: u64,
    pub x: f32,
    pub y: f32,
    pub z: f32,
    pub renderer_mode: String,
}

#[spacetimedb::table(accessor = lab_bench_state, public)]
#[derive(Clone, Debug)]
pub struct LabBenchState {
    #[primary_key]
    pub bench_id: u64,
    #[index(btree)]
    pub chunk_index: u64,
    pub chamber_id: u32,
    pub recipe_id: u32,
    pub recipe_slug: String,
    pub step_index: u8,
    pub burette_volume_ml: f32,
    pub dispensed_ml: f32,
    pub flask_volume_ml: f32,
    pub stopcock_open: bool,
    pub current_ph: f32,
    pub indicator_state: String,
    pub indicator_hex: String,
    pub concordant_titres: u8,
    pub completed: bool,
    pub provenance_sha256: String,
    pub updated_at: Timestamp,
}

#[spacetimedb::table(accessor = lab_apparatus_state, public)]
#[derive(Clone, Debug)]
pub struct LabApparatusState {
    #[primary_key]
    #[auto_inc]
    pub entity_id: u64,
    #[index(btree)]
    pub bench_id: u64,
    pub apparatus_desc_id: u32,
    #[index(btree)]
    pub chunk_index: u64,
    pub slot_name: String,
    pub fill_level_ml: f32,
    pub valve_open: bool,
    pub color_hex: String,
    pub local_x: f32,
    pub local_y: f32,
    pub local_z: f32,
}

/// Outbox table relayed to `tuath-global` by `tuath-relay` (BitCraftPublic pattern).
#[spacetimedb::table(accessor = inter_module_message, public)]
#[derive(Clone, Debug)]
pub struct InterModuleMessage {
    #[primary_key]
    #[auto_inc]
    pub id: u64,
    pub destination: String,
    pub student_id: String,
    pub base_amount: u64,
    pub language_code: String,
    pub provenance_sha256: String,
    pub subject_slug: String,
    pub chamber_id: String,
    pub created_at: Timestamp,
}

// =============================================================================
// Ephemeral Event Tables (SpacetimeDB 2.x `public, event`)
// =============================================================================

#[spacetimedb::table(accessor = titration_drop_event, public, event)]
#[derive(Clone, Debug)]
pub struct TitrationDropEvent {
    pub bench_id: u64,
    pub student_id: String,
    pub ml_dispensed: f32,
    pub new_burette_ml: f32,
    pub new_ph: f32,
    pub indicator_state: String,
    pub indicator_hex: String,
}

#[spacetimedb::table(accessor = anam_pulse_event, public, event)]
#[derive(Clone, Debug)]
pub struct AnamPulseEvent {
    pub student_id: String,
    pub bench_id: u64,
    pub formation: String,
    pub color_hex: String,
    pub spirit_delta: u64,
    pub language_code: String,
}

#[spacetimedb::table(accessor = chamber_step_feedback_event, public, event)]
#[derive(Clone, Debug)]
pub struct ChamberStepFeedbackEvent {
    pub bench_id: u64,
    pub student_id: String,
    pub step_order: u8,
    pub passed: bool,
    pub feedback_en: String,
    pub feedback_celtic: String,
}

// =============================================================================
// Lifecycle & Guarded Scheduled Agent
// =============================================================================

#[spacetimedb::reducer(init)]
pub fn initialize(ctx: &ReducerContext) {
    if ctx.db.realm_config().version().find(0).is_none() {
        ctx.db.realm_config().insert(RealmConfig {
            version: 0,
            realm_id: "tuath-realm-chemistry".to_string(),
            subject_slug: "chemistry".to_string(),
            agents_enabled: true,
        });
    }
    if ctx.db.lab_session_cleanup_timer().iter().next().is_none() {
        ctx.db.lab_session_cleanup_timer().insert(LabSessionCleanupTimer {
            scheduled_id: 0,
            scheduled_at: ScheduleAt::Interval(Duration::from_secs(300).into()),
        });
    }
    log::info!("tuath-realm initialized (SpacetimeDB 2.x)");
}

#[spacetimedb::reducer]
pub fn lab_session_cleanup_loop(ctx: &ReducerContext, _arg: LabSessionCleanupTimer) {
    let enabled = ctx
        .db
        .realm_config()
        .version()
        .find(0)
        .map(|c| c.agents_enabled)
        .unwrap_or(false);
    if !enabled {
        return;
    }
    log::debug!("lab_session_cleanup_loop tick");
}

// =============================================================================
// Two-Phase Atomic Static Syllabus Staging & Commit (BitCraftPublic pattern)
// =============================================================================

#[spacetimedb::reducer]
pub fn stage_syllabus_unit(ctx: &ReducerContext, row: SyllabusUnitDesc) {
    if ctx.db.staged_syllabus_unit_desc().id().find(row.id).is_some() {
        ctx.db.staged_syllabus_unit_desc().id().update(row);
    } else {
        ctx.db.staged_syllabus_unit_desc().insert(row);
    }
}

#[spacetimedb::reducer]
pub fn stage_formative_chamber(ctx: &ReducerContext, row: FormativeChamberDesc) {
    if ctx.db.staged_formative_chamber_desc().id().find(row.id).is_some() {
        ctx.db.staged_formative_chamber_desc().id().update(row);
    } else {
        ctx.db.staged_formative_chamber_desc().insert(row);
    }
}

#[spacetimedb::reducer]
pub fn stage_apparatus(ctx: &ReducerContext, row: ApparatusDesc) {
    if ctx.db.staged_apparatus_desc().id().find(row.id).is_some() {
        ctx.db.staged_apparatus_desc().id().update(row);
    } else {
        ctx.db.staged_apparatus_desc().insert(row);
    }
}

#[spacetimedb::reducer]
pub fn stage_experiment_recipe(ctx: &ReducerContext, row: ExperimentRecipeDesc) {
    if ctx.db.staged_experiment_recipe_desc().id().find(row.id).is_some() {
        ctx.db.staged_experiment_recipe_desc().id().update(row);
    } else {
        ctx.db.staged_experiment_recipe_desc().insert(row);
    }
}

#[spacetimedb::reducer]
pub fn stage_experiment_step(ctx: &ReducerContext, row: ExperimentStepDesc) {
    if ctx.db.staged_experiment_step_desc().id().find(row.id).is_some() {
        ctx.db.staged_experiment_step_desc().id().update(row);
    } else {
        ctx.db.staged_experiment_step_desc().insert(row);
    }
}

#[spacetimedb::reducer]
pub fn stage_asset_manifest(ctx: &ReducerContext, row: AssetManifestDesc) {
    if ctx
        .db
        .staged_asset_manifest_desc()
        .asset_key()
        .find(&row.asset_key)
        .is_some()
    {
        ctx.db.staged_asset_manifest_desc().asset_key().update(row);
    } else {
        ctx.db.staged_asset_manifest_desc().insert(row);
    }
}

#[spacetimedb::reducer]
pub fn clear_staged_static_data(ctx: &ReducerContext) {
    let ids: Vec<u32> = ctx.db.staged_syllabus_unit_desc().iter().map(|r| r.id).collect();
    for id in ids {
        ctx.db.staged_syllabus_unit_desc().id().delete(id);
    }
    let ids: Vec<u32> = ctx.db.staged_formative_chamber_desc().iter().map(|r| r.id).collect();
    for id in ids {
        ctx.db.staged_formative_chamber_desc().id().delete(id);
    }
    let ids: Vec<u32> = ctx.db.staged_apparatus_desc().iter().map(|r| r.id).collect();
    for id in ids {
        ctx.db.staged_apparatus_desc().id().delete(id);
    }
    let ids: Vec<u32> = ctx.db.staged_experiment_recipe_desc().iter().map(|r| r.id).collect();
    for id in ids {
        ctx.db.staged_experiment_recipe_desc().id().delete(id);
    }
    let ids: Vec<u32> = ctx.db.staged_experiment_step_desc().iter().map(|r| r.id).collect();
    for id in ids {
        ctx.db.staged_experiment_step_desc().id().delete(id);
    }
    let keys: Vec<String> = ctx
        .db
        .staged_asset_manifest_desc()
        .iter()
        .map(|r| r.asset_key)
        .collect();
    for k in keys {
        ctx.db.staged_asset_manifest_desc().asset_key().delete(&k);
    }
}

/// Atomically validate Gate G7 provenance + cross-table foreign keys across all
/// staged syllabus tables, then swap them into the live `*_desc` tables.
#[spacetimedb::reducer]
pub fn commit_staged_static_data(ctx: &ReducerContext) -> Result<(), String> {
    let units: Vec<SyllabusUnitDesc> = ctx.db.staged_syllabus_unit_desc().iter().collect();
    let chambers: Vec<FormativeChamberDesc> = ctx.db.staged_formative_chamber_desc().iter().collect();
    let apparatus: Vec<ApparatusDesc> = ctx.db.staged_apparatus_desc().iter().collect();
    let recipes: Vec<ExperimentRecipeDesc> = ctx.db.staged_experiment_recipe_desc().iter().collect();
    let steps: Vec<ExperimentStepDesc> = ctx.db.staged_experiment_step_desc().iter().collect();
    let assets: Vec<AssetManifestDesc> = ctx.db.staged_asset_manifest_desc().iter().collect();

    // 1. Validate Evidence Ladder Gate G7 on every syllabus-anchored row
    let mut unit_ids = HashSet::new();
    for u in &units {
        if !is_valid_provenance_sha256(&u.provenance_sha256) {
            return Err(format!("Gate G7 failure on syllabus_unit_desc id={}", u.id));
        }
        unit_ids.insert(u.id);
    }

    let mut asset_keys = HashSet::new();
    for a in &assets {
        if !is_valid_provenance_sha256(&a.provenance_sha256) {
            return Err(format!("Gate G7 failure on asset_manifest_desc key={}", a.asset_key));
        }
        asset_keys.insert(a.asset_key.clone());
    }

    let mut chamber_ids = HashSet::new();
    for c in &chambers {
        if !is_valid_provenance_sha256(&c.provenance_sha256) {
            return Err(format!("Gate G7 failure on formative_chamber_desc id={}", c.id));
        }
        if !unit_ids.is_empty() && !unit_ids.contains(&c.syllabus_unit_id) {
            return Err(format!(
                "Referential integrity error: chamber {} references missing syllabus_unit_id {}",
                c.id, c.syllabus_unit_id
            ));
        }
        chamber_ids.insert(c.id);
    }

    for ap in &apparatus {
        if !is_valid_provenance_sha256(&ap.provenance_sha256) {
            return Err(format!("Gate G7 failure on apparatus_desc id={}", ap.id));
        }
        if !asset_keys.is_empty() && !asset_keys.contains(&ap.model_asset_key) {
            return Err(format!(
                "Referential integrity error: apparatus {} references missing model_asset_key {}",
                ap.apparatus_slug, ap.model_asset_key
            ));
        }
    }

    let mut recipe_ids = HashSet::new();
    for r in &recipes {
        if !is_valid_provenance_sha256(&r.provenance_sha256) {
            return Err(format!("Gate G7 failure on experiment_recipe_desc id={}", r.id));
        }
        if !chamber_ids.is_empty() && !chamber_ids.contains(&r.chamber_id) {
            return Err(format!(
                "Referential integrity error: recipe {} references missing chamber_id {}",
                r.recipe_slug, r.chamber_id
            ));
        }
        recipe_ids.insert(r.id);
    }

    for s in &steps {
        if !recipe_ids.is_empty() && !recipe_ids.contains(&s.recipe_id) {
            return Err(format!(
                "Referential integrity error: step {} references missing recipe_id {}",
                s.id, s.recipe_id
            ));
        }
    }

    // 2. Atomic swap into live *_desc tables
    if !units.is_empty() {
        let old: Vec<u32> = ctx.db.syllabus_unit_desc().iter().map(|r| r.id).collect();
        for id in old {
            ctx.db.syllabus_unit_desc().id().delete(id);
        }
        for row in units {
            ctx.db.syllabus_unit_desc().insert(row);
        }
    }
    if !assets.is_empty() {
        let old: Vec<String> = ctx.db.asset_manifest_desc().iter().map(|r| r.asset_key).collect();
        for k in old {
            ctx.db.asset_manifest_desc().asset_key().delete(&k);
        }
        for row in assets {
            ctx.db.asset_manifest_desc().insert(row);
        }
    }
    if !chambers.is_empty() {
        let old: Vec<u32> = ctx.db.formative_chamber_desc().iter().map(|r| r.id).collect();
        for id in old {
            ctx.db.formative_chamber_desc().id().delete(id);
        }
        for row in chambers {
            ctx.db.formative_chamber_desc().insert(row);
        }
    }
    if !apparatus.is_empty() {
        let old: Vec<u32> = ctx.db.apparatus_desc().iter().map(|r| r.id).collect();
        for id in old {
            ctx.db.apparatus_desc().id().delete(id);
        }
        for row in apparatus {
            ctx.db.apparatus_desc().insert(row);
        }
    }
    if !recipes.is_empty() {
        let old: Vec<u32> = ctx.db.experiment_recipe_desc().iter().map(|r| r.id).collect();
        for id in old {
            ctx.db.experiment_recipe_desc().id().delete(id);
        }
        for row in recipes {
            ctx.db.experiment_recipe_desc().insert(row);
        }
    }
    if !steps.is_empty() {
        let old: Vec<u32> = ctx.db.experiment_step_desc().iter().map(|r| r.id).collect();
        for id in old {
            ctx.db.experiment_step_desc().id().delete(id);
        }
        for row in steps {
            ctx.db.experiment_step_desc().insert(row);
        }
    }

    // 3. Clear staging tables
    clear_staged_static_data(ctx);
    log::info!("commit_staged_static_data succeeded (Gate G7 + FK checks passed)");
    Ok(())
}

// =============================================================================
// Interactive Multiplayer 3D Chemistry Lab Reducers (Vertical Slice)
// =============================================================================

#[spacetimedb::reducer]
pub fn create_or_join_lab_bench(
    ctx: &ReducerContext,
    bench_id: u64,
    recipe_slug: String,
    chunk_index: u64,
) -> Result<(), String> {
    if ctx.db.lab_bench_state().bench_id().find(bench_id).is_some() {
        return Ok(());
    }

    let recipe = ctx
        .db
        .experiment_recipe_desc()
        .iter()
        .find(|r| r.recipe_slug == recipe_slug)
        .ok_or_else(|| format!("Unknown experiment recipe: {recipe_slug}"))?;

    let (init_ph, init_state, init_hex) =
        compute_titration_chemistry(0.0, recipe.equivalence_ml, recipe.tolerance_ml);

    ctx.db.lab_bench_state().insert(LabBenchState {
        bench_id,
        chunk_index,
        chamber_id: recipe.chamber_id,
        recipe_id: recipe.id,
        recipe_slug: recipe.recipe_slug.clone(),
        step_index: 1,
        burette_volume_ml: 50.0,
        dispensed_ml: 0.0,
        flask_volume_ml: recipe.analyte_volume_ml,
        stopcock_open: false,
        current_ph: init_ph,
        indicator_state: init_state.to_string(),
        indicator_hex: init_hex.to_string(),
        concordant_titres: 0,
        completed: false,
        provenance_sha256: recipe.provenance_sha256.clone(),
        updated_at: ctx.timestamp,
    });

    // Spawn 3D apparatus entities from apparatus_desc onto the lab bench
    let slots: &[(&str, f32, f32, f32, f32, &str)] = &[
        ("burette", 0.0, 1.55, 0.0, 50.0, "#E0F2FE"),
        ("conical_flask", 0.0, 0.25, 0.0, recipe.analyte_volume_ml, init_hex),
        ("clamp_stand", -0.35, 0.0, -0.1, 0.0, "#64748B"),
        ("white_tile", 0.0, 0.02, 0.0, 0.0, "#F8FAFC"),
        ("pipette", 0.65, 0.12, 0.2, 25.0, "#BAE6FD"),
    ];

    for (role, lx, ly, lz, fill, color) in slots {
        if let Some(desc) = ctx
            .db
            .apparatus_desc()
            .iter()
            .find(|a| a.interactive_role == *role)
        {
            ctx.db.lab_apparatus_state().insert(LabApparatusState {
                entity_id: 0,
                bench_id,
                apparatus_desc_id: desc.id,
                chunk_index,
                slot_name: (*role).to_string(),
                fill_level_ml: *fill,
                valve_open: false,
                color_hex: (*color).to_string(),
                local_x: *lx,
                local_y: *ly,
                local_z: *lz,
            });
        }
    }

    Ok(())
}

#[spacetimedb::reducer]
pub fn toggle_stopcock(ctx: &ReducerContext, bench_id: u64, open: bool) -> Result<(), String> {
    let mut bench = ctx
        .db
        .lab_bench_state()
        .bench_id()
        .find(bench_id)
        .ok_or_else(|| format!("Lab bench {bench_id} not found"))?;

    bench.stopcock_open = open;
    bench.updated_at = ctx.timestamp;
    ctx.db.lab_bench_state().bench_id().update(bench);

    let items: Vec<LabApparatusState> = ctx
        .db
        .lab_apparatus_state()
        .bench_id()
        .filter(bench_id)
        .collect();
    for mut item in items {
        if item.slot_name == "burette" {
            item.valve_open = open;
            ctx.db.lab_apparatus_state().entity_id().update(item);
        }
    }
    Ok(())
}

#[spacetimedb::reducer]
pub fn dispense_reagent(
    ctx: &ReducerContext,
    bench_id: u64,
    student_id: String,
    ml_delta: f32,
) -> Result<(), String> {
    if ml_delta <= 0.0 || ml_delta > 10.0 {
        return Err("ml_delta must be in (0.0, 10.0]".to_string());
    }

    let mut bench = ctx
        .db
        .lab_bench_state()
        .bench_id()
        .find(bench_id)
        .ok_or_else(|| format!("Lab bench {bench_id} not found"))?;

    let recipe = ctx
        .db
        .experiment_recipe_desc()
        .id()
        .find(bench.recipe_id)
        .ok_or_else(|| "Experiment recipe missing".to_string())?;

    let actual_delta = ml_delta.min(bench.burette_volume_ml);
    if actual_delta <= 0.0 {
        return Err("Burette is empty — reset bench to refill".to_string());
    }

    bench.burette_volume_ml = ((bench.burette_volume_ml - actual_delta) * 100.0).round() / 100.0;
    bench.dispensed_ml = ((bench.dispensed_ml + actual_delta) * 100.0).round() / 100.0;
    bench.flask_volume_ml = ((bench.flask_volume_ml + actual_delta) * 100.0).round() / 100.0;

    let (new_ph, indicator_state, indicator_hex) =
        compute_titration_chemistry(bench.dispensed_ml, recipe.equivalence_ml, recipe.tolerance_ml);

    bench.current_ph = new_ph;
    bench.indicator_state = indicator_state.to_string();
    bench.indicator_hex = indicator_hex.to_string();
    bench.updated_at = ctx.timestamp;

    let new_burette_ml = bench.burette_volume_ml;
    let new_flask_ml = bench.flask_volume_ml;
    ctx.db.lab_bench_state().bench_id().update(bench);

    // Sync apparatus fill levels & flask indicator colour
    let items: Vec<LabApparatusState> = ctx
        .db
        .lab_apparatus_state()
        .bench_id()
        .filter(bench_id)
        .collect();
    for mut item in items {
        if item.slot_name == "burette" {
            item.fill_level_ml = new_burette_ml;
            ctx.db.lab_apparatus_state().entity_id().update(item);
        } else if item.slot_name == "conical_flask" {
            item.fill_level_ml = new_flask_ml;
            item.color_hex = indicator_hex.to_string();
            ctx.db.lab_apparatus_state().entity_id().update(item);
        }
    }

    // Broadcast ephemeral 3D droplet & colour transition event to all collaborators
    ctx.db.titration_drop_event().insert(TitrationDropEvent {
        bench_id,
        student_id,
        ml_dispensed: actual_delta,
        new_burette_ml,
        new_ph,
        indicator_state: indicator_state.to_string(),
        indicator_hex: indicator_hex.to_string(),
    });

    Ok(())
}

#[spacetimedb::reducer]
pub fn submit_titration_reading(
    ctx: &ReducerContext,
    bench_id: u64,
    student_id: String,
    reported_titre_ml: f32,
    reported_molarity: f32,
    language_code: String,
) -> Result<(), String> {
    let mut bench = ctx
        .db
        .lab_bench_state()
        .bench_id()
        .find(bench_id)
        .ok_or_else(|| format!("Lab bench {bench_id} not found"))?;

    let recipe = ctx
        .db
        .experiment_recipe_desc()
        .id()
        .find(bench.recipe_id)
        .ok_or_else(|| "Experiment recipe missing".to_string())?;

    let titre_ok = (reported_titre_ml - recipe.equivalence_ml).abs() <= recipe.tolerance_ml
        && (bench.dispensed_ml - recipe.equivalence_ml).abs() <= (recipe.tolerance_ml * 2.0);
    let molarity_ok = (reported_molarity - recipe.titrant_molarity).abs() <= 0.015;
    let passed = titre_ok && molarity_ok;

    if passed {
        bench.concordant_titres = bench.concordant_titres.saturating_add(1);
        bench.completed = true;
        bench.step_index = 6;
        bench.updated_at = ctx.timestamp;

        let provenance = bench.provenance_sha256.clone();
        let chamber_str = format!("chamber-{}", bench.chamber_id);
        ctx.db.lab_bench_state().bench_id().update(bench);

        let is_celtic = NATIVE_CELTIC_CODES.contains(&language_code.trim().to_ascii_lowercase().as_str());
        let spirit_delta = if is_celtic { 150 } else { 100 };

        // Emit ephemeral ANAM companion pulse + feedback
        ctx.db.anam_pulse_event().insert(AnamPulseEvent {
            student_id: student_id.clone(),
            bench_id,
            formation: "KineticSwarm".to_string(),
            color_hex: "#2DD4BF".to_string(),
            spirit_delta,
            language_code: language_code.clone(),
        });

        ctx.db.chamber_step_feedback_event().insert(ChamberStepFeedbackEvent {
            bench_id,
            student_id: student_id.clone(),
            step_order: 6,
            passed: true,
            feedback_en: format!(
                "Concordant titre verified ({reported_titre_ml:.2} cm3, {reported_molarity:.3} M). +{spirit_delta} ANAM Spirit!"
            ),
            feedback_celtic: format!(
                "Toirt comhchordach deimhnithe ({reported_titre_ml:.2} cm3, {reported_molarity:.3} M). +{spirit_delta} Spiorad ANAM!"
            ),
        });

        // Enqueue inter-module outbox message to tuath-global
        ctx.db.inter_module_message().insert(InterModuleMessage {
            id: 0,
            destination: "global".to_string(),
            student_id,
            base_amount: 100,
            language_code,
            provenance_sha256: provenance,
            subject_slug: "chemistry".to_string(),
            chamber_id: chamber_str,
            created_at: ctx.timestamp,
        });
    } else {
        ctx.db.chamber_step_feedback_event().insert(ChamberStepFeedbackEvent {
            bench_id,
            student_id,
            step_order: bench.step_index,
            passed: false,
            feedback_en: "Check your endpoint volume and M1V1/n1 = M2V2/n2 calculation (2 HCl : 1 Na2CO3).".to_string(),
            feedback_celtic: "Seiceail do thoirt chriochphointe agus an ríomh M1V1/n1 = M2V2/n2 (2 HCl : 1 Na2CO3).".to_string(),
        });
    }

    Ok(())
}

#[spacetimedb::reducer]
pub fn reset_lab_bench(ctx: &ReducerContext, bench_id: u64) -> Result<(), String> {
    let mut bench = ctx
        .db
        .lab_bench_state()
        .bench_id()
        .find(bench_id)
        .ok_or_else(|| format!("Lab bench {bench_id} not found"))?;

    let recipe = ctx
        .db
        .experiment_recipe_desc()
        .id()
        .find(bench.recipe_id)
        .ok_or_else(|| "Experiment recipe missing".to_string())?;

    let (init_ph, init_state, init_hex) =
        compute_titration_chemistry(0.0, recipe.equivalence_ml, recipe.tolerance_ml);

    bench.burette_volume_ml = 50.0;
    bench.dispensed_ml = 0.0;
    bench.flask_volume_ml = recipe.analyte_volume_ml;
    bench.stopcock_open = false;
    bench.current_ph = init_ph;
    bench.indicator_state = init_state.to_string();
    bench.indicator_hex = init_hex.to_string();
    bench.completed = false;
    bench.step_index = 1;
    bench.updated_at = ctx.timestamp;
    ctx.db.lab_bench_state().bench_id().update(bench);

    let items: Vec<LabApparatusState> = ctx
        .db
        .lab_apparatus_state()
        .bench_id()
        .filter(bench_id)
        .collect();
    for mut item in items {
        if item.slot_name == "burette" {
            item.fill_level_ml = 50.0;
            item.valve_open = false;
            ctx.db.lab_apparatus_state().entity_id().update(item);
        } else if item.slot_name == "conical_flask" {
            item.fill_level_ml = recipe.analyte_volume_ml;
            item.color_hex = init_hex.to_string();
            ctx.db.lab_apparatus_state().entity_id().update(item);
        }
    }

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn titration_curve_hits_methyl_orange_endpoint_and_overshoot() {
        let (ph0, state0, hex0) = compute_titration_chemistry(0.0, 22.5, 0.2);
        assert!(ph0 > 10.0);
        assert_eq!(state0, "alkaline_yellow");
        assert_eq!(hex0, "#FACC15");

        let (ph_eq, state_eq, hex_eq) = compute_titration_chemistry(22.5, 22.5, 0.2);
        assert!((3.1..=4.4).contains(&ph_eq), "unexpected endpoint pH {ph_eq}");
        assert_eq!(state_eq, "endpoint_peach");
        assert_eq!(hex_eq, "#FDBA74");

        let (ph_over, state_over, hex_over) = compute_titration_chemistry(26.0, 22.5, 0.2);
        assert!(ph_over < 3.1);
        assert_eq!(state_over, "overshoot_red");
        assert_eq!(hex_over, "#EF4444");
    }

    #[test]
    fn location_state_is_32_byte_aligned() {
        assert_eq!(std::mem::size_of::<LocationState>(), 32);
    }
}
