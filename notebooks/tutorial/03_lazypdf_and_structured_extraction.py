# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo>=0.13.0",
# ]
# ///
"""Step 03 — LazyPDF Page Chunking & Pydantic v2 Structured Extraction."""

import marimo

__generated_with_marimo__ = "0.13.0"
app = marimo.App(width="full")

TUTORIAL_STEP = {
    "step": 3,
    "slug": "lazypdf_and_structured_extraction",
    "title": "03 — LazyPDF & Pydantic v2 Structured Extraction",
    "prev_notebook": "02_dlt_cache_first_ingestion.py",
    "next_notebook": "04_cocoindex_1_4_incremental_indexing.py",
}


@app.cell
def _imports():
    import json

    import marimo as mo

    return json, mo


@app.cell
def _header(mo):
    mo.md(
        """
        # Step 03: LazyPDF Chunking & Pydantic v2 Structured Extraction

        In Step 03 we convert raw syllabus PDFs into strongly typed bilingual records using:
        1. **LazyPDF** page-window streaming (extracting only pages matching syllabus headings).
        2. **Pydantic v2 + `@structured_extractor`** (`ExtractCurriculumSyllabus`) targeting `gemini-4-neon-aistudio` or local Gemma 4 (`:8888`).
        """
    )
    return


@app.cell
def _subject_selector(mo):
    subject_picker = mo.ui.dropdown(
        options=["computer_science", "mathematics", "gaeilge"],
        value="computer_science",
        label="Select syllabus fixture",
    )
    subject_picker
    return (subject_picker,)


@app.cell
def _structured_preview(json, mo, subject_picker):
    fixtures = {
        "computer_science": {
            "jurisdiction": "IE_NCCA",
            "title_en": "Leaving Certificate Computer Science",
            "title_ga": "Ríomheolaíocht na hArdteistiméireachta",
            "strands": ["Practices and Principles", "Core Concepts", "Applied Learning Tasks (ALT1-ALT4)"],
            "client": "gemini-4-neon-aistudio",
            "offline_fallback": "unsloth/gemma-4-26B-A4B-it-GGUF",
        },
        "mathematics": {
            "jurisdiction": "IE_NCCA",
            "title_en": "Leaving Certificate Mathematics (HL)",
            "title_ga": "Matamaitic na hArdteistiméireachta (AL)",
            "strands": ["Statistics & Probability", "Geometry & Trigonometry", "Number", "Algebra", "Functions & Calculus"],
            "client": "gemini-4-neon-aistudio",
            "offline_fallback": "unsloth/gemma-4-26B-A4B-it-GGUF",
        },
        "gaeilge": {
            "jurisdiction": "IE_NCCA",
            "title_en": "Leaving Certificate Irish (T1 / T2)",
            "title_ga": "Gaeilge na hArdteistiméireachta (T1 / T2)",
            "strands": ["Cumarsáid", "Litríocht", "Feasacht Teanga agus Cultúir"],
            "client": "gemini-4-neon-aistudio",
            "offline_fallback": "unsloth/gemma-4-26B-A4B-it-GGUF",
        },
    }
    payload = fixtures[subject_picker.value]
    mo.md(
        f"### Extracted Structured Payload (`ExtractCurriculumSyllabus`)\n\n"
        f"```json\n{json.dumps(payload, indent=2, ensure_ascii=False)}\n```"
    )
    return (payload,)


@app.cell
def _nav_footer(mo):
    mo.md(
        """
        ---
        **Previous:** `02_dlt_cache_first_ingestion.py` | **Next:** `marimo edit notebooks/tutorial/04_cocoindex_1_4_incremental_indexing.py`
        """
    )
    return


if __name__ == "__main__":
    app.run()
