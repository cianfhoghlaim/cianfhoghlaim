"""Unified Curriculum Search & Comparison Tools (`agents.tools.curriculum`).

Consolidates `curriculum_search.py` (ADK functions) and `curriculum_tools.py`
(Agno `CurriculumSearchTools` Toolkit) on top of the canonical Lakehouse spine:
  1. `cianfhoghlaim_extracted_chunks` (LanceDB hybrid vector + BM25 FTS via 768-d `EmbeddingGemma2Embedder`)
  2. `ni_roi_secondary_chunks` (LanceDB secondary curriculum chunks via `open_lance_store()`)
  3. DuckLake (`lake.cianfhoghlaim.*_documents`, `lake.cianfhoghlaim.extracted_documents`,
     `lake.education.subjects` via `cianfhoghlaim.dlt_common.lakehouse_connection`)
"""
from __future__ import annotations

import json
import logging
from typing import Any

from pydantic import BaseModel

from ._sync import run_async

logger = logging.getLogger(__name__)

try:
    from google.adk.tools import ToolContext
except ImportError:
    ToolContext = Any  # type: ignore[assignment,misc]

try:
    from agno.tools import Toolkit
except ImportError:

    class Toolkit:  # type: ignore[no-redef]
        def __init__(self, name: str = "toolkit", **_kwargs: Any) -> None:
            self.name = name

        def register(self, _fn: Any) -> None:
            pass


_NATION_TO_ISO: dict[str, str] = {
    "ireland": "ie",
    "republic_of_ireland": "ie",
    "roi": "ie",
    "ie": "ie",
    "northern_ireland": "ni",
    "ni": "ni",
    "england": "eng",
    "eng": "eng",
    "en": "eng",
    "scotland": "sct",
    "sct": "sct",
    "sc": "sct",
    "wales": "wls",
    "wls": "wls",
    "wl": "wls",
    "isle_of_man": "im",
    "iom": "im",
    "im": "im",
    "jersey": "je",
    "jey": "je",
    "je": "je",
    "guernsey": "gg",
    "ggy": "gg",
    "gg": "gg",
}

_STATIC_SUBJECTS_BY_LEVEL: dict[str, list[dict[str, Any]]] = {
    "primary": [
        {"code": "irish", "name": "Gaeilge", "name_en": "Irish"},
        {"code": "english", "name": "Béarla", "name_en": "English"},
        {"code": "mathematics", "name": "Matamaitic", "name_en": "Mathematics"},
        {"code": "sese", "name": "OSIE", "name_en": "Social Environmental & Scientific Ed"},
        {"code": "arts", "name": "Na hEalaíona", "name_en": "Arts Education"},
        {"code": "pe", "name": "Corpoideachas", "name_en": "Physical Education"},
        {"code": "sphe", "name": "OSPS", "name_en": "Social Personal & Health Education"},
    ],
    "junior_cycle": [
        {"code": "gaeilge", "name": "Gaeilge", "name_en": "Irish"},
        {"code": "english", "name": "Béarla", "name_en": "English"},
        {"code": "mathematics", "name": "Matamaitic", "name_en": "Mathematics"},
        {"code": "science", "name": "Eolaíocht", "name_en": "Science"},
        {"code": "history", "name": "Stair", "name_en": "History"},
        {"code": "geography", "name": "Tíreolaíocht", "name_en": "Geography"},
        {"code": "french", "name": "Fraincis", "name_en": "French"},
        {"code": "business", "name": "Gnó", "name_en": "Business Studies"},
    ],
    "senior_cycle": [
        {"code": "gaeilge", "name": "Gaeilge", "name_en": "Irish"},
        {"code": "english", "name": "Béarla", "name_en": "English"},
        {"code": "mathematics", "name": "Matamaitic", "name_en": "Mathematics"},
        {"code": "applied_mathematics", "name": "Matamaitic Fheidhmeach", "name_en": "Applied Mathematics"},
        {"code": "biology", "name": "Bitheolaíocht", "name_en": "Biology"},
        {"code": "chemistry", "name": "Ceimic", "name_en": "Chemistry"},
        {"code": "physics", "name": "Fisic", "name_en": "Physics"},
        {"code": "computer_science", "name": "Ríomheolaíocht", "name_en": "Computer Science"},
        {"code": "history", "name": "Stair", "name_en": "History"},
        {"code": "geography", "name": "Tíreolaíocht", "name_en": "Geography"},
    ],
}
_STATIC_SUBJECTS_BY_LEVEL["leaving_cert"] = _STATIC_SUBJECTS_BY_LEVEL["senior_cycle"]


