# /// script
# requires-python = ">=3.12"
# dependencies = ["marimo>=0.20.0", "duckdb>=1.2.0", "pandas", "sympy"]
# ///

"""Cianfhoghlaim Human-in-the-Loop (HITL) Review Workbench — reactive marimo companion.

Backed by the exact same `observability/hitl_ops_service.py` engine and
`stedding/lakehouse/hitl_reviews.duckdb` store as the React `/hitl` UI (`:3087`).

Run with:
    uv run marimo edit notebooks/00_hitl_workbench.py --port 2718
"""

import marimo

__generated_with = "0.23.13"
app = marimo.App(width="full", app_title="Cianfhoghlaim HITL Review Workbench")


@app.cell
def imports():
    import sys
    from pathlib import Path

    import marimo as mo
    import pandas as pd

    repo_root = Path(__file__).resolve().parent.parent
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from observability.hitl_ops_service import (
        HitlReviewStore,
        compute_anam_delta_e,
        get_hitl_queue,
        preview_caighdean_normalization,
        revalidate_ipad_response,
        seed_hitl_demo_workspace,
    )

    return (
        HitlReviewStore,
        compute_anam_delta_e,
        get_hitl_queue,
        mo,
        pd,
        preview_caighdean_normalization,
        revalidate_ipad_response,
        seed_hitl_demo_workspace,
    )


@app.cell
def header_and_controls(HitlReviewStore, mo, seed_hitl_demo_workspace):
    store = HitlReviewStore()
    seed_btn = mo.ui.button(
        label="Seed Demo Samples (iPad Bilingual PDF + Lineage)",
        kind="success",
        on_click=lambda _: seed_hitl_demo_workspace(),
    )
    counts = store.summary_counts()
    mo.vstack(
        [
            mo.md(
                "# Cianfhoghlaim HITL Review Workbench\n"
                "Interactive human-in-the-loop verification for **Zotero Highlights**, "
                "**iPad Bilingual Leaving Cert Exams**, **Dúchas & HiddenHeritages Seanchló HTR**, "
                "and **Zero-Pixel Media-Intel (`shippable=False`)**.\n\n"
                f"**Approved counts in `stedding/lakehouse/hitl_reviews.duckdb`**: `{counts}`"
            ),
            seed_btn,
        ]
    )
    return (store,)


@app.cell
def domain_queues(get_hitl_queue, mo, pd):
    z_q = get_hitl_queue("zotero", limit=15)["items"]
    i_q = get_hitl_queue("ipad_exams", limit=15)["items"]
    h_q = get_hitl_queue("heritage_htr", limit=15)["items"]
    m_q = get_hitl_queue("media_intel", limit=15)["items"]

    tab_zotero = mo.vstack(
        [
            mo.md(f"### Zotero PDF Highlights ({len(z_q)} queued, read-only `../leabharlann/zotero/`)"),
            mo.ui.table(pd.DataFrame(z_q), selection=None) if z_q else mo.md("_No Zotero highlights queued._"),
        ]
    )
    tab_ipad = mo.vstack(
        [
            mo.md(f"### iPad Handwritten Bilingual LC Exams ({len(i_q)} queued, local Gemma 4 `:8888` only)"),
            mo.ui.table(
                pd.DataFrame([{k: v for k, v in r.items() if not k.endswith("_b64")} for r in i_q]),
                selection=None,
            )
            if i_q
            else mo.md("_No iPad exam pages queued — click Seed Demo Samples above._"),
        ]
    )
    tab_heritage = mo.vstack(
        [
            mo.md(f"### Dúchas & HiddenHeritages Seanchló HTR ({len(h_q)} queued)"),
            mo.ui.table(pd.DataFrame(h_q), selection=None) if h_q else mo.md("_No heritage items queued._"),
        ]
    )
    tab_media = mo.vstack(
        [
            mo.md(f"### Zero-Pixel Media-Intel & ANAM (`shippable=False`, {len(m_q)} queued)"),
            mo.ui.table(pd.DataFrame(m_q), selection=None) if m_q else mo.md("_No media descriptors queued._"),
        ]
    )

    mo.ui.tabs(
        {
            "1. Zotero Highlights": tab_zotero,
            "2. iPad Bilingual LC Exams": tab_ipad,
            "3. Dúchas & HiddenHeritages HTR": tab_heritage,
            "4. Zero-Pixel Media & ANAM": tab_media,
        }
    )
    return


