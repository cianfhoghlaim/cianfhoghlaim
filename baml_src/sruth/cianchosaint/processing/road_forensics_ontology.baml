// BAML Schema: HMGCC CH-2026-001 Multi-Jurisdictional Road Forensics Ontology
//
// Air-gapped local Gemma 4 E4B / 26B-A4B primary when invoked on `stedding/`
// photos (`build_baml_client_registry(source_path=...)`).

enum RoadForensicsJurisdiction {
  IE_GALWAY
  NI_BELFAST
  EN_LONDON
  CROSS_BORDER_ALL_ISLAND
}

class RoadForensicsObservation {
  jurisdiction RoadForensicsJurisdiction
  plate_format_class string @description("e.g. '520x111_car_standard', '228x178_motorcycle_rear', 'obscured_or_non_compliant'")
  estimated_speed_kmh float? @description("Kinematic velocity estimate from 3-photo sequence if computed")
  applicable_speed_limit_kmh int? @description("e.g. 30 for Galway 2026 urban bye-laws")
  tyre_or_modification_flags string[] @description("Observed tyre tread/cord or illegal vehicle modification indicators")
  statutory_references string[] @description("Applicable road traffic statutes or bye-laws")
  confidence float
  osint_ceiling_enforced bool
  analyst_review_required bool
}

function ExtractRoadForensicsObservation(
  scene_description: string,
  jurisdiction_hint: string
) -> RoadForensicsObservation {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract a conservative, court-ready `RoadForensicsObservation` from the forensic
    field report below. Always set `osint_ceiling_enforced = true` and
    `analyst_review_required = true`. Do not invent plate numbers or speeds not present.

    {{ ctx.output_format }}

    jurisdiction_hint: {{ jurisdiction_hint }}
    scene_description: {{ scene_description }}
  "#
}
