"""OCR-Router (:8090 -> host :8091) — Multi-Stack Local OCR & VLM Capability Gateway.

Dispatches incoming PDFs/DOCX/images by requested capability (`forms`, `layout`,
`tables+latex`, `doctags`, `gaelic`, `english`, `vlm_ocr`, `tesseract-fallback`)
across the local `bunchloch` multi-stack extraction fleet:
  - docling-serve (:5001)     — IBM Docling 258M DocTags layout
  - stirling-pdf  (:8085)     — PDF AcroForm / page repair & OCR helper
  - paddleocr     (:8891)     — Forms, exam boxes, vehicle plates
  - dots-ocr      (:8001)     — Classical OCR specialist
  - olmocr        (:8003)     — Tables + LaTeX mathematical markup
  - mlx-omni      (:10240)    — Apple Silicon MLX Granite-Docling / layout
  - llama-swap    (:8080)     — Local GGUF multi-model VLM router
  - unsloth-vlm   (:8888)     — Native Metal Gemma 4 E4B / 26B-A4B Vision
  - pymupdf4llm / python-docx — Fast local digital-PDF & DOCX markdown safety net
"""
from __future__ import annotations

import base64
import io
import re
import os
import tempfile
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF
import httpx
import pymupdf4llm
from docx import Document as DocxDocument
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

app = FastAPI(title="Cianfhoghlaim OCR-Router", version="0.2.0")

TIMEOUT_S = float(os.getenv("OCR_ROUTER_TIMEOUT_MS", "45000")) / 1000.0
WEBHOOK_URL = os.getenv("OCR_WEBHOOK_URL", "").strip()
WEBHOOK_TOKEN = os.getenv("OCR_WEBHOOK_TOKEN", "").strip()

BACKENDS: dict[str, dict[str, str]] = {
    "docling-serve": {
        "base": os.getenv("OCR_DOCLING_SERVE_URL", "http://host.docker.internal:5001"),
        "health": "/health",
        "model": "granite-docling-258M",
    },
    "stirling-pdf": {
        "base": os.getenv("OCR_STIRLING_PDF_URL", "http://host.docker.internal:8085"),
        "health": "/api/v1/info/status",
        "model": "stirling-pdf-acroform",
    },
    "paddleocr": {
        "base": os.getenv("OCR_PADDLEOCR_URL", "http://host.docker.internal:8891"),
        "health": "/health",
        "model": "paddleocr-2.6",
    },
    "dots-ocr": {
        "base": os.getenv("OCR_DOTS_OCR_URL", "http://host.docker.internal:8001"),
        "health": "/health",
        "model": "dots-ocr",
    },
    "olmocr": {
        "base": os.getenv("OCR_OLMOCR_URL", "http://host.docker.internal:8003"),
        "health": "/health",
        "model": "olmocr-2-7b-1025",
    },
    "mlx-omni": {
        "base": os.getenv("OCR_MLX_OMNI_URL", "http://host.docker.internal:10240"),
        "health": "/v1/models",
        "model": "granite-docling-258M-MLX",
    },
    "llama-swap": {
        "base": os.getenv("OCR_LLAMA_SWAP_URL", "http://host.docker.internal:8080"),
        "health": "/v1/models",
        "model": "gemma-4-26B-A4B",
    },
    "unsloth-metal": {
        "base": os.getenv("OCR_UNSLOTH_URL", "http://host.docker.internal:8888"),
        "health": "/health",
        "model": "unsloth/gemma-4-E4B-it-GGUF",
    },
}

CAPABILITY_CHAIN: dict[str, list[str]] = {
    "doctags": ["docling-serve", "pymupdf4llm"],
    "tables+latex": ["olmocr", "docling-serve", "unsloth-metal", "pymupdf4llm"],
    "forms": ["paddleocr", "docling-serve", "pymupdf4llm"],
    "layout": ["mlx-omni", "docling-serve", "pymupdf4llm"],
    "gaelic": ["unsloth-metal", "llama-swap", "docling-serve", "pymupdf4llm"],
    "english": ["docling-serve", "unsloth-metal", "pymupdf4llm"],
    "vlm_ocr": ["unsloth-metal", "llama-swap", "docling-serve", "pymupdf4llm"],
    "tesseract-fallback": ["dots-ocr", "docling-serve", "pymupdf4llm"],
}


_DATA_URI_IMG = re.compile(r"!\[[^\]]*\]\(data:[^)]*\)")
_B64_RUN = re.compile(r"[A-Za-z0-9+/=_-]{80,}")


def _clean_markdown(md: str) -> str:
    """Drop embedded base64 images and long opaque tokens that backends emit inline."""
    md = _DATA_URI_IMG.sub("", md)
    md = _B64_RUN.sub("", md)
    md = re.sub(r"[ \t]+\n", "\n", md)
    return re.sub(r"\n{3,}", "\n\n", md).strip()


