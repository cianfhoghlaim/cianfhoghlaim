# `notebooks/jupyter/` — 84 Self-Hosted Jupyter Workbooks, Convex Sync & ADK Tooling

> **84 `.ipynb` notebooks converted deterministically from the flat-numbered `notebooks/*.py` fleet via [`scripts/notebooks/marimo_to_jupyter.py`](../../scripts/notebooks/marimo_to_jupyter.py), paired 1:1 with pre-rendered JSON snapshots for Self-Hosted `Convex`, `<JupyterWorkbench />`, and `Google ADK 2.16+`.**

Back to Notebooks Overview: [`../README.md`](../README.md) · Google Colab GPU Curriculum (`00`–`08`): [`../colab/README.md`](../colab/README.md).

---

## 1. End-to-End Jupyter ↔ Bonneagar ↔ Convex ↔ ADK ↔ TanStack Integration

```mermaid
flowchart LR
    NB["notebooks/jupyter/*.ipynb\n(84 Workbooks + jupyter_patterns.py)"] --> JUP["bonneagar/stacks/jupyter (:8889)\njupyter.cianfhoghlaim.ie\n(TinyAuth v5.2 + Pocket ID v3 Passkeys)"]
    NB --> SNAP["84 JSON Snapshots + manifest.json\npublic/notebooks/jupyter/"]
    SNAP --> CVX["Self-Hosted Convex (:3210)\nconvex/notebooks.ts + http.ts"]
    CVX --> UI["TanStack Start 1.0 (:3087)\n@cianfhoghlaim/a2ui <JupyterWorkbench />"]
    NB & CVX --> ADK["Google ADK 2.16+ Agents\nagents/adk/tools/{jupyter_tools,convex_tools}.py"]
```

- **Zero-Password Self-Hosted Server ([`bonneagar/stacks/jupyter/`](../../bonneagar/stacks/jupyter/README.md)):** Runs behind Traefik `tinyauth-browser` ForwardAuth (`Pocket ID v3.0.0` passkey login, groups `admin,researchers`) with **Multi-Provider `Locket v0.4.0`** `0400` RAM-`tmpfs` hydration of `JUPYTER_TOKEN`, `LITELLM_API_KEY`, and `MOTHERDUCK_TOKEN`.
- **CI Validation & Snapshot Pipeline ([`.github/workflows/jupyter-validate-and-snapshot.yaml`](../../.github/workflows/jupyter-validate-and-snapshot.yaml)):** Validates `.ipynb` schema integrity and refreshes the 84 static/Convex-ready snapshots in `web/apps/cianfhoghlaim-nua/public/notebooks/jupyter/`.

---

## 2. Commands

```bash
# Open JupyterLab locally
uv run jupyter lab notebooks/jupyter/

# Re-sync or validate .ipynb conversions & public JSON snapshots
uv run python scripts/notebooks/marimo_to_jupyter.py --help
```
