## ADDED Requirements

### Requirement: TitanHQ-Standard Email, DNSSEC, DoH, and Spectral Lateralisation Verification
Cianchosaint SHALL verify email ingress (`SPF`, `DKIM` `Ed25519`/`RSA>=2048`, `DMARC`, Punycode/homoglyph anti-spoofing), `DNSSEC`/`DoH` transport, Benjamini–Hochberg FDR DNS-tunneling anomalies, and `CS4423`/`MP491` micro-segmentation ($R_{\text{eff}} < 1$) across all 8 British Isles policing and intelligence fleets.

#### Scenario: Spoofed Punycode or weaponised attachment email is quarantined with zero lateral pivot
- **WHEN** `verify_email_ingress_and_anti_phishing` inspects a message spoofing an agency domain or carrying an unverified/macro-enabled attachment
- **THEN** the message is quarantined with `allow_intranet_smb_or_ad_pivot == False` and `human_review_required == True`

#### Scenario: DNSSEC downgrade and high-entropy DNS tunneling are flagged by BH-FDR
- **WHEN** `audit_dnssec_doh_and_covert_exfiltration` evaluates plaintext UDP/53 fallback or high-entropy encoded subdomain queries
- **THEN** `DNSSEC`/`DoH` policy violations and Benjamini–Hochberg FDR tunneling anomalies are deterministically reported offline

#### Scenario: Segmented station topology suppresses lateralisation below epidemic threshold
- **WHEN** `evaluate_network_lateralisation_and_epidemic_threshold` compares a flat legacy VLAN against a Zero-Trust segmented Cianchosaint topology
- **THEN** the segmented graph achieves $R_{\text{eff}} < 1.0$ and strictly reduces worst-case compromise blast radius

### Requirement: All-Island Twin-City Station, 5G, Weather, and Steep-Hill Road-Physics Comparator
Cianchosaint SHALL provide an offline, licence-gated (`assert_dataset_allowed`), zero-PII (`assert_h3_only_no_pii`) comparator pairing Galway City (`Mill Street Garda Station` / `Shantalla Road`) against Bangor, Co. Down (`Bangor Police Station` / `A21 Conlig`) and sizing an air-gapped Apple Silicon (`:8888` Gemma 4) station SOC via `MP307` Erlang-C $M/M/c$ queueing.

#### Scenario: Steep downhill wet and icy stopping physics and measurement crosswalks compute deterministically
- **WHEN** `evaluate_shantalla_cookes_corner_and_conlig_physics` and `compare_roi_and_ni_measurement_and_5g_systems` execute offline with `USE_LOCAL_SCRAPES=true`
- **THEN** stopping distances, amber dilemma zones (`ROI_DIRECT_RED_TO_GREEN` vs `UK_NI_RED_AMBER_2S`), Nilsson fatal-risk multipliers, and licence-checked `met.ie` / `Met Office` / `ComReg` / `Ofcom` crosswalks are returned on `H3_HEXAGON` cells with zero PII

#### Scenario: Single Apple Silicon laptop sustains air-gapped station SOC telemetry triage
- **WHEN** `evaluate_twin_station_cyber_rf_and_apple_silicon_soc` models station-scale RF, 5G `SUCI -> 2G`, Evil-Twin Wi-Fi, email, DNSSEC, and Stroom alert streams on local Gemma 4 (`:8888`)
- **THEN** $M/M/c$ utilization satisfies $\rho < 1.0$ with `allow_cloud_egress == False`

### Requirement: Tier-3 UK–Ireland Subsea 4-Layer Threat Taxonomy, Electrical Grid, PSN Migration, and Schematics
Cianchosaint SHALL expose an allowlisted, `H3_HEXAGON`-scoped Tier-3 DLT source and 4 deterministic `CT537`/`CT511`/`CT861` + UoG Mathematics SVG schematics covering subsea cables (4 attack layers), UK–NI–ROI–EU electrical interconnectors (`MA378` `PCHIP`), Cameron-era `PSN` -> Zero-Trust evolution, data-centre/5G HRV risk, and Phase-2 Google/Apple whitepaper hooks.

#### Scenario: Four Tier-3 infrastructure resources pass OSINT allowlist and H3 zero-PII checks
- **WHEN** `uk_ireland_subsea_energy_5g_grid_source()` materializes offline and `lint_license.py` scans `sruth/cianchosaint`
- **THEN** all 4 resources yield custody-hashed `H3_HEXAGON` records with 0 `lint_license.py` violations

#### Scenario: Four formal CT537, CT511, CT861, and UoG Mathematics SVGs generate cleanly
- **WHEN** `scripts/docs/generate_cianchosaint_3tier_schematics_svgs.py` executes
- **THEN** 4 well-formed SVG files exist under `docs/assets/schematics/cianchosaint/` and are linked in `sruth/cianchosaint/README.md`

### Requirement: Phase-2 Google UK and Apple UK/Cork Whitepaper Bottleneck Resolution Audit
Cianchosaint SHALL deterministically evaluate how Google UK/Ireland and Apple UK/Cork security whitepapers, silicon patents, and sovereign Cianchosaint guardrails resolve all 5 British Isles 3-tier cyber bottlenecks (`BN_01`..`BN_05`) across 7 `H3_HEXAGON` R&D hubs with zero standing backdoors and zero cloud egress.

#### Scenario: Five 3-tier cyber bottlenecks achieve quantified risk reduction with zero standing backdoors
- **WHEN** `evaluate_google_apple_whitepaper_bottleneck_resolutions` executes offline
- **THEN** all 7 British-Isles R&D hubs project onto `H3_HEXAGON` cells, all 5 bottlenecks achieve `> 80%` relative risk reduction, and `standing_carrier_or_cloud_backdoor_keys == 0`

