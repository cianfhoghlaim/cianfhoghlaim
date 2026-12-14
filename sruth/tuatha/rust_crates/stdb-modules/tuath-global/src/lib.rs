//! `tuath-global` — Global SpacetimeDB 2.10+ Module for TUATHA.
//!
//! Mirrors Clockwork Labs' `BitCraftServer/packages/global_module` topology:
//! - Single authoritative global database (`tuath-global`) for cross-realm
//!   student identity, school cohorts, Evidence Ladder Gate G7 mastery records,
//!   ANAM companion progression, realm directory, and inter-module outbox.
//! - Uses `CaseConversionPolicy::None` for predictable Rust/TS/SQL names.
//! - Uses `ActiveConnectionState` so stale disconnects never drop active sessions.
//! - Uses SpacetimeDB 2.x `#[view]` for caller-scoped student & safeguarding views.

use spacetimedb::{
    log, view, CaseConversionPolicy, Identity, ReducerContext, Table, Timestamp, ViewContext,
};

#[spacetimedb::settings]
const CASE_CONVERSION_POLICY: CaseConversionPolicy = CaseConversionPolicy::None;

/// Native Celtic vernacular language codes earning the 1.5x ANAM Spirit multiplier.
pub const NATIVE_CELTIC_CODES: &[&str] = &["ga", "gd", "cy", "gv", "kw", "br", "sco", "nrf"];

/// Validate Evidence Ladder Gate G7: non-empty 64-character hex SHA-256 hash.
pub fn is_valid_provenance_sha256(hash: &str) -> bool {
    let trimmed = hash.trim();
    trimmed.len() == 64 && trimmed.bytes().all(|b| b.is_ascii_hexdigit())
}

/// Compute ANAM Spirit reward with the 1.5x Native Celtic Vernacular Multiplier.
pub fn compute_anam_spirit_reward(base_amount: u64, language_code: &str) -> u64 {
    let norm = language_code.trim().to_ascii_lowercase();
    if NATIVE_CELTIC_CODES.contains(&norm.as_str()) {
        (base_amount * 3) / 2
    } else {
        base_amount
    }
}

/// Resolve companion tier (1..=5) and Sol-inspired ANAM formation from balance.
pub fn resolve_anam_tier_and_formation(balance: u64) -> (u8, &'static str) {
    match balance {
        0..=149 => (1, "AmbientCloak"),
        150..=399 => (2, "ScoutWisp"),
        400..=799 => (3, "ProtectiveBarrier"),
        800..=1499 => (4, "OghamGlyphProjection"),
        _ => (5, "KineticSwarm"),
    }
}

// =============================================================================
// Configuration, Roles & Active Connection Tracking (BitCraftPublic pattern)
// =============================================================================

#[spacetimedb::table(accessor = global_config, public)]
#[derive(Clone, Debug)]
pub struct GlobalConfig {
    #[primary_key]
    pub version: u32,
    pub env: String,
    pub agents_enabled: bool,
}

#[spacetimedb::table(accessor = identity_role)]
#[derive(Clone, Debug)]
pub struct IdentityRole {
    #[primary_key]
    pub identity: Identity,
    /// "admin" | "teacher" | "safeguarding_lead" | "student"
    pub role: String,
}

#[spacetimedb::table(accessor = active_connection_state)]
#[derive(Clone, Debug)]
pub struct ActiveConnectionState {
    #[primary_key]
    pub identity: Identity,
    pub connection_id_hex: String,
    pub connected_at: Timestamp,
}

// =============================================================================
// Student Identity, Cross-Realm Progress & ANAM Companion State
// =============================================================================

#[spacetimedb::table(accessor = player_identity, public)]
#[derive(Clone, Debug)]
pub struct PlayerIdentity {
    #[primary_key]
    pub identity: Identity,
    #[unique]
    pub student_id: String,
    pub display_name: String,
    /// IE | WL | SC | IM | EN | NI | JE | GG
    pub jurisdiction: String,
    /// ga | gd | cy | gv | kw | br | sco | nrf | en
    pub preferred_language: String,
    pub school_cohort_id: String,
    pub online: bool,
    pub updated_at: Timestamp,
}

#[spacetimedb::table(accessor = player_progress, public)]
#[derive(Clone, Debug)]
pub struct PlayerProgress {
    #[primary_key]
    pub student_id: String,
    pub total_xp: u64,
    pub level: u32,
    pub chambers_completed: u32,
    pub current_realm: String,
    pub updated_at: Timestamp,
}

#[spacetimedb::table(accessor = anam_companion_state, public)]
#[derive(Clone, Debug)]
pub struct AnamCompanionState {
    #[primary_key]
    pub student_id: String,
    pub anam_spirit_balance: u64,
    pub companion_tier: u8,
    pub active_formation: String,
    pub preferred_language: String,
    pub last_provenance_sha256: String,
    pub updated_at: Timestamp,
}

