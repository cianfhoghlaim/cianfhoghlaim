# Case Study 1: Tri-Jurisdictional (`IE` · `EN` · `NI`) Cryptocurrency Fraud, Offshore VASP Pooling, Signal-Group Predation & Lawful Seizure Chain

> **Scope & Legal Boundary (`BUSL-1.1`)**: Documents the **public statutory framework** governing how policing and asset-recovery bodies in the **Republic of Ireland (`IE`)**, **England (`EN` / E&W)**, and **Northern Ireland (`NI`)** investigate offshore VASP regulatory arbitrage, intermediary wallet pooling, pump-and-dump signal networks, and fragile recursive DeFi leverage. CIANCHOSAINT's public mode strictly terminates at **Stage 0** (allowlisted OSINT preservation & non-auto-submitting drafts; zero Person-of-Interest surveillance).

---

## 1. Strategic Context

- **Regulatory Arbitrage & Offshore Routing**: As documented in the workspace's political-finance & illicit-crypto research, actors routinely route digital assets through low-friction foreign VASP registries using **pooled intermediary wallets** and **smurfing** (splitting transfers below reporting thresholds) to obscure beneficial ownership.
- **High-Control Signal Networks & DeFi Fragility**: Encrypted Telegram/Discord "signal" channels combine front-running pump-and-dump schemes, pig-butchering social engineering, and extremist fundraising. On-chain recursive leverage positions (e.g. Health Factor `1.12` at `9×` leverage) collapse rapidly when collateral drops `~10.7%` or bank off-ramps are frozen.
- **Cross-Border Enforcement Asymmetry (`IE` vs `EN` / `NI`)**: Post-Brexit, UK civil judgments no longer travel automatically to EU Member States, whereas **Republic of Ireland** judgments benefit from **Brussels I Recast** and **EU e-Evidence European Production Orders (Reg (EU) 2023/1543, Aug 2026)**.

---

## 2. Tri-Jurisdictional Stage 0–7 Statutory Chain

| Stage | Republic of Ireland (`IE`) | England (`EN` / E&W) | Northern Ireland (`NI`) |
| :--- | :--- | :--- | :--- |
| **0 — Public OSINT** | Allowlisted Central Bank of Ireland, Courts.ie, Garda notices; SHA-256 CBOR custody seal. | Allowlisted FCA Crypto Register/Warnings, Electoral Commission, NCA, OFSI. | Allowlisted PSNI, NI OCTF, NICSC, FCA UK-wide regime. |
| **1 — VASP / Off-Ramp Identification** | Central Bank of Ireland (**MiCA Reg 2023/1114**, **TFR Reg 2023/1113**), *CJA (ML/TF) Acts 2010–2021*. | **FSMA 2023**, **MLR 2017** (Travel Rule), HMRC / Electoral Commission liaison. | UK-wide **FCA / MLR 2017** + NI↔IE land-border cash/VASP coordination. |
| **2 — Preservation & Production** | **EU e-Evidence Reg (EU) 2023/1543** (EPOs, 10-day / 8-hour emergency) to EU legal reps. | **IPA 2016 Part 3** (OCDA), **Crime (OPO) Act 2019** (UK–US Data Access). | **IPA 2016 Part 3**, **Crime (OPO) Act 2019**, **McCullough Review** controls. |
| **3 — Device & Key Seizure** | *CJA (Misc Provisions) Act 1997 s.10*, *Criminal Justice Act 2011 s.15* (electronic records/keys). | *PACE 1984 s.8/19/20*, *RIPA 2000 s.49* decryption notice. | *PACE (NI) Order 1989 Art. 10/20–22*, *RIPA 2000 s.49*. |
| **4 — Crypto Freezing / Confiscation** | **CAB** — *Proceeds of Crime Acts 1996–2016*. | **ECCTA 2023** + *POCA 2002 Parts 2 & 5* (wallet freezing orders). | **ECCTA 2023** + *POCA 2002 Part 4* (NI). |
| **5 — Cross-Border Sharing** | *CJA (Mutual Assistance) Act 2008* + **March 2026 Cork UK–IE Summit MoU**. | **UK–EU TCA Part III**. | **PSNI–Garda Cross-Border Strategy 2025–2027** + **March 2026 Cork Summit MoU**. |

---

## 3. Runnable Offline Example (CIANCHOSAINT)

```python
from sruth.cianchosaint.agents.cianchosaint.tools.crypto_cyber_forensics import (
    evaluate_defi_liquidation_fragility,
    lookup_tri_jurisdiction_crypto_statutes,
)

# 1. Compute tri-jurisdictional statutory gateways (PUBLIC read, OSINT ceiling)
gateways = lookup_tri_jurisdiction_crypto_statutes(
    scenario="offshore VASP wallet pooling with cross-border NI/ROI off-ramp",
    jurisdictions=("ie", "en", "ni"),
)
print(gateways["jurisdictions"].keys())

# 2. Quantify recursive DeFi liquidation fragility (HF = (Collateral * LT) / Debt)
risk = evaluate_defi_liquidation_fragility(
    collateral_value=750_000.0,
    liquidation_threshold=0.896,
    total_debt=600_000.0,
    leverage_multiple=9.0,
)
print(risk)  # {'health_factor': 1.12, 'risk_band': 'CRITICAL', 'collateral_drop_to_liquidation_pct': 10.71, ...}
```
