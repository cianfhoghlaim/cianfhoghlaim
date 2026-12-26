"""Offline unit tests for `dlt_sources.local.academic_context_source`."""

from pathlib import Path

from dlt_sources.local.academic_context_source import (
    ACADEMIC_DOMAINS,
    build_academic_resources,
    classify_academic_domain,
    render_academic_context_markdown,
)


def test_classify_academic_domain_routes_modules_and_zotero_topics() -> None:
    assert (
        classify_academic_domain(
            "ollscoil_na_gaillimhe/mata/applied_statistics_1",
            "ollscoil_na_gaillimhe/mata/applied_statistics_1/lecture1.pdf",
        )
        == "statistical_inference_and_modelling"
    )
    assert (
        classify_academic_domain(
            "ollscoil_na_gaillimhe/mata/networks",
            "ollscoil_na_gaillimhe/mata/networks/complex_networks.pdf",
        )
        == "networks_and_knowledge_graphs"
    )
    assert (
        classify_academic_domain(
            "zotero",
            "zotero/Barry et al. - 2022 - gaBERT -- an Irish Language Model.pdf",
        )
        == "irish_and_low_resource_nlp"
    )
    assert (
        classify_academic_domain(
            "zotero",
            "zotero/Blecher et al. - 2023 - Nougat Neural Optical Understanding.pdf",
        )
        == "ocr_htr_and_document_ai"
    )
    assert (
        classify_academic_domain(
            "zotero",
            "zotero/Beutel et al. - 2022 - Flower Federated Learning.pdf",
        )
        == "llm_systems_agents_and_federated"
    )


def test_build_and_render_academic_context_uses_leabharlann_main_and_no_local_paths(
    tmp_path: Path,
) -> None:
    mod_dir = tmp_path / "ollscoil_na_gaillimhe" / "mata" / "applied_statistics_1"
    mod_dir.mkdir(parents=True)
    (mod_dir / "ANOVA Notes 2025.pdf").write_bytes(b"%PDF-1.4 test")

    zot_dir = tmp_path / "zotero"
    zot_dir.mkdir(parents=True)
    (zot_dir / "gaBERT Irish NLP 2022.pdf").write_bytes(b"%PDF-1.4 test")

    rows = build_academic_resources(
        tmp_path,
        source_dirs=(
            "ollscoil_na_gaillimhe/mata/applied_statistics_1",
            "zotero",
        ),
    )
    assert len(rows) == 2
    assert all("leabharlann/blob/leabharlann-main/" in r.mirror_url for r in rows)
    assert all("/Users/" not in r.mirror_url for r in rows)

    md = render_academic_context_markdown(rows)
    assert "/Users/" not in md
    assert str(tmp_path) not in md
    assert "leabharlann-main" in md
    assert len(ACADEMIC_DOMAINS) == 6
    assert "ANOVA%20Notes%202025.pdf" in md
    assert "gaBERT%20Irish%20NLP%202022.pdf" in md