class CurriculumSearchResult(BaseModel):
    """Canonical result from curriculum search."""

    text: str
    nation: str
    subject: str
    language: str
    score: float
    learning_outcome_code: str | None = None


class CurriculumComparison(BaseModel):
    """Comparison of curriculum content across British Isles nations."""

    query: str
    results_by_nation: dict[str, list[CurriculumSearchResult]]
    similarities: list[str]
    differences: list[str]


def _detect_lang(text: str) -> str:
    return "ga" if any(ch in text for ch in "áéíóúÁÉÍÓÚ") else "en"


async def search_curriculum(
    query: str,
    nation: str | None = None,
    subject: str | None = None,
    language: str | None = None,
    limit: int = 10,
    tool_context: ToolContext = None,
    *,
    nations: list[str] | None = None,
    subjects: list[str] | None = None,
    levels: list[str] | None = None,
) -> list[CurriculumSearchResult]:
    """Search British Isles curriculum content via LanceDB (768-d EmbeddingGemma 2) + DuckLake."""
    _ = (tool_context, levels)
    target_nations = [nation] if nation else (nations or [])
    iso_slugs = {
        _NATION_TO_ISO.get(n.strip().lower(), n.strip().lower())
        for n in target_nations
        if n and n.strip()
    }
    single_iso = next(iter(iso_slugs)) if len(iso_slugs) == 1 else None
    subject_filters = [s.strip().lower() for s in ([subject] if subject else (subjects or [])) if s]

    output: list[CurriculumSearchResult] = []
    seen_codes: set[str] = set()
    overfetch = max(limit * 4, 20) if (language or subject_filters or len(iso_slugs) > 1) else limit

    # 1. Primary: Domain 4 LanceDB `cianfhoghlaim_extracted_chunks` (768-d EmbeddingGemma 2)
    try:
        from cocoindex_flows.local.ducklake_extracted import search_extracted_chunks

        hits = search_extracted_chunks(
            query,
            lance_table="cianfhoghlaim_extracted_chunks",
            limit=overfetch,
            iso_slug=single_iso,
        )
        for h in hits:
            text = str(h.get("text", ""))
            hit_iso = str(h.get("iso_slug") or "").lower()
            if iso_slugs and hit_iso and hit_iso not in iso_slugs:
                continue
            detected_lang = _detect_lang(text)
            if language and detected_lang != language:
                continue
            subj_val = str(subject or h.get("subject") or h.get("filename") or "curriculum")
            if subject_filters and not any(
                sf in subj_val.lower() or sf in text.lower() for sf in subject_filters
            ):
                continue
            code = h.get("chunk_id")
            if code and code in seen_codes:
                continue
            if code:
                seen_codes.add(str(code))
            dist = float(h.get("distance", 0.0))
            score = round(1.0 / (1.0 + max(dist, 0.0)), 4)
            output.append(
                CurriculumSearchResult(
                    text=text,
                    nation=str(h.get("jurisdiction") or h.get("iso_slug") or "unknown"),
                    subject=subj_val,
                    language=detected_lang,
                    score=score,
                    learning_outcome_code=str(code) if code else None,
                )
            )
            if len(output) >= limit:
                return output[:limit]
    except Exception as exc:
        logger.debug("Primary LanceDB extracted chunk search skipped: %s", exc)

    # 1b. Canonical CocoIndex curriculum tables in LanceDB (`CANONICAL_APP_TABLE_MAP`)
    if len(output) < limit:
        try:
            from cianfhoghlaim.dlt_common import open_lance_store
            from cocoindex_flows._shared.cocoindex_query_api import (
                CANONICAL_APP_TABLE_MAP,
                hybrid_search_lance_table,
            )

            db = open_lance_store()
            listing = db.list_tables()
            existing_lance = set(getattr(listing, "tables", listing))
            curriculum_prefixes = (
                "cianfhoghlaim.ireland.leaving_cycle.",
                "cianfhoghlaim.jc.",
                "cianfhoghlaim.lc.",
                "cianfhoghlaim.ireland.education.",
                "cianfhoghlaim.england.",
                "cianfhoghlaim.eng.education.",
                "cianfhoghlaim.ni.education.",
                "cianfhoghlaim.sct.education.",
                "cianfhoghlaim.wls.education.",
                "cianfhoghlaim.im.education.",
                "cianfhoghlaim.je.education.",
                "cianfhoghlaim.gg.education.",
                "cianfhoghlaim.celtic.curriculum_chunks",
            )
            canonical_tables = [
                tbl_name
                for tbl_name in dict.fromkeys(CANONICAL_APP_TABLE_MAP.values())
                if tbl_name in existing_lance and tbl_name.startswith(curriculum_prefixes)
            ]
            has_subject_specific = bool(subject_filters) and any(
                any(sf.replace(" ", "_") in cand for sf in subject_filters)
                for cand in canonical_tables
            )
            for tbl_name in canonical_tables:
                if has_subject_specific and not any(
                    sf.replace(" ", "_") in tbl_name for sf in subject_filters
                ):
                    continue
                hits = hybrid_search_lance_table(tbl_name, query, top_k=min(overfetch, 15))
                for h in hits:
                    text = str(
                        h.get("chunk_text")
                        or h.get("embedded_text")
                        or h.get("standardized_text")
                        or h.get("text")
                        or h.get("content")
                        or ""
                    ).strip()
                    if not text:
                        continue
                    hit_iso = _NATION_TO_ISO.get(
                        str(h.get("iso_slug") or h.get("jurisdiction") or "").lower(),
                        str(h.get("iso_slug") or h.get("jurisdiction") or "").lower(),
                    )
                    if not hit_iso:
                        for cand_iso in ("ie", "eng", "sct", "wls", "ni", "im", "je", "gg"):
                            if f".{cand_iso}." in tbl_name or (
                                cand_iso == "ie" and ".ireland." in tbl_name
                            ) or (cand_iso == "eng" and ".england." in tbl_name):
                                hit_iso = cand_iso
                                break
                    if iso_slugs and hit_iso and hit_iso not in iso_slugs:
                        continue
                    detected_lang = str(h.get("language") or _detect_lang(text))
                    if language and detected_lang != language:
                        continue
                    subj_val = str(
                        subject or h.get("subject") or h.get("subject_slug") or tbl_name.split(".")[-2]
                    )
                    if subject_filters and not any(
                        sf in subj_val.lower() or sf in text.lower() for sf in subject_filters
                    ):
                        continue
                    cid = str(h.get("chunk_id") or h.get("id") or "")
                    if cid and cid in seen_codes:
                        continue
                    if cid:
                        seen_codes.add(cid)
                    rrf = float(h.get("_rrf_score", 0.0))
                    score = round(min(0.5 + rrf * 10.0, 0.99), 4) if rrf > 0 else 0.7
                    output.append(
                        CurriculumSearchResult(
                            text=text[:600],
                            nation=str(hit_iso or "ie"),
                            subject=subj_val,
                            language=detected_lang,
                            score=score,
                            learning_outcome_code=cid or None,
                        )
                    )
                    if len(output) >= limit:
                        return output[:limit]
        except Exception as exc:
            logger.debug("Canonical CocoIndex curriculum LanceDB search skipped: %s", exc)

    # 2. Secondary: LanceDB `ni_roi_secondary_chunks` via `open_lance_store()`
    if len(output) < limit:
        try:
            from cianfhoghlaim.dlt_common import open_lance_store

            db = open_lance_store()
            listing = db.list_tables()
            existing = set(getattr(listing, "tables", listing))
            if "ni_roi_secondary_chunks" in existing:
                tbl = db.open_table("ni_roi_secondary_chunks")
                q_terms = [t.lower() for t in query.split() if len(t) > 2]
                for row in tbl.to_arrow().to_pylist():
                    content = str(row.get("content") or "")
                    if not content:
                        continue
                    row_jur = str(row.get("jurisdiction") or "").lower()
                    row_iso = _NATION_TO_ISO.get(row_jur, row_jur)
                    if iso_slugs and row_iso and row_iso not in iso_slugs:
                        continue
                    detected_lang = _detect_lang(content)
                    if language and detected_lang != language:
                        continue
                    row_subj = str(row.get("subject") or "curriculum")
                    if subject_filters and not any(
                        sf in row_subj.lower() or sf in content.lower() for sf in subject_filters
                    ):
                        continue
                    hay = f"{row.get('title', '')} {row_subj} {content}".lower()
                    term_hits = sum(1 for t in q_terms if t in hay) if q_terms else 1
                    if term_hits == 0:
                        continue
                    cid = str(row.get("chunk_id") or "")
                    if cid and cid in seen_codes:
                        continue
                    if cid:
                        seen_codes.add(cid)
                    score = round(min(0.45 + 0.1 * term_hits, 0.92), 4)
                    output.append(
                        CurriculumSearchResult(
                            text=content[:350],
                            nation=str(row.get("jurisdiction") or "ie"),
                            subject=row_subj,
                            language=detected_lang,
                            score=score,
                            learning_outcome_code=cid or None,
                        )
                    )
                    if len(output) >= limit:
                        return output[:limit]
        except Exception as exc:
            logger.debug("Secondary LanceDB ni_roi_secondary_chunks search skipped: %s", exc)

    # 3. Tertiary: DuckLake subject catalog (`lake.education.subjects`)
    if len(output) < limit:
        try:
            from cianfhoghlaim.dlt_common import lakehouse_connection

            remaining = limit - len(output)
            with lakehouse_connection(
                attach_lance=False, attach_lake=True, read_only=True
            ) as con:
                cols = {
                    str(r[0]).lower()
                    for r in con.execute("DESCRIBE lake.education.subjects").fetchall()
                }
                nation_col = "subnation_slug" if "subnation_slug" in cols else "jurisdiction"
                phase_col = "education_phase" if "education_phase" in cols else "stage"
                board_col = "exam_board" if "exam_board" in cols else "board"
                q_norm = query.strip().lower().replace(" ", "_")
                q_like = f"%{q_norm}%"
                q_raw_like = f"%{query.strip()}%"
                conds = [
                    f"(LOWER(subject_slug) LIKE LOWER(?) OR LOWER(subject_slug) LIKE LOWER(?)"
                    f" OR LOWER({nation_col}) LIKE LOWER(?) OR LOWER({phase_col}) LIKE LOWER(?)"
                    f" OR LOWER(COALESCE({board_col}, '')) LIKE LOWER(?))"
                ]
                params: list[Any] = [q_like, q_raw_like, q_raw_like, q_raw_like, q_raw_like]
                if iso_slugs:
                    placeholders = ", ".join("?" for _ in iso_slugs)
                    conds.append(f"LOWER({nation_col}) IN ({placeholders})")
                    params.extend(sorted(iso_slugs))
                if subject_filters:
                    subj_clauses = []
                    for sf in subject_filters:
                        subj_clauses.append("LOWER(subject_slug) LIKE LOWER(?)")
                        params.append(f"%{sf.replace(' ', '_')}%")
                    conds.append("(" + " OR ".join(subj_clauses) + ")")
                params.append(remaining)
                rows = con.execute(
                    f"""
                    SELECT {nation_col}, subject_slug, {phase_col}, language, {board_col}
                    FROM lake.education.subjects
                    WHERE {' AND '.join(conds)}
                    LIMIT ?
                    """,
                    params,
                ).fetchall()
                for subnation_slug, subject_slug, edu_phase, row_lang, board in rows:
                    subj_display = str(subject_slug or "unknown").replace("_", " ").title()
                    board_label = f", {board}" if board else ""
                    text = f"{subj_display} ({edu_phase}{board_label})"
                    detected_lang = str(row_lang or _detect_lang(text))
                    if language and detected_lang != language:
                        continue
                    output.append(
                        CurriculumSearchResult(
                            text=text,
                            nation=str(subnation_slug or "unknown"),
                            subject=str(subject_slug or "unknown"),
                            language=language or detected_lang,
                            score=0.5,
                            learning_outcome_code=None,
                        )
                    )
        except Exception as exc:
            logger.warning("DuckLake subject catalog fallback unavailable: %s", exc)

    return output[:limit]


