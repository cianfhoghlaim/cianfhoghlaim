// CIANCHOSAINT — Intranational British Isles Cyber Defence, Multimodal Verification
// & Apple Field Device Certificate/RF Spoofing BAML Schemas.
//
// Enforces British-Isles BUSL-1.1 OSINT ceiling and mandatory human analyst review.

class BritishIslesCyberIncidentLesson {
  lesson_id string
  subnation string @description("ie | ni | en | sc | wl | im | je | gg")
  body string
  year int
  attack_class string
  summary string
  preventive_control_ids string[]
  affected_platforms string[]
  source_url string
  osint_ceiling_enforced bool
}

class NearbyDeviceCertRFVerdict {
  device_platform string @description("ios | ipados | macos")
  risk_level string @description("LOW | MEDIUM | HIGH | CRITICAL")
  cert_findings string[]
  wifi_spoofing_findings string[]
  ble_mac_findings string[]
  hmgcc_rf_implant_hint bool
  recommended_local_model string @description("gemma-4-e2b | gemma-4-e4b")
  analyst_review_required bool
}

class MultimodalAuthenticityVerdict {
  modality string @description("image | audio")
  provenance_status string
  synthetic_probability_indicator float
  triage_band string @description("LOW | MEDIUM | HIGH")
  signals string[]
  evidential_notice string
  analyst_review_required bool
}

class RegulatedMultimodalShareReceipt {
  package_id string
  sender_org string
  recipient_org string
  statutory_gateway_id string
  merkle_root_sha256 string
  clearance_scope string
  analyst_review_required bool
}

function ExtractCyberIncidentLesson(raw_text: string) -> BritishIslesCyberIncidentLesson {
  client Primary
  prompt #"
    Extract a structured intranational British Isles cyber-incident lesson and its
    concrete preventive controls from the official public text below.
    Always set osint_ceiling_enforced = true.

    Text:
    {{ raw_text }}

    {{ ctx.output_format }}
  "#
}

function SummarizeNearbyRFAndCertTriage(telemetry_json: string) -> NearbyDeviceCertRFVerdict {
  client Primary
  prompt #"
    Summarize the offline X.509 certificate, Wi-Fi Evil-Twin, BLE, and MAC/OUI spoofing
    telemetry below for a frontline officer on an Apple police device.
    Set analyst_review_required = true.

    Telemetry:
    {{ telemetry_json }}

    {{ ctx.output_format }}
  "#
}
