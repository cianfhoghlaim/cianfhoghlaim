"""Tests for the X-Men: Evolution ANAM extraction (Class F animation)."""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MONOREPO_ROOT = REPO_ROOT.parents[1]
if str(MONOREPO_ROOT) not in sys.path:
    sys.path.insert(0, str(MONOREPO_ROOT))

SCHEMAS_PY = REPO_ROOT / "tuatha" / "schemas" / "__init__.py"
SOURCE_YAML = (
    REPO_ROOT / "tuatha" / "sources" / "anam" / "xmen_evolution" / "source.yaml"
)
COCO_APP = REPO_ROOT / "tuatha" / "cocoindex" / "anam" / "xmen_scenes.py"


class TestXmenStructuredSchema:
    """Pydantic v2 + `@structured_extractor` schema validation tests."""

    def test_schemas_file_exists(self) -> None:
        assert SCHEMAS_PY.exists(), f"Missing schemas file: {SCHEMAS_PY}"

    def test_defines_xmen_scene_class(self) -> None:
        from schemas_src import types

        cls = getattr(types, "XmenScene", None)
        assert cls is not None
        for field_name in (
            "scene_id",
            "character",
            "team",
            "ability_name",
            "power_class",
            "powers",
            "shippable",
        ):
            assert field_name in cls.model_fields

        usage_cls = getattr(types, "XmenPowerUsage", None)
        assert usage_cls is not None
        for field_name in ("color_hex", "particle_motion"):
            assert field_name in usage_cls.model_fields

    def test_defines_power_class_enum(self) -> None:
        from schemas_src import types

        enum_cls = getattr(types, "XmenPowerClass", None)
        assert enum_cls is not None
        members = {m.value for m in enum_cls}
        assert {"Alpha", "Beta", "Omega"}.issubset(members)

    def test_defines_team_enum(self) -> None:
        from schemas_src import types

        enum_cls = getattr(types, "XmenTeam", None)
        assert enum_cls is not None
        members = {m.value for m in enum_cls}
        assert {"XMen", "Brotherhood", "XFactor", "Independents"}.issubset(members)

    def test_defines_particle_motion_enum(self) -> None:
        from schemas_src import types

        enum_cls = getattr(types, "XmenParticleMotion", None)
        assert enum_cls is not None
        members = {m.value for m in enum_cls}
        assert {
            "RadialBurst",
            "DirectedJet",
            "AmbientAura",
            "Transformation",
            "Absorption",
        }.issubset(members)

    def test_extract_function(self) -> None:
        content = SCHEMAS_PY.read_text(encoding="utf-8")
        assert "def ExtractXmenScene(" in content
        assert "XmenSceneClient" in content
        assert "LANGUAGE: English only" in content


class TestXmenSourceYaml:
    def test_source_yaml_exists(self) -> None:
        assert SOURCE_YAML.exists(), f"Missing source.yaml: {SOURCE_YAML}"

    def test_source_yaml_shippable_false(self) -> None:
        content = SOURCE_YAML.read_text(encoding="utf-8")
        assert "shippable: false" in content

    def test_source_yaml_has_legal_notes(self) -> None:
        content = SOURCE_YAML.read_text(encoding="utf-8")
        assert "legal_notes:" in content
        assert "Marvel Animation" in content
        assert "Disney+" in content

    def test_source_yaml_no_wikipedia(self) -> None:
        content = SOURCE_YAML.read_text(encoding="utf-8")
        assert "Wikipedia Foundation" not in content

    def test_source_yaml_lance_table(self) -> None:
        content = SOURCE_YAML.read_text(encoding="utf-8")
        assert "cianfhoghlaim.tuatha.xmen.scenes" in content


class TestXmenCocoIndexApp:
    def test_coco_app_exists(self) -> None:
        assert COCO_APP.exists(), f"Missing CocoIndex app: {COCO_APP}"

    def test_coco_app_table_name(self) -> None:
        content = COCO_APP.read_text(encoding="utf-8")
        assert 'TABLE_NAME = "cianfhoghlaim.tuatha.xmen.scenes"' in content

    def test_coco_app_via_hermes(self) -> None:
        content = COCO_APP.read_text(encoding="utf-8")
        assert "Hermes" in content or "hermes_client" in content


class TestXmenCrossSourceJoin:
    def test_xmen_added_to_source_tables(self) -> None:
        anam_particles = REPO_ROOT / "tuatha" / "cocoindex" / "anam" / "anam_particles.py"
        content = anam_particles.read_text(encoding="utf-8")
        assert "cianfhoghlaim.tuatha.xmen.scenes" in content

    def test_xmen_bias_mode_balanced(self) -> None:
        anam_particles = REPO_ROOT / "tuatha" / "cocoindex" / "anam" / "anam_particles.py"
        content = anam_particles.read_text(encoding="utf-8")
        assert '"xmen.scenes": "balanced"' in content


class TestXmenDagsterAssets:
    def test_dagster_xmen_raw_scenes(self) -> None:
        anam_py = REPO_ROOT / "tuatha" / "dagster" / "anam.py"
        content = anam_py.read_text(encoding="utf-8")
        assert "def xmen_raw_scenes(" in content

    def test_dagster_xmen_scenes_embedded(self) -> None:
        anam_py = REPO_ROOT / "tuatha" / "dagster" / "anam.py"
        content = anam_py.read_text(encoding="utf-8")
        assert "def xmen_scenes_embedded(" in content
        assert "tuatha_xmen_scenes" in content


class TestXmenMediaDescriptorTool:
    def test_extract_xmen_descriptor_tool_defined(self) -> None:
        media_agent = (
            REPO_ROOT / "tuatha" / "agents" / "media_intel" / "media_descriptor_agent.py"
        )
        content = media_agent.read_text(encoding="utf-8")
        assert "def extract_xmen_descriptor_tool(" in content

    def test_extract_xmen_in_tools_list(self) -> None:
        media_agent = (
            REPO_ROOT / "tuatha" / "agents" / "media_intel" / "media_descriptor_agent.py"
        )
        content = media_agent.read_text(encoding="utf-8")
        assert '"extract_xmen_descriptor"' in content

    def test_xmen_rights_holder(self) -> None:
        media_agent = (
            REPO_ROOT / "tuatha" / "agents" / "media_intel" / "media_descriptor_agent.py"
        )
        content = media_agent.read_text(encoding="utf-8")
        assert "Marvel Animation / Disney+" in content

    def test_no_wikipedia_rights_holder(self) -> None:
        media_agent = (
            REPO_ROOT / "tuatha" / "agents" / "media_intel" / "media_descriptor_agent.py"
        )
        content = media_agent.read_text(encoding="utf-8")
        assert "Wikipedia Foundation" not in content


class TestXmenNotebookTab:
    def test_xmen_tab_exists(self) -> None:
        tab = REPO_ROOT / "tuatha" / "notebooks" / "anam" / "tabs" / "xmen_scenes.py"
        assert tab.exists()

    def test_xmen_tab_table_name(self) -> None:
        tab = REPO_ROOT / "tuatha" / "notebooks" / "anam" / "tabs" / "xmen_scenes.py"
        content = tab.read_text(encoding="utf-8")
        assert "TABLE_XMEN" in content
        assert "cianfhoghlaim.tuatha.xmen.scenes" in content

    def test_xmen_tab_celtic_deity_map(self) -> None:
        tab = REPO_ROOT / "tuatha" / "notebooks" / "anam" / "tabs" / "xmen_scenes.py"
        content = tab.read_text(encoding="utf-8")
        assert "Cyclops" in content
        assert "Taranis" in content
        assert "Cernunnos" in content
