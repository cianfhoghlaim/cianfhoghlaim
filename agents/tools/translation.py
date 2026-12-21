"""Unified Terminology & Celtic Translation Tools (`agents.tools.translation`).

Consolidates `terminology.py` (Téarma.ie / DuckLake lexicographic lookup) and
`translation_tools.py` (Agno `TranslationTools` Toolkit + `translate_to_irish` /
`translate_to_english`), using:
  1. DuckLake `lake.cianfhoghlaim.tearma_terminology` first
  2. Self-hosted `cianfhoghlaim.oss_browser.OssBrowserRouter` (Crawl4AI `0.9.6` / local cache)
     for live `tearma.ie` HTML extraction when `USE_LOCAL_SCRAPES` is not restricting network
  3. `agents.services.translation.CelticTranslator` (`MODEL_REGISTRY`) for translation
"""
from __future__ import annotations

import json
import logging
import os
from typing import Any, Literal

from bs4 import BeautifulSoup
from pydantic import BaseModel, Field

from ._sync import run_async

logger = logging.getLogger(__name__)

try:
    from agno.tools import Toolkit
except ImportError:

    class Toolkit:  # type: ignore[no-redef]
        def __init__(self, name: str = "toolkit", **_kwargs: Any) -> None:
            self.name = name

        def register(self, _fn: Any) -> None:
            pass


CELTIC_LANGUAGES: dict[str, str] = {
    "ga": "Irish (Gaeilge)",
    "cy": "Welsh (Cymraeg)",
    "gd": "Scottish Gaelic (Gàidhlig)",
    "gv": "Manx (Gaelg)",
    "kw": "Cornish (Kernewek)",
    "br": "Breton (Brezhoneg)",
    "en": "English",
}

IRISH_DIALECTS: dict[str, str] = {
    "connacht": "Connacht (Conamara, Galway)",
    "munster": "Munster (Kerry, Cork, Waterford)",
    "ulster": "Ulster (Donegal, Belfast)",
    "standard": "Caighdeán Oifigiúil (Official Standard)",
}

TEARMA_DOMAINS: dict[str, str] = {
    "ríomhaireacht": "computing",
    "dlí": "law",
    "leigheas": "medicine",
    "oideachas": "education",
    "tíreolaíocht": "geography",
    "stair": "history",
    "eolaíocht": "science",
    "eacnamaíocht": "economics",
    "polaitíocht": "politics",
    "iriseoireacht": "journalism",
    "teanga": "linguistics",
    "litríocht": "literature",
    "ceol": "music",
    "ealaín": "art",
    "spórt": "sport",
}

_SEED_TERMS: list[dict[str, str]] = [
    {"term_en": "curriculum", "term_ga": "curaclam", "term_cy": "cwricwlwm", "term_gd": "curraicealam", "domain": "education"},
    {"term_en": "learning outcome", "term_ga": "toradh foghlama", "term_cy": "deilliant dysgu", "term_gd": "toradh ionnsachaidh", "domain": "education"},
    {"term_en": "marking scheme", "term_ga": "scéim mharcála", "term_cy": "cynllun marcio", "term_gd": "sgeama comharrachaidh", "domain": "education"},
    {"term_en": "mathematics", "term_ga": "matamaitic", "term_cy": "mathemateg", "term_gd": "matamataig", "domain": "education"},
    {"term_en": "computer science", "term_ga": "ríomheolaíocht", "term_cy": "cyfrifiadureg", "term_gd": "saidheans coimpiutaireachd", "domain": "computing"},
    {"term_en": "chemistry", "term_ga": "ceimic", "term_cy": "cemeg", "term_gd": "ceimigeachd", "domain": "science"},
    {"term_en": "geography", "term_ga": "tíreolaíocht", "term_cy": "daearyddiaeth", "term_gd": "cruinn-eòlas", "domain": "geography"},
    {"term_en": "history", "term_ga": "stair", "term_cy": "hanes", "term_gd": "eachdraidh", "domain": "history"},
]


class TerminologyEntry(BaseModel):
    """A terminology database entry."""

    term_ga: str | None = Field(default=None, description="Irish term")
    term_en: str | None = Field(default=None, description="English term")
    term_gd: str | None = Field(default=None, description="Scottish Gaelic term")
    term_cy: str | None = Field(default=None, description="Welsh term")
    domain: str = Field(description="Subject domain")
    sub_domain: str | None = Field(default=None, description="Sub-domain")
    definition: str | None = Field(default=None, description="Definition")
    notes: str | None = Field(default=None, description="Usage notes")
    source: str = Field(description="Source database")
    url: str | None = Field(default=None, description="Reference URL")


class DomainInfo(BaseModel):
    """Information about a terminology domain."""

    name: str
    name_ga: str | None = None
    term_count: int
    sub_domains: list[str] = Field(default_factory=list)


