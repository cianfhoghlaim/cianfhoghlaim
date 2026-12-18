// CIANCHOSAINT Road-Safety, License-Plate, Illegal-Lighting & HMGCC Vehicle Dataset BAML Schemas.
// Licence: BUSL-1.1 (per LICENSE.md)

enum RoadSceneTriageCategory {
  ROAD_VEHICLE_ACTIVE
  PARKED_VEHICLE
  DOCUMENT_OR_SIGN
  SCREENSHOT_UI
  NON_ROAD_PERSONAL
}

enum RoadPlateFormat {
  UK_NI
  UK_GB
  IE_ROI
  EU_OTHER
  DIPLOMATIC_OR_TRADE
  OBFUSCATED_ILLEGAL
  PARTIAL_BLURRED
  NONE_VISIBLE
}

enum RoadPlateObfuscationType {
  ALTERED_FONT_OR_SPACING
  TINTED_OR_REFLECTIVE_COVER
  PHYSICAL_OBSTRUCTION_MUD_TAPE
  MISSING_FRONT_OR_REAR_PLATE
  MOTION_BLUR_ONLY
  NONE
}

enum RoadLightingAnomalyType {
  DAYTIME_FRONT_FOG_LIGHTS
  DAYTIME_OR_CLEAR_REAR_FOG_LIGHT
  CONSTANT_BRAKE_LIGHTS_IN_MOTION
  FLASHING_FOG_OR_HEADLIGHTS
  DAZZLING_HIGH_BEAM_OR_LIGHTBAR
  DEFECTIVE_SINGLE_HEADLIGHT_OR_TAILLIGHT
  ILLEGAL_COLOURED_EMISSIVE_LAMP
}

enum RoadVisibilityCondition {
  CLEAR_GOOD_VISIBILITY
  LIGHT_RAIN_OR_OVERCAST
  HEAVY_RAIN_OR_SPRAY
  FOG_OR_FALLING_SNOW_UNDER_100M
  NIGHT_STREET_LIT
  NIGHT_UNLIT
}

enum RoadVehicleClass {
  HATCHBACK_SALOON
  SUV_CROSSOVER
  VAN_LCV
  HGV_BUS
  MOTORCYCLE
  UNKNOWN_VEHICLE
}

enum RoadVehicleOrientation {
  RECEDING_DRIVING_AWAY
  APPROACHING
  LATERAL_CROSSING
  PARKED_STATIONARY
}

class NormalizedBBox {
  x_min float @description("Normalized left coordinate in [0.0, 1.0]")
  y_min float @description("Normalized top coordinate in [0.0, 1.0]")
  x_max float @description("Normalized right coordinate in [0.0, 1.0]")
  y_max float @description("Normalized bottom coordinate in [0.0, 1.0]")
}

class PhotoGateDecision {
  scene_category RoadSceneTriageCategory
  contains_motor_vehicle bool @description("True if one or more road motor vehicles are visible")
  contains_license_plate_candidate bool @description("True if a rear or front registration plate region is visible")
  contains_illuminated_vehicle_lamps bool @description("True if headlights, fog lights, brake lights, or light bars are lit")
  confidence float @description("Gate confidence in [0.0, 1.0]")
  brief_reason string @description("1-sentence reason for triage routing")
}

class HMGCCVehiclePartObservation {
  part_category string @description("External component category: lamp_assembly, plate_mount, bumper_bodywork, exhaust, glazing_tint, roof_or_antenna_attachment, wheel_tyre")
  observation_detail string @description("Observed state, aftermarket modification, attachment, or defect")
  anomaly_or_modification_flag bool @description("True if non-factory modification, illegal tint/lamp, damage, or unusual attachment")
  confidence float @description("Component observation confidence in [0.0, 1.0]")
}

class RoadVehicleObservation {
  vehicle_index int @description("0-based index of the vehicle within the photograph")
  vehicle_class RoadVehicleClass
  orientation RoadVehicleOrientation
  make string? @description("Inferred vehicle manufacturer, e.g. 'Volkswagen', 'BMW', 'Ford', 'Audi'")
  model string? @description("Inferred model & generation if identifiable, e.g. 'Golf Mk7', '3 Series F30'")
  colour_primary string @description("Primary exterior bodywork colour")
  vehicle_bbox NormalizedBBox @description("Tight normalized [0..1] bounding box around the vehicle body")
  plate_bbox NormalizedBBox? @description("Tight normalized [0..1] bounding box around the license plate if visible")
  plate_text_raw string? @description("Exact characters read from the registration plate, preserving spacing/hyphens")
  plate_text_normalized string? @description("Upper-case alphanumeric normalized registration mark (no spaces/hyphens)")
  plate_format RoadPlateFormat
  plate_confidence float @description("OCR confidence for plate_text_normalized in [0.0, 1.0]")
  obfuscation_types RoadPlateObfuscationType[]
  front_fog_lights_illuminated bool @description("True if lower bumper front fog lamps are illuminated")
  rear_fog_light_illuminated bool @description("True if high-intensity rear fog lamp is illuminated")
  brake_lights_illuminated bool @description("True if left/right/centre high-level brake lamps are illuminated")
  dazzling_high_beam_or_lightbar bool @description("True if main/high beams or auxiliary LED bars are dazzling camera/traffic")
  lighting_anomalies RoadLightingAnomalyType[]
  hmgcc_part_observations HMGCCVehiclePartObservation[] @description("Structured external vehicle part & attachment inventory for HMGCC offline VLM dataset")
  evidential_notes string @description("Concise factual description of vehicle, plate legibility, lamp state, and road context")
}

