// =============================================================================
// BAML context: crypto_cyber_forensics_extraction.baml
//
// CIANCHOSAINT — Tri-jurisdictional (IE · EN · NI) cryptocurrency regulation,
// smart-contract security audit, and threat-typology extraction schemas.
//
// Anchored to:
//   - March 2026 Cork UK–Ireland Summit MoU & PSNI–Garda Cross-Border Strategy
//   - MI5 Palace Barracks / NICSC / QUB CSIT Cyber-AI Hub
//   - 7 smart-contract vulnerability classes used in Cianchosaint security audits
//   - EU MiCA (Reg 2023/1114), TFR (Reg 2023/1113), ECCTA 2023, POCA 2002,
//     Irish CJA (ML/TF) Acts 2010–2021, Proceeds of Crime Acts 1996–2016
//
// All dossiers strictly enforce:
//   - osint_ceiling_enforced = true
//   - licence_posture = "BUSL-1.1 (British-Isles-only)"
//   - analyst_review_required = true
// =============================================================================

enum CryptoForensicsJurisdiction {
  IE
  EN
  NI
  CROSS_BORDER_CTA @alias("cross_border_cta")
}

enum CryptoRegulatorCode {
  CENTRAL_BANK_IE
  FCA_UK
  OFSI_UK
  ELECTORAL_COMMISSION_UK
  GARDA_CAB
  NCA_UK
  PSNI_OCTF
}

enum SmartContractVulnClass {
  MISSING_ACCESS_CONTROL
  SIGNATURE_REPLAY
  ASSEMBLY_ECRECOVER_MALLEABILITY
  UNBOUNDED_LOOP_DOS
  HARDCODED_KEY_OR_SEED
  UNVALIDATED_CBOR_OR_ABI
  CONTROL_PLANE_OR_TEE_TRUST
}

class CryptoRegulatoryNotice {
  notice_id                string
  jurisdiction             CryptoForensicsJurisdiction
  regulator                CryptoRegulatorCode
  title                    string
  source_url               string
  vasp_or_casp_names       string[] @description("Named corporate entities/VASPs from public regulatory notices only")
  statutory_citations      string[] @description("e.g. MiCA Reg (EU) 2023/1114, ECCTA 2023, POCA 2002, CJA 2010-2021")
  arbitrage_indicators     string[] @description("Offshore VASP routing, wallet pooling, smurfing, unregistered promotion")
  osint_ceiling_enforced   bool @description("Always True")
  licence_posture          string @description("Always 'BUSL-1.1 (British-Isles-only)'")
  analyst_review_required  bool @description("Always True")
  @@stream.done
}

class SmartContractVulnFinding {
  vuln_class               SmartContractVulnClass
  severity                 string @description("CRITICAL | HIGH | MEDIUM | LOW")
  location_hint            string
  evidence_excerpt         string
  remediation              string
}

class SmartContractSecurityAudit {
  audit_id                 string
  contract_name            string
  findings                 SmartContractVulnFinding[]
  uses_eip712              bool
  uses_pqc_ready_agility   bool
  osint_ceiling_enforced   bool @description("Always True")
  licence_posture          string @description("Always 'BUSL-1.1 (British-Isles-only)'")
  analyst_review_required  bool @description("Always True")
  @@stream.done
}

class CryptoSignalThreatDossier {
  dossier_id               string
  jurisdiction             CryptoForensicsJurisdiction
  typology_labels          string[] @description("e.g. pump_and_dump, pig_butchering, offshore_vasp_pooling, extremist_fundraising")
  defi_protocols_mentioned string[]
  health_factor_noted      float?
  leverage_multiple_noted  float?
  statutory_gateways       string[] @description("Applicable IE / EN / NI lawful Stage 0-7 gateways")
  osint_ceiling_enforced   bool @description("Always True")
  licence_posture          string @description("Always 'BUSL-1.1 (British-Isles-only)'")
  analyst_review_required  bool @description("Always True")
  @@stream.done
}

function ExtractCryptoRegulatoryNotice(
  input: string,
  jurisdiction: string
) -> CryptoRegulatoryNotice {
  client Primary
  prompt #"
    {{ _.role("user") }}
    You are a British Isles public-sector OSINT analyst working under BUSL-1.1 (CIANCHOSAINT edition).
    Extract a structured `CryptoRegulatoryNotice` strictly from the public official input below.

    Jurisdiction context: {{ jurisdiction }}

    Rules:
    - Do NOT invent facts, entities, or statutory sections not present in the input.
    - Always set `osint_ceiling_enforced = true`, `licence_posture = "BUSL-1.1 (British-Isles-only)"`,
      and `analyst_review_required = true`.

    Input:
    ---
    {{ input }}

    {{ ctx.output_format }}
  "#
}

function ExtractSmartContractSecurityAudit(
  contract_source: string,
  contract_name: string
) -> SmartContractSecurityAudit {
  client Primary
  prompt #"
    {{ _.role("user") }}
    You are a British Isles defensive cybersecurity engineer auditing smart-contract source code
    for educational / investigative awareness (non-financial, OSINT-only).

    Contract: {{ contract_name }}
    Check specifically for these 7 vulnerability classes:
    1. MISSING_ACCESS_CONTROL
    2. SIGNATURE_REPLAY
    3. ASSEMBLY_ECRECOVER_MALLEABILITY
    4. UNBOUNDED_LOOP_DOS
    5. HARDCODED_KEY_OR_SEED
    6. UNVALIDATED_CBOR_OR_ABI
    7. CONTROL_PLANE_OR_TEE_TRUST

    Always set `osint_ceiling_enforced = true`, `licence_posture = "BUSL-1.1 (British-Isles-only)"`,
    and `analyst_review_required = true`.

    Source:
    ---
    {{ contract_source }}

    {{ ctx.output_format }}
  "#
}

function ExtractCryptoSignalThreatDossier(
  input: string,
  jurisdiction: string
) -> CryptoSignalThreatDossier {
  client Primary
  prompt #"
    {{ _.role("user") }}
    You are a British Isles public-sector financial-crime & cyber analyst.
    Extract only publicly observable OSINT typology indicators, DeFi fragility metrics, and
    lawful Stage 0-7 statutory gateways for jurisdiction {{ jurisdiction }}.

    Rules:
    - Never emit private Person-of-Interest (PoI) data.
    - Always set `osint_ceiling_enforced = true`, `licence_posture = "BUSL-1.1 (British-Isles-only)"`,
      and `analyst_review_required = true`.

    Input:
    ---
    {{ input }}

    {{ ctx.output_format }}
  "#
}
