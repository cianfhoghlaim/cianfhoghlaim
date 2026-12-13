# /// script
# requires-python = ">=3.11"
# dependencies = ["marimo>=0.13.0", "pandas>=2.2.0"]
# ///
"""media_intel_explorer_per_medium — Live Per-Medium Catalogue & CRRA 2000 / S.I. 567/2021 Compliance Explorer."""
import marimo

__generated_with = "0.14.10"
app = marimo.App(width="wide", app_title="Media-Intel Explorer — Per-Medium")


@app.cell
def _setup():
    import marimo as mo
    import pandas as pd

    from agents.adk.tools.media_library import power_descriptor_targets, summary
    from notebooks._shared.subject_notebook_engine import load_anam_media_descriptors

    lib_summary = summary()
    targets = power_descriptor_targets()
    anam_rows = load_anam_media_descriptors()
    return anam_rows, lib_summary, mo, pd, targets


@app.cell
def _display(anam_rows, lib_summary, mo, pd, targets):
    df_targets = pd.DataFrame(targets)
    df_anam = pd.DataFrame(anam_rows)
    mo.vstack(
        [
            mo.md(
                f"# Media-Intel Explorer — Per-Medium Catalogue  \n"
                f"**First-Class Works:** `{lib_summary['first_class']}` · **Retro Homage Tier:** `{lib_summary['artifacts']}` · "
                f"**All `shippable=False`:** `{lib_summary['all_description_only']}`"
            ),
            mo.md("## 1. Registered `MEDIA_LIBRARY` Routing Table (`MODEL_REGISTRY` Resolved)"),
            mo.ui.table(df_targets, page_size=15),
            mo.md("## 2. Extracted `ANAM` Spirit Descriptors (`CRRA 2000` & `S.I. No. 567/2021`)"),
            mo.ui.table(df_anam, page_size=15),
        ]
    )
    return df_anam, df_targets


if __name__ == "__main__":
    app.run()
