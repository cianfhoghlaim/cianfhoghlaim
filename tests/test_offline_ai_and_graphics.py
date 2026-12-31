"""Comprehensive tests for Component 1: Offline AI, Multi-Page VLM OCR & Local Scientific Graphics."""
from __future__ import annotations

import base64
import io
import json
from pathlib import Path
from typing import Any

import httpx
import pymupdf
import pytest
from PIL import Image

from agents.adk.tools import image_generation as adk_img
from cianfhoghlaim.model_registry import (
    MODEL_REGISTRY,
    build_structured_client_registry,
    filter_models,
    is_offline_mode,
    model_for,
)
from cianfhoghlaim.structured_output import ImageInput, StructuredClientRegistry
from meaisinfhoghlaim.media_studio.fibo.resources import ValidationResource
from meaisinfhoghlaim.media_studio.local_image_server import (
    app as local_image_app,
)
from meaisinfhoghlaim.media_studio.local_image_server import (
    render_local_image,
    render_scientific_diagram,
)
from meaisinfhoghlaim.ocr.ensemble.ensembled_extractor import (
    EnsembledExtractor,
    _call_docling,
    _call_gemma4,
    _call_gemma4_vision,
    _resolve_gemma4_light_model,
    _resolve_gemma4_vision_model,
    extract_pdf_text_fallback,
)

# ─── 1. Offline Mode & StructuredClientRegistry ──────────────────────────────


def test_is_offline_mode_env_and_stedding_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CIANFHOGHLAIM_OFFLINE_ONLY", raising=False)
    assert is_offline_mode() is False
    assert is_offline_mode("/tmp/public_syllabus.pdf") is False

    # Any path inside stedding/ forces zero-egress offline mode
    assert is_offline_mode("stedding/lakehouse/chemistry_notes.pdf") is True
    assert is_offline_mode(Path("/tmp/workspace/stedding/corpus/doc.pdf")) is True

    for truthy in ("1", "true", "TRUE", "yes", "Yes"):
        monkeypatch.setenv("CIANFHOGHLAIM_OFFLINE_ONLY", truthy)
        assert is_offline_mode() is True
        assert is_offline_mode("/tmp/public_syllabus.pdf") is True

    monkeypatch.setenv("CIANFHOGHLAIM_OFFLINE_ONLY", "0")
    assert is_offline_mode("/tmp/public_syllabus.pdf") is False