/// Private append-only Evidence Ladder G7 audit log; exposed safely via #[view].
#[spacetimedb::table(accessor = mastery_audit_log)]
#[derive(Clone, Debug)]
pub struct MasteryAuditLog {
    #[primary_key]
    #[auto_inc]
    pub log_id: u64,
    #[index(btree)]
    pub student_id: String,
    #[index(btree)]
    pub school_cohort_id: String,
    pub subject_slug: String,
    pub chamber_id: String,
    pub score_pct: u8,
    pub language_code: String,
    pub spirit_awarded: u64,
    pub provenance_sha256: String,
    pub recorded_at: Timestamp,
}

// =============================================================================
// Realm Directory & Inter-Module Outbox (BitCraftPublic sharding pattern)
// =============================================================================

#[spacetimedb::table(accessor = realm_connection_info, public)]
#[derive(Clone, Debug)]
pub struct RealmConnectionInfo {
    #[primary_key]
    pub realm_id: String,
    pub subject_slug: String,
    pub database_name: String,
    pub host_url: String,
    pub active_players: u32,
    pub updated_at: Timestamp,
}

#[spacetimedb::table(accessor = inter_module_message)]
#[derive(Clone, Debug)]
pub struct InterModuleMessage {
    #[primary_key]
    #[auto_inc]
    pub id: u64,
    pub target_realm_id: String,
    pub message_kind: String,
    pub payload_json: String,
    pub created_at: Timestamp,
}

#[spacetimedb::table(accessor = inter_module_message_counter)]
#[derive(Clone, Debug)]
pub struct InterModuleMessageCounter {
    #[primary_key]
    pub source_module_id: String,
    pub last_processed_message_id: u64,
}

// =============================================================================
// Caller-Scoped Views (SpacetimeDB 2.x #[view])
// =============================================================================

#[view(accessor = my_mastery_history, name = "my_mastery_history", public)]
pub fn my_mastery_history(ctx: &ViewContext) -> Vec<MasteryAuditLog> {
    let Some(player) = ctx.db.player_identity().identity().find(ctx.sender()) else {
        return Vec::new();
    };
    ctx.db
        .mastery_audit_log()
        .student_id()
        .filter(&player.student_id)
        .collect()
}

#[view(accessor = school_safeguarding_audit_view, name = "school_safeguarding_audit_view", public)]
pub fn school_safeguarding_audit_view(ctx: &ViewContext) -> Vec<MasteryAuditLog> {
    let Some(role_row) = ctx.db.identity_role().identity().find(ctx.sender()) else {
        return Vec::new();
    };
    if role_row.role != "admin"
        && role_row.role != "teacher"
        && role_row.role != "safeguarding_lead"
    {
        return Vec::new();
    }
    let cohort_id = ctx
        .db
        .player_identity()
        .identity()
        .find(ctx.sender())
        .map(|p| p.school_cohort_id)
        .unwrap_or_else(|| "default-cohort".to_string());
    ctx.db
        .mastery_audit_log()
        .school_cohort_id()
        .filter(&cohort_id)
        .collect()
}

// =============================================================================
// Lifecycle & Core Reducers
// =============================================================================

#[spacetimedb::reducer(init)]
pub fn initialize(ctx: &ReducerContext) {
    if ctx.db.global_config().version().find(0).is_none() {
        ctx.db.global_config().insert(GlobalConfig {
            version: 0,
            env: "dev".to_string(),
            agents_enabled: true,
        });
    }
    if ctx.db.identity_role().identity().find(ctx.sender()).is_none() {
        ctx.db.identity_role().insert(IdentityRole {
            identity: ctx.sender(),
            role: "admin".to_string(),
        });
    }
    log::info!("tuath-global initialized (SpacetimeDB 2.x)");
}

#[spacetimedb::reducer(client_connected)]
pub fn client_connected(ctx: &ReducerContext) {
    let conn_hex = ctx
        .connection_id()
        .map(|c| format!("{c:?}"))
        .unwrap_or_else(|| "direct".to_string());

    let state = ActiveConnectionState {
        identity: ctx.sender(),
        connection_id_hex: conn_hex,
        connected_at: ctx.timestamp,
    };
    if ctx.db.active_connection_state().identity().find(ctx.sender()).is_some() {
        ctx.db.active_connection_state().identity().update(state);
    } else {
        ctx.db.active_connection_state().insert(state);
    }

    if let Some(mut player) = ctx.db.player_identity().identity().find(ctx.sender()) {
        player.online = true;
        player.updated_at = ctx.timestamp;
        ctx.db.player_identity().identity().update(player);
    }
}