async def find_similar_content(
    text: str,
    source_nation: str,
    target_nations: list[str] | None = None,
    limit_per_nation: int = 3,
    tool_context: ToolContext = None,
) -> dict[str, list[CurriculumSearchResult]]:
    """Find equivalent curriculum content across British Isles jurisdictions."""
    _ = tool_context
    if target_nations is None:
        all_nations = ["england", "scotland", "wales", "northern_ireland", "ireland"]
        target_nations = [n for n in all_nations if n != source_nation]
    results: dict[str, list[CurriculumSearchResult]] = {}
    for nation in target_nations:
        results[nation] = await search_curriculum(
            query=text,
            nation=nation,
            limit=limit_per_nation,
        )
    return results


async def compare_curricula(
    topic: str | None = None,
    subject: str | None = None,
    nations: list[str] | None = None,
    level: str | None = None,
    tool_context: ToolContext = None,
) -> CurriculumComparison:
    """Compare how a topic or subject is covered across British Isles national curricula."""
    _ = (level, tool_context)
    effective_query = topic or subject or "curriculum"
    if nations is None:
        nations = ["england", "scotland", "wales", "northern_ireland", "ireland"]

    results_by_nation: dict[str, list[CurriculumSearchResult]] = {}
    for nation in nations:
        results_by_nation[nation] = await search_curriculum(
            query=effective_query,
            nation=nation,
            subject=subject,
            limit=5,
        )

    similarities: list[str] = []
    differences: list[str] = []
    nations_with_content = [n for n, r in results_by_nation.items() if r]
    nations_without = [n for n in nations if n not in nations_with_content]

    if len(nations_with_content) == len(nations):
        similarities.append(
            f"Topic '{effective_query}' is covered across all {len(nations)} nations"
        )
    elif nations_without:
        differences.append(f"Topic appears less prominent in: {', '.join(nations_without)}")

    avg_scores = {
        nation: sum(r.score for r in res) / len(res)
        for nation, res in results_by_nation.items()
        if res
    }
    if len(avg_scores) >= 2:
        max_nation = max(avg_scores, key=lambda k: avg_scores[k])
        min_nation = min(avg_scores, key=lambda k: avg_scores[k])
        if avg_scores[max_nation] - avg_scores[min_nation] > 0.1:
            differences.append(
                f"Strongest coverage in {max_nation}, weakest in {min_nation}"
            )

    return CurriculumComparison(
        query=effective_query,
        results_by_nation=results_by_nation,
        similarities=similarities,
        differences=differences,
    )


