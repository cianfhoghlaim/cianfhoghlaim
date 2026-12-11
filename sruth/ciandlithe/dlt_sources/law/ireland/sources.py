"""dlt_sources.law.ireland.sources — Ireland statutory & operational law @dlt.source wrappers.

Delegates to the 8 Irish OSINT legal sources under
``dlt_sources/ciandlithe/ireland/law/``:

Statutory sources:
1. ``irish_statute_book`` — irishstatutebook.ie ELI XML walker
2. ``doj`` — Department of Justice
3. ``lawreform`` — Law Reform Commission

Operational sources:
4. ``courts_ie`` — Courts Service Ireland (forms, judgements, fees, rules)
5. ``workplace_relations`` — Workplace Relations Commission (pages, decisions)
6. ``injuries_ie`` — Personal Injuries Assessment Board (pages, forms)
7. ``citizensinformation`` — Citizens Information Board (articles)
8. ``gov_ie_law`` — gov.ie ministerial legal publications

Every yielded record enforces ``osint_ceiling_enforced=True`` and
``analyst_review_required=True`` per ``LICENSE.md §3.8 + §5``.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

import dlt

from ...ciandlithe.ireland.law import (
    citizensinformation,
    courts_ie,
    doj,
    gov_ie_law,
    injuries_ie,
    irish_statute_book,
    lawreform,
    workplace_relations,
)
from ._factory import IrelandLawJurisdictionPipeline, ireland_law_source

STATUTORY_SOURCE_NAMES: tuple[str, ...] = ("irish_statute_book", "doj", "lawreform")
OPERATIONAL_SOURCE_NAMES: tuple[str, ...] = (
    "courts_ie",
    "workplace_relations",
    "injuries_ie",
    "citizensinformation",
    "gov_ie_law",
)
ALL_IRELAND_LAW_SOURCES: tuple[str, ...] = (
    STATUTORY_SOURCE_NAMES + OPERATIONAL_SOURCE_NAMES
)


@dataclass(frozen=True)
class IrelandLawSourceSpec:
    """Metadata describing one delegated Ireland law DLT source."""

    name: str
    law_category: str
    cohort: str
    source_fn: Callable[..., Any]
    resource_specs: tuple[tuple[str, str, list[str]], ...]
    osint_ceiling_enforced: bool = True
    analyst_review_required: bool = True


IRELAND_LAW_SOURCE_FACTORIES: dict[str, IrelandLawSourceSpec] = {
    "irish_statute_book": IrelandLawSourceSpec(
        name="irish_statute_book",
        law_category="statutory",
        cohort="statutes_si_court_rules",
        source_fn=irish_statute_book.irish_statute_book_source,
        resource_specs=(("acts", "irish_statute_book_acts", ["act_id"]),),
    ),
    "doj": IrelandLawSourceSpec(
        name="doj",
        law_category="statutory",
        cohort="statutes_si_court_rules",
        source_fn=doj.doj_source,
        resource_specs=(("pages", "doj_pages", ["url"]),),
    ),
    "lawreform": IrelandLawSourceSpec(
        name="lawreform",
        law_category="statutory",
        cohort="statutes_si_court_rules",
        source_fn=lawreform.lawreform_source,
        resource_specs=(("pages", "lawreform_pages", ["url"]),),
    ),
    "courts_ie": IrelandLawSourceSpec(
        name="courts_ie",
        law_category="operational",
        cohort="court_judgments_tribunal_decisions",
        source_fn=courts_ie.courts_ie_source,
        resource_specs=(
            ("forms", "courts_ie_forms", ["url"]),
            ("judgements", "courts_ie_judgements", ["url"]),
            ("fees", "courts_ie_fees", ["url"]),
            ("rules", "courts_ie_rules", ["url"]),
        ),
    ),
    "workplace_relations": IrelandLawSourceSpec(
        name="workplace_relations",
        law_category="operational",
        cohort="workplace_relations_wrc_et",
        source_fn=workplace_relations.workplace_relations_source,
        resource_specs=(
            ("pages", "workplace_relations_pages", ["url"]),
            ("decisions", "workplace_relations_decisions", ["url"]),
        ),
    ),
    "injuries_ie": IrelandLawSourceSpec(
        name="injuries_ie",
        law_category="operational",
        cohort="personal_injury_piab_nhs",
        source_fn=injuries_ie.injuries_ie_source,
        resource_specs=(
            ("pages", "injuries_ie_pages", ["url"]),
            ("forms", "injuries_ie_forms", ["url"]),
        ),
    ),
    "citizensinformation": IrelandLawSourceSpec(
        name="citizensinformation",
        law_category="operational",
        cohort="civil_litigation_forms",
        source_fn=citizensinformation.citizensinformation_source,
        resource_specs=(("articles", "citizensinformation_articles", ["url"]),),
    ),
    "gov_ie_law": IrelandLawSourceSpec(
        name="gov_ie_law",
        law_category="operational",
        cohort="statutes_si_court_rules",
        source_fn=gov_ie_law.gov_ie_law_source,
        resource_specs=(("pages", "gov_ie_law_pages", ["url"]),),
    ),
}


def enforce_osint_ceiling(
    row: dict[str, Any],
    *,
    source_family: str,
    law_category: str,
    cohort: str,
) -> dict[str, Any]:
    """Attach mandatory OSINT ceiling and manual-review flags to a yielded row."""
    normalized = dict(row)
    normalized.setdefault("jurisdiction", "ireland")
    normalized.setdefault("nation", "ie")
    normalized.setdefault("domain", "law")
    normalized["source_family"] = source_family
    normalized["law_category"] = law_category
    normalized.setdefault("cohort", cohort)
    normalized["osint_ceiling_enforced"] = True
    normalized["analyst_review_required"] = True
    return normalized


def _wrap_dlt_resource(
    spec: IrelandLawSourceSpec,
    *,
    underlying_resource: str,
    resource_name: str,
    primary_key: list[str],
    source_kwargs: dict[str, Any] | None = None,
) -> Any:
    """Create a DLT resource wrapper delegating to ``spec.source_fn``."""
    call_kwargs = dict(source_kwargs or {})

    @dlt.resource(
        name=resource_name,
        write_disposition="merge",
        primary_key=primary_key,
    )
    def _resource() -> Iterator[dict[str, Any]]:
        upstream = spec.source_fn(**call_kwargs)
        resource = upstream.resources[underlying_resource]
        for row in resource:
            yield enforce_osint_ceiling(
                row,
                source_family=spec.name,
                law_category=spec.law_category,
                cohort=spec.cohort,
            )

    return _resource


def _build_resources_for_names(
    names: tuple[str, ...],
    *,
    source_kwargs_by_name: dict[str, dict[str, Any]] | None = None,
) -> tuple[Any, ...]:
    """Build wrapped DLT resources for a tuple of source names."""
    kwargs_map = source_kwargs_by_name or {}
    resources: list[Any] = []
    for name in names:
        spec = IRELAND_LAW_SOURCE_FACTORIES[name]
        per_source_kwargs = kwargs_map.get(name)
        for underlying_name, wrapped_name, pk in spec.resource_specs:
            resources.append(
                _wrap_dlt_resource(
                    spec,
                    underlying_resource=underlying_name,
                    resource_name=wrapped_name,
                    primary_key=pk,
                    source_kwargs=per_source_kwargs,
                )
            )
    return tuple(resources)


def _require_osint_ceiling(osint_ceiling_enforced: bool) -> None:
    """Enforce the mandatory OSINT ceiling invariant for all Ciandlithe sources."""
    if not osint_ceiling_enforced:
        msg = "osint_ceiling_enforced must be True for Ciandlithe sources"
        raise ValueError(msg)


def _build_source_resources(
    name: str,
    *,
    osint_ceiling_enforced: bool,
    **source_kwargs: Any,
) -> Any:
    """Build wrapped DLT resource(s) for a single registered source family."""
    _require_osint_ceiling(osint_ceiling_enforced)
    spec = IRELAND_LAW_SOURCE_FACTORIES[name]
    resources = tuple(
        _wrap_dlt_resource(
            spec,
            underlying_resource=underlying_name,
            resource_name=underlying_name,
            primary_key=pk,
            source_kwargs=source_kwargs,
        )
        for underlying_name, _wrapped, pk in spec.resource_specs
    )
    return resources[0] if len(resources) == 1 else resources


@dlt.source(name="irish_statute_book_law")
def irish_statute_book_law_source(
    start_year: int = irish_statute_book.START_YEAR,
    end_year: int = irish_statute_book.END_YEAR,
    max_pages: int = 50,
    osint_ceiling_enforced: bool = True,
):
    """OSINT-enforced wrapper over ``irish_statute_book_source``."""
    return _build_source_resources(
        "irish_statute_book",
        osint_ceiling_enforced=osint_ceiling_enforced,
        start_year=start_year,
        end_year=end_year,
        max_pages=max_pages,
    )


@dlt.source(name="doj_law")
def doj_law_source(max_pages: int = 30, osint_ceiling_enforced: bool = True):
    """OSINT-enforced wrapper over ``doj_source``."""
    return _build_source_resources(
        "doj",
        osint_ceiling_enforced=osint_ceiling_enforced,
        max_pages=max_pages,
    )


@dlt.source(name="lawreform_law")
def lawreform_law_source(max_pages: int = 30, osint_ceiling_enforced: bool = True):
    """OSINT-enforced wrapper over ``lawreform_source``."""
    return _build_source_resources(
        "lawreform",
        osint_ceiling_enforced=osint_ceiling_enforced,
        max_pages=max_pages,
    )


@dlt.source(name="courts_ie_law")
def courts_ie_law_source(max_pages: int = 200, osint_ceiling_enforced: bool = True):
    """OSINT-enforced wrapper over ``courts_ie_source``."""
    return _build_source_resources(
        "courts_ie",
        osint_ceiling_enforced=osint_ceiling_enforced,
        max_pages=max_pages,
    )


@dlt.source(name="workplace_relations_law")
def workplace_relations_law_source(
    max_pages: int = 300,
    osint_ceiling_enforced: bool = True,
):
    """OSINT-enforced wrapper over ``workplace_relations_source``."""
    return _build_source_resources(
        "workplace_relations",
        osint_ceiling_enforced=osint_ceiling_enforced,
        max_pages=max_pages,
    )


@dlt.source(name="injuries_ie_law")
def injuries_ie_law_source(max_pages: int = 80, osint_ceiling_enforced: bool = True):
    """OSINT-enforced wrapper over ``injuries_ie_source``."""
    return _build_source_resources(
        "injuries_ie",
        osint_ceiling_enforced=osint_ceiling_enforced,
        max_pages=max_pages,
    )


@dlt.source(name="citizensinformation_law")
def citizensinformation_law_source(
    max_pages: int = 400,
    osint_ceiling_enforced: bool = True,
):
    """OSINT-enforced wrapper over ``citizensinformation_source``."""
    return _build_source_resources(
        "citizensinformation",
        osint_ceiling_enforced=osint_ceiling_enforced,
        max_pages=max_pages,
    )


@dlt.source(name="gov_ie_law")
def gov_ie_law_source(max_pages: int = 800, osint_ceiling_enforced: bool = True):
    """OSINT-enforced wrapper over ``gov_ie_law.gov_ie_law_source``."""
    return _build_source_resources(
        "gov_ie_law",
        osint_ceiling_enforced=osint_ceiling_enforced,
        max_pages=max_pages,
    )


@dlt.source(name="ireland_statutory_law")
def ireland_statutory_law_source(
    max_pages: int = 30,
    start_year: int = irish_statute_book.START_YEAR,
    end_year: int = irish_statute_book.END_YEAR,
    osint_ceiling_enforced: bool = True,
):
    """Composite DLT source covering Ireland's 3 statutory OSINT sources."""
    _require_osint_ceiling(osint_ceiling_enforced)
    return _build_resources_for_names(
        STATUTORY_SOURCE_NAMES,
        source_kwargs_by_name={
            "irish_statute_book": {
                "start_year": start_year,
                "end_year": end_year,
                "max_pages": max_pages,
            },
            "doj": {"max_pages": max_pages},
            "lawreform": {"max_pages": max_pages},
        },
    )


