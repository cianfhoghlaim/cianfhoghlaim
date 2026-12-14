# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo>=0.13.0",
# ]
# ///
"""Step 08 — Pangolin Zero-Trust Gateway & Hugging Face Spaces CI/CD."""

import marimo

__generated_with_marimo__ = "0.13.0"
app = marimo.App(width="full")

TUTORIAL_STEP = {
    "step": 8,
    "slug": "pangolin_zero_trust_and_hf_spaces",
    "title": "08 — Pangolin Zero-Trust & HF Spaces",
    "prev_notebook": "07_a2ui_portfolio_and_soulbound_x402.py",
    "next_notebook": None,
}


@app.cell
def _imports():
    from pathlib import Path

    import marimo as mo

    return Path, mo


@app.cell
def _header(mo):
    mo.md(
        """
        # Step 08: Pangolin Zero-Trust & Reusable HF Spaces CI/CD

        In the final step of the tutorial we close the deployment loop:
        1. **Pangolin Zero-Trust** (`ai.cianfhoghlaim.ie`) isolates self-hosted services and Infisical/Locket secrets.
        2. **`.github/workflows/spaces-sync.yml`** publishes `gradio`, `docker`, and `static` Spaces via `workflow_call`.
        3. **`scripts/ci/publish_hf_space.py --dry-run`** enforces zero-secret and zero-`stedding/` preflight before any upload.
        """
    )
    return


@app.cell
def _sdk_selector(mo):
    sdk_picker = mo.ui.dropdown(
        options=["gradio", "docker", "static"],
        value="gradio",
        label="Preview reusable workflow_call snippet for SDK",
    )
    sdk_picker
    return (sdk_picker,)


@app.cell
def _workflow_snippet(Path, mo, sdk_picker):
    repo_root = Path(__file__).resolve().parents[2]
    workflow_exists = (repo_root / ".github" / "workflows" / "spaces-sync.yml").is_file()
    cli_exists = (repo_root / "scripts" / "ci" / "publish_hf_space.py").is_file()

    snippet = f"""jobs:
  publish-space:
    uses: ./.github/workflows/spaces-sync.yml
    with:
      space_dir: spaces/an_scrudu
      space_slug: an-scrudu
      sdk: {sdk_picker.value}
      dry_run: true
    secrets: inherit
"""
    mo.vstack(
        [
            mo.md(
                f"**Workflow present:** `{workflow_exists}` | **Publisher CLI present:** `{cli_exists}`\n\n"
                f"```yaml\n{snippet}```"
            ),
            mo.md(
                """
                ### Where to Go Next
                - Run offline preflight: `python scripts/ci/publish_hf_space.py --space-dir spaces/an_scrudu --space-slug an-scrudu --sdk gradio --dry-run`
                - Explore domain notebooks in `notebooks/lc/`, `notebooks/gcse/`, and `notebooks/dashboards/`.
                """
            ),
        ]
    )
    return


@app.cell
def _nav_footer(mo):
    mo.md(
        """
        ---
        **Previous:** `07_a2ui_portfolio_and_soulbound_x402.py` | **Tutorial complete (8 / 8)**
        """
    )
    return


if __name__ == "__main__":
    app.run()
