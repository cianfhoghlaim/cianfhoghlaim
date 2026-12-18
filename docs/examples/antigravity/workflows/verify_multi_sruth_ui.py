"""Antigravity `/run-workflow` multi-pillar UI & staging Lakehouse verification script.

Fans out 5 parallel Hydrogen (`flash_lite`) agents across the 5 pillars of
`cianfhoghlaim-nua` to verify JSON contracts, British Isles / Tri-Jurisdiction
coverage, GEMINI.md Rule #2 zero-vault boundaries, and chunk budgets.

Invoke in Antigravity:
    /run-workflow Run docs/examples/antigravity/workflows/verify_multi_sruth_ui.py
"""

PILLARS = [
    ("infra_agentic", "web/apps/cianfhoghlaim-nua/src/components/architecture/InteractivePlatformExplorer.tsx", "/api/bonneagar/two-node"),
    ("cianfhoghlaim_8_isles", "web/apps/cianfhoghlaim-nua/src/routes/education.tsx", "/api/curriculum/british-isles/overview"),
    ("cianchosaint_tri_jur", "web/apps/cianfhoghlaim-nua/routes/(researcher)/cianchosaint.tsx", "/api/sruth/cianchosaint/hmgcc-case-study"),
    ("ciancheiltis_8_langs", "web/apps/cianfhoghlaim-nua/src/routes/ciancheiltis.tsx", "/api/sruth/ciancheiltis/overview"),
    ("ciandlithe_tri_jur", "web/apps/cianfhoghlaim-nua/routes/(researcher)/ciandlithe.tsx", "/api/sruth/ciandlithe/public-statutes"),
]

results = parallel([
    agent(
        role=f"Verify {name}",
        model="flash_lite",
        prompt=(
            f"Audit {path} and its edge/staging JSON contract ({endpoint}) in "
            f"web/apps/cianfhoghlaim-nua/worker/edge-worker.ts and scripts/generate-edge-showcase-snapshot.ts. "
            f"Verify: (1) zero private vault leaks (dlithe_vault/chosaint_vault/identity), "
            f"(2) all required jurisdictions/vernaculars are represented, and "
            f"(3) graceful rendering in edge-snapshot mode. Return concise JSON."
        ),
    )
    for name, path, endpoint in PILLARS
])

finish({"pillars_audited": len(results), "results": results})
