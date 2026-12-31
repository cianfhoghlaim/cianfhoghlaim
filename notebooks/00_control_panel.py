# /// script
# requires-python = ">=3.12"
# dependencies = ["marimo>=0.20.0", "duckdb>=1.2.0", "pandas", "pyyaml"]
# ///

"""Cianfhoghlaim Deployment Control Panel — 8-tab reactive marimo workbench.

Reads from and writes to `deployment-choice.yaml` via
`notebooks._shared.schema` and surfaces live Bonneagar stacks, Two-Node
`arm1-oci` (11-service ClickHouse-Free Lakehouse) + `bunchloch` Apple Silicon
health, and `observability.*_runs` DuckLake lineage via
`observability.hitl_ops_service`.

Run with:
    uv run marimo edit notebooks/00_control_panel.py --port 2718
"""

import marimo

__generated_with = "0.23.13"
app = marimo.App(width="full", app_title="Cianfhoghlaim Control Panel")


@app.cell
def imports():
    import sys
    from pathlib import Path

    import marimo as mo
    import pandas as pd

    repo_root = Path(__file__).resolve().parent.parent
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    if str(repo_root / "notebooks" / "_shared") not in sys.path:
        sys.path.insert(0, str(repo_root / "notebooks" / "_shared"))

    from db import connect_md
    from meaisinfhoghlaim.models import MODEL_REGISTRY, filter_models
    from observability.hitl_ops_service import (
        get_architecture_topology_and_explanations,
        get_bonneagar_and_lakehouse_status,
        get_lakehouse_and_observability_snapshot,
    )
    from schema import (
        deployment_choice_path,
        list_structured_classes,
        list_cocoindex_apps,
        list_dlt_sources,
        read_deployment_choice,
        schema_introspect_full,
        write_deployment_choice,
    )

    return (
        MODEL_REGISTRY,
        connect_md,
        deployment_choice_path,
        filter_models,
        get_architecture_topology_and_explanations,
        get_bonneagar_and_lakehouse_status,
        get_lakehouse_and_observability_snapshot,
        list_structured_classes,
        list_cocoindex_apps,
        list_dlt_sources,
        mo,
        pd,
        read_deployment_choice,
        schema_introspect_full,
        write_deployment_choice,
    )


@app.cell
def load_state(MODEL_REGISTRY, read_deployment_choice):
    all_model_entries = list(MODEL_REGISTRY.entries())
    state = read_deployment_choice()
    if not state:
        state = {
            "version": 1,
            "enabled_models": {e.key: e.available for e in all_model_entries},
            "enabled_pipelines": {},
            "enabled_datasets": {},
            "enabled_stacks": {},
            "monitoring": {"registry_audit": True, "structured_ts_codegen": True},
        }
    return all_model_entries, state


@app.cell
def tab_models_cell(all_model_entries, filter_models, mo, pd, state, write_deployment_choice):
    families = (
        "ocr_vision",
        "text_llm",
        "embedder",
        "rerank",
        "image_gen",
        "voice",
        "translation",
        "decision_system1",
        "tabular_fm",
    )
    family_checkboxes = {}
    for fam in families:
        fam_entries = filter_models(fam)
        family_checkboxes[fam] = mo.ui.multiselect(
            options=[e.key for e in fam_entries],
            value=[
                k
                for k, v in state.get("enabled_models", {}).items()
                if v and k in {e.key for e in fam_entries}
            ],
            label=f"{fam} ({len(fam_entries)})",
        )

    def _save_models(_: object) -> None:
        selected = {k for cb in family_checkboxes.values() for k in cb.value}
        updated = dict(state)
        updated["enabled_models"] = {e.key: (e.key in selected) for e in all_model_entries}
        write_deployment_choice(updated)

    save_models_btn = mo.ui.button(
        label="Save Models to deployment-choice.yaml",
        kind="success",
        on_click=_save_models,
    )
    models_df = pd.DataFrame(
        [
            {
                "enabled": state.get("enabled_models", {}).get(e.key, e.available),
                "key": e.key,
                "family": e.family,
                "role": e.role,
                "backend": e.backend,
                "available": e.available,
            }
            for e in all_model_entries
        ]
    )
    tab_models_view = mo.vstack(
        [
            mo.md(f"## 1. Models ({len(all_model_entries)} entries across 7 families)"),
            mo.hstack([family_checkboxes[f] for f in families[:4]], wrap=True),
            mo.hstack([family_checkboxes[f] for f in families[4:]], wrap=True),
            save_models_btn,
            mo.ui.table(models_df, selection=None),
        ]
    )
    return (tab_models_view,)