#[spacetimedb::reducer(client_disconnected)]
pub fn client_disconnected(ctx: &ReducerContext) {
    let conn_hex = ctx
        .connection_id()
        .map(|c| format!("{c:?}"))
        .unwrap_or_else(|| "direct".to_string());

    // Only sign out if the disconnecting socket matches the latest active connection.
    if let Some(active) = ctx.db.active_connection_state().identity().find(ctx.sender()) {
        if active.connection_id_hex != conn_hex {
            return;
        }
    }

    if let Some(mut player) = ctx.db.player_identity().identity().find(ctx.sender()) {
        player.online = false;
        player.updated_at = ctx.timestamp;
        ctx.db.player_identity().identity().update(player);
    }
}

#[spacetimedb::reducer]
pub fn register_student(
    ctx: &ReducerContext,
    student_id: String,
    display_name: String,
    jurisdiction: String,
    preferred_language: String,
    school_cohort_id: String,
) -> Result<(), String> {
    if student_id.trim().is_empty() {
        return Err("student_id must not be empty".to_string());
    }
    let row = PlayerIdentity {
        identity: ctx.sender(),
        student_id: student_id.clone(),
        display_name,
        jurisdiction,
        preferred_language: preferred_language.clone(),
        school_cohort_id,
        online: true,
        updated_at: ctx.timestamp,
    };
    if ctx.db.player_identity().identity().find(ctx.sender()).is_some() {
        ctx.db.player_identity().identity().update(row);
    } else {
        ctx.db.player_identity().insert(row);
    }

    if ctx.db.player_progress().student_id().find(&student_id).is_none() {
        ctx.db.player_progress().insert(PlayerProgress {
            student_id: student_id.clone(),
            total_xp: 0,
            level: 1,
            chambers_completed: 0,
            current_realm: "chemistry".to_string(),
            updated_at: ctx.timestamp,
        });
    }

    if ctx.db.anam_companion_state().student_id().find(&student_id).is_none() {
        ctx.db.anam_companion_state().insert(AnamCompanionState {
            student_id,
            anam_spirit_balance: 0,
            companion_tier: 1,
            active_formation: "AmbientCloak".to_string(),
            preferred_language,
            last_provenance_sha256: String::new(),
            updated_at: ctx.timestamp,
        });
    }
    Ok(())
}

#[spacetimedb::reducer]
pub fn award_anam_spirit(
    ctx: &ReducerContext,
    student_id: String,
    base_amount: u64,
    language_code: String,
    provenance_sha256: String,
    subject_slug: String,
    chamber_id: String,
) -> Result<(), String> {
    if !is_valid_provenance_sha256(&provenance_sha256) {
        return Err(
            "Evidence Ladder Gate G7 violation: provenance_sha256 must be a valid 64-char SHA-256 hex digest"
                .to_string(),
        );
    }
    if base_amount == 0 {
        return Err("base_amount must be > 0".to_string());
    }

    let awarded = compute_anam_spirit_reward(base_amount, &language_code);
    let mut state = ctx
        .db
        .anam_companion_state()
        .student_id()
        .find(&student_id)
        .unwrap_or(AnamCompanionState {
            student_id: student_id.clone(),
            anam_spirit_balance: 0,
            companion_tier: 1,
            active_formation: "AmbientCloak".to_string(),
            preferred_language: language_code.clone(),
            last_provenance_sha256: String::new(),
            updated_at: ctx.timestamp,
        });

    state.anam_spirit_balance = state.anam_spirit_balance.saturating_add(awarded);
    let (tier, formation) = resolve_anam_tier_and_formation(state.anam_spirit_balance);
    state.companion_tier = tier;
    state.active_formation = formation.to_string();
    state.preferred_language = language_code.clone();
    state.last_provenance_sha256 = provenance_sha256.clone();
    state.updated_at = ctx.timestamp;

    if ctx.db.anam_companion_state().student_id().find(&student_id).is_some() {
        ctx.db.anam_companion_state().student_id().update(state);
    } else {
        ctx.db.anam_companion_state().insert(state);
    }

    let school_cohort_id = ctx
        .db
        .player_identity()
        .student_id()
        .find(&student_id)
        .map(|p| p.school_cohort_id)
        .unwrap_or_else(|| "default-cohort".to_string());

    ctx.db.mastery_audit_log().insert(MasteryAuditLog {
        log_id: 0,
        student_id,
        school_cohort_id,
        subject_slug,
        chamber_id,
        score_pct: 100,
        language_code,
        spirit_awarded: awarded,
        provenance_sha256,
        recorded_at: ctx.timestamp,
    });

    Ok(())
}