def test_build_structured_client_registry_routes_text_and_vision_to_unsloth(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-dummy-gemini-key")
    monkeypatch.setenv("GEMINI_PRIMARY_MODEL", "gemini-4-neon")
    monkeypatch.setenv("GEMINI_STRONG_MODEL", "gemini-4-carbon")
    monkeypatch.setenv("UNSLOTH_BASE_URL", "http://localhost:8888/v1")
    monkeypatch.setenv("UNSLOTH_API_KEY", "local-unsloth")
    monkeypatch.setenv("UNSLOTH_MODEL", "unsloth/gemma-4-26B-A4B-it-GGUF")
    monkeypatch.setenv("UNSLOTH_VISION_MODEL", "unsloth/gemma-4-E4B-it-GGUF")
    monkeypatch.delenv("CIANFHOGHLAIM_OFFLINE_ONLY", raising=False)

    from schemas_src import extractors as b

    # Online registry preserves Tier-1 cloud endpoint
    online_cfg = build_structured_client_registry(offline_only=False)
    assert online_cfg.offline_only is False
    online_cr = StructuredClientRegistry(offline_only=False)
    chain_online = online_cr.resolve_chain(b.ExtractCurriculumSyllabus.client)
    assert chain_online[0].backend == "google_ai_ultra"
    assert "generativelanguage.googleapis.com" in (chain_online[0].base_url or "")

    # Offline registry (triggered via stedding/ path) forces local Unsloth :8888
    offline_cfg = build_structured_client_registry(source_path="stedding/corpus/sample.pdf")
    assert offline_cfg.offline_only is True
    offline_cr = StructuredClientRegistry(source_path="stedding/corpus/sample.pdf")
    chain_text = offline_cr.resolve_chain(b.ExtractCurriculumSyllabus.client)
    assert chain_text[0].base_url == "http://localhost:8888/v1"
    assert chain_text[0].model == "unsloth/gemma-4-26B-A4B-it-GGUF"
    assert all(ep.local_files_only is True for ep in chain_text)

    # Vision client routes to UNSLOTH_VISION_MODEL (E4B) on :8888 and ImageInput parses base64
    sample_img = ImageInput.from_base64(
        "image/png",
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=",
    )
    assert sample_img.mime_type == "image/png"
    assert sample_img.base64_data is not None
    chain_vision = offline_cr.resolve_chain("OfflineLocalVision")
    assert chain_vision[0].base_url == "http://localhost:8888/v1"
    assert chain_vision[0].model == "unsloth/gemma-4-E4B-it-GGUF"


# ─── 2. MODEL_REGISTRY New Vision & Image Roles ───────────────────────────


@pytest.mark.parametrize(
    ("role", "expected_gguf"),
    [
        ("hades_boon", "unsloth/gemma-4-E4B-it-GGUF"),
        ("media_descriptor", "unsloth/gemma-4-E4B-it-GGUF"),
        ("xmen_scene", "unsloth/gemma-4-26B-A4B-it-GGUF"),
        ("sol_particle_companion", "unsloth/gemma-4-E4B-it-GGUF"),
        ("syllabus_diagram", "unsloth/gemma-4-26B-A4B-it-GGUF"),
    ],
)
def test_model_registry_new_ocr_vision_roles(role: str, expected_gguf: str) -> None:
    resolved_key = model_for("ocr_vision", role)
    entry = MODEL_REGISTRY[resolved_key]
    assert entry.available is True
    assert entry.unsloth_id == expected_gguf


def test_model_registry_svg_diagram_and_image_gen_8890() -> None:
    key = model_for("image_gen", "svg_diagram")
    assert key == "local/image/svg-diagram-bilingual"
    entry = MODEL_REGISTRY[key]
    assert entry.available is True
    assert entry.env_var == "LOCAL_IMAGE_GEN_BASE_URL"
    assert "8890/v1" in entry.notes

    active_image_models = filter_models("image_gen", available=True)
    assert len(active_image_models) >= 6
    for img_entry in active_image_models:
        assert img_entry.env_var == "LOCAL_IMAGE_GEN_BASE_URL"
        assert "8890/v1" in img_entry.notes


# ─── 3. EnsembledExtractor Multi-Page & Offline PDF Fallback ──────────────


def _make_multipage_pdf(pdf_path: Path, page_texts: list[str]) -> Path:
    doc = pymupdf.open()
    for text in page_texts:
        page = doc.new_page(width=595, height=842)
        page.insert_text((72, 120), text, fontsize=16)
    doc.save(str(pdf_path))
    doc.close()
    return pdf_path


def test_ensembled_extractor_defaults_and_gguf_mapping(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("UNSLOTH_BASE_URL", raising=False)
    monkeypatch.delenv("LITELLM_BASE_URL", raising=False)
    monkeypatch.delenv("LLAMA_SWAP_BASE_URL", raising=False)

    extractor = EnsembledExtractor()
    assert extractor.gemma4_vision_endpoint == "http://localhost:8888/v1"
    assert extractor.gemma4_endpoint == "http://localhost:8888/v1"
    assert (
        _resolve_gemma4_vision_model("http://localhost:8888/v1")
        == "unsloth/gemma-4-26B-A4B-it-GGUF"
    )
    assert (
        _resolve_gemma4_light_model("http://localhost:8888/v1")
        == "unsloth/gemma-4-E4B-it-GGUF"
    )


@pytest.mark.asyncio
async def test_docling_offline_extracts_real_multipage_text(tmp_path: Path) -> None:
    pdf_file = _make_multipage_pdf(
        tmp_path / "lc_chemistry_3page.pdf",
        [
            "Page One: Volumetric Titration of Sodium Carbonate",
            "Page Two: Burette Meniscus and Phenolphthalein Indicator",
            "Page Three: Stoichiometric Molarity Calculation",
        ],
    )
    # Point docling_url at a closed local port so offline fallback runs
    extracted = await _call_docling(pdf_file, "http://127.0.0.1:59999/v1", max_pages=10)
    assert "Volumetric Titration of Sodium Carbonate" in extracted
    assert "Burette Meniscus and Phenolphthalein Indicator" in extracted
    assert "Stoichiometric Molarity Calculation" in extracted
    assert "%PDF-" not in extracted
    assert "endstream" not in extracted

    limited = extract_pdf_text_fallback(pdf_file, max_pages=2)
    assert "Page One" in limited
    assert "Page Two" in limited
    assert "Page Three" not in limited


@pytest.mark.asyncio
async def test_vlm_paths_iterate_across_all_pdf_pages(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pdf_file = _make_multipage_pdf(
        tmp_path / "four_page_exam.pdf",
        ["Exam Page 1", "Exam Page 2", "Exam Page 3", "Exam Page 4"],
    )
    recorded_calls: list[dict[str, Any]] = []

    async def fake_post(self: Any, url: str, **kwargs: Any) -> httpx.Response:
        payload = kwargs.get("json") or {}
        recorded_calls.append({"url": url, "model": payload.get("model"), "payload": payload})
        body = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps({"extracted_call": len(recorded_calls)})
                    }
                }
            ]
        }
        return httpx.Response(200, json=body, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)

    raw_vis = await _call_gemma4_vision(pdf_file, "http://localhost:8888/v1", max_pages=50)
    parsed_vis = json.loads(raw_vis)
    assert parsed_vis["model"] == "unsloth/gemma-4-26B-A4B-it-GGUF"
    assert parsed_vis["page_count"] == 4
    assert parsed_vis["pages_processed"] == 4
    assert [p["page_number"] for p in parsed_vis["pages"]] == [1, 2, 3, 4]

    recorded_calls.clear()
    raw_light = await _call_gemma4(pdf_file, "http://localhost:8888/v1", max_pages=3)
    parsed_light = json.loads(raw_light)
    assert parsed_light["model"] == "unsloth/gemma-4-E4B-it-GGUF"
    assert parsed_light["page_count"] == 4
    assert parsed_light["pages_processed"] == 3
    assert [p["page_number"] for p in parsed_light["pages"]] == [1, 2, 3]