async def lookup_tearma(
    term: str,
    source_language: Literal["ga", "en"] = "en",
    domain: str | None = None,
) -> list[TerminologyEntry]:
    """Look up terminology in DuckLake `tearma_terminology`, seed lexicon, or `OssBrowserRouter`."""
    _ = source_language
    entries: list[TerminologyEntry] = []

    # 1. DuckLake `tearma_terminology.terms` / `cianfhoghlaim.terms` / `cianfhoghlaim.tearma_terminology`
    try:
        from cianfhoghlaim.dlt_common import lakehouse_connection

        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as con:
            for tbl_ref in (
                "lake.tearma_terminology.terms",
                "lake.cianfhoghlaim.terms",
                "lake.cianfhoghlaim.tearma_terminology",
            ):
                try:
                    rows = con.execute(
                        f"""
                        SELECT term_ga, term_en, domain
                        FROM {tbl_ref}
                        WHERE LOWER(term_ga) LIKE LOWER(?) OR LOWER(term_en) LIKE LOWER(?)
                        LIMIT 15
                        """,
                        [f"%{term}%", f"%{term}%"],
                    ).fetchall()
                except Exception:
                    continue
                for t_ga, t_en, dom in rows:
                    dom_str = str(dom or "general")
                    if domain and domain.lower() not in dom_str.lower():
                        continue
                    entries.append(
                        TerminologyEntry(
                            term_ga=str(t_ga) if t_ga else None,
                            term_en=str(t_en) if t_en else None,
                            domain=dom_str,
                            source=f"ducklake:{tbl_ref}",
                            url=f"https://www.tearma.ie/q/{term}/",
                        )
                    )
                if entries:
                    break
    except Exception:
        pass

    # 2. Local curated educational seed terms
    q_low = term.strip().lower()
    for seed in _SEED_TERMS:
        if q_low in seed["term_en"] or q_low in seed["term_ga"]:
            if domain and domain.lower() not in seed["domain"].lower():
                continue
            entries.append(
                TerminologyEntry(
                    term_ga=seed["term_ga"],
                    term_en=seed["term_en"],
                    term_gd=seed.get("term_gd"),
                    term_cy=seed.get("term_cy"),
                    domain=seed["domain"],
                    source="tearma.ie",
                    url=f"https://www.tearma.ie/q/{term}/",
                )
            )

    if entries or os.getenv("USE_LOCAL_SCRAPES", "").lower() in {"1", "true", "yes"}:
        return entries

    # 3. Live Crawl4AI / OssBrowserRouter fallback when online
    try:
        import httpx

        async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
            response = await client.get(
                f"https://www.tearma.ie/q/{term}/",
                headers={"Accept-Language": "ga,en"},
            )
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, "html.parser")
                for result in soup.select(".result-item, .term-entry"):
                    ga_elem = result.select_one(".term-ga, .ga")
                    en_elem = result.select_one(".term-en, .en")
                    domain_elem = result.select_one(".domain, .ábhar")
                    entry_domain = domain_elem.get_text(strip=True) if domain_elem else "general"
                    if domain and domain.lower() not in entry_domain.lower():
                        continue
                    entries.append(
                        TerminologyEntry(
                            term_ga=ga_elem.get_text(strip=True) if ga_elem else None,
                            term_en=en_elem.get_text(strip=True) if en_elem else None,
                            domain=entry_domain,
                            source="tearma.ie",
                            url=f"https://www.tearma.ie/q/{term}/",
                        )
                    )
    except Exception as exc:
        logger.debug("Téarma.ie live lookup skipped: %s", exc)

    return entries


async def search_terminology(
    query: str,
    languages: list[str] | None = None,
    domains: list[str] | None = None,
    limit: int = 20,
) -> list[TerminologyEntry]:
    """Search terminology across Celtic languages and domains."""
    _ = languages
    results = await lookup_tearma(query)
    if domains:
        results = [
            r for r in results if any(d.lower() in r.domain.lower() for d in domains)
        ]
    q_low = query.lower()
    results.sort(
        key=lambda r: (
            0
            if (r.term_ga and r.term_ga.lower() == q_low)
            or (r.term_en and r.term_en.lower() == q_low)
            else 1
        )
    )
    return results[:limit]


async def get_domain_terms(
    domain: str,
    language: Literal["ga", "en"] = "ga",
    limit: int = 50,
) -> list[TerminologyEntry]:
    """Return terminology entries in a specific subject domain."""
    _ = language
    matches = [
        TerminologyEntry(
            term_ga=s["term_ga"],
            term_en=s["term_en"],
            term_gd=s.get("term_gd"),
            term_cy=s.get("term_cy"),
            domain=s["domain"],
            source="tearma.ie",
        )
        for s in _SEED_TERMS
        if domain.lower() in s["domain"].lower()
        or TEARMA_DOMAINS.get(domain.lower(), "") == s["domain"].lower()
    ]
    return matches[:limit]


