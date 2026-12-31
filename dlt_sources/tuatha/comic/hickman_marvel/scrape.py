"""hickman_marvel scrape DLT resource.

Class A comics source. Ingests Jonathan Hickman's Marvel saga descriptors
(*FF*, *Avengers / New Avengers*, *Infinity*, *Secret Wars*, *House of X /
Powers of X*, *X-Men 2019*) including Tom Muller / Hickman data-page
typographic infographic grammar & mutant-circuit synergy patterns.

Panel images and thumbnails are NEVER stored; strictly description-only under
Republic of Ireland `CRRA 2000` & `S.I. No. 567/2021` Regulation 4.
"""
from __future__ import annotations

import datetime
import os
import uuid
from collections.abc import Iterator
from typing import Any

import dlt

CANONICAL_LICENCE = "CRRA-2000-SI-567-2021-TDM-description-only"
CANONICAL_BASIS = "SI_567_2021_Reg4_TDM_NonExpressive"

_V1_PUBLICATIONS: list[dict[str, Any]] = [
    {
        "id": "ff_570_611",
        "title": "Fantastic Four #570-611 ('Solve Everything' & Council of Reeds)",
        "wikipedia_url": "https://en.wikipedia.org/wiki/Fantastic_Four_(comics)",
        "diagram_topology": "multiversal council matrix",
        "mutant_or_team_circuit": "Bridge multiversal observation & Future Foundation interdisciplinary problem-solving pod",
        "syllabus_infographic_adaptation": (
            "Adapts clean sans-serif header rules and numbered axiom callouts to "
            "LC Applied Mathematics & Physics multi-variable modelling cards."
        ),
    },
    {
        "id": "ff_1_23_future_foundation",
        "title": "FF (vol. 2) #1-23 — Future Foundation Pedagogical Cohort Diagrams",
        "wikipedia_url": "https://en.wikipedia.org/wiki/Future_Foundation",
        "diagram_topology": "modular learner pod network",
        "mutant_or_team_circuit": "Future Foundation student cohort (art, physics, biology, computation specialists)",
        "syllabus_infographic_adaptation": (
            "Structures cross-subject STEM investigation teams where each learner role "
            "contributes a typed input to a shared experimental synthesis card."
        ),
    },
    {
        "id": "avengers_2012_machine",
        "title": "Avengers (2012) #1-44 — The Avengers Machine Roster Wheel",
        "wikipedia_url": "https://en.wikipedia.org/wiki/Avengers_(Marvel_Comics)",
        "diagram_topology": "radial circuit",
        "mutant_or_team_circuit": "18-node radial Avengers Machine capability wheel with colour-coded sub-rings",
        "syllabus_infographic_adaptation": (
            "Inspires radial curriculum competency wheels mapping NCCA Senior Cycle "
            "Key Competencies and Computer Science Strand 1-3 learning outcomes."
        ),
    },
    {
        "id": "new_avengers_2013_incursions",
        "title": "New Avengers (2013) #1-33 — Incursion Geometry & Cosmology Charts",
        "wikipedia_url": "https://en.wikipedia.org/wiki/New_Avengers",
        "diagram_topology": "intersecting dual-sphere phase diagram",
        "mutant_or_team_circuit": "Illuminati analytical telemetry & overlapping orbital decay geometry",
        "syllabus_infographic_adaptation": (
            "Drives high-contrast intersecting circle / locus geometry infographics "
            "for LC Mathematics Coordinate Geometry and Venn probability spaces."
        ),
    },
    {
        "id": "infinity_2013_builders_map",
        "title": "Infinity (2013) #1-6 — Galactic Council & Builder Vector Cartography",
        "wikipedia_url": "https://en.wikipedia.org/wiki/Infinity_(Marvel_Comics_event)",
        "diagram_topology": "directed acyclic fleet transit graph",
        "mutant_or_team_circuit": "Galactic Corridor waypoint telemetry and symbolic faction glyphs",
        "syllabus_infographic_adaptation": (
            "Models directed acyclic prerequisite graphs (DAGs) across UK NCCE and "
            "NCCA Computer Science algorithmic learning progressions."
        ),
    },
    {
        "id": "secret_wars_2015_battleworld",
        "title": "Secret Wars (2015) #1-9 — Battleworld Domain Cartography & Barony Index",
        "wikipedia_url": "https://en.wikipedia.org/wiki/Secret_Wars_(2015_miniseries)",
        "diagram_topology": "voronoi regional partition map with numbered legend",
        "mutant_or_team_circuit": "41-domain geopolitical partition table pairing numeric map keys with jurisdictional metadata",
        "syllabus_infographic_adaptation": (
            "Directly informs the 8-subnation British Isles curriculum equivalency "
            "atlas (IE, EN, SC, WL, NI, IM, JE, GG) with clean numbered legend tables."
        ),
    },
    {
        "id": "house_of_x_2019_resurrection_circuit",
        "title": "House of X (2019) #1-6 — The Five Mutant Circuit & Omega Taxonomy Data Pages",
        "wikipedia_url": "https://en.wikipedia.org/wiki/House_of_X_and_Powers_of_X",
        "diagram_topology": "five-node synchronous mutant circuit & tabular Omega roster",
        "mutant_or_team_circuit": "The Five (Goldballs/Egg, Proteus, Elixir, Tempus, Hope Summers) + Cerebro backup pipeline",
        "syllabus_infographic_adaptation": (
            "Canonical template for stark white high-contrast data pages (`TaxonomyDataCard`) "
            "explaining 5-stage Chemistry titration/distillation pipelines and multi-agent workflows."
        ),
    },
    {
        "id": "powers_of_x_2019_dominion_hierarchy",
        "title": "Powers of X (2019) #1-6 — X0/X1/X2/X3 Logarithmic Timeline & Concentric Intelligence Rings",
        "wikipedia_url": "https://en.wikipedia.org/wiki/Powers_of_X",
        "diagram_topology": "concentric dominion hierarchy & base-10 logarithmic timeline",
        "mutant_or_team_circuit": "10^0 / 10^1 / 10^2 / 10^3 temporal scale index & Stronghold/Titan/Dominion hierarchy",
        "syllabus_infographic_adaptation": (
            "Structures logarithmic pH/orders-of-magnitude scales in Chemistry & Maths "
            "and layered abstraction hierarchies (Hardware -> OS -> Runtime -> Agent) in CS."
        ),
    },
]


