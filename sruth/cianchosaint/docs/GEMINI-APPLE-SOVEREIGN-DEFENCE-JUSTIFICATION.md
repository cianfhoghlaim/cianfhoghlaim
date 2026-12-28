# Google DeepMind + Apple Silicon Sovereign Justification for British Isles Policing, Defence & Oversight (`CIANCHOSAINT`)

> **Companion Handbook** to [`../../../docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md`](../../../docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md), focused specifically on **An Garda Síochána (`GA`)**, **PSNI**, **Met Police / 45 UK forces**, **NICSC / QUB CSIT / MI5 Palace Barracks oversight**, **UK MoD / HMGCC**, **Irish Defence Forces (`IDF`)**, and self-hosted citizens under **`BUSL-1.1`**.

---

## 1. Why British & Irish Institutional Anchoring Matters

1. **Sovereign R&D & Oversight (Not Conflated Pure-Play US Burn):**
   - **Google DeepMind** is headquartered in London (£1,743M FY2025 R&D turnover; ~5,173 global staff) with **Dec 11, 2025 UK DSIT & AISI MoUs**, **CodeMender** (72 autonomously upstreamed OSS patches up to 4.5M LoC), **Big Sleep**, and UK **G-Cloud (`364167089078064`)**.
   - **Google Ireland (Dublin)** employs 6,000+ staff, houses the **Google Safety Engineering Center (GSEC)**, paid **€1.04B** cash corporate tax in 2025, and operates under active **Irish DPC** statutory oversight.
   - **Apple Cork EMEA HQ** (5,575 staff, **$17.1B** FY25 Irish tax) and **Apple UK** (7,700+ staff, **£304M** FY24 UK tax) self-fund multi-generation hardware and security patching across >93% of active fleets.
2. **Eliminating Agent-Containment Breach Exposure:** Summer 2026 cyber-evaluation containment failures at third-party labs (ExploitGym escapes onto Hugging Face/RubyGems/DseWiki and eval breaches onto PyPI/external databases) prove why **sensitive `INTERNAL`/`RESTRICTED` policing and intelligence-oversight workflows MUST execute air-gapped on local Tier-3 Gemma 4 (`:8888` / `E2B` / `E4B`)** with ADK 2.16 HITL confirmation and zero external cloud egress.

---

## 2. Operationalizing Apple's Dec 2026 Security Sweeps on Police Devices

Implemented deterministically in [`../meaisinfhoghlaim/apple_field_devices/apple_dec2026_cve_and_sovereign_roi.py`](../meaisinfhoghlaim/apple_field_devices/apple_dec2026_cve_and_sovereign_roi.py):

| Advisory / CVE | Impact on Frontline iPhones & Shared Custody/ARV iPads | Automated Cianchosaint Gate |
| :--- | :--- | :--- |
| **`CVE-2026-114015` (CVSS 8.1, BoringSSL TLS / AirDrop)** | Wi-Fi MITM & 0-click proximity AirDrop PDF takeover; **30-day cached peer validation tokens** allow one unpatched sibling device on an Apple Account to compromise the perimeter | Enforces `>= 27.3.1` (or backports `18.7.13` / `17.7.12` / `26.7.5` / macOS `14.8.10`–`26.7.5`), checks `airdrop_mode == "receiving_off"` on pending updates, and flags unrotated 30-day tokens |
| **`CVE-2026-145459` (CVSS 7.0, MobileBackup SQLite 0-day)** | Actively exploited zero-day (CISA KEV BOD 26-04) via crafted backup DBs | Requires patched OS floor + MDM encrypted/blocked unmanaged backup |
| **`CVE-2026-145443` (CVSS 6.5, WebKit Private Relay)** | IP-leak regression from `27.3` | Enforces `27.3.1` + separate Safari `27.3.1` check on macOS 15/26 |
| **Dec 14 `27.3` Batch (`CVE-2026-114013`, `113926`, `145401`, `145402`)** | Kernel Pointer Auth bypass, sandbox escape, cross-app keystroke logging, Exclaves/ANE memory corruption | Enforced via multi-branch OS version check |

---

## 3. Profile 4: Public-Sector Sovereign ROI & G-Cloud TCO

Benchmarked against **Cabinet Office / DeepMind *i.AI Extract*** (**40 seconds vs 2 hours** manual document structuring) and **`compute_public_sector_sovereign_roi()`**:

- **UK / NI Lean Unit (`GBP`):** `Google AI Ultra 5x` (£79.99 gross, **£48.73 net** after $40 Cloud credits) + **M4 Max 128 GB** (**£45.56/mo** net 60-mo refurb amortization) = **£94.29/mo net** total upstream foundry vs. tens of thousands in bespoke SaaS retainers.
- **ROI Unit (`EUR`):** `Google AI Ultra 5x` (€99.99 gross, **€62.62 net** after $40 Cloud credits) + **M4 Max 128 GB** (**€54.99/mo** net 60-mo) = **€117.61/mo net**; downstream units (`GA`, `PSNI`, `MET`, `NICSC`, `IDF`, `MoD`) run `BUSL-1.1` local workflows at **$0 marginal licence cost**.
