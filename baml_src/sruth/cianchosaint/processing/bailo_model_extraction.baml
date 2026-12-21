// CIANCHOSAINT: BAML extraction schema for the GCHQ Bailo ML model registry.
//
// Routes through the canonical 3-tier `Primary` client chain in `baml_src/clients.baml`.

class BailoModel {
  model_id string @description("Canonical `<provider>/<model_name>` identifier")
  provider string @description("Serving provider slug, e.g. 'google_ai_ultra', 'vertex_ai', 'unsloth_studio'")
  model_name string @description("Model identifier, e.g. 'gemini-4-neon-aistudio', 'gemma-4-26b-a4b'")
  version string @description("Semantic or date version tag")
  tier string @description("Routing tier: '1_primary', '2', '3', or '4_last_resort'")
  approver string @description("Approving governance role or reviewer ID")
  audit_trail_id string @description("Audit trail identifier prefixed with 'bailo-audit-'")
  access_control_read string[] @description("Authorized reader groups (must include 'cianchosaint-l4')")
  access_control_write string[] @description("Authorized writer groups (must include 'cianchosaint-l4')")
  provenance_repo string @description("Source repository URI")
  provenance_image string @description("Container or artifact digest")
  licence string @description("Model & artifact licence identifier")
  approval_state string @description("Governance state: 'approved', 'pending', or 'rejected'")
  osint_ceiling_enforced bool @description("Always true per OSINT governance ceiling")
  licence_posture string @description("Applicable licence posture string")
  analyst_review_required bool @description("True whenever approval_state != 'approved' or manual review is required")
}

function ExtractBailoModel(input: string) -> BailoModel {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the structured Bailo ML model registry record (`BailoModel`) from the following Bailo REST API response or governance manifest.

    Rules:
    - `model_id` MUST follow `<provider>/<model_name>` (e.g. `google_ai_ultra/gemini-4-neon-aistudio`, `vertex_ai/gemini-3.5-flash`, `unsloth_studio/gemma-4-26b-a4b`).
    - `tier` MUST be one of: `1_primary`, `2`, `3`, `4_last_resort`.
    - `audit_trail_id` MUST be prefixed with `bailo-audit-` (e.g. `bailo-audit-unsloth_studio-gemma-4-26b-a4b-v1.0`).
    - `access_control_read` and `access_control_write` MUST include `cianchosaint-l4`.
    - Flag any non-`approved` `approval_state` with `analyst_review_required = true`, and enforce `osint_ceiling_enforced = true`.

    {{ ctx.output_format }}

    BAILO INPUT:
    {{ input }}
  "#
}
