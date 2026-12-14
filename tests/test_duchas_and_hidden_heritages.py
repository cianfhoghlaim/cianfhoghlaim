"""Comprehensive unit tests for Track 4: Dúchas Bailiúchán na Scol HTR & Hidden Heritages."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import duckdb
import pytest
import yaml


@pytest.fixture
def lineage_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point `RunLineageRecorder` and `USE_LOCAL_SCRAPES` at an isolated temporary DuckDB."""
    db_file = tmp_path / "test_lineage.duckdb"
    monkeypatch.setenv("CIANFHOGHLAIM_LINEAGE_DB", str(db_file))
    monkeypatch.setenv("TUATHA_ENABLE_REMOTE_TELEMETRY", "0")
    monkeypatch.setenv("USE_LOCAL_SCRAPES", "true")
    return db_file


def _fetch_lineage_rows(db_file: Path) -> list[tuple[str, str, int, str]]:
    conn = duckdb.connect(str(db_file), read_only=True)
    try:
        return conn.execute(
            "SELECT pipeline_stage, source_path, rows_emitted, status "
            "FROM observability.file_processing_runs ORDER BY started_at"
        ).fetchall()
    finally:
        conn.close()


def test_lexicographic_duchas_import() -> None:
    """`dlt_sources.lexicographic.duchas` imports cleanly via `_http_factories`."""
    from dlt_sources.lexicographic.duchas import _get_duchas_factory, duchas_source

    factory = _get_duchas_factory()
    assert factory.base_url == "https://www.duchas.ie"
    src = duchas_source(collection="cbes", max_pages=1)
    assert "volumes" in src.resources
    assert "schools_xml" in src.resources


def test_transcription_line_and_tei_xml_parsing(monkeypatch: pytest.MonkeyPatch) -> None:
    """`TranscriptionLine` & `PageTranscription` sync bbox/x/y/width/height and TEI metadata."""
    from dlt_sources.cultural_heritage._duchas_corpus_helpers import (
        PageTranscription,
        TranscriptionLine,
        _fetch_page_transcription,
        _parse_tei_transcription,
    )

    line_from_bbox = TranscriptionLine(
        line_id="l_01",
        line_number=1,
        text="Ḃí sgeul mór aige.",
        bbox=(40, 80, 520, 32),
    )
    assert line_from_bbox.x == 40
    assert line_from_bbox.y == 80
    assert line_from_bbox.width == 520
    assert line_from_bbox.height == 32

    line_from_xywh = TranscriptionLine(
        line_number=2,
        text="Tháinig sé san oidhche.",
        x=45,
        y=120,
        width=500,
        height=30,
    )
    assert line_from_xywh.bbox == (45, 120, 500, 30)
    assert line_from_xywh.line_id == "line_0002"

    sample_tei = (
        '<TEI xmlns="http://www.tei-c.org/ns/1.0">'
        "<teiHeader><fileDesc><titleStmt><respStmt><name>Máire Ní Ógáin</name></respStmt></titleStmt>"
        "<publicationStmt><date>2024-03-17</date></publicationStmt></fileDesc></teiHeader>"
        '<text><body><pb n="12"/>'
        '<lb xml:id="L1" facs="50,30,600,34"/>Ḃí fear fadó i gConamara.<lb xml:id="L2" bbox="50,75,580,34"/>'
        "D'inis sé <unclear>sgeul</unclear> ⁊ <gap/> don mhuintir."
        "</body></text></TEI>"
    )
    parsed = _parse_tei_transcription(sample_tei)
    assert len(parsed) == 2
    assert parsed[0].line_id == "L1"
    assert parsed[0].line_number == 1
    assert parsed[0].bbox == (50, 30, 600, 34)
    assert parsed[0].x == 50 and parsed[0].width == 600
    assert "[sgeul?]" in parsed[1].text
    assert "[...]" in parsed[1].text
    # Ensure `<unclear>sgeul</unclear>` does not duplicate "sgeul" outside brackets
    assert parsed[1].text.count("sgeul") == 1

    monkeypatch.setenv("USE_LOCAL_SCRAPES", "true")
    page_trans = _fetch_page_transcription("0062", "5001201", "cbes")
    assert isinstance(page_trans, PageTranscription)
    assert page_trans.transcriber != ""
    assert page_trans.transcription_date != ""
    assert len(page_trans.lines) == 3