class OcrPathRequest(BaseModel):
    capability: str = "doctags"
    file_path: str | None = None
    document_id: str | None = None
    max_pages: int = 12


async def _probe_backend(client: httpx.AsyncClient, key: str) -> bool:
    if key == "pymupdf4llm":
        return True
    spec = BACKENDS.get(key)
    if not spec:
        return False
    base = spec["base"].rstrip("/")
    if base.endswith("/v1"):
        base = base[:-3]
    probe_paths = (
        (spec["health"], "/v1/models", "/api/auth/status")
        if key == "unsloth-metal"
        else (spec["health"],)
    )
    for path in probe_paths:
        try:
            r = await client.get(f"{base}{path}", timeout=1.5)
            if r.status_code < 500:
                return True
        except Exception:
            continue
    return False


def _extract_docx(raw: bytes) -> str:
    doc = DocxDocument(io.BytesIO(raw))
    parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    for tbl in doc.tables:
        for row in tbl.rows:
            cells = [c.text.strip().replace("\n", " ") for c in row.cells]
            if any(cells):
                parts.append("| " + " | ".join(cells) + " |")
    return "\n\n".join(parts)


def _extract_pymupdf(raw: bytes, max_pages: int) -> tuple[str, int]:
    try:
        full_doc = fitz.open(stream=raw, filetype="pdf")
        total_pages = len(full_doc)
        full_doc.close()
    except Exception:
        total_pages = 1
    bounded_raw = _slice_pdf_bytes(raw, max_pages=max_pages)
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=True) as tmp:
        tmp.write(bounded_raw)
        tmp.flush()
        md = pymupdf4llm.to_markdown(tmp.name)
        return md, total_pages


def _slice_pdf_bytes(raw: bytes, max_pages: int) -> bytes:
    try:
        doc = fitz.open(stream=raw, filetype="pdf")
        if len(doc) <= max_pages:
            doc.close()
            return raw
        out = fitz.open()
        out.insert_pdf(doc, from_page=0, to_page=max_pages - 1)
        sliced = out.tobytes()
        out.close()
        doc.close()
        return sliced
    except Exception:
        return raw


async def _call_docling(client: httpx.AsyncClient, raw: bytes, filename: str, max_pages: int = 8) -> str | None:
    base = BACKENDS["docling-serve"]["base"].rstrip("/")
    if base.endswith("/v1"):
        base = base[:-3]
    bounded_pdf = _slice_pdf_bytes(raw, max_pages=min(max_pages, 4))
    for path in ("/v1alpha/convert/file", "/v1/convert/file"):
        try:
            resp = await client.post(
                f"{base}{path}",
                files={"files": (filename, bounded_pdf, "application/pdf")},
                timeout=min(TIMEOUT_S, 14.0),
            )
            if resp.status_code == 200:
                payload = resp.json()
                doc = payload.get("document") or {}
                md = doc.get("md_content") or payload.get("md_content") or payload.get("markdown")
                if isinstance(md, str) and len(md.strip()) > 40:
                    return md
        except Exception:
            continue
    return None


async def _call_vlm_page(
    client: httpx.AsyncClient,
    backend_key: str,
    raw: bytes,
    ext: str,
    capability: str,
    max_pages: int = 6,
) -> str | None:
    base = BACKENDS[backend_key]["base"].rstrip("/")
    if not base.endswith("/v1"):
        base = f"{base}/v1"
    page_images: list[bytes] = []
    if ext == ".pdf":
        doc = fitz.open(stream=raw, filetype="pdf")
        if len(doc) == 0:
            doc.close()
            return None
        for page_idx in range(min(len(doc), max(1, max_pages))):
            pix = doc[page_idx].get_pixmap(dpi=150)
            page_images.append(pix.tobytes("png"))
        doc.close()
    else:
        page_images.append(raw)

    prompt = (
        "Transcribe this educational/historical page accurately into clean Markdown, preserving Irish/Celtic fadas (á,é,í,ó,ú), headings, and math formulas."
        if capability == "gaelic"
        else "Extract all text, tables, and LaTeX equations from this page into clean Markdown."
    )
    rendered_pages: list[str] = []
    for idx, img_bytes in enumerate(page_images, 1):
        b64 = base64.b64encode(img_bytes).decode("ascii")
        try:
            resp = await client.post(
                f"{base}/chat/completions",
                json={
                    "model": BACKENDS[backend_key]["model"],
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                            ],
                        }
                    ],
                    "temperature": 0.1,
                    "max_tokens": 2048,
                },
                timeout=TIMEOUT_S,
            )
            if resp.status_code == 200:
                txt = resp.json()["choices"][0]["message"]["content"]
                if txt and len(txt.strip()) > 20:
                    rendered_pages.append(f"<!-- Page {idx} -->\n{txt.strip()}")
        except Exception:
            continue
    if rendered_pages:
        return "\n\n---\n\n".join(rendered_pages)
    return None


