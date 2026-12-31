# `notebooks/` — 3-Tier Scientific, Exploratory & Reactive Notebook Fleet

> **Three complementary notebook runtimes sharing [`_shared/`](_shared/) (`Ibis` + `DuckDB 1.5.5` + `DuckLake` + `LanceDB` + `RAGAS` helpers): `84` Self-Hosted `Jupyter` `.ipynb` workbooks ([`jupyter/`](jupyter/README.md)), `9` `Google Colab` (AI Ultra GPU & `20 TB` Drive) literate labs ([`colab/`](colab/README.md)), and `107` dual-mode `Marimo` `.py` reactive operator consoles.**

---

## 1. Choosing the Right Notebook Tier

| Tier | Location & Count | Runtime & Auth | When to Use It |
|:--|:--|:--|:--|
| **1. Self-Hosted JupyterLab & Convex Snapshots** | [`notebooks/jupyter/`](jupyter/README.md) (**84** `.ipynb` + `84` JSON snapshots in `web/apps/cianfhoghlaim-nua/public/notebooks/jupyter/`) | `bonneagar/stacks/jupyter/` (`jupyter.cianfhoghlaim.ie` `:8889` behind **TinyAuth `v5.2` + Pocket ID `v3.0`** passkeys), synced to **Self-Hosted Convex** (`convex/notebooks.ts`), rendered in `<JupyterWorkbench />`, and callable by **Google ADK** (`agents/adk/tools/jupyter_tools.py`) | Standard `.ipynb` data exploration, persistent cell outputs, agent-inspected execution snapshots, and CI-validated notebook runs (`.github/workflows/jupyter-validate-and-snapshot.yaml`). |
| **2. Google Colab (AI Ultra GPU & `20 TB` Drive)** | [`notebooks/colab/`](colab/README.md) (**9** `.ipynb` curriculum labs `00`–`08`) | Colab `L4`/`A100`/TPU + `/content/drive` (`archive-raw`) with `assert_colab_zone_a_only()` `ZeroEgressViolationError` guard | Deep pedagogical walkthroughs (`dlt`, `DuckLake 1.5.5`, `CocoIndex`, `Unsloth` Gemma 4 QLoRA, `Flower` FedAvg, inline PDF page thumbnails across `5,003` ROI files, VLM-vs-OCR benchmarks). |
| **3. Dual-Mode Marimo Reactive Consoles** | `notebooks/*.py` (**107** flat-numbered `.py` files `00`–`40`) | `marimo 0.26+` (`@app.cell` reactive DAG + `if __name__ == "__main__":` CLI script mode) | Pure-Python Git-diffable operator UIs (`00_control_panel.py` reading `MODEL_REGISTRY` & writing `deployment-choice.yaml`) and local Zone-B HITL review. |

---

## 2. Shared Helpers & Quick Commands

All three notebook tiers import canonical lakehouse and observability helpers from `notebooks/_shared/`:
- `_shared/db.py` & `nb_utils.py` — `Ibis`-first `connect_md()`, `connect_local_lakehouse()`, `connect_lance()`, and RAGAS distribution metrics
- `_shared/jupyter_patterns.py` — dual-runtime Jupyter/Colab display, snapshot serialization, and Convex sync helpers
- `_shared/duckdb_modern.py`, `_shared/pdf_observability.py`, `_shared/vlm_ocr_benchmark.py` — zero-copy Arrow `DuckLake 1.5.5`, inline `PyMuPDF` thumbnails, and Track-A vs Track-B OCR/VLM benchmarks

```bash
# 1. Launch Self-Hosted / Local JupyterLab over the 84 converted .ipynb notebooks
uv run jupyter lab notebooks/jupyter/

# 2. Launch the 9-notebook Google Colab / Local Pedagogical Suite
uv run jupyter lab notebooks/colab/

# 3. Run or edit dual-mode Marimo reactive operator panels
mise run notebook:control-panel                      # 00_control_panel.py
uv run notebooks/01_overview_setup.py --limit 10     # Standalone CLI mode
mise run notebook:smoke
```