@dlt.source(name="ireland_operational_law")
def ireland_operational_law_source(
    max_pages: int = 100,
    osint_ceiling_enforced: bool = True,
):
    """Composite DLT source covering Ireland's 5 operational OSINT sources."""
    _require_osint_ceiling(osint_ceiling_enforced)
    return _build_resources_for_names(
        OPERATIONAL_SOURCE_NAMES,
        source_kwargs_by_name={
            name: {"max_pages": max_pages} for name in OPERATIONAL_SOURCE_NAMES
        },
    )


@dlt.source(name="ireland_all_law")
def ireland_all_law_source(
    max_pages: int = 50,
    start_year: int = irish_statute_book.START_YEAR,
    end_year: int = irish_statute_book.END_YEAR,
    osint_ceiling_enforced: bool = True,
):
    """Unified DLT source fan-out across all 8 Ireland statutory & operational sources."""
    _require_osint_ceiling(osint_ceiling_enforced)
    kwargs_map: dict[str, dict[str, Any]] = {
        "irish_statute_book": {
            "start_year": start_year,
            "end_year": end_year,
            "max_pages": max_pages,
        },
    }
    for name in ALL_IRELAND_LAW_SOURCES:
        if name != "irish_statute_book":
            kwargs_map[name] = {"max_pages": max_pages}
    return _build_resources_for_names(
        ALL_IRELAND_LAW_SOURCES,
        source_kwargs_by_name=kwargs_map,
    )


__all__ = [
    "ALL_IRELAND_LAW_SOURCES",
    "IRELAND_LAW_SOURCE_FACTORIES",
    "IrelandLawJurisdictionPipeline",
    "IrelandLawSourceSpec",
    "OPERATIONAL_SOURCE_NAMES",
    "STATUTORY_SOURCE_NAMES",
    "citizensinformation_law_source",
    "courts_ie_law_source",
    "doj_law_source",
    "enforce_osint_ceiling",
    "gov_ie_law_source",
    "injuries_ie_law_source",
    "ireland_all_law_source",
    "ireland_law_source",
    "ireland_operational_law_source",
    "ireland_statutory_law_source",
    "irish_statute_book_law_source",
    "lawreform_law_source",
    "workplace_relations_law_source",
]
