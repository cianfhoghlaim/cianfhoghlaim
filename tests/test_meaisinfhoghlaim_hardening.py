"""Unit tests for Track 5: `meaisinfhoghlaim/` Hardening & Observability."""
from __future__ import annotations

from contextlib import contextmanager
import inspect
import io
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import duckdb
import pymupdf as fitz
import pytest
from PIL import Image

from meaisinfhoghlaim.certificate.backends.gemini_flash_image_compositor import (
    GeminiFlashImageCompositor,
)
from meaisinfhoghlaim.certificate.pipeline import (
    run_certificate_pipeline,
    wrap_png_as_pdf,
)
from meaisinfhoghlaim.certificate.types import (
    CertificationCitation,
    CertificationCriteria,
)
from meaisinfhoghlaim.datasets.irish_processing import IrishOCRProcessor
from meaisinfhoghlaim.document_factory import CONVERTER_REGISTRY, CONVERTERS
from meaisinfhoghlaim.document_factory import ducklake_extractor
from meaisinfhoghlaim.evaluation.compare import _run_vision_eval
from meaisinfhoghlaim.evaluation.ragas_metrics import (
    RAGAS_AVAILABLE,
    compute_ragas_metrics,
)
from meaisinfhoghlaim.media_studio import local_image_server
from meaisinfhoghlaim.media_studio.routers.vlm_router import VlmBackend, VlmRouter
from meaisinfhoghlaim.models.registry import all_models
from meaisinfhoghlaim.process.irish_document_scanner import (
    IrishDocumentScanner,
    Language,
    ScannerConfig,
)


def test_document_factory_exports_converters_registry() -> None:
    assert CONVERTERS is CONVERTER_REGISTRY
    assert "pymupdf4llm" in CONVERTERS
    assert "docling" in CONVERTERS
    assert "marker" in CONVERTERS


