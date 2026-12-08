import marimo

__generated_with = "0.14.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import json
    from pathlib import Path

    import marimo as mo

    repo_root = Path(__file__).resolve().parents[2]
    ingest_dir = repo_root / "stedding" / "ingest_queue" / "comics"
    captures_dir = Path("/Users/cianmacandeisigh/dev/stedding/comic_captures")
    return captures_dir, ingest_dir, json, mo, repo_root


@app.cell
def _(captures_dir, ingest_dir, json, mo):
    captures_jsonl = ingest_dir / "media_comics_captures.jsonl"
    catalog_jsonl = ingest_dir / "media_comics_series_catalog.jsonl"
    tuatha_jsonl = ingest_dir / "media_comics_tuatha_descriptors.jsonl"

    rows = (
        [json.loads(line) for line in captures_jsonl.read_text().splitlines() if line.strip()]
        if captures_jsonl.is_file()
        else []
    )
    catalog = (
        [json.loads(line) for line in catalog_jsonl.read_text().splitlines() if line.strip()]
        if catalog_jsonl.is_file()
        else []
    )
    tuatha = (
        [json.loads(line) for line in tuatha_jsonl.read_text().splitlines() if line.strip()]
        if tuatha_jsonl.is_file()
        else []
    )
    raw_count = (
        len([p for p in captures_dir.iterdir() if p.is_file()])
        if captures_dir.is_dir()
        else 0
    )

    mo.md(
        f"""
        # Comic Scholarship, Stack Bridge & Tuatha Media-Intel Explorer

        - **Capture Corpus (`/stedding/comic_captures`)**: `{raw_count}` chronological reader captures
        - **Hydrated Captures (`media_comics_captures`)**: `{len(rows)}` (`provenance_shippable = False` enforced)
        - **Reconciled Series (`media_comics_series_catalog`)**: `{len(catalog)}`
        - **Tuatha MMO Descriptors (`media_comics_tuatha_descriptors`)**: `{len(tuatha)}`
        - **Connected Stack**: Issuarr (`http://127.0.0.1:8090`) · Codex (`http://127.0.0.1:9810`)
        """
    )
    return catalog, rows, tuatha


@app.cell
def _(catalog, mo):
    mo.ui.table(catalog, label="Reconciled Comic Series & Issuarr / Codex Status") if catalog else mo.md("_Run `mise run data:hydrate:comics` to populate series catalog._")
    return


@app.cell
def _(json, mo, rows):
    palette_cards = []
    for r in rows[:12]:
        swatches = json.loads(r.get("dominant_hex_json", "[]"))
        chips = " ".join(
            f"`{hx}`" for hx in swatches
        )
        palette_cards.append(
            f"- **{r.get('capture_filename')}** (`{r.get('reading_session_id')}`) → "
            f"**{r.get('series_title')}** ({r.get('publisher')}) · "
            f"Art: *{r.get('penciler') or '—'}* / Color: *{r.get('colorist') or '—'}* · "
            f"Palette: {chips}"
        )
    mo.md("### Sampled Captures & Colorist Hex Swatches\n" + "\n".join(palette_cards)) if palette_cards else mo.md("")
    return


if __name__ == "__main__":
    app.run()