# ─── 4. Local Scientific Diagram, Infographic & Raster Renderers ──────────


@pytest.mark.parametrize(
    ("subject", "diagram_kind", "expected_token"),
    [
        ("chemistry", "titration", "Buiréad"),
        ("chemistry", "distillation", "Liebig"),
        ("chemistry", "gas_collection", "Sorcóir"),
        ("computer_science", "ArchitectureFlow", "PRIMM"),
        ("computer_science", "StateMachine", "START / TÚS"),
        ("computer_science", "TruthTable", "A ∧ B"),
        ("computer_science", "TaxonomyDataCard", "CLASSIFICATION MATRIX"),
        ("mathematics", "calculus_curve", "Formula Booklet"),
        ("mathematics", "unit_circle", "cos θ"),
    ],
)
def test_render_scientific_diagram_svg_and_png_crisp_multikb(
    tmp_path: Path, subject: str, diagram_kind: str, expected_token: str
) -> None:
    sha_full = "a1b2c3d4e5f60718293a4b5c6d7e8f90123456789abcdef0"
    res = render_scientific_diagram(
        title=f"Syllabus Test: {diagram_kind}",
        subject=subject,
        diagram_kind=diagram_kind,
        source_pdf_sha256=sha_full,
        page_number=14,
        output_dir=tmp_path,
    )
    assert res["stub"] is False
    assert res["renderer"] == "scientific_svg_raster"
    assert res["size_bytes"] > 5120, f"Expected PNG > 5 KB, got {res['size_bytes']} B"
    assert "<svg" in res["svg"]
    assert expected_token in res["svg"]
    assert sha_full[:12] in res["svg"]
    assert "p.14" in res["svg"]

    img = Image.open(io.BytesIO(res["png_bytes"]))
    assert img.size == (1200, 900)
    assert Path(res["png_path"]).stat().st_size > 5120
    assert Path(res["svg_path"]).exists()


def test_render_generic_chemistry_apparatus_from_mandatory_experiment(tmp_path: Path) -> None:
    apparatus = [
        {"name_en": "Pipette (25 cm³)", "name_ga": "Pípéad (25 cm³)", "purpose": "Measure aliquot"},
        {"name_en": "Volumetric Flask", "name_ga": "Fleascán Toirtmhéadrach", "purpose": "Standard solution"},
        {"name_en": "Deionised Wash Bottle", "name_ga": "Buidéal Nite Dí-ianaithe", "purpose": "Rinse walls"},
    ]
    res = render_scientific_diagram(
        title="Preparation of Standard Sodium Carbonate Solution",
        subject="chemistry",
        diagram_kind="generic_apparatus",
        apparatus=apparatus,
        output_dir=tmp_path,
    )
    assert res["stub"] is False
    assert res["size_bytes"] > 5120
    assert "Fleascán Toirtmhéadrach" in res["svg"]