@pytest.mark.asyncio
async def test_ducklake_extractor_records_file_processing_lineage(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sample_md = tmp_path / "ncca_gaeilge_syllabus.md"
    sample_md.write_text(
        "# Curaclam na Gaeilge\nTá síneadh fada agus léamh na filíochta riachtanach.",
        encoding="utf-8",
    )

    lake_db = tmp_path / "fake_lake.duckdb"
    setup_con = duckdb.connect(str(lake_db))
    setup_con.execute("ATTACH ':memory:' AS lake_mem")
    setup_con.close()

    # Create a DuckDB file with an attached `lake` catalog alias pointing at a file DB
    catalog_db = tmp_path / "catalog.duckdb"
    con_init = duckdb.connect(str(catalog_db))
    con_init.execute("CREATE SCHEMA IF NOT EXISTS cianfhoghlaim")
    con_init.execute(
        """
        CREATE TABLE cianfhoghlaim.ie_documents (
            document_id VARCHAR,
            jurisdiction VARCHAR,
            iso_slug VARCHAR,
            filename VARCHAR,
            file_ext VARCHAR,
            local_path VARCHAR,
            s3_uri VARCHAR
        )
        """
    )
    con_init.execute(
        "INSERT INTO cianfhoghlaim.ie_documents VALUES (?, ?, ?, ?, ?, ?, ?)",
        ["doc_1", "ie", "ie", sample_md.name, "md", str(sample_md), "s3://lake/ie/doc_1.md"],
    )
    con_init.close()

    @contextmanager
    def fake_lakehouse_connection(**_kwargs: Any):
        con = duckdb.connect()
        con.execute(f"ATTACH '{catalog_db}' AS lake")
        try:
            yield con
        finally:
            con.close()

    monkeypatch.setattr(ducklake_extractor, "lakehouse_connection", fake_lakehouse_connection)

    lineage_db = tmp_path / "lineage.duckdb"
    res = await ducklake_extractor.extract_documents_to_ducklake_async(
        iso_slug="ie",
        subject="gaeilge",
        lineage_db_path=lineage_db,
    )
    assert res["extracted_count"] == 1
    assert res["total_fadas"] >= 3

    lcon = duckdb.connect(str(lineage_db), read_only=True)
    try:
        rows = lcon.execute(
            "SELECT pipeline_stage, subject_slug, status, rows_emitted FROM observability.file_processing_runs"
        ).fetchall()
        assert len(rows) == 1
        assert rows[0] == ("ducklake_extractor", "gaeilge", "completed", 1)
    finally:
        lcon.close()


@pytest.mark.asyncio
async def test_ragas_04_available_and_vision_eval_gaelic_metrics_and_lineage(
    tmp_path: Path,
) -> None:
    assert RAGAS_AVAILABLE is True

    lineage_db = tmp_path / "eval_lineage.duckdb"
    dataset = [
        {
            "question": "Cad is toirtmheascadh aigéad agus bun ann?",
            "answer": "Is toirtmheascadh aigéad agus bun é chun tiúchan a ríomh.",
            "contexts": ["Is toirtmheascadh aigéad agus bun é chun tiúchan a ríomh sa tsaotharlann."],
            "ground_truth": "Is toirtmheascadh aigéad agus bun é chun tiúchan a ríomh.",
        }
    ]
    ragas_score = compute_ragas_metrics(
        dataset,
        target_asset="ie_chemistry_ga",
        lineage_db_path=lineage_db,
    )
    assert 0.0 < ragas_score.composite <= 1.0

    # Vision eval with custom VLM backend returning Gaelic text with fadas & Tironian et
    doc_txt = tmp_path / "gaeilge_sample.txt"
    gold_text = "Tá sé go hálainn ⁊ scrúdú na Gaeilge."
    doc_txt.write_text(gold_text, encoding="utf-8")

    class FakeGaelicVlmBackend(VlmBackend):
        def chat(
            self,
            model: str,
            messages: list[dict[str, Any]],
            *,
            temperature: float,
            max_tokens: int,
            extra_body: dict[str, Any] | None,
        ) -> dict[str, Any]:
            return {
                "model": model,
                "choices": [{"index": 0, "message": {"role": "assistant", "content": gold_text}}],
            }

    class OfflineErrorVlmBackend(VlmBackend):
        def chat(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
            raise ConnectionError("Unsloth server offline")

    ocr_model = all_models()[0]
    sample_exact = await _run_vision_eval(
        ocr_model,
        "ie/education/leaving_cert/gaeilge",
        doc_txt,
        vlm_router=VlmRouter(backend=FakeGaelicVlmBackend()),
        lineage_db_path=lineage_db,
    )
    assert sample_exact.cer == 0.0
    assert sample_exact.wer == 0.0
    assert sample_exact.fada_consistent is True
    assert sample_exact.tironian_detected is True
    assert "skeleton" not in sample_exact.notes

    # Offline fallback when server raises ConnectionError
    sample_offline = await _run_vision_eval(
        ocr_model,
        "ie/education/leaving_cert/gaeilge",
        doc_txt,
        vlm_router=VlmRouter(backend=OfflineErrorVlmBackend()),
        lineage_db_path=lineage_db,
    )
    assert "offline_stub_fallback" in sample_offline.notes

    lcon = duckdb.connect(str(lineage_db), read_only=True)
    try:
        eval_rows = lcon.execute(
            "SELECT evaluator_kind, target_asset FROM observability.evaluation_runs"
        ).fetchall()
        assert len(eval_rows) == 3
        kinds = {r[0] for r in eval_rows}
        assert "ragas" in kinds
        assert any(k.startswith("vision_ocr:") for k in kinds)
    finally:
        lcon.close()


@pytest.mark.asyncio
async def test_certificate_compositor_and_real_pymupdf_pdf_and_lineage(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    comp_src = inspect.getsource(GeminiFlashImageCompositor)
    mod_src = Path(inspect.getfile(GeminiFlashImageCompositor)).read_text(encoding="utf-8")
    assert "gemini_hackathon" not in mod_src
    assert "cianfhoghlaim_model_registry" not in mod_src
    assert "ImageGenRouter" in comp_src

    compositor = GeminiFlashImageCompositor()
    concept = SimpleNamespace(
        subject="chemistry",
        topic="Volumetric Analysis",
        lo_text="Standardise HCl against Na2CO3",
        visual_cue="burette and conical flask",
    )
    comp_res = compositor.render(concept=concept, seed=42)
    assert comp_res.success is True
    assert len(comp_res.image_b64) > 20

    # Test wrap_png_as_pdf directly & via run_certificate_pipeline
    buf = io.BytesIO()
    Image.new("RGB", (320, 240), (30, 128, 198)).save(buf, format="PNG")
    pdf_bytes = wrap_png_as_pdf(buf.getvalue())
    assert pdf_bytes.startswith(b"%PDF-")
    opened = fitz.open(stream=pdf_bytes, filetype="pdf")
    assert len(opened) == 1
    opened.close()

    async def fake_extract_criteria(
        _pdfs: list[tuple[str, str]],
        subject_slug: str,
        stage: str,
    ) -> CertificationCriteria:
        return CertificationCriteria(
            stage=stage,
            subject_slug=subject_slug,
            award_descriptor="Exceptional",
            descriptor_vocabulary=["Volumetric precision", "Stoichiometric mastery"],
            key_competencies=["Communicating", "Critical and Creative Thinking"],
            policy_citations=[
                CertificationCitation(
                    source_pdf="ncca_chem.pdf",
                    page=4,
                    quote="Mandatory volumetric titration competency.",
                    relevance="Direct match",
                )
            ],
        )

    monkeypatch.setattr(
        "meaisinfhoghlaim.certificate.pipeline.extract_certification_criteria",
        fake_extract_criteria,
    )

    lineage_db = tmp_path / "cert_lineage.duckdb"
    cert = await run_certificate_pipeline(
        learner_id="lrn_001",
        learner_name="Aoife Ní Mhurchú",
        subject_slug="chemistry",
        stage="scoil_sinsearach",
        lo_codes=["CHEM.1.1", "CHEM.2.3"],
        ncca_policy_pdfs=[("ncca_chem.pdf", "Mandatory volumetric titration competency.")],
        lineage_db_path=lineage_db,
    )
    assert cert.png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    assert cert.pdf_bytes.startswith(b"%PDF-")
    assert cert.pdf_bytes != cert.png_bytes

    lcon = duckdb.connect(str(lineage_db), read_only=True)
    try:
        ag_rows = lcon.execute(
            "SELECT subject_slug, asset_key, asset_kind, passed_gate FROM observability.asset_generation_runs"
        ).fetchall()
        assert len(ag_rows) == 1
        assert ag_rows[0] == ("chemistry", "cert-lrn_001-chemistry", "certificate_pdf", True)
    finally:
        lcon.close()


@pytest.mark.asyncio
async def test_irish_ocr_processor_vlm_router_and_scanner_bilingual_and_mobile_export(
    tmp_path: Path,
) -> None:
    calls: list[int] = []

    class StagedIrishVlmBackend(VlmBackend):
        def chat(self, model: str, messages: list[dict[str, Any]], **_kwargs: Any) -> dict[str, Any]:
            calls.append(1)
            # First call returns poor fada-stripped Irish; fallback call returns rich fada Connacht Irish
            if len(calls) == 1:
                txt = "ta se agus bhi muinteoir sa scoil leamh scriobh paipear scrudu"
            else:
                txt = "Tá sé go maith agus bhí múinteoir agus scoláire ag léamh agus ag scríobh céard atá muid a dhéanamh."
            return {
                "model": model,
                "choices": [{"index": 0, "message": {"role": "assistant", "content": txt}}],
            }

    buf = io.BytesIO()
    Image.new("RGB", (64, 32), (255, 255, 255)).save(buf, format="PNG")

    processor = IrishOCRProcessor(
        quality_threshold=0.75,
        vlm_router=VlmRouter(backend=StagedIrishVlmBackend()),
    )
    result = await processor.process_with_fallback(buf.getvalue(), "gemma-4-e4b-vision")
    assert result["fallback_used"] is True
    assert "múinteoir" in result["text"]

    scanner = IrishDocumentScanner(
        ScannerConfig(
            use_lancedb_cloud=False,
            use_local_lakehouse=False,
            kafka_streaming=False,
        )
    )
    bilingual_prompt = scanner._build_ocr_prompt(Language.BILINGUAL)
    assert "fadas" in bilingual_prompt
    assert "á, é, í, ó, ú" in bilingual_prompt

    exports = scanner.export_for_mobile("iphone_15_pro", output_dir=tmp_path / "mobile_out")
    assert "mlx" in exports
    cfg_json = json.loads((exports["mlx"] / "config.json").read_text(encoding="utf-8"))
    assert cfg_json["max_memory_gb"] == 3.5
    assert cfg_json["target_device"] == "iphone_15_pro"


def test_training_local_lazy_transformers_import_and_langfuse_v4_callbacks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import meaisinfhoghlaim.training.local as training_local
    from meaisinfhoghlaim.training.local import langfuse_callbacks as lf_mod

    assert hasattr(training_local, "GaelicOCRMLflowCallback")
    assert hasattr(training_local, "LangfuseTrainingCallback")
    assert hasattr(training_local, "UnslothTrainer")

    lf_src = inspect.getsource(lf_mod)
    assert ".trace(" not in lf_src
    assert "langfuse.score(" not in lf_src
    assert "start_as_current_observation" in lf_src
    assert "create_score" in lf_src

    recorded_obs: list[dict[str, Any]] = []
    recorded_scores: list[dict[str, Any]] = []
    flushed: list[bool] = []

    class FakeObservation:
        def __init__(self, name: str, as_type: str, metadata: Any) -> None:
            self.name = name
            self.as_type = as_type
            self.metadata = metadata
            self.trace_id = "trace_v4_12345"
            self.id = f"obs_{len(recorded_obs)}"

        def update(self, **kwargs: Any) -> None:
            recorded_obs.append({"event": "update", "name": self.name, **kwargs})

        def end(self) -> None:
            recorded_obs.append({"event": "end", "name": self.name})

    class FakeLangfuseV4:
        @contextmanager
        def start_as_current_observation(self, *, name: str, as_type: str = "span", **kwargs: Any):
            obs = FakeObservation(name=name, as_type=as_type, metadata=kwargs.get("metadata"))
            recorded_obs.append({"event": "start", "name": name, "as_type": as_type, **kwargs})
            yield obs

        def create_score(self, **kwargs: Any) -> None:
            recorded_scores.append(kwargs)

        def flush(self) -> None:
            flushed.append(True)

    monkeypatch.setattr(lf_mod, "_get_langfuse", lambda: FakeLangfuseV4())

    cb = training_local.LangfuseTrainingCallback(model_name="gemini-4-neon-aistudio", log_every_n_steps=10)
    args = SimpleNamespace(
        num_train_epochs=2,
        per_device_train_batch_size=4,
        gradient_accumulation_steps=1,
    )
    state = SimpleNamespace(max_steps=20, global_step=10, epoch=1.0, best_metric=0.12)
    control = SimpleNamespace()

    cb.on_train_begin(args, state, control)
    cb.on_log(args, state, control, logs={"loss": 0.42})
    cb.on_evaluate(args, state, control, metrics={"eval_loss": 0.15, "eval_cer": 0.04})
    cb.on_train_end(args, state, control)

    gen_cb = training_local.LangfuseGenerationCallback(model_name="gemini-4-neon-aistudio")
    gen_cb.log_generation(
        prompt="Scríobh alt faoi Oíche Shamhna.",
        response=" Féile ársa Cheilteach is ea Oíche Shamhna.",
        latency_ms=120.5,
        token_usage={"prompt_tokens": 20, "completion_tokens": 30},
    )

    assert any(o["event"] == "start" and o["as_type"] == "generation" for o in recorded_obs)
    score_names = {s["name"] for s in recorded_scores}
    assert {"eval_loss", "character_error_rate", "best_metric", "estimated_cost_usd", "cost_usd"} <= score_names
    assert len(flushed) >= 2


def test_local_image_server_stedding_default_dir_and_asset_lineage(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert "/tmp/" not in str(local_image_server.DEFAULT_OUTPUT_DIR)
    assert local_image_server.DEFAULT_OUTPUT_DIR.parts[-3:] == ("stedding", "assets", "image_gen")

    lineage_db = tmp_path / "img_lineage.duckdb"
    monkeypatch.setenv("CIANFHOGHLAIM_LINEAGE_DB", str(lineage_db))

    out_dir = tmp_path / "renders"
    emblem = local_image_server.render_local_image(
        "Celtic bronze shield with Ogham script",
        output_dir=out_dir,
        width=512,
        height=512,
    )
    diag = local_image_server.render_scientific_diagram(
        title="Acid-Base Titration",
        subject="chemistry",
        diagram_kind="titration",
        output_dir=out_dir,
    )
    assert Path(emblem["png_path"]).is_file()
    assert Path(diag["png_path"]).is_file()

    lcon = duckdb.connect(str(lineage_db), read_only=True)
    try:
        rows = lcon.execute(
            "SELECT asset_key, asset_kind, passed_gate FROM observability.asset_generation_runs"
        ).fetchall()
        assert len(rows) == 2
        keys = {r[0] for r in rows}
        assert {emblem["asset_id"], diag["asset_id"]} == keys
    finally:
        lcon.close()
