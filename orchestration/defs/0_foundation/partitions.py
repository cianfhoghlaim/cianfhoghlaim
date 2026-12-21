"""Canonical Partition Definitions for the Cianfhoghlaim Platform (Layer 0 Foundation).

Consolidates `partitions.py` and `partitions_v2.py`:
- Canonical 4-cycle `ireland_curriculum_partitions` & `ireland_curriculum_with_language`
- Canonical BIEP v3 2-axis `biep_v3_scope_year_partition` (`cianfhoghlaim_scope` x `year_partitions`)
- Runtime `CURRICULUM_CONFIG_SCHEMA`, `QUICK_CRAWL_CONFIG_SCHEMA`, and `SUBJECT_GROUPS`
- Domain, 8-subnation, Celtic language, dialect, and geospatial partitions
"""
from __future__ import annotations

from typing import Any

import structlog
from dagster import (
    Array,
    DynamicPartitionsDefinition,
    Field,
    MultiPartitionsDefinition,
    Noneable,
    StaticPartitionsDefinition,
)

# ============================================================================
# Canonical Curriculum Partitions (4 cycles + optional language)
# ============================================================================

ireland_curriculum_partitions = StaticPartitionsDefinition(
    [
        "early_childhood",
        "primary",
        "junior_cycle",
        "senior_cycle",
    ]
)

ireland_curriculum_with_language = MultiPartitionsDefinition(
    {
        "cycle": ireland_curriculum_partitions,
        "language": StaticPartitionsDefinition(["en", "ga"]),
    }
)

ireland_cycle_partitions = ireland_curriculum_partitions
ireland_language_partitions = StaticPartitionsDefinition(["en", "ga"])

# ============================================================================
# BIEP v3 2-axis scope x year partition
# ============================================================================


def scope_partition_key(
    jurisdiction: str,
    stage: str,
    subject_slug: str,
    board: str = "none",
    qualification_level: str | None = None,
    language: str = "en",
) -> str:
    """Build canonical `<jurisdiction>__<stage>__<subject_slug>__<board>__<qualification_level>__<language>` scope key."""
    return (
        f"{jurisdiction}__{stage}__{subject_slug}__{board}__"
        f"{qualification_level or 'untiered'}__{language}"
    )


year_partitions = StaticPartitionsDefinition(
    [*[str(y) for y in range(2017, 2028)], "undated"]
)

biep_v3_scope_year_partition = MultiPartitionsDefinition(
    partitions_defs={
        "scope": DynamicPartitionsDefinition(name="cianfhoghlaim_scope"),
        "year": year_partitions,
    }
)

# ============================================================================
# Subject Groups & Runtime Config Schemas
# ============================================================================

CORE_SUBJECTS = ["english", "irish", "mathematics"]

SUBJECT_GROUPS: dict[str, list[str]] = {
    "core": CORE_SUBJECTS,
    "stem": ["science", "technology", "engineering", "computer_science"],
    "humanities": ["history", "geography", "religious_education"],
    "languages": ["french", "german", "spanish", "italian"],
    "arts": ["art", "music", "drama"],
    "applied": ["business", "economics", "home_economics"],
    "practical": ["applied_technology", "graphics", "wood_technology", "engineering"],
    "wellbeing": ["pe", "sphe", "cspe", "wellbeing"],
}

ALL_SUBJECTS = sorted({s for subjects in SUBJECT_GROUPS.values() for s in subjects})


def get_subjects_for_group(group: str) -> list[str]:
    return list(SUBJECT_GROUPS.get(group, []))


def get_all_subjects() -> list[str]:
    return list(ALL_SUBJECTS)


CURRICULUM_CONFIG_SCHEMA = {
    "subjects": Field(
        Noneable(Array(str)),
        default_value=None,
        description="List of subject slugs to process. None = all subjects for the cycle.",
    ),
    "languages": Field(
        Array(str),
        default_value=["en", "ga"],
        description="Languages to crawl. Default: both English and Irish.",
    ),
    "max_pages_per_subject": Field(
        int,
        default_value=50,
        description="Maximum pages to crawl per subject per source.",
    ),
    "sources": Field(
        Array(str),
        default_value=["curriculumonline", "ncca", "examinations"],
        description="Sources to include in the crawl.",
    ),
    "deduplicate": Field(
        bool,
        default_value=True,
        description="Whether to deduplicate content across sources.",
    ),
}

QUICK_CRAWL_CONFIG_SCHEMA = {
    "subjects": Field(Array(str), default_value=CORE_SUBJECTS),
    "languages": Field(Array(str), default_value=["en"]),
    "max_pages_per_subject": Field(int, default_value=20),
}


def parse_cycle_config(partition_key: str, config: dict[str, Any]) -> dict[str, Any]:
    return {
        "cycle": partition_key,
        "subjects": config.get("subjects"),
        "languages": config.get("languages", ["en", "ga"]),
        "max_pages_per_subject": config.get("max_pages_per_subject", 50),
        "sources": config.get("sources", ["curriculumonline", "ncca", "examinations"]),
        "deduplicate": config.get("deduplicate", True),
    }


def validate_subjects(subjects: list[str] | None, cycle: str) -> list[str] | None:
    if subjects is None:
        return None
    try:
        from dlt_sources.common.curriculum_registry import SubjectRegistry

        registry = SubjectRegistry.from_default()
        cycle_subjects = [s.slug for s in registry.get_subjects_for_cycle(cycle)]
        valid_subjects = [s for s in subjects if s in cycle_subjects]
        if len(valid_subjects) != len(subjects):
            invalid = sorted(set(subjects) - set(valid_subjects))
            structlog.get_logger(__name__).warning(
                "invalid_subjects_for_cycle",
                cycle=cycle,
                invalid_subjects=invalid,
            )
        return valid_subjects if valid_subjects else None
    except ImportError:
        return subjects


