"""Dynamic Workflow (/run-workflow): Parallel audit & hydration check of all 7 Deep Research case studies.

Run in Antigravity via:
    /run-workflow Run docs/examples/antigravity/workflows/hydrate_deep_research_case_studies.py

Fans out across all 7 Deep Research case-study pipelines in parallel on `flash_lite`
(Gemini 4 Hydrogen) to verify DLT sources, Pydantic v2 structured schemas (`schemas_src/`), DuckLake targets, and
`sruth/*` boundary isolation, then aggregates a single health table.
"""

from pathlib import Path

CASE_STUDIES = [
    {
        "slug": "instagram_vlm_5nation_politics",
        "title": "Ad-Free Instagram VLM & 5-Nation 14-Party Leadership Timeline",
        "paths": [
            "dlt_sources/official_media/instagram_adfree_collector.py",
            "schemas_src/extractors/processing.py",
            "sruth/cianchosaint/dlt_sources/cianchosaint/politicians/british_isles_party_hydrator.py",
            "sruth/cianchosaint/dlt_sources/cianchosaint/bipp_v2/reform_uk_accountability.py",
        ],
    },
    {
        "slug": "psni_all_island_road_harm",
        "title": "PSNI & All-Island Road-Harm Bi-Temporal Pipeline (GTA VI Window)",
        "paths": [
            "sruth/cianchosaint/dlt_sources/road_safety/psni_all_island_road_harm.py",
        ],
    },
    {
        "slug": "hmgcc_apple_gemma4_forensics",
        "title": "HMGCC CH-2026-001 Road-Forensics & Apple Edge Gemma 4",
        "paths": [
            "sruth/cianchosaint/dlt_sources/road_safety/multi_jurisdiction_road_ontology.py",
            "schemas_src/extractors/sruth.py",
        ],
    },
    {
        "slug": "ni_full_lifecycle_education",
        "title": "Northern Ireland Full-Lifecycle Education (Stages A-D + Directed Time)",
        "paths": [
            "dlt_sources/british_isles/northern_ireland/education/ni_full_lifecycle_sources.py",
            "schemas_src/extractors/british_isles.py",
        ],
    },
    {
        "slug": "tuatha_curriculum_media_bridge",
        "title": "Tuatha Graphic Novel & Animation Curriculum Mapping (shippable=false)",
        "paths": [
            "dlt_sources/tuatha_media_intel/curriculum_media_bridge.py",
            "schemas_src/extractors/tuatha.py",
        ],
    },
    {
        "slug": "bonneagar_music_isrc_navidrome",
        "title": "Bonneagar Navidrome/Beets Stack & Gemma 4 Vision Screenshot-to-ISRC",
        "paths": [
            "dlt_sources/api_sources/music_screenshot_isrc_pipeline.py",
            "schemas_src/extractors/processing.py",
            "bonneagar/stacks/navidrome/compose.yaml",
        ],
    },
    {
        "slug": "leabharlann_transnational_politics",
        "title": "Read-Only Leabharlann Transnational Politics & Legal Pluralism",
        "paths": [
            "sruth/ciandlithe/dlt_sources/transnational_political_corpus.py",
            "schemas_src/extractors/sruth.py",
        ],
    },
    {
        "slug": "platform_ux_stock_temporal_graph",
        "title": "Bi-Temporal Stock, Software-Update Docs, Captive UX & ICD-11 6B41 Trauma De-Entrapment Graph",
        "paths": [
            "dlt_sources/platform_ux_temporal_graph.py",
            "dlt_sources/gdpr_app_takeout_self_audit.py",
            "agents/meaisinfhoghlaim/memory/platform_ux_temporal_graph_sync.py",
            "meaisinfhoghlaim/nlp/dating_and_ephemeral_ux_audit.py",
            "cocoindex_flows/local/platform_ux_temporal_indexing.py",
        ],
    },
]

CASE_STUDY_SCHEMA = {
    "type": "object",
    "properties": {
        "slug": {"type": "string"},
        "files_present": {"type": "integer"},
        "files_expected": {"type": "integer"},
        "policy_violations": {"type": "array", "items": {"type": "string"}},
        "status": {"type": "string", "enum": ["pass", "warn", "fail"]},
        "summary": {"type": "string"},
    },
    "required": [
        "slug",
        "files_present",
        "files_expected",
        "policy_violations",
        "status",
        "summary",
    ],
}

phase("Discover 7 Deep Research case-study surfaces")
root = Path(WORKSPACES[0]) if WORKSPACES else Path.cwd()
log(f"Auditing {len(CASE_STUDIES)} Deep Research case-study pipelines under {root}")

phase("Parallel read-only conformance check (Hydrogen / flash_lite)")


def make_case_study_agent(cs: dict):
    paths_str = "\n".join(f"- `{p}`" for p in cs["paths"])
    prompt = f"""Audit the `{cs['slug']}` Deep Research case-study pipeline ({cs['title']}) read-only:
Expected files:
{paths_str}

Verify:
1. All expected files exist and are non-empty.
2. No retired provider strings (`opencode.json`, `llama-swap`, `op://`) or hardcoded model strings outside MODEL_REGISTRY.
3. Strict `sruth/*` isolation and zero writes to `leabharlann/`.
Return the structured JSON verdict.
"""
    return agent(
        prompt=prompt,
        schema=CASE_STUDY_SCHEMA,
        role=f"Verify {cs['slug']}",
        type_name="research",
        model="flash_lite",
    )


results = await parallel(CASE_STUDIES, make_case_study_agent)

phase("Aggregate case-study hydration audit")
for r in results:
    print(
        f"[{r['status'].upper()}] {r['slug']}: "
        f"{r['files_present']}/{r['files_expected']} files, "
        f"violations={len(r['policy_violations'])} — {r['summary']}"
    )
