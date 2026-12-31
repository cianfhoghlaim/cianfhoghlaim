"""Tests for Republic of Ireland CRRA 2000 / S.I. No. 567/2021 compliance,
Sol (Dust of Krypton) -> ANAM particle formations, Aang longitudinal progression,
Jonathan Hickman data-page infographic grammar, CocoIndex v1.3 media flows,
and the 1.5x Celtic vernacular ANAM reward calculator.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
for _p in (
    REPO_ROOT,
    REPO_ROOT / "packages" / "dlt-common" / "src",
    REPO_ROOT / "packages" / "fleet" / "src",
    REPO_ROOT / "packages" / "theming" / "src",
):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from agents.adk.tools.media_library import (  # noqa: E402
    CANONICAL_IRISH_COPYRIGHT_BASIS,
    CANONICAL_IRISH_LICENCE,
    MEDIA_LIBRARY,
    Provenance,
    assert_description_only,
    get_media,
)
from cianfhoghlaim.fleet.celtic_bonus import (  # noqa: E402
    CELTIC_MULTIPLIER,
    STANDARD_MULTIPLIER,
    calculate_anam_reward,
)
from cocoindex_flows.media import (  # noqa: E402
    image_generation_flow,
    media_power_embedding,
    retro_design_embedding,
)
from dlt_sources.tuatha.comic.dc_absolute_superman import (  # noqa: E402
    SOL_ANAM_COUNTERPARTS,
    absolute_superman_anam_particles,
    absolute_superman_sol_formations,
)
from dlt_sources.tuatha.comic.hickman_marvel.scrape import (  # noqa: E402
    marvel_hickman_panel_descriptors,
)
from dlt_sources.media_games.games.hades_wow_golden_sun_pokemon.capture import (  # noqa: E402
    gameplay_capture_descriptors,
)
from dlt_sources.media_text.animation.atla_korra_aang_film.scrape import (  # noqa: E402
    avatar_frame_descriptors,
)


def test_media_library_irish_copyright_and_entries() -> None:
    assert_description_only()
    for entry in MEDIA_LIBRARY:
        assert entry.provenance.shippable is False
        assert entry.provenance.shippable_art_path is None
        assert entry.provenance.licence == CANONICAL_IRISH_LICENCE
        assert entry.provenance.irish_copyright_basis == CANONICAL_IRISH_COPYRIGHT_BASIS
        assert "fair-use" not in entry.provenance.licence.lower()

    sol = get_media("dc_absolute_superman")
    assert sol is not None
    assert sol.title == "Absolute Superman (Jason Aaron & Rafa Sandoval)"
    assert sol.structured_function == "ExtractComicParticle"
    assert sol.model_role == "sol_particle_companion"
    assert sol.provenance.rights_holder == "DC Comics"
    for formation in (
        "AmbientCloak",
        "ProtectiveBarrier",
        "KineticSwarm",
        "OghamGlyphProjection",
        "ScoutWisp",
    ):
        assert formation in sol.notes

    hickman_saga = get_media("marvel_hickman_avengers_secret_wars")
    assert hickman_saga is not None
    assert "Secret Wars" in hickman_saga.title
    assert get_media("xmen_hickman") is not None


def test_provenance_rejects_shippable_or_fair_use() -> None:
    with pytest.raises(ValueError, match="shippable must be False"):
        Provenance(rights_holder="DC Comics", shippable=True)
    with pytest.raises(ValueError, match="fair-use"):
        Provenance(rights_holder="DC Comics", licence="fair-use-description")
    with pytest.raises(ValueError, match="shippable_art_path"):
        Provenance(rights_holder="DC Comics", shippable_art_path="/tmp/panel.png")


def test_source_yamls_zero_thumb_blob_and_irish_tdm_licence() -> None:
    yaml_paths = [
        REPO_ROOT / "dlt_sources/tuatha_media_intel/comic/source.yaml",
        REPO_ROOT / "dlt_sources/tuatha_media_intel/hades/source.yaml",
        REPO_ROOT / "dlt_sources/tuatha_media_intel/gba/source.yaml",
        REPO_ROOT / "dlt_sources/media_comics/comics/hickman_marvel/source.yaml",
        REPO_ROOT / "dlt_sources/media_comics/comics/dc_absolute_superman/source.yaml",
        REPO_ROOT / "dlt_sources/media_text/animation/atla_korra_aang_film/source.yaml",
    ]
    for path in yaml_paths:
        raw = path.read_text(encoding="utf-8")
        assert "thumb_blob" not in raw, f"Forbidden thumb_blob found in {path}"
        assert "fair-use-description" not in raw, f"Forbidden fair-use-description in {path}"
        parsed = yaml.safe_load(raw)
        src = parsed.get("source", {})
        assert src.get("licence_summary") == CANONICAL_IRISH_LICENCE
        assert src.get("irish_copyright_basis") == CANONICAL_IRISH_COPYRIGHT_BASIS

    hades_raw = (REPO_ROOT / "dlt_sources/tuatha_media_intel/hades/source.yaml").read_text(
        encoding="utf-8"
    )
    assert "gba_doctor" not in hades_raw


def test_dc_absolute_superman_sol_formations_and_anam_counterparts() -> None:
    formations = list(absolute_superman_sol_formations())
    assert len(formations) == 5
    seen_states = {r["formation_state"] for r in formations}
    assert seen_states == {
        "AmbientCloak",
        "ProtectiveBarrier",
        "KineticSwarm",
        "OghamGlyphProjection",
        "ScoutWisp",
    }
    for row in formations:
        assert "thumb_blob" not in row
        assert row["provenance"]["shippable"] is False
        assert row["provenance"]["shippable_art_path"] is None
        assert row["provenance"]["licence"] == CANONICAL_IRISH_LICENCE
        assert row["provenance"]["irish_copyright_basis"] == CANONICAL_IRISH_COPYRIGHT_BASIS

    anam = list(absolute_superman_anam_particles())
    assert len(anam) == 5
    assert {r["celtic_deity"] for r in anam} == {
        "Lugh",
        "Brigid",
        "Manannan",
        "Ogma",
        "TheDagda",
    }
    assert SOL_ANAM_COUNTERPARTS == {
        "AmbientCloak": "Lugh",
        "ProtectiveBarrier": "Brigid",
        "KineticSwarm": "Manannan",
        "OghamGlyphProjection": "Ogma",
        "ScoutWisp": "TheDagda",
    }
    for row in anam:
        assert row["provenance"]["shippable"] is False
        assert "ga" in row["vernacular_descriptions"]


def test_aang_progression_hickman_grammar_and_no_legacy_dsl_imports() -> None:
    source_files = [
        REPO_ROOT / "dlt_sources/media_games/games/hades_wow_golden_sun_pokemon/capture.py",
        REPO_ROOT / "dlt_sources/media_comics/comics/hickman_marvel/scrape.py",
        REPO_ROOT / "dlt_sources/media_text/animation/atla_korra_aang_film/scrape.py",
        REPO_ROOT / "dlt_sources/media_comics/comics/dc_absolute_superman/absolute_superman_ingest.py",
    ]
    _legacy_pkg = "ba" + "ml_src"
    for sf in source_files:
        txt = sf.read_text(encoding="utf-8")
        assert f"from {_legacy_pkg}." not in txt, f"Illegal import from {_legacy_pkg} in {sf}"
        assert "from schemas_src import extractors as b" in txt

    atla_rows = list(avatar_frame_descriptors())
    aang_stages = [r for r in atla_rows if r["stage_id"].startswith("aang_stage")]
    assert len(aang_stages) == 6
    assert [r["progression_stage"]["stage_index"] for r in aang_stages] == [1, 2, 3, 4, 5, 6]
    for r in atla_rows:
        assert r["provenance"]["shippable"] is False
        assert r["provenance"]["licence"] == CANONICAL_IRISH_LICENCE

    hickman_rows = list(marvel_hickman_panel_descriptors())
    assert len(hickman_rows) >= 8
    for r in hickman_rows:
        assert r["hickman_data_page"]["has_typographic_hierarchy"] is True
        assert r["hickman_data_page"]["syllabus_infographic_adaptation"]
        assert r["provenance"]["shippable"] is False

    game_rows = list(gameplay_capture_descriptors())
    assert len(game_rows) >= 4
    for r in game_rows:
        assert r["provenance"]["shippable"] is False
        assert r["provenance"]["licence"] == CANONICAL_IRISH_LICENCE


def test_cocoindex_media_flows_enforce_non_shippable_and_primary_keys() -> None:
    assert media_power_embedding.PRIMARY_KEY_COLUMNS == ("media_class", "media_key")
    assert retro_design_embedding.PRIMARY_KEY_COLUMNS == ("platform", "game_id", "scene_id")
    assert image_generation_flow.PRIMARY_KEY_COLUMNS == ("asset_id",)

    with pytest.raises(ValueError, match="shippable"):
        media_power_embedding.validate_power_descriptor_non_shippable(
            {"provenance": {"shippable": True}}, media_key="bad"
        )
    with pytest.raises(ValueError, match="thumb_blob"):
        media_power_embedding.validate_power_descriptor_non_shippable(
            {"thumb_blob": b"123", "provenance": {"shippable": False}}, media_key="bad"
        )


def test_celtic_1_5x_anam_bonus_and_g7_provenance() -> None:
    real_sha = "54b295b296ef92772da0c121781e5dd02860d1b8cfe27bbe541c3be2792d66ed"

    with pytest.raises(ValueError, match="G7 Provenance"):
        calculate_anam_reward(100, "IE", "ga", "", 1.0)
    with pytest.raises(ValueError, match="G7 Provenance"):
        calculate_anam_reward(100, "IE", "ga", "   ", 1.0)

    ga_reward = calculate_anam_reward(100, "IE", "ga", real_sha, 1.0)
    assert ga_reward.multiplier == CELTIC_MULTIPLIER == 1.5
    assert ga_reward.awarded_anam == 150
    assert ga_reward.celtic_bonus_applied is True
    assert ga_reward.companion_evolution_unlocked is True
    assert ga_reward.companion_formation == "OghamGlyphProjection"
    assert ga_reward.celtic_deity_patron == "Ogma"

    en_reward = calculate_anam_reward(100, "IE", "en", real_sha, 1.0)
    assert en_reward.multiplier == STANDARD_MULTIPLIER == 1.0
    assert en_reward.awarded_anam == 100
    assert en_reward.celtic_bonus_applied is False
    assert en_reward.companion_evolution_unlocked is False

    for jur, lang in (
        ("WL", "cy"),
        ("SC", "gd"),
        ("SC", "sco"),
        ("IM", "gv"),
        ("EN", "kw"),
        ("NI", "uls"),
        ("JE", "nrf-je"),
        ("GG", "nrf-gg"),
    ):
        r = calculate_anam_reward(20, jur, lang, real_sha, 1.0)
        assert r.multiplier == 1.5
        assert r.awarded_anam == 30
        assert r.companion_evolution_unlocked is True