class RoadVehicleExtractionResult {
  scene_category RoadSceneTriageCategory
  visibility_condition RoadVisibilityCondition
  vehicles RoadVehicleObservation[]
  requires_live_photo_mov_keyframes bool @description("True if motion blur, partial plate, or suspected flashing/brake-riding warrants .MOV keyframe extraction")
  statutory_contravention_suspected bool @description("True if illegal daytime/clear-visibility fog lights, plate obfuscation, or hazardous lighting is observed")
  osint_ceiling_enforced bool @description("Always true: strictly local/evidential photo analysis, zero private profile scraping")
  analyst_review_required bool @description("Always true: human citizen or police analyst review required prior to any report submission")
}

class MultiFrameLightingAndMotionAssessment {
  burst_id string
  same_primary_vehicle_tracked bool @description("True if the primary vehicle appears across 2 or more frames in the sequence")
  best_resolved_plate_normalized string? @description("Highest-confidence registration plate read synthesized across all frames")
  best_plate_confidence float @description("Synthesized multi-frame plate confidence in [0.0, 1.0]")
  motion_pattern RoadVehicleOrientation
  constant_brake_lights_while_moving bool @description("True if brake lamps remain continuously lit across frames while vehicle moves/recedes")
  flashing_fog_or_headlights_detected bool @description("True if fog lights or headlights toggle/flash between consecutive frames")
  temporal_evidence_summary string @description("Factual cross-frame comparison of vehicle displacement, lamp persistence/flashing, and plate legibility")
  analyst_review_required bool
}

function GatePhotoForRoadIntelligence(
  img: image,
  exif_summary: string
) -> PhotoGateDecision {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Inspect the photograph and its EXIF summary (`{{ exif_summary }}`) and decide whether
    it depicts a road scene with motor vehicles, registration plates, or illuminated vehicle lamps,
    versus an indoor/personal non-road photo, document scan, or UI screenshot.

    {{ img }}

    {{ ctx.output_format }}
  "#
}

function ExtractRoadVehicleIntelligence(
  img: image,
  exif_context: string,
  solar_phase: string,
  jurisdiction: string,
  emissive_lamp_metrics: string
) -> RoadVehicleExtractionResult {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Examine this road-safety photograph (`{{ exif_context }}`, solar={{ solar_phase }},
    jurisdiction={{ jurisdiction }}, emissive_metrics={{ emissive_lamp_metrics }}):
    {{ img }}

    Extract structured vehicle, plate, obfuscation, illegal-lighting, and HMGCC external
    vehicle-component annotations. Always enforce `osint_ceiling_enforced: true` and
    `analyst_review_required: true`.

    {{ ctx.output_format }}
  "#
}

function CompareMultiFrameVehicleBurst(
  frames: image[],
  frame_timestamps_iso: string[],
  exif_focal_35mm: float,
  burst_id: string
) -> MultiFrameLightingAndMotionAssessment {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Compare chronological frames (`burst_id={{ burst_id }}`, timestamps={{ frame_timestamps_iso }},
    focal_35mm={{ exif_focal_35mm }}mm) for vehicle tracking, best plate read, constant brake
    lights while moving, and flashing fog/headlights:
    {% for f in frames %}
    Frame {{ loop.index }}: {{ f }}
    {% endfor %}
    {{ ctx.output_format }}
  "#
}

enum RoadHazardOffenceType {
  LASER_POINTER_FROM_VEHICLE
  ILLEGAL_DAYTIME_FOG_LIGHTS
  CONSTANT_BRAKE_RIDING
  FLASHING_OR_DAZZLING_LAMPS
  SCHOOL_ZONE_SPEEDING
  OBFUSCATED_OR_MISSING_PLATE
  COORDINATED_STREET_RACING_OR_CONVOY
  DANGEROUS_DRIVING_OR_HARASSMENT
}

