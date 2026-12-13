"""Tests for SpacetimeDB 1-to-1 client parity, FIBO/Unsloth endpoint fixes, Gaeilge gramadach tool, and Media-Intel corpus helpers."""
from __future__ import annotations

import pytest

from tuatha.agents.media_intel import (
    compare_class_consistency,
    extract_comic_descriptor_tool,
    extract_gameplay_descriptor_tool,
    list_descriptors_by_class,
    media_descriptor_agent,
    search_descriptors,
    summarise_corpus,
)
from tuatha.api.spacetimedb_client import (
    ANAM_FORMATIONS,
    NATIVE_CELTIC_VERNACULARS,
    SpacetimeDBClient,
    SpacetimeDBConfig,
    compute_anam_spirit_award,
)
from tuatha.asset_generation.fibo.resources import FiboResource, ValidationResource
from tuatha.asset_generation.image_gen.unsloth_client import DEFAULT_BASE_URL, UnslothClient
from tuatha.asset_generation.invoke import FIBO_AVAILABLE
from tuatha.subjects.gaeilge import gael_agent
from tuatha.tools import review_gael_gramadach


class TestSpacetimeDBParity:
    def test_vernacular_multiplier_all_eight_codes(self) -> None:
        assert NATIVE_CELTIC_VERNACULARS == {"ga", "gd", "cy", "gv", "kw", "br", "sco", "nrf"}
        for code in NATIVE_CELTIC_VERNACULARS:
            awarded, bonus = compute_anam_spirit_award(100, code)
            assert bonus is True
            assert awarded == 150
        en_awarded, en_bonus = compute_anam_spirit_award(100, "en")
        assert en_bonus is False
        assert en_awarded == 100

    async def test_g7_rejects_empty_provenance_sha256(self) -> None:
        client = SpacetimeDBClient(config=SpacetimeDBConfig(force_in_memory=True))
        with pytest.raises(ValueError, match="Evidence Ladder G7"):
            await client.award_anam_spirit(
                player_id="stud-1",
                base_amount=100,
                jurisdiction="IE",
                language_used="ga",
                provenance_sha256="   ",
            )
        with pytest.raises(ValueError, match="Evidence Ladder G7"):
            await client.record_chamber_mastery(
                player_id="stud-1",
                jurisdiction="IE",
                subject="chemistry",
                lo_code="LC-CHEM-LO-2.1",
                mastery_bp=9000,
                language_used="ga",
                provenance_sha256="",
            )

    async def test_award_anam_spirit_and_formation_upgrades(self) -> None:
        client = SpacetimeDBClient(config=SpacetimeDBConfig(force_in_memory=True))
        sha = "a" * 64
        res = await client.award_anam_spirit(
            player_id="stud-ga",
            base_amount=100,
            jurisdiction="IE",
            language_used="ga",
            provenance_sha256=sha,
        )
        assert res["ok"] is True
        state = res["state"]
        assert state["anam_spirit_balance"] == 150
        assert state["celtic_bonus_applied"] is True
        assert state["companion_level"] == 2
        assert state["companion_formation"] == "ScoutWisp"
        assert state["companion_formation"] in ANAM_FORMATIONS
        assert state["provenance_sha256"] == sha

        mastery = await client.record_chamber_mastery(
            player_id="stud-ga",
            jurisdiction="WL",
            subject="chemistry",
            lo_code="WJEC-CHEM-3.2",
            mastery_bp=9250,
            language_used="cy",
            provenance_sha256=sha,
        )
        assert mastery["state"]["mastery_records"][0]["vernacular_completed"] is True
        assert mastery["state"]["mastery_records"][0]["mastery_bp"] == 9250


class TestAssetGenerationAndAgents:
    def test_fibo_and_validation_defaults(self) -> None:
        fibo = FiboResource()
        val = ValidationResource()
        assert fibo.litellm_api_base == "http://localhost:8890/v1"
        assert str(fibo.client.base_url).rstrip("/") == "http://localhost:8890"
        assert val.litellm_api_base == "http://localhost:8888/v1"
        assert val.vlm_model_name == "unsloth/gemma-4-E4B-it-GGUF"
        assert str(val.client.base_url).rstrip("/") == "http://localhost:8888"

    def test_unsloth_client_strips_trailing_v1(self) -> None:
        assert DEFAULT_BASE_URL == "http://localhost:8890"
        c1 = UnslothClient(base_url="http://localhost:8890/v1/", api_key="test-key")
        c2 = UnslothClient(api_key="test-key")
        assert c1.base_url == "http://localhost:8890"
        assert c2.base_url == "http://localhost:8890"
        c1.close()
        c2.close()

    def test_invoke_fibo_available(self) -> None:
        assert FIBO_AVAILABLE is True

    def test_gaeilge_includes_gramadach_tool(self) -> None:
        tool_fns = [getattr(t, "func", t) for t in gael_agent.tools]
        assert review_gael_gramadach in tool_fns

    async def test_media_descriptor_agent_model_and_corpus_helpers(self) -> None:
        assert media_descriptor_agent.model != "minimax-m3"
        d1 = await extract_comic_descriptor_tool(
            image_url="",
            caption_text="Turquoise dust swarm cloak around protagonist",
            source_url="https://example.org/comic/1",
            source_page=4,
            work="Absolute Superman",
        )
        d2 = await extract_gameplay_descriptor_tool(
            image_url="",
            session_log="Athena deflect boon turquoise burst",
            source_url="https://example.org/hades/1",
            source_timestamp="2026-12-13T00:00:00Z",
            work="Hades",
        )
        assert d1["provenance"]["shippable"] is False
        assert d2["provenance"]["shippable"] is False

        comics = await list_descriptors_by_class("comic")
        assert len(comics) >= 1

        summary = await summarise_corpus()
        assert summary["total_descriptors"] >= 2
        assert summary["registered_sources"] == 13
        assert "Media-Intel" in summary["summary_en"]
        assert "Media-Intel" in summary["summary_ga"]

        consistency = await compare_class_consistency("fire")
        assert consistency["consistency_score"] > 0.0

        hits = await search_descriptors("turquoise")
        assert len(hits) >= 1