def _live_llm_enabled() -> bool:
    return os.environ.get("LIVE_LLM", "").lower() in {"1", "true", "yes"}


@dlt.resource(
    name="marvel_hickman_comics_descriptors",
    write_disposition="merge",
    primary_key=("work", "publication_id"),
)
def marvel_hickman_panel_descriptors(
    publications: list[dict[str, Any]] | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield description-only Hickman data-page & mutant-circuit records via `structured_client`."""
    resolved_publications = _V1_PUBLICATIONS if publications is None else publications
    firecrawl_key_present = bool(os.environ.get("FIRECRAWL_API_KEY"))

    for pub in resolved_publications:
        source_url = pub["wikipedia_url"]
        source_timestamp = datetime.datetime.now(tz=datetime.UTC).isoformat()

        record: dict[str, Any] | None = None
        if _live_llm_enabled() and pub.get("local_image") is not None:
            try:
                from schemas_src import extractors as b

                descriptor = b.ExtractComicDescriptor(
                    image=pub["local_image"],
                    caption_text=f"Hickman data-page grammar: {pub['title']}",
                    source_url=source_url,
                    source_page=1,
                    work="Jonathan Hickman Marvel run",
                    language="en",
                    evidence=f"Publication: {pub['title']}",
                )
                record = descriptor.model_dump(mode="json")
            except Exception:
                record = None

        hickman_data_page = {
            "has_typographic_hierarchy": True,
            "diagram_topology": pub["diagram_topology"],
            "color_coded_nodes": True,
            "syllabus_infographic_adaptation": pub["syllabus_infographic_adaptation"],
        }

        if record is None:
            record = {
                "publication_id": pub["id"],
                "publication_title": pub["title"],
                "work": "Jonathan Hickman Marvel run",
                "medium": "comic",
                "language": "en",
                "source_url": source_url,
                "source_timestamp": source_timestamp,
                "power_event": {
                    "circuit_name": pub["mutant_or_team_circuit"],
                    "synergy_pattern": "Combinatorial multi-specialist circuit where distinct roles compose into a higher-order system.",
                },
                "visual_grammar": {
                    "layout_archetype": "Minimalist stark-white editorial data page with Swiss-grid rule lines and geometric vector nodes",
                    "diagram_topology": pub["diagram_topology"],
                },
                "palette": {
                    "background_hex": "#FAFAFA",
                    "ink_hex": "#111111",
                    "accent_hex": "#D90429",
                },
                "hickman_data_page": hickman_data_page,
                "provenance": {
                    "rights_holder": "Marvel Comics",
                    "licence": CANONICAL_LICENCE,
                    "irish_copyright_basis": CANONICAL_BASIS,
                    "derivation_class": "description_only",
                    "shippable": False,
                    "shippable_art_path": None,
                },
            }
        else:
            record["publication_id"] = pub["id"]
            record["publication_title"] = pub["title"]
            record["hickman_data_page"] = record.get("hickman_data_page") or hickman_data_page
            record["provenance"] = {
                "rights_holder": "Marvel Comics",
                "licence": CANONICAL_LICENCE,
                "irish_copyright_basis": CANONICAL_BASIS,
                "derivation_class": "description_only",
                "shippable": False,
                "shippable_art_path": None,
            }
            record.pop("thumb_blob", None)

        record["_acquisition_id"] = str(uuid.uuid4())
        record["_firecrawl_plan"] = "plan_a_keyless"
        record["_firecrawl_key_present"] = firecrawl_key_present
        yield record