class GeneralizedRoadIncidentRecord {
  incident_summary string @description("Neutral, factual 2-3 sentence summary combining photographic evidence and witness description")
  detected_offence_types RoadHazardOffenceType[]
  plate_text_normalized string? @description("Normalized registration mark if visible in photo")
  plate_format RoadPlateFormat
  laser_beam_or_glare_visible bool @description("True if laser beam, lens flare, or directed light hazard is visible")
  serious_escalation_recommended bool @description("True for Laser Misuse (Vehicles) Act 2018, Endangerment s.13, or organised dangerous driving")
  applicable_statutes string[] @description("Applicable UK/NI/ROI statutory citations")
  osint_ceiling_enforced bool @description("Always true: strictly public evidence preservation, zero keeper/private-group lookup")
  analyst_review_required bool @description("Always true: manual human review required before any official portal submission")
}

function GeneralizeCitizenPhotoAndDescription(
  img: image,
  witness_description: string,
  exif_context: string,
  jurisdiction: string
) -> GeneralizedRoadIncidentRecord {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Combine this citizen road-safety photograph with the witness's brief description into a
    canonical, factual, court-ready lakehouse intake record.

    - Witness description: {{ witness_description }}
    - EXIF & Geospatial Context: {{ exif_context }}
    - Resolved Jurisdiction: {{ jurisdiction }}

    {{ img }}

    Classify all applicable `RoadHazardOffenceType` values (including `LASER_POINTER_FROM_VEHICLE`
    under the UK Laser Misuse (Vehicles) Act 2018 or Ireland NFOAPA 1997 s.13 Endangerment),
    extract any visible registration plate without guessing unseen characters, and enforce
    `osint_ceiling_enforced: true` and `analyst_review_required: true`.

    {{ ctx.output_format }}
  "#
}

enum CivicInfrastructureDefectType {
  TORN_OPEN_ELECTRICITY_BOX
  CRASH_DAMAGED_RAILING_OR_BARRIER
  DAMAGED_OR_OBSCURED_ROAD_SIGN
  UNREPAIRED_CARRIAGEWAY_OR_FOOTPATH_HAZARD
  STREET_LIGHTING_OUTAGE
  ILLEGAL_DUMPING_OR_OBSTRUCTION
  NONE_OBSERVED
}

enum MunicipalReportingTarget {
  GALWAY_CITY_COUNCIL_ROADS
  ESB_NETWORKS_DANGEROUS_PLANT
  DFI_ROADS_NIDIRECT
  NIE_NETWORKS_EMERGENCY
  BELFAST_CITY_COUNCIL
  ARDS_AND_NORTH_DOWN_COUNCIL
  DONEGAL_COUNTY_COUNCIL_ROADS
  NONE
}

class UnifiedPhotoTriageExtraction {
  scene_summary string @description("Concise factual description of what is visible in the archived photo")
  vehicle_present bool @description("True if a motor vehicle or registration plate is visible")
  plate_text_raw string? @description("Raw visible registration plate characters, or null if none visible")
  plate_format RoadPlateFormat @description("British Isles registration mark format")
  lighting_anomalies RoadLightingAnomalyType[] @description("Observed illegal or hazardous vehicle lighting")
  road_offences RoadHazardOffenceType[] @description("Applicable road-safety hazard classifications")
  civic_defects CivicInfrastructureDefectType[] @description("Visible municipal or utility public-safety hazards such as torn-open electricity boxes or crash-damaged railings")
  suggested_tags string[] @description("Concise snake_case tags suggested for human confirmation in the triage workbench")
  recommended_municipal_target MunicipalReportingTarget @description("Statutory council or utility authority for any observed civic defect")
  immediate_public_safety_hazard bool @description("True if exposed live electrical equipment, collapsed crash barrier, or active road endangerment is visible")
  analyst_review_required bool @description("Always true — human confirmation required before any report draft")
}

function ExtractUnifiedPhotoAndCivicHazards(
  photo: image,
  gps_locality: string,
  capture_timestamp_utc: string
) -> UnifiedPhotoTriageExtraction {
  client Primary
  prompt #"
    You are a local zero-egress British Isles road-safety and civic-infrastructure triage analyst.
    Inspect this archived photograph captured at {{ capture_timestamp_utc }} in {{ gps_locality }}.

    {{ photo }}

    Extract:
    1. Any visible vehicle registration plate characters verbatim (never invent unseen characters) and any illegal lighting or road-safety hazards.
    2. Any visible civic or utility infrastructure defects requiring council or utility attention — specifically torn-open electricity street boxes/pillars (ESB Networks in ROI / NIE Networks in NI), crash-damaged pedestrian railings or road barriers (Galway City Council / DfI Roads nidirect / Belfast City Council / Ards & North Down), obscured speed signs, or carriageway hazards.
    3. Suggested snake_case tags for rapid human-in-the-loop confirmation. Always set `analyst_review_required: true`.

    {{ ctx.output_format }}
  "#
}