def test_cultural_heritage_duchas_cbes_local_and_api_headers(
    lineage_db: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`cultural_heritage.duchas` supports `USE_LOCAL_SCRAPES`, Gaois API v0.6 key header, & lineage."""
    from dlt_sources.cultural_heritage.duchas import _get_duchas_factory, duchas_source

    monkeypatch.setenv("GAOIS_API_KEY", "test-gaois-secret-key")
    factory = _get_duchas_factory()
    assert factory.headers.get("X-Api-Key") == "test-gaois-secret-key"

    src = duchas_source(collection="cbes", county="Galway")
    volumes = list(src.resources["volumes"])
    stories = list(src.resources["stories"])
    schools = list(src.resources["schools_xml"])

    assert len(volumes) == 1
    assert volumes[0]["county"] == "Galway"
    assert len(stories) == 1
    assert "sgeul" in stories[0]["transcript"].lower()
    assert len(schools) == 1
    assert schools[0]["school_name"] == "Scoil Náisiúnta an Spidéil"

    lineage_rows = _fetch_lineage_rows(lineage_db)
    stages = {r[0] for r in lineage_rows}
    assert "duchas_volumes_ingest" in stages
    assert "duchas_stories_ingest" in stages
    assert "duchas_schools_xml_ingest" in stages


def test_duchas_images_and_htr_sources_no_placeholders(
    lineage_db: Path,
    tmp_path: Path,
) -> None:
    """`duchas_corpus`, `duchas_images`, and `duchas_images_htr` are `@dlt.source`s without placeholders."""
    from dlt.extract.source import DltSource

    from dlt_sources.cultural_heritage.duchas_corpus import (
        duchas_images_source as corpus_images_source,
    )
    from dlt_sources.cultural_heritage.duchas_images import duchas_images_source
    from dlt_sources.cultural_heritage.duchas_images_htr import (
        _fetch_page_data,
        duchas_images_htr_source,
    )

    s1 = corpus_images_source(download_images=True)
    s2 = duchas_images_source(download_images=True)
    assert isinstance(s1, DltSource)
    assert isinstance(s2, DltSource)

    pages = list(s2.resources["manuscript_pages"])
    trans = list(s2.resources["transcriptions"])
    corrs = list(s2.resources["meitheal_corrections"])
    samples = list(s2.resources["training_samples"])

    assert len(pages) == 3
    assert all(p.get("image_bytes") for p in pages)
    assert len(trans) == 3
    assert all(t["transcriber"] for t in trans)
    assert len(corrs) >= 3
    assert all(c["volume_number"] != "placeholder" for c in corrs)
    assert len(samples) == 3
    assert all(s["sample_id"] != "placeholder" for s in samples)

    # Verify `duchas_images_htr_source` offline + `_fetch_page_data` call signatures
    htr_src = duchas_images_htr_source(
        county="Kerry",
        download_images=True,
        image_output_dir=tmp_path / "htr_imgs",
    )
    htr_pages = list(htr_src.resources["manuscript_pages_htr"])
    assert len(htr_pages) == 1
    assert Path(htr_pages[0]["image_path"]).exists()
    assert htr_pages[0]["page_width"] > 0

    # Also unit-test live `_fetch_page_data` helper call-signature path with a mocked client
    mock_client = MagicMock()
    html_resp = MagicMock()
    html_resp.text = (
        "<html><body><span class='county-name'>Galway</span>"
        "<span class='school-name'>An Spidéal</span>"
        "<span class='teacher-name'>Seán Ó Flatharta</span></body></html>"
    )
    html_resp.raise_for_status.return_value = None
    mock_client.get.return_value = html_resp

    rec = _fetch_page_data(
        mock_client,
        collection="cbes",
        volume_number=62,
        page_id=5001201,
        download_images=True,
        image_size="full",
        image_dir=tmp_path / "htr_live_mock",
    )
    assert rec is not None
    assert "doras.gaois.ie" in rec["image_url"]
    assert "sgeul" in rec["transcription_text"].lower()
    assert Path(rec["image_path"]).exists()


def test_caighdean_seanchlo_and_pre_standard_normalization(tmp_path: Path) -> None:
    """`CaighdeanTransform` normalizes Cló Gaelach punctum delens, `⁊`, and pre-1948 spellings offline."""
    from cocoindex_flows._shared.caighdean_standardize import CaighdeanTransform

    # Point at an empty temp dir to guarantee external `pairs.txt` is absent
    caighdean = CaighdeanTransform(data_dir=tmp_path / "nonexistent_caighdean_dir")

    # Test all 9 punctum delens consonants (lowercase + uppercase)
    punctum_sample = "ḃ ċ ḋ ḟ ġ ṁ ṗ ṡ ṫ Ḃ Ċ Ḋ Ḟ Ġ Ṁ Ph Ṡ Ṫ"
    norm_punctum = caighdean.transform(punctum_sample).transformed
    assert norm_punctum == "bh ch dh fh gh mh ph sh th Bh Ch Dh Fh Gh Mh Ph Sh Th"

    # Test pre-reform Dúchas Bailiúchán na Scol sentence
    diplomatic = (
        "Ḃí sgeul mór ⁊ sgeulta i nGaedhilg san oidhche sin: "
        "biadh go ceann bliadhna, bliadhain amháin, ceud fear chum an bhaile, "
        "athrughadh fearrde ⁊ d'imthigh an scéalaidhe."
    )
    res = caighdean.transform(diplomatic)
    assert res.was_modified
    out = res.transformed

    assert "Bhí scéal mór agus scéalta i nGaeilge san oíche sin:" in out
    assert "bia go ceann bliana, bliain amháin, céad fear chun an bhaile," in out
    assert "athrú fearrde agus d'imigh an scéalaí." in out
    assert caighdean.standardize("gaedhilge") == "Gaeilge"


def test_colpali_ogham_range_and_baml_multimodal_signatures() -> None:
    """`ColPaliAligner` detects Ogham `0x1680..0x169F` (not Yi `0xA000..0xA4CF`) and BAML takes `image`."""
    from meaisinfhoghlaim.alignment.colpali_aligner import ColPaliAligner

    aligner = ColPaliAligner(device="cpu")
    ogham_feats = aligner.detect_gaelic_features("ᚁᚂᚃᚄᚅ")  # U+1681..U+1685 Ogham
    assert ogham_feats["has_ogham"] is True
    assert ogham_feats["has_seanchlo"] is True

    yi_feats = aligner.detect_gaelic_features("\ua000\ua123")  # Yi Syllables (previously mislabeled)
    assert yi_feats["has_ogham"] is False
    assert yi_feats["has_seanchlo"] is False

    punctum_feats = aligner.detect_gaelic_features("Ḋún ⁊ Ḃaile")
    assert punctum_feats["has_punctum_delens"] is True
    assert punctum_feats["has_tironian_et"] is True

    baml_text = Path(
        "/Users/cianmacandeisigh/dev/cianfhoghlaim/baml_src/celtic/gaois/duchas.baml"
    ).read_text(encoding="utf-8")
    assert "function ExtractDuchasImageBoundingBox(\n  page_image: image," in baml_text
    assert "function ExtractDuchasTranscription(\n  handwritten_image: image," in baml_text


def test_irish_htr_dataset_generator_process_duchas_source(
    lineage_db: Path,
    tmp_path: Path,
) -> None:
    """`IrishHTRDatasetGenerator.process_duchas_source()` emits segmented samples + Caighdeán text."""
    from meaisinfhoghlaim.datasets.irish_htr_dataset import (
        DatasetConfig,
        IrishHTRDatasetGenerator,
    )

    cfg = DatasetConfig(
        output_dir=str(tmp_path / "htr_out"),
        enable_augmentation=False,
        use_lancedb=False,
    )
    gen = IrishHTRDatasetGenerator(config=cfg)
    emitted = gen.process_duchas_source(county="Galway", max_pages=2)

    assert emitted > 0
    assert len(gen.samples) == emitted
    first = gen.samples[0]
    assert first.diplomatic_transcription != ""
    assert first.standardized_transcription != ""
    # Diplomatic had seanchló / pre-1948 forms; standardized has modern Caighdeán forms
    all_std = " ".join(s.standardized_transcription for s in gen.samples)
    assert "scéal" in all_std or "oíche" in all_std or "Gaeilge" in all_std

    unsloth_row = first.to_unsloth_format()
    assert "diplomatic_transcription" in unsloth_row["metadata"]
    assert "standardized_transcription" in unsloth_row["metadata"]

    stages = {r[0] for r in _fetch_lineage_rows(lineage_db)}
    assert "irish_htr_dataset_generation" in stages


def test_hidden_heritages_and_extended_cross_gaelic_alignment(lineage_db: Path) -> None:
    """`hidden_heritages_source` & `hidden_heritages_extended_source` emit `ga`+`gd` ATU rows & alignments."""
    from dlt_sources.cultural_heritage import hidden_heritages_extended
    from dlt_sources.cultural_heritage.hidden_heritages import hidden_heritages_source
    from dlt_sources.cultural_heritage.hidden_heritages_extended import (
        hidden_heritages_extended_source,
    )

    src = hidden_heritages_source()
    tales = list(src.resources["tales"])
    lines = list(src.resources["manuscript_lines"])
    atu_variants = list(src.resources["atu_variants"])

    langs = {t["language"] for t in tales}
    assert langs == {"ga", "gd"}
    collections = {t["collection"] for t in tales}
    assert collections == {"CBE", "SSS"}
    atu_numbers = {v["atu_number"] for v in atu_variants}
    assert {"ATU 300", "ATU 480", "ATU 707"}.issubset(atu_numbers)
    assert len(lines) >= 12
    assert all(t["source_url"].startswith("https://www.hiddenheritages.ai/") for t in tales)

    # Verify non-existent `hiddenheritage.duchas.ie` domain is completely removed
    ext_source_code = Path(hidden_heritages_extended.__file__).read_text(encoding="utf-8")
    assert "hiddenheritage.duchas.ie" not in ext_source_code

    ext_src = hidden_heritages_extended_source()
    alignments = list(ext_src.resources["cross_gaelic_atu_alignments"])
    oral_histories = list(ext_src.resources["oral_histories"])
    place_lore = list(ext_src.resources["place_name_lore"])

    assert len(alignments) == 3
    aligned_atus = {a["atu_number"] for a in alignments}
    assert aligned_atus == {"ATU 300", "ATU 480", "ATU 707"}
    for row in alignments:
        assert row["motif_jaccard_score"] > 0.0
        assert row["cognate_count"] >= 1
        assert row["distance_km"] is not None and row["distance_km"] > 100.0

    assert len(oral_histories) == len(tales)
    assert len(place_lore) == len(tales)

    stages = {r[0] for r in _fetch_lineage_rows(lineage_db)}
    assert "hidden_heritages_tales_ingest" in stages
    assert "hidden_heritages_cross_gaelic_alignment" in stages


def test_hidden_heritages_cocoindex_dagster_defs_and_codeolas_catalog(
    lineage_db: Path,
    tmp_path: Path,
) -> None:
    """Verify CocoIndex App, Dagster `defs.yaml`, and Códeolas `tuatha_history.yaml` entries."""
    from cianfhoghlaim.codeolas.catalog import load_catalog, validate_paths
    from cocoindex_flows.cultural_heritage import hidden_heritages_embedding
    from dlt_sources.cultural_heritage.hidden_heritages import hidden_heritages_source

    # 1. CocoIndex flow payload + DuckDB reader
    tales = list(hidden_heritages_source().resources["tales"])
    chunk_payload = hidden_heritages_embedding.build_chunk_payload(tales[0])
    assert chunk_payload["chunk_id"].startswith("hidden_heritages:")
    assert chunk_payload["atu_number"] == "ATU 300"
    assert (
        hidden_heritages_embedding.HIDDEN_HERITAGES_CHUNKS_TABLE
        == "cianfhoghlaim.language.hidden_heritages_chunks"
    )

    sample_db = tmp_path / "hh_sample.duckdb"
    con = duckdb.connect(str(sample_db))
    con.execute("CREATE SCHEMA hidden_heritages")
    con.execute(
        "CREATE TABLE hidden_heritages.tales (tale_id VARCHAR, language VARCHAR, title VARCHAR, transcription VARCHAR)"
    )
    con.execute(
        "INSERT INTO hidden_heritages.tales VALUES ('cbe_1', 'ga', 'Sgeul', 'Ḃí sgeul mór ann.')"
    )
    con.close()
    read_rows = hidden_heritages_embedding.read_hidden_heritages_tales(db_path=sample_db)
    assert len(read_rows) == 1
    assert read_rows[0]["tale_id"] == "cbe_1"

    # 2. Dagster pipeline defs.yaml
    defs_path = Path(
        "/Users/cianmacandeisigh/dev/cianfhoghlaim/orchestration/pipelines/cultural_heritage/hidden_heritages/defs.yaml"
    )
    assert defs_path.is_file()
    defs_data = yaml.safe_load(defs_path.read_text(encoding="utf-8"))
    assert defs_data["type"] == "orchestration.components.CelticDltLoadCollectionComponent"
    assert (
        defs_data["attributes"]["loads"][0]["source"]
        == "dlt_sources.cultural_heritage.hidden_heritages"
    )

    # 3. Códeolas catalog validation
    catalog_dir = Path(
        "/Users/cianmacandeisigh/dev/cianfhoghlaim/packages/codeolas/catalog"
    )
    sources = load_catalog(catalog_dir)
    assert validate_paths(sources) == []
    source_ids = {s.id for s in sources}
    assert {
        "docs.gaois.duchas",
        "docs.gaois.hiddenheritages",
        "docs.ria.corpas",
        "docs.dias.isos",
    }.issubset(source_ids)