@app.cell
def tab_pipelines_cell(
    list_cocoindex_apps,
    list_dlt_sources,
    mo,
    pd,
    state,
    write_deployment_choice,
):
    dlt_rows = list_dlt_sources()
    coco_rows = list_cocoindex_apps()
    dlt_names = sorted({r["source_name"] for r in dlt_rows})
    coco_names = sorted({r["app_name"] for r in coco_rows if r.get("app_name")})

    dlt_checkbox = mo.ui.multiselect(
        options=dlt_names[:200],
        value=[k for k, v in state.get("enabled_pipelines", {}).items() if v and k in set(dlt_names[:200])],
        label=f"Enabled DLT sources ({len(dlt_names)} total)",
    )
    coco_checkbox = mo.ui.multiselect(
        options=coco_names[:200],
        value=[k for k, v in state.get("enabled_pipelines", {}).items() if v and k in set(coco_names[:200])],
        label=f"Enabled CocoIndex Apps ({len(coco_names)} total)",
    )

    def _save_pipelines(_: object) -> None:
        updated = dict(state)
        enabled = dict(updated.get("enabled_pipelines", {}))
        for k in dlt_names[:200]:
            enabled[k] = k in set(dlt_checkbox.value)
        for k in coco_names[:200]:
            enabled[k] = k in set(coco_checkbox.value)
        updated["enabled_pipelines"] = enabled
        write_deployment_choice(updated)

    save_pipelines_btn = mo.ui.button(
        label="Save Pipelines to deployment-choice.yaml",
        kind="success",
        on_click=_save_pipelines,
    )
    tab_pipelines_view = mo.vstack(
        [
            mo.md(
                f"## 2. Pipelines\n- **DLT sources**: {len(dlt_rows)}\n- **CocoIndex Apps**: {len(coco_rows)}"
            ),
            dlt_checkbox,
            coco_checkbox,
            save_pipelines_btn,
            mo.ui.table(pd.DataFrame(dlt_rows[:100]), selection=None),
        ]
    )
    return (tab_pipelines_view,)


@app.cell
def tab_datasets_cell(connect_md, mo, pd, schema_introspect_full):
    try:
        conn = connect_md()
    except Exception:
        conn = None
    rows = schema_introspect_full(conn)
    df = pd.DataFrame(rows[:250]) if rows else pd.DataFrame([{"schema_name": "none", "table_name": "no tables", "source": "metadata"}])
    by_source = pd.DataFrame(rows)["source"].value_counts().to_dict() if rows else {}
    tab_datasets_view = mo.vstack(
        [
            mo.md(
                f"## 3. Datasets (Read-Only)\n"
                f"- **DuckDB**: {by_source.get('duckdb', 0)} cols | "
                f"**LanceDB**: {by_source.get('lance', 0)} mounts | "
                f"**Pydantic v2**: {by_source.get('structured', 0)} classes"
            ),
            mo.ui.table(df, selection=None),
        ]
    )
    return (tab_datasets_view,)


@app.cell
def tab_stacks_cell(get_bonneagar_and_lakehouse_status, mo, pd, state, write_deployment_choice):
    infra = get_bonneagar_and_lakehouse_status(include_live_docker=False)
    stacks = infra.get("stacks", [])
    stack_names = [s["stack_name"] for s in stacks]

    stack_checkbox = mo.ui.multiselect(
        options=stack_names,
        value=[s["stack_name"] for s in stacks if s.get("enabled")],
        label=f"Enabled bonneagar stacks ({len(stack_names)} discovered)",
    )

    def _save_stacks(_: object) -> None:
        selected = set(stack_checkbox.value)
        updated = dict(state)
        updated["enabled_stacks"] = {name: (name in selected) for name in stack_names}
        write_deployment_choice(updated)

    save_stacks_btn = mo.ui.button(
        label="Save Stacks to deployment-choice.yaml",
        kind="success",
        on_click=_save_stacks,
    )
    lh_df = pd.DataFrame(infra.get("lakehouse_services", []))
    stacks_df = pd.DataFrame(
        [
            {
                "stack": s["stack_name"],
                "enabled": s["enabled"],
                "gold_standard": s["gold_standard"],
                "port": s.get("port") or "-",
                "category": s.get("category") or "-",
            }
            for s in stacks
        ]
    )
    tab_stacks_view = mo.vstack(
        [
            mo.md(
                f"## 4. Bonneagar Stacks & 16-Service Lakehouse\n"
                f"Discovered **{len(stacks)}** stacks in `bonneagar/stacks/` "
                f"(core lakehouse probes: **{sum(1 for r in infra.get('lakehouse_services', []) if r.get('up'))}/{len(infra.get('lakehouse_services', []))} UP**)."
            ),
            mo.ui.table(lh_df, selection=None),
            stack_checkbox,
            save_stacks_btn,
            mo.ui.table(stacks_df, selection=None),
        ]
    )
    return (tab_stacks_view,)


@app.cell
def tab_registry_cell(all_model_entries, filter_models, list_structured_classes, mo, pd):
    fam_rows = []
    for _fam in ("ocr_vision", "text_llm", "embedder", "rerank", "image_gen", "voice", "translation"):
        entries = filter_models(_fam)
        available = sum(1 for e in entries if e.available)
        fam_rows.append({"family": _fam, "total": len(entries), "available": available, "deprecated": len(entries) - available})
    tab_registry_view = mo.vstack(
        [
            mo.md(
                f"## 5. Centralized Registry & Pydantic v2\n"
                f"- **MODEL_REGISTRY**: {len(all_model_entries)} entries\n"
                f"- **Pydantic v2 classes**: {len(list_structured_classes())}\n"
                f"- Run `mise run lint:registry --strict` for drift checks."
            ),
            mo.ui.table(pd.DataFrame(fam_rows), selection=None),
        ]
    )
    return (tab_registry_view,)


