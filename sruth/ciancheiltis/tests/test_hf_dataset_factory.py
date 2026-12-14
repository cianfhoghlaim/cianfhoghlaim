"""Offline tests for the 7-vernacular Celtic NLP HuggingFace & Unsloth dataset factory."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from sruth.ciancheiltis.meaisinfhoghlaim.hf_dataset_factory import (
    VERNACULAR_CODES,
    VERNACULAR_METADATA,
    CelticHFDatasetFactory,
    build_seed_examples,
    infer_caighdean_and_dialect,
)


def test_all_seven_vernacular_codes_registered() -> None:
    expected = ("ga", "gd", "cy", "gv", "kw", "br", "sco")
    assert VERNACULAR_CODES == expected
    assert set(VERNACULAR_METADATA.keys()) == set(expected)
    for code in expected:
        spec = VERNACULAR_METADATA[code]
        assert spec.code == code
        assert spec.autonym
        assert spec.default_dialect in spec.dialects


@pytest.mark.parametrize(
    ("vernacular", "text", "hint", "expected_caighdean", "expected_dialect"),
    [
        ("ga", "Caomhnaíonn an leabharlann lámhscríbhinní.", None, True, "caighdean"),
        ("ga", "Cad é mar atá tú fosta?", None, False, "ulster"),
        ("ga", "Céard a bhí ar siúl?", None, False, "connacht"),
        ("ga", "Ní fheadar cá bhfuil sé anso.", None, False, "munster"),
        ("ga", "Dia duit a chara", "east_belfast_turas", False, "east_belfast_turas"),
        ("gd", "Madainn mhath", None, False, "hebridean_standard"),
        ("cy", "Bore da", "gogledd", False, "gogledd"),
        ("sco", "It's a braw mornin", None, False, "ulster_scots"),
    ],
)
def test_caighdean_and_dialect_tagging(
    vernacular: str,
    text: str,
    hint: str | None,
    expected_caighdean: bool,
    expected_dialect: str,
) -> None:
    is_caighdean, dialect = infer_caighdean_and_dialect(vernacular, text, hint)  # type: ignore[arg-type]
    assert is_caighdean is expected_caighdean
    assert dialect == expected_dialect


def test_corpus_loaders_and_unsloth_messages() -> None:
    factory = CelticHFDatasetFactory()
    clarin = factory.load_clarin_uk_records(
        [
            {
                "vernacular": "cy",
                "text": "Croeso i Gymru.",
                "english_gloss": "Welcome to Wales.",
                "dialect": "cymraeg_byw",
            }
        ]
    )
    corpas = factory.load_corpas_na_gaeilge_records(
        [
            {
                "irish_text": "Tá an aimsir go breá inniu.",
                "english_gloss": "The weather is fine today.",
                "dialect": "caighdean",
            }
        ]
    )
    tg4 = factory.load_tg4_foghlaim_records(
        [
            {
                "transcript": "Cad é an scéal agat?",
                "english_gloss": "What is the news with you?",
            }
        ]
    )

    assert len(clarin) == 1 and clarin[0].source_corpus == "clarin_uk"
    assert len(corpas) == 1 and corpas[0].is_caighdean is True
    assert len(tg4) == 1 and tg4[0].dialect == "ulster" and tg4[0].is_caighdean is False

    msgs = corpas[0].to_unsloth_messages()
    assert [m["role"] for m in msgs] == ["system", "user", "assistant"]
    assert "Caighdeán" in msgs[0]["content"]
    assert msgs[2]["content"] == "Tá an aimsir go breá inniu."


def test_parquet_and_croissant_export_in_tmp_path(tmp_path: Path) -> None:
    factory = CelticHFDatasetFactory(build_seed_examples())
    result = factory.export_parquet_and_croissant(
        tmp_path / "celtic_export",
        dataset_name="ciancheiltis-test-bundle",
    )

    assert set(result.vernacular_counts.keys()) == set(VERNACULAR_CODES)
    assert result.total_examples == 10
    assert result.caighdean_count >= 1
    assert "east_belfast_turas" in result.dialect_counts
    assert "connacht" in result.dialect_counts
    assert "munster" in result.dialect_counts

    # Verify Parquet files and schema
    total_rows = 0
    for split_name, pq_path in result.parquet_files.items():
        assert pq_path.is_file()
        table = pq.read_table(pq_path)
        assert table.num_rows > 0
        total_rows += table.num_rows
        assert "messages_json" in table.column_names
        assert "is_caighdean" in table.column_names
        assert "dialect" in table.column_names
        # Verify messages_json is valid JSON chat array
        first_messages = json.loads(table["messages_json"][0].as_py())
        assert isinstance(first_messages, list) and len(first_messages) == 3
        # Verify SHA-256 matches reported checksum
        actual_sha = hashlib.sha256(pq_path.read_bytes()).hexdigest()
        assert result.sha256_by_file[pq_path.name] == actual_sha
        assert split_name in {"train", "validation", "test"}

    assert total_rows == result.total_examples

    # Verify Croissant 1.0 JSON-LD
    assert result.croissant_path.is_file()
    croissant = json.loads(result.croissant_path.read_text(encoding="utf-8"))
    assert croissant["@type"] == "sc:Dataset"
    assert croissant["conformsTo"] == "http://mlcommons.org/croissant/1.0"
    assert set(croissant["inLanguage"]) == set(VERNACULAR_CODES)
    assert len(croissant["distribution"]) == len(result.parquet_files)
    assert croissant["cianfhoghlaim:unslothLoraConfig"]["zeroCloudEgress"] is True
    assert (
        croissant["cianfhoghlaim:unslothLoraConfig"]["localEndpoint"]
        == "http://127.0.0.1:8888"
    )
