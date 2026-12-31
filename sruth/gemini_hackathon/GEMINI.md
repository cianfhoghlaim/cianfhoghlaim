# `sruth/gemini_hackathon` — Public Agentic Studios & Equivalency Showcases Flow

## Scope & Intent
- Public-facing Gradio studios, HuggingFace Spaces demos, Pedagogy Overlay, and Cross-Jurisdiction Curriculum Equivalency Graph showcases built for Gemini & Google ADK demonstrations.
- Heavy local demo datasets and cached weights symlink to `../../stedding/gemini_hackathon_data` and `../../stedding/huggingface/gemini_hackathon_models`.

## Boundaries & Contracts
- **Canonical Substrate**: Consume NCCE / BIEP v3 curriculum extractions and LanceDB vector stores from root `schemas_src` and `cocoindex_flows/` rather than duplicating standalone `.py` subject trees.
- **No cross-`sruth` imports**: Do not import directly from `sruth/{cianchosaint,ciancheiltis,ciandlithe,tuatha}`; share jurisdictional theming tokens via root `packages/theming` (`cianfhoghlaim.theming`).
- **Model Routing**: Default to AI Studio Gemini → Vertex AI Gemini → Local Unsloth Gemma 4 (`MODEL_REGISTRY` / `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py`).