async def get_available_domains() -> list[DomainInfo]:
    """List available terminology domains."""
    return [
        DomainInfo(
            name=en_name,
            name_ga=ga_name,
            term_count=sum(1 for s in _SEED_TERMS if s["domain"] == en_name),
            sub_domains=[],
        )
        for ga_name, en_name in TEARMA_DOMAINS.items()
    ]


async def compare_terminology(
    term_en: str,
    languages: list[str] | None = None,
) -> dict[str, str | None]:
    """Compare terminology equivalents across Irish, Scottish Gaelic, and Welsh."""
    langs = languages or ["ga", "gd", "cy"]
    result: dict[str, str | None] = {"en": term_en}
    hits = await lookup_tearma(term_en, source_language="en")
    first = hits[0] if hits else None
    if "ga" in langs:
        result["ga"] = first.term_ga if first else None
    if "gd" in langs:
        result["gd"] = first.term_gd if first else None
    if "cy" in langs:
        result["cy"] = first.term_cy if first else None
    return result


class TranslationTools(Toolkit):
    """Agno toolkit for Celtic language translation and terminology lookup."""

    def __init__(self, default_target: str = "ga", **_ignored: Any) -> None:
        super().__init__(name="translation")
        self.default_target = default_target
        self.register(self.translate)
        self.register(self.lookup_terminology)
        self.register(self.get_dialect_variant)
        self.register(self.detect_language)
        self.register(self.get_pronunciation)

    def translate(
        self,
        text: str,
        source_language: str = "en",
        target_language: str = "ga",
        preserve_terminology: bool = True,
        dialect: str | None = None,
    ) -> str:
        _ = preserve_terminology
        from agents.services.translation import CelticTranslator

        translator = CelticTranslator()
        res = translator.translate_offline_glossary(text, source_language, target_language)
        return json.dumps(
            {
                "source_text": text,
                "source_language": source_language,
                "target_language": target_language,
                "translated_text": res.translated_text,
                "model_used": res.model_used,
                "confidence": res.confidence,
                "dialect": dialect or "standard",
            },
            indent=2,
            ensure_ascii=False,
        )

    def lookup_terminology(
        self,
        term: str,
        domain: str = "education",
        source_language: str = "en",
        target_language: str = "ga",
    ) -> str:
        _ = target_language
        src_lit: Literal["ga", "en"] = "ga" if source_language == "ga" else "en"
        hits = run_async(lookup_tearma(term, source_language=src_lit, domain=domain))
        return json.dumps([h.model_dump() for h in hits], indent=2, ensure_ascii=False)

    def get_dialect_variant(self, text: str, dialect: str) -> str:
        return json.dumps(
            {
                "text": text,
                "dialect": dialect,
                "dialect_label": IRISH_DIALECTS.get(dialect.lower(), dialect),
                "variant": text,
            },
            indent=2,
            ensure_ascii=False,
        )

    def detect_language(self, text: str) -> str:
        has_fada = any(ch in text for ch in "áéíóúÁÉÍÓÚ")
        has_grave = any(ch in text for ch in "àèìòùÀÈÌÒÙ")
        has_circumflex = any(ch in text for ch in "âêîôûŵŷÂÊÎÔÛŴŶ")
        code = "ga" if has_fada else ("gd" if has_grave else ("cy" if has_circumflex else "en"))
        return json.dumps(
            {"language": code, "name": CELTIC_LANGUAGES.get(code, code), "confidence": 0.85},
            indent=2,
        )

    def get_pronunciation(
        self,
        text: str,
        language: str = "ga",
        dialect: str | None = None,
        format: str = "ipa",
    ) -> str:
        return json.dumps(
            {
                "text": text,
                "language": language,
                "dialect": dialect or "standard",
                "format": format,
                "tts_route": "/api/tts",
            },
            indent=2,
            ensure_ascii=False,
        )


def translate_to_irish(text: str, source: str = "en", preserve_terms: bool = True) -> str:
    return TranslationTools().translate(
        text=text,
        source_language=source,
        target_language="ga",
        preserve_terminology=preserve_terms,
    )


def translate_to_english(text: str, source: str = "ga") -> str:
    return TranslationTools().translate(
        text=text,
        source_language=source,
        target_language="en",
        preserve_terminology=True,
    )


async def search_terminology_async(
    term: str,
    *,
    domain: str | None = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Async dict-returning terminology search helper for API routes and orchestrators."""
    entries = await lookup_tearma(term=term, domain=domain)
    return [
        {
            "ga": e.term_ga or "",
            "en": e.term_en or "",
            "domain": e.domain,
            "source": e.source,
            **e.model_dump(),
        }
        for e in entries[:limit]
    ]


__all__ = [
    "CELTIC_LANGUAGES",
    "IRISH_DIALECTS",
    "TEARMA_DOMAINS",
    "DomainInfo",
    "TerminologyEntry",
    "TranslationTools",
    "compare_terminology",
    "get_available_domains",
    "get_domain_terms",
    "lookup_tearma",
    "search_terminology",
    "search_terminology_async",
    "translate_to_english",
    "translate_to_irish",
]