def test_render_local_image_procedural_celtic_and_fastapi_8890(tmp_path: Path) -> None:
    emblem = render_local_image(
        "Irish round tower at sunset with emerald moss knotwork",
        style="tuatha-filigree",
        width=800,
        height=800,
        output_dir=tmp_path,
    )
    assert emblem["stub"] is False
    assert emblem["renderer"] == "procedural_svg_raster"
    assert emblem["size_bytes"] > 5120

    # Test FastAPI OpenAI-compatible /v1/images/generations endpoint directly
    from fastapi.testclient import TestClient

    client = TestClient(local_image_app)
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    gen_resp = client.post(
        "/v1/images/generations",
        json={
            "model": "local/image/svg-diagram-bilingual",
            "prompt": "Acid-base titration apparatus with burette and conical flask",
            "size": "1024x768",
            "n": 1,
        },
    )
    assert gen_resp.status_code == 200
    payload = gen_resp.json()
    assert payload["stub"] is False
    png_raw = base64.b64decode(payload["data"][0]["b64_json"])
    assert len(png_raw) > 5120


# ─── 5. FIBO ValidationResource & ADK Image Generation Offline Fallback ───


@pytest.mark.asyncio
async def test_fibo_validation_resource_uses_vlm_model_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("UNSLOTH_VISION_MODEL", raising=False)
    vr = ValidationResource()
    assert vr.vlm_model_name == "unsloth/gemma-4-E4B-it-GGUF"

    captured_models: list[str] = []

    async def fake_vlm_post(self: Any, url: str, **kwargs: Any) -> httpx.Response:
        body = kwargs.get("json") or {}
        captured_models.append(body.get("model", ""))
        reply = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "scores": {
                                    "scientific_accuracy": 0.92,
                                    "educational_clarity": 0.95,
                                    "concept_alignment": 0.90,
                                    "overall": 0.92,
                                },
                                "issues": [],
                                "feedback": "Crisp bilingual diagram.",
                            }
                        )
                    }
                }
            ]
        }
        return httpx.Response(200, json=reply, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_vlm_post)
    sample_im = Image.new("RGB", (128, 128), (240, 249, 255))
    validation = await vr.validate_image(
        sample_im,
        concept_title="Titration",
        concept_description="Volumetric acid-base titration",
        visual_requirements={"diagram_type": "apparatus"},
    )
    assert captured_models == ["unsloth/gemma-4-E4B-it-GGUF"]
    assert validation["passes_threshold"] is True


@pytest.mark.asyncio
async def test_adk_generate_2d_asset_and_syllabus_diagram_inprocess_offline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Point LOCAL_IMAGE_GEN_BASE_URL to an unused port so in-process fallback triggers
    monkeypatch.setenv("LOCAL_IMAGE_GEN_BASE_URL", "http://127.0.0.1:59998/v1")
    monkeypatch.setattr(adk_img, "ASSETS_OUTPUT_DIR", tmp_path)

    asset_res = await adk_img.generate_2d_asset(
        prompt="Tuatha stone standing circle in misty Glendalough",
        role="default",
        width=768,
        height=768,
    )
    assert asset_res["stub"] is False
    assert asset_res["size_bytes"] > 5120
    assert Path(asset_res["file_path"]).exists()

    diag_res = await adk_img.generate_syllabus_diagram(
        title="Liebig Condenser Distillation Setup",
        subject="chemistry",
        diagram_kind="distillation",
        labels_en=["Thermometer", "Round-Bottom Flask"],
        labels_vernacular=["Teirmiméadar", "Fleascán Tóin Chruinn"],
        provenance_footer="SEC LC Chemistry Syllabus • sha256:deadbeefcafe • p.22",
    )
    assert diag_res["stub"] is False
    assert diag_res["model"] == "local/image/svg-diagram-bilingual"
    assert diag_res["size_bytes"] > 5120
    assert "Teirmiméadar" in diag_res["svg"]
    assert "deadbeefcafe" in diag_res["svg"]
    assert Path(diag_res["png_path"]).stat().st_size > 5120
    assert Path(diag_res["svg_path"]).exists()
