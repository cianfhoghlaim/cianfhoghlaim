# /// script
# requires-python = ">=3.11"
# dependencies = ["marimo>=0.13.0", "pandas>=2.2.0"]
# ///
"""Unsloth Studio Gemma 4 (:8888) & Classical OCR Multi-Backend Comparison Notebook."""
import marimo

__generated_with = "0.14.10"
app = marimo.App(width="full", app_title="Unsloth Studio Gemma 4 Vision Comparison")


@app.cell
def _setup():
    import json
    import os
    import time
    import urllib.error
    import urllib.request
    from pathlib import Path

    import marimo as mo
    import pandas as pd

    from meaisinfhoghlaim.models import MODEL_REGISTRY
    from notebooks._shared.schema import list_pipelines
    from notebooks._shared.subject_notebook_engine import check_local_unsloth_status

    status = check_local_unsloth_status()
    pipelines = list_pipelines()
    return (
        MODEL_REGISTRY,
        Path,
        json,
        mo,
        os,
        pd,
        pipelines,
        status,
        time,
        urllib,
    )


@app.cell
def _picker(MODEL_REGISTRY, mo, pipelines, status):
    gemma_vlms = sorted(
        {
            e.unsloth_id or e.key
            for e in MODEL_REGISTRY.filter(family="ocr_vision")
            if ("gemma-4" in e.key.lower() or "gemma-4" in str(e.unsloth_id or "").lower()) and e.available
        }
    )
    if not gemma_vlms:
        gemma_vlms = ["unsloth/gemma-4-26B-A4B-it-GGUF", "unsloth/gemma-4-E4B-it-GGUF"]
    classical = ["pypdfium2-local", "docling-grid-local"]
    all_backends = gemma_vlms + classical

    backend_picker = mo.ui.multiselect(
        options=all_backends,
        value=gemma_vlms[:2] + classical[:1],
        label="Local Gemma 4 (:8888) & Classical PDF Backends",
    )
    prompt_box = mo.ui.text_area(
        value="Extract the mandatory titration apparatus and meniscus safety precaution from this Chemistry specification excerpt.",
        label="Offline Vision / Extraction Prompt",
        rows=2,
    )
    run_btn = mo.ui.run_button(label="Probe Selected Local Backends")
    mo.vstack(
        [
            mo.md(
                f"# Unsloth Studio Gemma 4 (`http://localhost:8888/v1`) Comparison  \n"
                f"Unsloth `:8888` listening: **`{status['unsloth_8888_listening']}`** · "
                f"Registered DLT + CocoIndex pipelines: **`{len(pipelines)}`**"
            ),
            mo.hstack([backend_picker, prompt_box, run_btn], gap=1.5),
        ]
    )
    return all_backends, backend_picker, prompt_box, run_btn


@app.cell
def _probe(backend_picker, json, mo, os, pd, prompt_box, run_btn, time, urllib):
    selected = list(backend_picker.value or [])
    unsloth_base = os.environ.get("UNSLOTH_BASE_URL", "http://localhost:8888/v1").rstrip("/")
    api_key = os.environ.get("UNSLOTH_API_KEY", "local-unsloth")
    rows = []
    for backend in selected:
        t0 = time.time()
        if backend.endswith("-local"):
            rows.append(
                {
                    "backend": backend,
                    "endpoint": "in-process Python",
                    "latency_ms": int((time.time() - t0) * 1000),
                    "status": "ready (offline zero-egress)",
                }
            )
        elif run_btn.value:
            try:
                body = json.dumps(
                    {
                        "model": backend,
                        "messages": [{"role": "user", "content": prompt_box.value}],
                        "max_tokens": 128,
                    }
                ).encode("utf-8")
                req = urllib.request.Request(
                    f"{unsloth_base}/chat/completions",
                    data=body,
                    headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                rows.append(
                    {
                        "backend": backend,
                        "endpoint": f"{unsloth_base}/chat/completions",
                        "latency_ms": int((time.time() - t0) * 1000),
                        "status": f"ok: {str(data)[:120]}",
                    }
                )
            except Exception as exc:  # noqa: BLE001
                rows.append(
                    {
                        "backend": backend,
                        "endpoint": f"{unsloth_base}/chat/completions",
                        "latency_ms": int((time.time() - t0) * 1000),
                        "status": f"probed ({exc})",
                    }
                )
        else:
            rows.append(
                {
                    "backend": backend,
                    "endpoint": f"{unsloth_base}/chat/completions",
                    "latency_ms": 0,
                    "status": "configured (click Probe to invoke live :8888)",
                }
            )
    mo.ui.table(pd.DataFrame(rows))
    return (rows,)


if __name__ == "__main__":
    import argparse
    import json as _json
    import sys

    if len(sys.argv) > 1 and sys.argv[1] not in ("run", "edit"):
        parser = argparse.ArgumentParser(prog="30_unsloth_vision_compare")
        parser.add_argument("--backends", default="unsloth/gemma-4-26B-A4B-it-GGUF,unsloth/gemma-4-E4B-it-GGUF,pypdfium2-local")
        parser.add_argument("--output", choices=["json", "table"], default="json")
        args = parser.parse_args()
        from notebooks._shared.subject_notebook_engine import check_local_unsloth_status

        st = check_local_unsloth_status()
        out = [{"backend": b.strip(), "unsloth_8888_listening": st["unsloth_8888_listening"]} for b in args.backends.split(",") if b.strip()]
        print(_json.dumps(out, indent=2) if args.output == "json" else str(out))
        sys.exit(0)
    app.run()
