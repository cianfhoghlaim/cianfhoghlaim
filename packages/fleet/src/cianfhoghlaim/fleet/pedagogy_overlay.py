"""cianfhoghlaim.fleet.pedagogy_overlay — canonical 12 NCCE pedagogy principles
and learning-graph cell annotation engine.

Promoted into `packages/fleet` with zero cross-`sruth` imports. Provides the
12 evidence-based computing/STEM pedagogy principles (`PRIMM`, `Dual Coding`,
`Semantic Waves`, `Pair programming`, `Worked examples`, `Lead with concepts`,
`Live coding`, `Formative assessment`, `Talking points`, `Unplugged first`,
`Spaced retrieval`, `Interleaving`) and deterministic + Pydantic v2-backed cell overlay.
"""
from __future__ import annotations

import datetime as _dt
import logging
import os
from dataclasses import asdict, dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PedagogyPrinciple:
    """One evidence-based pedagogy principle from the NCCE 12-principle framework."""

    id: str
    name: str
    summary: str
    how_to_apply: str
    examples: tuple[str, ...] = field(default_factory=tuple)


CANONICAL_PEDAGOGY_PRINCIPLES: tuple[PedagogyPrinciple, ...] = (
    PedagogyPrinciple(
        id="primm",
        name="PRIMM",
        summary="Predict → Run → Investigate → Modify → Make",
        how_to_apply=(
            "Present working code or a chemical/mathematical model first; ask learners "
            "to predict output before execution, investigate structure, modify parameters, "
            "and make an original solution."
        ),
        examples=("Predict Python loop trace before execution", "Modify ALT2 dataset filter"),
    ),
    PedagogyPrinciple(
        id="dual_coding",
        name="Dual Coding",
        summary="Pair verbal/symbolic explanations with clean structural visual diagrams",
        how_to_apply=(
            "Pair every formal specification clause or algorithm with a high-contrast "
            "Hickman-style data card, state machine, or apparatus schematic."
        ),
        examples=("Stack frame diagram beside recursion", "Liebig distillation vector schematic"),
    ),
    PedagogyPrinciple(
        id="semantic_waves",
        name="Semantic Waves",
        summary="Unpack abstract concepts into concrete examples, then repack into formal terminology",
        how_to_apply=(
            "Descend the semantic wave from formal syllabus notation to concrete physical/code "
            "analogies, then ascend back to precise bilingual technical vocabulary."
        ),
        examples=("Analogy -> Python trace -> Big-O notation", "Vinegar titration -> molarity stoichiometry"),
    ),
    PedagogyPrinciple(
        id="worked_examples",
        name="Worked Examples",
        summary="Model complete expert step-by-step derivations before faded independent practice",
        how_to_apply=(
            "Provide explicit step rubrics (method marks + accuracy marks) and fade "
            "scaffolding progressively across exercises."
        ),
        examples=("Step-by-step first-principles derivative", "Primary standard Na2CO3 molarity calculation"),
    ),
    PedagogyPrinciple(
        id="pair_programming",
        name="Pair Programming",
        summary="Structured driver + navigator collaboration with role rotation",
        how_to_apply="Alternate tactical implementation (driver) and strategic verification (navigator).",
        examples=("ALT1 collaborative web/data artefact", "Peer rubric verification"),
    ),
    PedagogyPrinciple(
        id="lead_with_concepts",
        name="Lead with Concepts",
        summary="Anchor new abstractions in prior conceptual mental models before syntax",
        how_to_apply="Establish conceptual invariants before introducing language-specific punctuation.",
        examples=("State transitions before `while` syntax", "Equilibrium balance before Kc algebra"),
    ),
    PedagogyPrinciple(
        id="live_coding",
        name="Live Coding",
        summary="Model authentic problem-solving and debugging out loud",
        how_to_apply="Surface diagnostic reasoning when encountering edge cases and syntax/unit errors.",
        examples=("Live boundary-value test debugging", "Dimensional analysis sanity check"),
    ),
    PedagogyPrinciple(
        id="formative_assessment",
        name="Formative Assessment",
        summary="Frequent low-stakes diagnostic checks targeting known misconceptions",
        how_to_apply="Embed hinge questions and handwriting HTR step checks every 10-15 minutes.",
        examples=("3-choice trace hinge question", "Meniscus & indicator colour checkpoint"),
    ),
    PedagogyPrinciple(
        id="talking_points",
        name="Talking Points",
        summary="Structured bilingual oral reasoning stems",
        how_to_apply="Prompt learners to articulate reasoning in English and native Celtic vernaculars.",
        examples=("Explain algorithm complexity as Gaeilge / Cymraeg",),
    ),
    PedagogyPrinciple(
        id="unplugged_first",
        name="Unplugged First",
        summary="Kinaesthetic / tangible modelling prior to digital abstraction",
        how_to_apply="Use physical cards, molecular models, or paper state graphs before code.",
        examples=("Card-sort merge sort", "Paper FSM transition walk"),
    ),
    PedagogyPrinciple(
        id="spaced_retrieval",
        name="Spaced Retrieval",
        summary="Revisit foundational skills across expanding intervals",
        how_to_apply="Schedule 1-week, 1-month, and 1-term bilingual recall quests.",
        examples=("Stoichiometry + calculus starter retrieval",),
    ),
    PedagogyPrinciple(
        id="interleaving",
        name="Interleaving",
        summary="Mix distinct problem archetypes so learners practise strategy selection",
        how_to_apply="Blend differentiation, integration, and coordinate geometry or sorting + searching.",
        examples=("Mixed Strand 1-3 CS problem set",),
    ),
)