async def _emit_webhook(envelope: dict[str, Any]) -> bool:
    if not WEBHOOK_URL:
        return False
    headers = {"Authorization": f"Bearer {WEBHOOK_TOKEN}"} if WEBHOOK_TOKEN else {}
    try:
        async with httpx.AsyncClient() as client:
            r = await client.post(WEBHOOK_URL, json=envelope, headers=headers, timeout=4.0)
            return r.status_code < 400
    except Exception:
        return False


@app.get("/health")
async def health() -> dict[str, Any]:
    return {"status": "healthy", "service": "ocr-router", "timestamp": datetime.now(UTC).isoformat()}


@app.get("/capabilities")
async def capabilities() -> dict[str, Any]:
    async with httpx.AsyncClient() as client:
        live: dict[str, bool] = {}
        for k in BACKENDS:
            live[k] = await _probe_backend(client, k)
        live["pymupdf4llm"] = True
    return {"backends": live, "dispatch_chains": CAPABILITY_CHAIN}


async def _dispatch_bytes(
    raw: bytes,
    filename: str,
    capability: str,
    document_id: str,
    max_pages: int = 12,
) -> dict[str, Any]:
    t0 = time.monotonic()
    ext = Path(filename).suffix.lower()
    cap = capability if capability in CAPABILITY_CHAIN else "doctags"

    if ext in {".md", ".txt", ".json", ".csv"}:
        text = raw.decode("utf-8", errors="replace")
        backend_used, model_used, page_count = "direct-text", "utf8-passthrough", 1
    elif ext == ".docx":
        text = _extract_docx(raw)
        backend_used, model_used, page_count = "python-docx", "docx-table-aware", 1
    else:
        text = ""
        backend_used = "pymupdf4llm"
        model_used = "pymupdf4llm-1.28"
        page_count = 1
        chain = CAPABILITY_CHAIN[cap]
        async with httpx.AsyncClient() as client:
            # Fast digital-PDF check first so clean Born-Digital syllabi don't stall 30s if dense,
            # EXCEPT when capability explicitly requests VLM (`gaelic` / `vlm_ocr`) or `doctags` on low-density scans.
            fast_md, page_count = ("", 1)
            if ext == ".pdf":
                try:
                    fast_md, page_count = _extract_pymupdf(raw, max_pages=max_pages)
                except Exception:
                    fast_md = ""

            needs_deep_ocr = (
                cap in {"gaelic", "vlm_ocr", "forms", "tables+latex"}
                or len(fast_md.strip()) < 250
            )

            if needs_deep_ocr:
                for candidate in chain:
                    if candidate == "pymupdf4llm":
                        if fast_md.strip():
                            text = fast_md
                            backend_used = "pymupdf4llm"
                            model_used = "pymupdf4llm-1.28"
                            break
                    elif candidate == "docling-serve" and ext == ".pdf":
                        if await _probe_backend(client, "docling-serve"):
                            md = await _call_docling(client, raw, filename, max_pages=max_pages)
                            if md:
                                text = md
                                backend_used = "docling-serve"
                                model_used = BACKENDS["docling-serve"]["model"]
                                break
                    elif candidate in {"unsloth-metal", "llama-swap"}:
                        if await _probe_backend(client, candidate):
                            md = await _call_vlm_page(client, candidate, raw, ext, cap)
                            if md:
                                text = md
                                backend_used = candidate
                                model_used = BACKENDS[candidate]["model"]
                                break

            if not text.strip():
                text = fast_md

    text = _clean_markdown(text)
    duration_ms = int((time.monotonic() - t0) * 1000)
    envelope = {
        "document_id": document_id,
        "capability": cap,
        "backend_used": backend_used,
        "model": model_used,
        "page_count": page_count,
        "char_count": len(text),
        "duration_ms": duration_ms,
        "completed_at": datetime.now(UTC).isoformat(),
    }
    delivered = await _emit_webhook(envelope)
    return {**envelope, "webhook_delivered": delivered, "markdown": text}


@app.post("/ocr")
async def ocr_json(req: OcrPathRequest) -> dict[str, Any]:
    if not req.file_path:
        raise HTTPException(status_code=400, detail="file_path required (or use /ocr/upload)")
    p = Path(req.file_path)
    if not p.is_file():
        raise HTTPException(status_code=404, detail=f"File not found: {req.file_path}")
    doc_id = req.document_id or str(uuid.uuid4())
    return await _dispatch_bytes(p.read_bytes(), p.name, req.capability, doc_id, max_pages=req.max_pages)


@app.post("/ocr/upload")
async def ocr_upload(
    file: UploadFile = File(...),
    capability: str = Form("doctags"),
    document_id: str | None = Form(None),
    max_pages: int = Form(12),
) -> dict[str, Any]:
    raw = await file.read()
    doc_id = document_id or str(uuid.uuid4())
    return await _dispatch_bytes(raw, file.filename or "upload.pdf", capability, doc_id, max_pages=max_pages)
