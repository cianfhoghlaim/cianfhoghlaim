// CIANCHOSAINT — OpenMined-Inspired Federated Datasite Governance BAML Schemas.
//
// Enforces British-Isles BUSL-1.1 OSINT ceiling, statutory basis citations,
// privacy-budget accounting, and mandatory human analyst review for all
// cross-national (IE <-> NI <-> EN) federated data sharing and FedRAG outputs.

class FederatedDataSharingProposal {
  proposal_id string
  owner_org string
  requester_org string
  jurisdictions string[]
  statutory_basis string
  operation string @description("One of: count, mean, sum, histogram, cosine_topk, linear_gradient_step")
  min_cohort_size int @description("Must be >= 5 for k-anonymity protection")
  clearance_scope string @description("public | internal | restricted")
  osint_ceiling_enforced bool @description("Must be true under BUSL-1.1")
  analyst_review_required bool @description("Must be true before Private Twin execution")
}

class DatasitePrivacyRiskAssessment {
  datasite_id string
  asset_id string
  epsilon_spent float
  max_epsilon float
  delta float
  aggregation_strategy string @description("fedavg | trimmed_mean | multi_krum")
  byzantine_resilience_verified bool
  reidentification_risk string @description("LOW | MEDIUM | HIGH")
  blocking_issues string[]
}

class CrossNationalFedRAGSynthesis {
  query string
  consulted_orgs string[]
  effective_clearance_scope string @description("Most restrictive scope across contributing peers")
  allow_cloud_egress bool @description("Must be false whenever effective_clearance_scope != public")
  custody_merkle_root string
  summary string
  cited_sources string[]
  statutory_caveats string[]
  analyst_review_required bool
}

function ExtractFederatedSharingProposal(raw_brief: string) -> FederatedDataSharingProposal {
  client Primary
  prompt #"
    Extract a structured cross-national federated data sharing proposal from the brief below.
    Always set osint_ceiling_enforced = true and analyst_review_required = true.
    Ensure min_cohort_size >= 5.

    Brief:
    {{ raw_brief }}

    {{ ctx.output_format }}
  "#
}

function AssessDatasitePrivacyRisk(telemetry_json: string) -> DatasitePrivacyRiskAssessment {
  client Primary
  prompt #"
    Assess differential privacy budget compliance and Byzantine resilience for the
    federated Datasite training telemetry below. Flag any epsilon overrun or missing
    robust aggregation rule as a blocking issue.

    Telemetry:
    {{ telemetry_json }}

    {{ ctx.output_format }}
  "#
}