async def get_learning_outcomes(
    nation: str = "ireland",
    subject: str = "mathematics",
    stage: str | None = None,
    tool_context: ToolContext = None,
) -> list[dict[str, Any]]:
    """Retrieve structured learning outcomes for a subject in a nation from LanceDB/DuckLake."""
    _ = tool_context
    query = f"{subject} learning outcomes {stage or ''}".strip()
    hits = await search_curriculum(query=query, nation=nation, subject=subject, limit=25)
    return [
        {
            "code": h.learning_outcome_code or f"{nation.upper()}-{subject.upper()}-{idx:03d}",
            "text": h.text,
            "stage": stage or "secondary",
            "strand": h.subject,
            "language": h.language,
            "score": h.score,
        }
        for idx, h in enumerate(hits, start=1)
    ]


async def get_curriculum_subjects(
    level: str = "leaving_cert",
    nation: str = "ireland",
) -> list[dict[str, Any]]:
    """Query DuckLake `lake.education.subjects` for a nation/level with static fallback."""
    phase_aliases: dict[str, tuple[str, ...]] = {
        "leaving_cert": ("leaving_cert", "leaving_certificate", "leaving_cycle", "senior_cycle", "secondary", "upper_secondary"),
        "senior_cycle": ("senior_cycle", "leaving_cert", "leaving_certificate", "leaving_cycle", "secondary", "upper_secondary"),
        "junior_cycle": ("junior_cycle", "junior_cert", "lower_secondary", "ks3"),
        "primary": ("primary", "ks1", "ks2", "foundation"),
        "gcse": ("gcse", "ks4", "national_5", "secondary"),
        "a_level": ("a_level", "alevel", "ks5", "higher", "advanced_higher", "upper_secondary"),
    }
    try:
        from cianfhoghlaim.dlt_common import lakehouse_connection

        iso = _NATION_TO_ISO.get(nation.lower().strip(), nation.lower().strip())
        nation_candidates = sorted(
            {
                nation.lower().strip(),
                iso,
                *(_ISO_TO_NATION_SLUGS.get(iso, ()) if "_ISO_TO_NATION_SLUGS" in globals() else ()),
                *(("republic_of_ireland",) if iso == "ie" else ()),
            }
        )
        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as con:
            cols = {
                str(r[0]).lower()
                for r in con.execute("DESCRIBE lake.education.subjects").fetchall()
            }
            nation_col = "subnation_slug" if "subnation_slug" in cols else "jurisdiction"
            phase_col = "education_phase" if "education_phase" in cols else "stage"
            board_col = "exam_board" if "exam_board" in cols else "board"
            placeholders = ", ".join("?" for _ in nation_candidates)
            rows = con.execute(
                f"""
                SELECT DISTINCT subject_slug, {phase_col}, {board_col}, language
                FROM lake.education.subjects
                WHERE LOWER({nation_col}) IN ({placeholders})
                ORDER BY subject_slug
                """,
                nation_candidates,
            ).fetchall()
            if rows:
                target_phases = phase_aliases.get(level.lower().strip(), (level.lower().strip(),))
                phase_filtered = [
                    r
                    for r in rows
                    if any(tp in str(r[1] or "").lower() for tp in target_phases)
                ]
                selected = (phase_filtered or rows)[:50]
                return [
                    {
                        "code": str(subj_slug).lower().replace(" ", "_"),
                        "name": str(subj_slug).replace("_", " ").title(),
                        "name_en": str(subj_slug).replace("_", " ").title(),
                        "qualification_level": str(edu_phase or level),
                        "education_phase": str(edu_phase or level),
                        "exam_board": str(board or ""),
                        "language": str(lang or "en"),
                        "source": "ducklake:lake.education.subjects",
                    }
                    for subj_slug, edu_phase, board, lang in selected
                ]
    except Exception as exc:
        logger.warning("DuckLake get_curriculum_subjects fallback to static catalog: %s", exc)
    fallback_rows = _STATIC_SUBJECTS_BY_LEVEL.get(
        level.lower(), _STATIC_SUBJECTS_BY_LEVEL["leaving_cert"]
    )
    return [{**row, "source": "static_fallback"} for row in fallback_rows]


