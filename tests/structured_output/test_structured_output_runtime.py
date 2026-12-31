"""Unit tests for `cianfhoghlaim.structured_output` and `schemas_src`."""
from __future__ import annotations

import os
from pathlib import Path

import pytest
from pydantic import BaseModel, Field

from cianfhoghlaim.model_registry.offline_registry import (
    build_structured_client_registry,
    is_offline_mode,
    is_zone_b_private,
)
from cianfhoghlaim.structured_output import (
    EXTRACTORS,
    DynamicSchemaBuilder,
    ExtractionCallRecord,
    ExtractionCollector,
    ExtractionUsage,
    StreamingResponseRegionParser,
    StructuredClientRegistry,
    StructuredModel,
    parse_chat_response,
    validate_structured_json,
)


class _SampleAnswer(StructuredModel):
    answer: int = Field(description="Computed integer answer")
    unit: str = "scalar"


def test_parse_chat_response_gemma_qwen_and_tool_calls() -> None:
    gemma_raw = (
        "<|channel|>thought\n17 * 23 = 391<channel|>\n"
        '<tool_call>{"city":"Bern"}</tool_call>\n'
        '{"answer": 391}'
    )
    parsed = parse_chat_response(gemma_raw)
    assert parsed.reasoning_content == "17 * 23 = 391"
    assert parsed.content == '{"answer": 391}'
    assert parsed.tool_calls == [{"city": "Bern"}]
    model = validate_structured_json(parsed.content, _SampleAnswer)
    assert model.answer == 391

    qwen_raw = '<think>Double checking arithmetic.</think>\n```json\n{"answer": 42}\n```'
    parsed_q = parse_chat_response(qwen_raw)
    assert parsed_q.reasoning_content == "Double checking arithmetic."
    model_q = validate_structured_json(parsed_q.content, _SampleAnswer)
    assert model_q.answer == 42


def test_streaming_response_region_parser_events() -> None:
    parser = StreamingResponseRegionParser()
    events = list(parser.feed("<think>step 1</think>{\"ok\":true}"))
    events.extend(parser.finalize())
    pairs = [(e.region, e.phase) for e in events]
    assert ("thinking", "open") in pairs
    assert ("thinking", "chunk") in pairs
    assert ("thinking", "close") in pairs
    assert ("content", "open") in pairs
    assert ("content", "chunk") in pairs
    assert ("content", "close") in pairs


def test_dynamic_schema_builder_replaces_type_builder() -> None:
    builder = DynamicSchemaBuilder()
    builder.CurriculumStrand.add_property("strand_code", "string", description="NCCA code")
    builder.CurriculumStrand.add_property("hours", "int", default=10)
    Model = builder.build_model("CurriculumStrand")
    assert issubclass(Model, BaseModel)
    inst = Model(strand_code="MA-1", hours=24)
    assert inst.model_dump() == {"strand_code": "MA-1", "hours": 24}
    schema = Model.model_json_schema()
    assert "strand_code" in schema["properties"]
    assert "hours" in schema["properties"]


def test_extraction_collector_tracks_usage_and_reasoning() -> None:
    collector = ExtractionCollector(name="unit_test")
    collector.record(
        ExtractionCallRecord(
            extractor_name="ExtractCurriculumSyllabus",
            model_id="unsloth/gemma-4-26B-A4B-it-GGUF",
            backend="openai_compatible",
            usage=ExtractionUsage(input_tokens=120, output_tokens=45),
            reasoning_content="Checked strand headers",
            raw_llm_response='{"ok": true}',
            http_response="200",
        )
    )
    assert collector.usage.total_tokens == 165
    assert collector.reasoning_content == "Checked strand headers"
    assert collector.http_responses() == ["200"]


def test_offline_airgap_enforces_local_endpoints_only() -> None:
    assert is_zone_b_private(Path("stedding/dlithe_vault/case.pdf"))
    assert is_offline_mode("stedding/identity/passport.pdf")
    cfg = build_structured_client_registry(source_path="stedding/chosaint_vault/doc.pdf")
    assert cfg.offline_only is True
    assert cfg.local_files_only is True

    reg = StructuredClientRegistry(source_path="stedding/dlithe_vault/doc.pdf")
    chain = reg.resolve_chain("Primary")
    assert all(ep.backend in {"openai_compatible", "hf_transformers"} for ep in chain)
    assert all(ep.local_files_only is True for ep in chain)


def test_schemas_src_registers_extractors_and_types() -> None:
    import schemas_src
    from schemas_src import extractors, types

    assert len(extractors.EXTRACTORS) >= 500
    assert hasattr(types, "ALevelAQASubject")
    assert hasattr(schemas_src, "to_dlq_table_name")