@app.cell
def live_validators_ui(mo):
    math_input = mo.ui.text(value="2*x + 4 = 2*(x + 2)", label="SymPy LaTeX/Algebra Step")
    chem_input = mo.ui.text(value="Na2CO3 + 2HCl -> 2NaCl + H2O + CO2", label="Chemical Equation")
    seanchlo_input = mo.ui.text(value="Bhí sgeul fada ⁊ oidhche dorcha", label="Seanchló Diplomatic Line")
    hex_input = mo.ui.text(value="#2DD4BF, #F59E0B", label="ANAM Palette Hexes (comma-separated)")
    mo.vstack([mo.md("## Live Validators Playground"), math_input, chem_input, seanchlo_input, hex_input])
    return chem_input, hex_input, math_input, seanchlo_input


@app.cell
def live_validators_output(
    chem_input,
    compute_anam_delta_e,
    hex_input,
    math_input,
    mo,
    preview_caighdean_normalization,
    revalidate_ipad_response,
    seanchlo_input,
):
    ipad_val = revalidate_ipad_response(
        subject_slug="chemistry",
        transcript=f"{math_input.value}\n{chem_input.value}",
        latex_steps=[math_input.value] if math_input.value.strip() else [],
        chemical_equations=[chem_input.value] if chem_input.value.strip() else [],
        language_code="ga",
    )
    caigh = preview_caighdean_normalization(seanchlo_input.value)
    hexes = [h.strip() for h in hex_input.value.split(",") if h.strip()]
    delta_e = compute_anam_delta_e(hexes)
    mo.md(
        f"- **iPad SymPy/Chem Validation**: `all_passed={ipad_val['all_passed']}` | `fadas={ipad_val['fada_count']}`\n"
        f"- **Caighdeán Normalisation**: `{caigh['caighdean_text']}` (seanchló chars: `{caigh['seanchlo_char_count']}`)\n"
        f"- **ANAM CIE76 ΔE**: `min_delta_e={delta_e['min_delta_e']}` | `passed_gate={delta_e['passed_gate']}`"
    )
    return


@app.cell
def unified_workbench_analytics(HitlReviewStore, mo):
    SYSTEM1_AUDIT_COLUMNS = (
        "jev_backend",
        "jev_model_version",
        "jev_confidence",
        "jev_prompt_hash",
        "escalation_reason",
    )

    def _sort_by_uncertainty(rows: list[dict]) -> list[dict]:
        """Sort rows ascending by |jev_confidence - 0.50| so uncertain 0.30..0.70 items surface first."""
        def _key(r: dict) -> tuple[int, float]:
            val = r.get("jev_confidence")
            if val is None:
                return (1, 1.0)
            try:
                return (0, abs(float(val) - 0.50))
            except (TypeError, ValueError):
                return (1, 1.0)
        return sorted(rows, key=_key)

    _store = HitlReviewStore()
    _regions = _sort_by_uncertainty(_store.list_region_annotations(limit=50))
    _comparisons = _store.list_model_comparisons(limit=50)
    _photos = _sort_by_uncertainty(_store.list_photo_routing_decisions(limit=50))
    _dr = _store.list_deep_research_verifications(limit=50)
    _has_audit = any(
        any(col in r for col in SYSTEM1_AUDIT_COLUMNS) for r in (*_regions, *_photos)
    )
    mo.vstack(
        [
            mo.md(
                "## Unified 5-Domain Document Workbench Telemetry\n"
                f"- **Region BBox / Transcription Annotations**: `{len(_regions)}` (sorted by uncertainty `|p - 0.50|`)\n"
                f"- **Side-by-Side Model Comparisons**: `{len(_comparisons)}`\n"
                f"- **Apple Photos Routing Gate Decisions**: `{len(_photos)}` (sorted by uncertainty `|p - 0.50|`)\n"
                f"- **Deep Research Citation Verifications**: `{len(_dr)}`\n"
                f"- **System-1 Audit Columns Detected**: `{_has_audit}` (`{', '.join(SYSTEM1_AUDIT_COLUMNS)}`)"
            ),
            mo.ui.tabs(
                {
                    "Region Annotations": mo.ui.table(_regions) if _regions else mo.md("_No region annotations yet._"),
                    "Model A/B Votes": mo.ui.table(_comparisons) if _comparisons else mo.md("_No A/B votes yet._"),
                    "Apple Photos Gate": mo.ui.table(_photos) if _photos else mo.md("_No photo routing decisions yet._"),
                    "Deep Research Citations": mo.ui.table(_dr) if _dr else mo.md("_No citation verifications yet._"),
                }
            ),
        ]
    )
    return


if __name__ == "__main__":
    app.run()