@app.cell
def tab_codeolas_cell(mo, pd):
    from pathlib import Path as _Path
    import duckdb as _duckdb

    db = _Path("stedding/codeolas/tracker.duckdb")
    if not db.is_file():
        tab_codeolas_view = mo.md("## 6. Códeolas Source Tracker\nNo `stedding/codeolas/tracker.duckdb` found. Run `mise run codeolas:sync`.")
    else:
        con = _duckdb.connect(str(db), read_only=True)
        try:
            recent = con.execute(
                "SELECT domain, source_id, kind, headline, CAST(detected_at AS VARCHAR) AS detected_at "
                "FROM codeolas.changes ORDER BY detected_at DESC LIMIT 25"
            ).df()
        finally:
            con.close()
        tab_codeolas_view = mo.vstack([mo.md("## 6. Códeolas Source Tracker"), mo.ui.table(recent, selection=None)])
    return (tab_codeolas_view,)


@app.cell
def tab_workflows_cell(mo, pd):
    import json
    from dlt_sources.bonneagar.interactive_workflows import collect_interactive_workflows

    wf_rows = collect_interactive_workflows(check_services=False)
    wf_df = pd.DataFrame(
        [
            {
                "workflow_id": r["workflow_id"],
                "privacy_tier": r["privacy_tier"],
                "ready": "YES" if r["ready"] else "WARN",
                "files": r["total_landed_files"],
                "adk_app": r["adk_app"] or "-",
                "mise_tasks": ", ".join(json.loads(r["mise_tasks_json"])[:2]) or "-",
            }
            for r in wf_rows
        ]
    )
    tab_workflows_view = mo.vstack([mo.md("## 7. Interactive Operator Workflows"), mo.ui.table(wf_df, selection=None)])
    return (tab_workflows_view,)


@app.cell
def tab_observability_cell(
    get_architecture_topology_and_explanations,
    get_lakehouse_and_observability_snapshot,
    mo,
    pd,
):
    snap = get_lakehouse_and_observability_snapshot()
    topo = get_architecture_topology_and_explanations()
    runs = snap.get("observability_runs", {})
    fp_df = pd.DataFrame(runs.get("file_processing_runs", []))
    mc_df = pd.DataFrame(runs.get("media_capture_runs", []))
    ev_df = pd.DataFrame(runs.get("evaluation_runs", []))
    planes_df = pd.DataFrame(
        [
            {
                "plane": p["title"],
                "probes_up": f"{sum(1 for pr in p['probes'] if pr['up'])}/{len(p['probes'])}",
                "cli": p["cli"],
            }
            for p in topo.get("planes", [])
        ]
    )
    tab_observability_view = mo.vstack(
        [
            mo.md(
                "## 8. Observability, DuckLake Lineage & Architecture Planes\n"
                f"HITL approved counts: `{snap.get('hitl_counts', {})}`"
            ),
            mo.ui.table(planes_df, selection=None),
            mo.md("### Recent `observability.file_processing_runs`"),
            mo.ui.table(fp_df, selection=None) if not fp_df.empty else mo.md("_No file processing runs recorded yet._"),
            mo.md("### Recent `observability.media_capture_runs`"),
            mo.ui.table(mc_df, selection=None) if not mc_df.empty else mo.md("_No media capture runs recorded yet._"),
            mo.md("### Recent `observability.evaluation_runs`"),
            mo.ui.table(ev_df, selection=None) if not ev_df.empty else mo.md("_No evaluation runs recorded yet._"),
        ]
    )
    return (tab_observability_view,)


@app.cell
def render_tabs(
    deployment_choice_path,
    mo,
    tab_codeolas_view,
    tab_datasets_view,
    tab_models_view,
    tab_observability_view,
    tab_pipelines_view,
    tab_registry_view,
    tab_stacks_view,
    tab_workflows_view,
):
    mo.vstack(
        [
            mo.md(
                f"# Cianfhoghlaim Deployment Control Panel\n"
                f"State file: `{deployment_choice_path()}` | Shared with Web `/ops` (`:3087`) and HITL Workbench (`notebooks/00_hitl_workbench.py`)."
            ),
            mo.ui.tabs(
                {
                    "1. Models": tab_models_view,
                    "2. Pipelines": tab_pipelines_view,
                    "3. Datasets": tab_datasets_view,
                    "4. Stacks & Lakehouse": tab_stacks_view,
                    "5. Registry": tab_registry_view,
                    "6. Códeolas": tab_codeolas_view,
                    "7. Workflows": tab_workflows_view,
                    "8. Observability & Lineage": tab_observability_view,
                }
            ),
        ]
    )
    return


if __name__ == "__main__":
    app.run()