# ============================================================================
# Domain, 8-Subnation, Celtic Language, Dialect & Geospatial Partitions
# ============================================================================

domain_partitions = StaticPartitionsDefinition(["ireland", "uk", "celtic"])

nation_partitions = StaticPartitionsDefinition(
    [
        "ireland",
        "england",
        "scotland",
        "wales",
        "northern_ireland",
        "isle_of_man",
        "jersey",
        "guernsey",
    ]
)

uk_nation_partitions = StaticPartitionsDefinition(
    ["england", "scotland", "wales", "northern_ireland"]
)

crown_dependency_partitions = StaticPartitionsDefinition(
    ["isle_of_man", "jersey", "guernsey"]
)

language_partitions = StaticPartitionsDefinition(["ga", "gd", "cy", "gv", "kw", "br"])
source_language_partitions = StaticPartitionsDefinition(["en", "ga", "cy"])

dialect_partitions = StaticPartitionsDefinition(["munster", "connacht", "ulster", "standard"])
dialect_area_partitions = DynamicPartitionsDefinition(name="dialect_areas")

ireland_source_partitions = StaticPartitionsDefinition(
    ["curriculumonline", "ncca", "examinations", "cso"]
)

_ALL_LEGACY_SUBJECTS = [
    "english",
    "irish",
    "mathematics",
    "science",
    "technology",
    "engineering",
    "history",
    "geography",
    "religious_education",
    "french",
    "german",
    "spanish",
    "art",
    "music",
    "drama",
    "pe",
    "sphe",
    "cspe",
    "wellbeing",
    "business",
    "economics",
    "home_economics",
    "applied_technology",
    "graphics",
    "wood_technology",
    "metalwork",
]

ireland_subject_partitions = StaticPartitionsDefinition(_ALL_LEGACY_SUBJECTS)

england_source_partitions = StaticPartitionsDefinition(["dfe", "ofsted", "aqa", "ocr", "edexcel"])
scotland_source_partitions = StaticPartitionsDefinition(["education_scotland", "sqa", "hmie"])
wales_source_partitions = StaticPartitionsDefinition(["curriculum_for_wales", "wjec", "estyn"])
ni_source_partitions = StaticPartitionsDefinition(["ccea", "eti", "deni"])

celtic_source_partitions = StaticPartitionsDefinition(
    ["duchas", "canuint", "tearma", "logainm", "treebank"]
)

geospatial_source_partitions = StaticPartitionsDefinition(
    ["geohive", "cso_small_areas", "ons_lsoa", "met_office", "ordnance_survey"]
)

ireland_multipartitions = MultiPartitionsDefinition(
    {
        "source": ireland_source_partitions,
        "language": StaticPartitionsDefinition(["en", "ga"]),
    }
)

celtic_multipartitions = MultiPartitionsDefinition(
    {
        "corpus": celtic_source_partitions,
        "language": language_partitions,
    }
)

uk_multipartitions = MultiPartitionsDefinition(
    {
        "nation": uk_nation_partitions,
        "source_type": StaticPartitionsDefinition(
            ["curriculum", "examinations", "statistics", "inspections"]
        ),
    }
)

geospatial_multipartitions = MultiPartitionsDefinition(
    {
        "source": geospatial_source_partitions,
        "region": StaticPartitionsDefinition(
            ["ireland", "northern_ireland", "scotland", "wales", "england"]
        ),
    }
)


def get_dialect_for_province(province: str) -> str:
    mapping = {
        "Cúige Mumhan": "munster",
        "Cúige Connacht": "connacht",
        "Cúige Uladh": "ulster",
        "Caighdeán Oifigiúil": "standard",
    }
    return mapping.get(province, "standard")


def get_nation_for_domain(domain: str) -> list[str]:
    domain_nations = {
        "ireland": ["ireland"],
        "uk": ["england", "scotland", "wales", "northern_ireland"],
        "celtic": ["ireland", "scotland", "wales"],
    }
    return domain_nations.get(domain, [])


def get_languages_for_nation(nation: str) -> list[str]:
    nation_languages = {
        "ireland": ["ga"],
        "scotland": ["gd"],
        "wales": ["cy"],
        "northern_ireland": ["ga"],
        "isle_of_man": ["gv"],
        "england": ["kw"],
    }
    return nation_languages.get(nation, [])


__all__ = [
    "ALL_SUBJECTS",
    "CORE_SUBJECTS",
    "CURRICULUM_CONFIG_SCHEMA",
    "QUICK_CRAWL_CONFIG_SCHEMA",
    "SUBJECT_GROUPS",
    "biep_v3_scope_year_partition",
    "celtic_multipartitions",
    "celtic_source_partitions",
    "crown_dependency_partitions",
    "dialect_area_partitions",
    "dialect_partitions",
    "domain_partitions",
    "england_source_partitions",
    "geospatial_multipartitions",
    "geospatial_source_partitions",
    "get_all_subjects",
    "get_dialect_for_province",
    "get_languages_for_nation",
    "get_nation_for_domain",
    "get_subjects_for_group",
    "ireland_curriculum_partitions",
    "ireland_curriculum_with_language",
    "ireland_cycle_partitions",
    "ireland_language_partitions",
    "ireland_multipartitions",
    "ireland_source_partitions",
    "ireland_subject_partitions",
    "language_partitions",
    "nation_partitions",
    "ni_source_partitions",
    "parse_cycle_config",
    "scope_partition_key",
    "scotland_source_partitions",
    "source_language_partitions",
    "uk_multipartitions",
    "uk_nation_partitions",
    "validate_subjects",
    "wales_source_partitions",
    "year_partitions",
]
