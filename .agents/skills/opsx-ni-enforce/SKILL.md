---
name: opsx-ni-enforce
description: Zero-egress OpenSpec verification, MCHP lexical firewall lint, EHR Probity Fork, and Bangor cluster pipeline execution for Northern Ireland primary-care and DDA 1995 redress (BLIP-NI-2026-014).
---

# Skill: `/opsx-ni-enforce`

1. Verify zero-egress boundary: confirm no cloud LLM API calls target `stedding/dlithe_vault/` or `/Volumes/CianVault`.
2. Verify NI statutory fidelity: NEVER cite GB `Equality Act 2010`, NHS England ICBs, or DWP instruments on Northern Ireland claims.
3. Run deterministic checks:
   - `uv run pytest -c sruth/ciandlithe/pyproject.toml --import-mode=importlib sruth/ciandlithe/tests/test_phase9_bangor_ni_healthcare_redress.py`
   - `uv run python -m sruth.ciandlithe.case_studies.vault_cli --stage mchp-lint --draft-file <path> --forum FORUM_PRACTICE_MCHP_STAGE1_2`
4. Run offline local Bangor cluster refresh inside `stedding/`:
   - `vault_cli --stage intake` (rescues extensionless `belfast_road`)
   - `vault_cli --stage sync-gdoc`
   - `vault_cli --stage merge-gdocs`
   - `vault_cli --stage bangor-forensics`
   - `vault_cli --stage build-bangor-packs`