#[spacetimedb::reducer]
pub fn record_chamber_mastery(
    ctx: &ReducerContext,
    student_id: String,
    subject_slug: String,
    chamber_id: String,
    score_pct: u8,
    language_code: String,
    provenance_sha256: String,
) -> Result<(), String> {
    if !is_valid_provenance_sha256(&provenance_sha256) {
        return Err("Evidence Ladder Gate G7 violation: invalid provenance_sha256".to_string());
    }

    let xp_gain = u64::from(score_pct) * 2;
    let mut progress = ctx
        .db
        .player_progress()
        .student_id()
        .find(&student_id)
        .unwrap_or(PlayerProgress {
            student_id: student_id.clone(),
            total_xp: 0,
            level: 1,
            chambers_completed: 0,
            current_realm: subject_slug.clone(),
            updated_at: ctx.timestamp,
        });

    progress.total_xp = progress.total_xp.saturating_add(xp_gain);
    progress.level = ((progress.total_xp / 500) + 1) as u32;
    if score_pct >= 60 {
        progress.chambers_completed = progress.chambers_completed.saturating_add(1);
    }
    progress.current_realm = subject_slug.clone();
    progress.updated_at = ctx.timestamp;

    if ctx.db.player_progress().student_id().find(&student_id).is_some() {
        ctx.db.player_progress().student_id().update(progress);
    } else {
        ctx.db.player_progress().insert(progress);
    }

    let base_spirit = u64::from(score_pct);
    if base_spirit > 0 {
        award_anam_spirit(
            ctx,
            student_id,
            base_spirit,
            language_code,
            provenance_sha256,
            subject_slug,
            chamber_id,
        )?;
    }
    Ok(())
}

#[spacetimedb::reducer]
pub fn register_realm(
    ctx: &ReducerContext,
    realm_id: String,
    subject_slug: String,
    database_name: String,
    host_url: String,
) {
    let row = RealmConnectionInfo {
        realm_id: realm_id.clone(),
        subject_slug,
        database_name,
        host_url,
        active_players: 0,
        updated_at: ctx.timestamp,
    };
    if ctx.db.realm_connection_info().realm_id().find(&realm_id).is_some() {
        ctx.db.realm_connection_info().realm_id().update(row);
    } else {
        ctx.db.realm_connection_info().insert(row);
    }
}

#[spacetimedb::reducer]
pub fn process_inter_module_message(
    ctx: &ReducerContext,
    source_module_id: String,
    message_id: u64,
    student_id: String,
    base_amount: u64,
    language_code: String,
    provenance_sha256: String,
    subject_slug: String,
    chamber_id: String,
) -> Result<(), String> {
    if let Some(counter) = ctx
        .db
        .inter_module_message_counter()
        .source_module_id()
        .find(&source_module_id)
    {
        if message_id <= counter.last_processed_message_id {
            return Ok(()); // Idempotent replay guard
        }
    }

    award_anam_spirit(
        ctx,
        student_id,
        base_amount,
        language_code,
        provenance_sha256,
        subject_slug,
        chamber_id,
    )?;

    let counter = InterModuleMessageCounter {
        source_module_id: source_module_id.clone(),
        last_processed_message_id: message_id,
    };
    if ctx
        .db
        .inter_module_message_counter()
        .source_module_id()
        .find(&source_module_id)
        .is_some()
    {
        ctx.db
            .inter_module_message_counter()
            .source_module_id()
            .update(counter);
    } else {
        ctx.db.inter_module_message_counter().insert(counter);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn gate_g7_validates_sha256_hex() {
        assert!(!is_valid_provenance_sha256(""));
        assert!(!is_valid_provenance_sha256("not-a-sha256"));
        let valid = "a".repeat(64);
        assert!(is_valid_provenance_sha256(&valid));
    }

    #[test]
    fn celtic_vernacular_multiplier_applies_to_all_8_codes() {
        for code in NATIVE_CELTIC_CODES {
            assert_eq!(compute_anam_spirit_reward(100, code), 150, "failed for {code}");
        }
        assert_eq!(compute_anam_spirit_reward(100, "en"), 100);
    }

    #[test]
    fn anam_tier_and_formation_progresses() {
        assert_eq!(resolve_anam_tier_and_formation(0), (1, "AmbientCloak"));
        assert_eq!(resolve_anam_tier_and_formation(200), (2, "ScoutWisp"));
        assert_eq!(resolve_anam_tier_and_formation(500), (3, "ProtectiveBarrier"));
        assert_eq!(resolve_anam_tier_and_formation(900), (4, "OghamGlyphProjection"));
        assert_eq!(resolve_anam_tier_and_formation(2000), (5, "KineticSwarm"));
    }
}