class CurriculumSearchTools(Toolkit):
    """Agno toolkit wrapping canonical LanceDB + DuckLake curriculum search."""

    def __init__(self, default_top_k: int = 10, **_ignored: Any) -> None:
        super().__init__(name="curriculum_search")
        self.default_top_k = default_top_k
        self.register(self.search_hybrid)
        self.register(self.search_semantic)
        self.register(self.search_keyword)
        self.register(self.get_learning_outcomes)
        self.register(self.get_subjects)

    def search_hybrid(
        self,
        vector_query: str,
        keyword_query: str | None = None,
        top_k: int = 10,
        vector_weight: float = 0.7,
        keyword_weight: float = 0.3,
        level: str | None = None,
        subject: str | None = None,
        nation: str = "ireland",
    ) -> str:
        _ = (vector_weight, keyword_weight)
        combined = f"{vector_query} {keyword_query or ''}".strip()
        hits = run_async(
            search_curriculum(
                query=combined,
                nation=nation,
                subject=subject,
                levels=[level] if level else None,
                limit=top_k or self.default_top_k,
            )
        )
        return json.dumps(
            {
                "results": [h.model_dump() for h in hits],
                "source": "lakehouse_lancedb",
                "query": vector_query,
            },
            indent=2,
            ensure_ascii=False,
        )

    def search_semantic(
        self,
        query: str,
        top_k: int = 10,
        level: str | None = None,
        subject: str | None = None,
    ) -> str:
        hits = run_async(
            search_curriculum(
                query=query,
                subject=subject,
                levels=[level] if level else None,
                limit=top_k or self.default_top_k,
            )
        )
        return json.dumps(
            {"results": [h.model_dump() for h in hits], "source": "lancedb", "query": query},
            indent=2,
            ensure_ascii=False,
        )

    def search_keyword(
        self,
        query: str,
        top_k: int = 10,
        exact_match: bool = False,
    ) -> str:
        hits = run_async(search_curriculum(query=query, limit=top_k or self.default_top_k))
        filtered = (
            [h for h in hits if query.lower() in h.text.lower()] if exact_match else hits
        )
        return json.dumps(
            {"results": [h.model_dump() for h in filtered], "source": "lancedb", "query": query},
            indent=2,
            ensure_ascii=False,
        )

    def get_learning_outcomes(
        self,
        subject: str,
        level: str,
        strand: str | None = None,
    ) -> str:
        rows = run_async(get_learning_outcomes(nation="ireland", subject=subject, stage=level))
        if strand:
            rows = [r for r in rows if strand.lower() in str(r.get("text", "")).lower()]
        return json.dumps(
            {
                "learning_outcomes": rows,
                "source": "lakehouse",
                "subject": subject,
                "level": level,
            },
            indent=2,
            ensure_ascii=False,
        )

    def get_subjects(self, level: str, nation: str = "ireland") -> str:
        subjects = run_async(get_curriculum_subjects(level=level, nation=nation))
        return json.dumps(
            {"subjects": subjects, "level": level, "nation": nation},
            indent=2,
            ensure_ascii=False,
        )


__all__ = [
    "CurriculumComparison",
    "CurriculumSearchResult",
    "CurriculumSearchTools",
    "compare_curricula",
    "find_similar_content",
    "get_curriculum_subjects",
    "get_learning_outcomes",
    "search_curriculum",
]
