"""CIANDLITHE Layer 2 — Materials Dagster assets (PDF OCR, Image VLM, ASR, Tier-3 Pydantic v2 labeling)."""
from __future__ import annotations

import dagster as dg
from dagster import AssetExecutionContext

VAULT_INTAKE_KEY = dg.AssetKey(["ciandlithe", "ingestion", "vault", "ciandlithe_vault_intake_inventory"])
EMAIL_BACKFILL_KEY = dg.AssetKey(["ciandlithe", "ingestion", "vault", "ciandlithe_email_chronology_backfill"])


@dg.asset(
    name="ciandlithe_pdf_multimodal_spans",
    key_prefix=["ciandlithe", "materials"],
    group_name="ciandlithe_materials",
    deps=[VAULT_INTAKE_KEY],
    description="Zero-egress PDF OCR and NormalizedBBox span extraction via local docling-serve / paddleocr / gemma-4-26B-A4B.",
    metadata={
        "zone": "B_private_vault",
        "egress_policy": "zero_egress_tier3_only",
        "module": "case_studies.multimodal_extractor.extract_pdf_multimodal_spans",
    },
    tags={"layer": "2_materials", "domain": "ciandlithe", "modality": "pdf"},
)
def ciandlithe_pdf_multimodal_spans(context) -> dg.MaterializeResult:
    try:
        from sruth.ciandlithe.case_studies import multimodal_extractor
    except ImportError:
        try:
            from case_studies import multimodal_extractor
        except ImportError as exc:
            context.log.warning("multimodal_extractor unavailable: %s", exc)
            return dg.MaterializeResult(metadata={"status": "skipped_unavailable", "error": str(exc)})
    has_fn = callable(getattr(multimodal_extractor, "extract_pdf_multimodal_spans", None))
    return dg.MaterializeResult(metadata={"status": "ready" if has_fn else "missing_entrypoint"})


@dg.asset(
    name="ciandlithe_image_vlm_spans",
    key_prefix=["ciandlithe", "materials"],
    group_name="ciandlithe_materials",
    deps=[VAULT_INTAKE_KEY],
    description="Zero-egress screenshot/image decoding, PaddleOCR, and local gemma-4-E4B VLM extraction.",
    metadata={
        "zone": "B_private_vault",
        "egress_policy": "zero_egress_tier3_only",
        "module": "case_studies.multimodal_extractor.extract_image_multimodal_spans",
    },
    tags={"layer": "2_materials", "domain": "ciandlithe", "modality": "image"},
)
def ciandlithe_image_vlm_spans(context) -> dg.MaterializeResult:
    try:
        from sruth.ciandlithe.case_studies import multimodal_extractor
    except ImportError:
        try:
            from case_studies import multimodal_extractor
        except ImportError as exc:
            context.log.warning("multimodal_extractor unavailable: %s", exc)
            return dg.MaterializeResult(metadata={"status": "skipped_unavailable", "error": str(exc)})
    has_fn = callable(getattr(multimodal_extractor, "extract_image_multimodal_spans", None))
    return dg.MaterializeResult(metadata={"status": "ready" if has_fn else "missing_entrypoint"})


@dg.asset(
    name="ciandlithe_audio_asr_transcripts",
    key_prefix=["ciandlithe", "materials"],
    group_name="ciandlithe_materials",
    deps=[VAULT_INTAKE_KEY],
    description="Local diarized ASR transcription for vault .opus/.mov/.mp4/.m4a exhibits (whisper-large-v3 + WhisperXAligner).",
    metadata={
        "zone": "B_private_vault",
        "egress_policy": "zero_egress_tier3_only",
        "module": "meaisinfhoghlaim.speech.local_vault_asr",
    },
    tags={"layer": "2_materials", "domain": "ciandlithe", "modality": "audio"},
)
def ciandlithe_audio_asr_transcripts(context) -> dg.MaterializeResult:
    try:
        from meaisinfhoghlaim.speech import local_vault_asr
    except ImportError as exc:
        context.log.warning("local_vault_asr unavailable: %s", exc)
        return dg.MaterializeResult(metadata={"status": "skipped_unavailable", "error": str(exc)})
    return dg.MaterializeResult(metadata={"status": "ready", "module": local_vault_asr.__name__})


@dg.asset(
    name="ciandlithe_structured_vault_labels",
    key_prefix=["ciandlithe", "materials"],
    group_name="ciandlithe_materials",
    deps=[
        ciandlithe_pdf_multimodal_spans,
        ciandlithe_image_vlm_spans,
        ciandlithe_audio_asr_transcripts,
        EMAIL_BACKFILL_KEY,
    ],
    description="Tier-3 zero-egress Pydantic v2 LabelVaultExhibitZeroEgress batch labeling and NI/ROI limitation calculation.",
    metadata={
        "zone": "B_private_vault",
        "egress_policy": "zero_egress_tier3_only",
        "module": "case_studies.vault_labeler.label_vault_exhibits_batch",
    },
    tags={"layer": "2_materials", "domain": "ciandlithe", "structured": "UnslothVaultOnly"},
)
def ciandlithe_structured_vault_labels(context) -> dg.MaterializeResult:
    try:
        from sruth.ciandlithe.case_studies import vault_labeler
    except ImportError:
        try:
            from case_studies import vault_labeler
        except ImportError as exc:
            context.log.warning("vault_labeler unavailable: %s", exc)
            return dg.MaterializeResult(metadata={"status": "skipped_unavailable", "error": str(exc)})
    has_fn = callable(getattr(vault_labeler, "label_vault_exhibits_batch", None))
    return dg.MaterializeResult(metadata={"status": "ready" if has_fn else "missing_entrypoint"})


LAYER2_ASSETS: list[dg.AssetsDefinition] = [
    ciandlithe_pdf_multimodal_spans,
    ciandlithe_image_vlm_spans,
    ciandlithe_audio_asr_transcripts,
    ciandlithe_structured_vault_labels,
]

__all__ = [
    "LAYER2_ASSETS",
    "ciandlithe_audio_asr_transcripts",
    "ciandlithe_structured_vault_labels",
    "ciandlithe_image_vlm_spans",
    "ciandlithe_pdf_multimodal_spans",
]
