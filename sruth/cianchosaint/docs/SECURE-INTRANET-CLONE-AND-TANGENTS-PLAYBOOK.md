# Secure Intranet Private-Clone & Self-Directed Agency Tangents Playbook

> **Audience:** An Garda Síochána (GNCCB / SDU), PSNI (Centralized Digital Intelligence Team / District Units), Metropolitan Police & 43 E&W Forces, Police Scotland, Ministry of Defence Police (`MDP`), MI5 (incl. Palace Barracks NI), GCHQ, NCA, HMGCC, JIO, and Irish Defence Forces (`J2` / CIS).  
> **Licence:** `BUSL-1.1 v2` (British-Isles public-sector bodies only).  
> **Companion CLI:** [`../scripts/intranet_airgap_bootstrap.py`](../scripts/intranet_airgap_bootstrap.py) · **OpenSpec:** [`2026-12-28-cianchosaint-intranet-deficits-and-tangents-v1`](../../../openspec/changes/2026-12-28-cianchosaint-intranet-deficits-and-tangents-v1/proposal.md)

---

## §1 — Why Agencies Clone Onto Their Own Secure Intranet

Public OSINT pipelines can run in Zone A (`ClearanceScope.PUBLIC`) with Google AI Ultra (`gemini-4-carbon`/`neon`/`hydrogen`). However, **operational policing, statutory platform production requests, active stalking/SPO dossiers, seized chat exports, and internal device/RF forensics** (`INTERNAL` / `RESTRICTED`) MUST run on an **agency-owned, zero-egress secure intranet** (e.g., PNN/OSPREY, PSNI isolated VLAN, Garda PULSE-adjacent lab, or HMGCC high-side enclave) using **local Sovereign Gemma 4** (`26B-A4B`, `E4B`, `E2B`) and embedded SQLite WAL / DuckDB storage.

Cloning privately lets each force:
1. Keep internal endpoints, DPIA IDs, and casework strictly inside its own accreditation boundary.
2. Build force-specific workflows (**"improvement tangents"**) without exposing internal operational priorities on public GitHub.
3. Reuse common British-Isles statutory gates, sanitizers, and Bailo/Gaffer/Stroom governance out of the box.

---

## §2 — Air-Gap / Data-Diode Transfer & Bootstrap Runbook

1. **Generate a Transfer Bill of Materials** on a connected staging box:
   ```bash
   python3 sruth/cianchosaint/scripts/intranet_airgap_bootstrap.py \
     export-bundle-manifest --output /tmp/cianchosaint_airgap_bom.json
   ```
2. **Bundle the Git Repository** (zero live GitHub connection required inside the intranet):
   ```bash
   git bundle create cianchosaint-intranet.bundle main
   # Inside the intranet Forgejo / GitLab mirror:
   git clone cianchosaint-intranet.bundle cianchosaint-private
   ```
3. **Prepare Offline Python Wheelhouse & Local GGUF Weights**:
   - Export locked deps via `uv export --no-hashes` and mirror `.whl` files into `./wheelhouse/`.
   - Transfer verified SHA-256 GGUF/MLX weights for `gemma-4-26b-a4b-it-gguf`, `gemma-4-e4b-it-4bit`, `gemma-4-e2b-it-4bit`, and `embeddinggemma-2-768d`.
4. **Drop Cloud SaaS Stacks**: Replace `motherduck`, external `github`, and external Gemini API calls with local embedded DuckDB/DuckLake + Garage S3 + `DurableIntranetCaseStore` (SQLite WAL) + `unsloth-serve-gemma4` + `bailo` + `gaffer` + `stroom`.
5. **Configure Zero-Egress Environment & Enterprise Root CA**:
   ```bash
   export INTRANET_AIRGAP_MODE=1
   export CIANCHOSAINT_INTRANET_DB_PATH="/srv/vault/intranet_cases.sqlite3"
   export SSL_CERT_FILE="/etc/pki/agency-root-ca.pem"
   unset MOTHERDUCK_TOKEN
   python3 sruth/cianchosaint/scripts/intranet_airgap_bootstrap.py verify-airgap --wheelhouse ./wheelhouse
   ```

---

## §3 — Private Endpoint Isolation (`intranet_sources_overlay.yaml`)

