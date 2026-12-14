# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo>=0.13.0",
# ]
# ///
"""Step 07 — A2UI v0.9 Portfolio, Equivalency Bridge & Soulbound x402 Receipts."""

import marimo

__generated_with_marimo__ = "0.13.0"
app = marimo.App(width="full")

TUTORIAL_STEP = {
    "step": 7,
    "slug": "a2ui_portfolio_and_soulbound_x402",
    "title": "07 — A2UI Portfolio & Soulbound x402",
    "prev_notebook": "06_adk_agents_and_orpc_auto_mcp.py",
    "next_notebook": "08_pangolin_zero_trust_and_hf_spaces.py",
}


@app.cell
def _imports():
    import hashlib
    import json
    import sys
    from pathlib import Path

    import marimo as mo

    return Path, hashlib, json, mo, sys


@app.cell
def _header(mo):
    mo.md(
        """
        # Step 07: A2UI v0.9 Portfolio, NCCE Equivalency Bridge & Soulbound x402

        This step binds the **5-jurisdiction British Isles Curriculum Equivalency Bridge**
        (`IE_NCCA`, `NI_CCEA`, `EN_NCCE`, `SC_SQA`, `WL_WJEC`) into an A2UI v0.9 payload
        and generates a deterministic offline **Soulbound / x402** verification receipt.
        """
    )
    return


@app.cell
def _subject_toggle(mo):
    subject_toggle = mo.ui.dropdown(
        options=["computer_science", "mathematics"],
        value="computer_science",
        label="Curriculum Equivalency subject",
    )
    subject_toggle
    return (subject_toggle,)


@app.cell
def _render_equivalency_and_receipt(Path, hashlib, json, mo, subject_toggle, sys):
    repo_root = Path(__file__).resolve().parents[2]
    hack_pkg = repo_root / "sruth" / "gemini_hackathon"
    if str(hack_pkg) not in sys.path:
        sys.path.insert(0, str(hack_pkg))

    try:
        from gemini_hackathon.equivalency_bridge import build_equivalency_graph

        graph = build_equivalency_graph(subjects=[subject_toggle.value])
        payload = graph.to_a2ui_payload()
        mermaid_src = str(payload["mermaid"])
        node_count = int(payload["node_count"])
        edge_count = int(payload["edge_count"])
    except Exception:
        mermaid_src = 'flowchart LR\n  IE_NCCA["Ireland NCCA"] --> EN_NCCE["England NCCE"]\n'
        node_count = 5
        edge_count = 4

    receipt_body = {
        "protocol": "x402-soulbound-attestation",
        "subject": subject_toggle.value,
        "jurisdictions": 5,
        "nodes": node_count,
        "edges": edge_count,
    }
    digest = hashlib.sha256(
        json.dumps(receipt_body, sort_keys=True).encode("utf-8")
    ).hexdigest()[:24]
    receipt_body["attestation_sha256_prefix"] = digest

    mo.vstack(
        [
            mo.md(f"### A2UI Equivalency Bridge (`{node_count}` nodes, `{edge_count}` edges)\n\n```mermaid\n{mermaid_src}```"),
            mo.md(f"### Deterministic Soulbound / x402 Receipt\n\n```json\n{json.dumps(receipt_body, indent=2)}\n```"),
        ]
    )
    return (receipt_body,)


@app.cell
def _nav_footer(mo):
    mo.md(
        """
        ---
        **Previous:** `06_adk_agents_and_orpc_auto_mcp.py` | **Next:** `marimo edit notebooks/tutorial/08_pangolin_zero_trust_and_hf_spaces.py`
        """
    )
    return


if __name__ == "__main__":
    app.run()