def list_pedagogy_principles() -> list[dict[str, Any]]:
    return [asdict(p) for p in CANONICAL_PEDAGOGY_PRINCIPLES]


def _heuristic_principles_for_cell(cell_text: str) -> list[str]:
    lowered = cell_text.lower()
    matched: list[str] = []
    if any(k in lowered for k in ("code", "python", "program", "loop", "function", "alt")):
        matched.append("primm")
    if any(k in lowered for k in ("diagram", "graph", "visual", "state", "flow", "architecture")):
        matched.append("dual_coding")
    if any(k in lowered for k in ("abstract", "model", "concept", "system", "protocol", "wave")):
        matched.append("semantic_waves")
    if any(k in lowered for k in ("step", "derive", "calculate", "trace", "solve")):
        matched.append("worked_examples")
    if not matched:
        matched = ["primm", "dual_coding", "semantic_waves"]
    return matched


def apply_pedagogy_overlay(
    graph: dict[str, Any],
    principles: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Annotate every cell in `graph` with matching pedagogy principle IDs."""
    resolved_principles = principles or list_pedagogy_principles()
    now_iso = _dt.datetime.now(_dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    if os.environ.get("LIVE_LLM", "").lower() in {"1", "true", "yes"}:
        try:
            from schemas_src import extractors as b

            if hasattr(b, "ApplyPedagogyPrinciples"):
                res = b.ApplyPedagogyPrinciples(graph=graph, principles=resolved_principles)  # type: ignore[arg-type]
                if hasattr(res, "model_dump"):
                    return res.model_dump(mode="json")
        except Exception as exc:
            logger.debug("pedagogy_overlay live Pydantic v2 fallback: %s", exc)

    cells = graph.get("cells") or []
    valid_ids = {p["id"] for p in resolved_principles if isinstance(p, dict) and p.get("id")}
    cell_annotations: dict[str, list[str]] = {}
    for cell in cells:
        if not isinstance(cell, dict):
            continue
        cell_id = str(
            cell.get("id")
            or f"{cell.get('row_id', 'row')}::{cell.get('column_id', 'col')}"
        )
        text = " ".join(
            str(cell.get(k, "")) for k in ("text", "title", "outcome", "row_label")
        )
        picks = [pid for pid in _heuristic_principles_for_cell(text) if pid in valid_ids]
        cell_annotations[cell_id] = picks or [resolved_principles[0]["id"]]

    return {
        "graph": graph,
        "cell_annotations": cell_annotations,
        "pedagogy_source": "canonical_ncce_12",
        "generated_at": now_iso,
    }


__all__ = [
    "CANONICAL_PEDAGOGY_PRINCIPLES",
    "PedagogyPrinciple",
    "apply_pedagogy_overlay",
    "list_pedagogy_principles",
]