**Never add internal hostnames (`.pnn.police.uk`, `.psni.local`, `.garda.intranet`, `.mod.uk`) to the public `osint_allowlist.yaml`.** Keep them in a gitignored `intranet_sources_overlay.yaml` inside your private clone and validate before every deployment:

```bash
python3 sruth/cianchosaint/scripts/intranet_airgap_bootstrap.py \
  validate-overlay --overlay ./intranet_sources_overlay.yaml
```

Required invariants enforced by `validate-overlay`:
- `licence_posture: "BUSL-1.1-v2-british-isles"`
- `external_egress_allowed: false`
- Every source carries `source_id`, `https://` `endpoint_url`, British-Isles `jurisdiction`, `clearance_scope`, and `dpia_ref`.

---

## §4 — Building Your Own Self-Directed Agency Improvement Tangents

Run the offline scaffolder on your private intranet clone to generate a complete, governance-compliant tangent skeleton:

```bash
python3 sruth/cianchosaint/scripts/intranet_airgap_bootstrap.py scaffold-tangent \
  --agency psni \
  --tangent-name spo_multilocus_triage \
  --jurisdiction NI \
  --clearance RESTRICTED \
  --output-dir ./tangents/psni_spo_multilocus_triage
```

This emits:
1. `openspec/changes/<date>-<agency>-<tangent>-v1/` (`proposal.md`, `tasks.md`, `specs/<tangent>/spec.md`)
2. `schemas_src/<tangent>_extraction.baml` (pinned exclusively to local `UnslothGemma4`)
3. `dlt_sources/<agency>_<tangent>.py` (reads `intranet_sources_overlay.yaml`, never public allowlist)
4. `tools/<agency>_<tangent>_tool.py` (`auto_submitted: False`, `human_review_required: True`, `allow_cloud_egress: False`)
5. `tests/test_<agency>_<tangent>.py` + `intranet_sources_overlay.example.yaml`

### Four Ready-to-Build Agency Tangent Blueprints

> **Zero-Code CNI Drop-In:** Staff without Python skills can drop plain CSV/YAML asset lists (ports, railways, electricity, water, gas, oil, 5G telecoms) directly into `build_protective_situational_atlas()` — see [`case-study/epicentre-cascade-5g-mast-and-cni-protective-atlas-case-studies.md`](case-study/epicentre-cascade-5g-mast-and-cni-protective-atlas-case-studies.md).

| Agency | Tangent Idea | Core Existing Modules Reused |
| :--- | :--- | :--- |
| **PSNI (Centralized Digital Intelligence Team)** | Repeat multi-locus stalking SPO & McCullough-compliant Level-1 OSINT audit pack | `build_multi_locus_spo_dossier()`, `DurableIntranetCaseStore` (5x5x5 NIM), `GafferBuslAndSubJudiceGate` |
| **An Garda Síochána (GNCCB / SDU)** | EU e-Evidence `(EU) 2023/1543` 10-day/8-hour EPO & NCSC Ireland cyber-incident correlation | `draft_lawful_platform_production_dossier(jurisdiction="IE")`, `query_oversight_and_devolved_sources("IE")` |
| **Met Police / Police Scotland** | Two-Stage Group-Topology warrant scoping & seized HTML chat-export sanitization | `stratify_group_topology_rings()`, `sanitize_suspect_chat_export()`, `query_oversight_and_devolved_sources("SC")` |
| **HMGCC / MoD Police (`MDP`)** | Counterfeit/implanted hardware X-ray & RF/certificate perimeter anomaly triage | `triage_counterfeit_or_implanted_device()`, `analyze_nearby_device_certs_and_rf()`, `BailoApprovalWorkflow` |

---

## §5 — Optional Clean-Room Back-Porting Across Forces

When a force builds a **generic, non-sensitive** improvement (e.g., a better HTML sanitizer regex or statutory checklist update) that benefits other British-Isles agencies:
1. Strip `intranet_sources_overlay.yaml`, SQLite databases, and case fixtures completely.
2. Run `audit_spreadsheet_or_csv_for_hidden_pii()` on any tabular artefact (PSNI-2023 prevention).
3. Run `python3 sruth/cianchosaint/scripts/lint_license.py` and confirm zero internal hostnames or `stedding/` references remain.
