"""ciancheiltis.dlt_sources.language.ud_parse — Universal Dependencies Celtic treebank loader.

Loads the Universal Dependencies treebanks for all 6 Celtic languages
(`gle`/`ga`, `cym`/`cy`, `gla`/`gd`, `bre`/`br`, `mnx`/`gv`, `cor`/`kw`)
using each language's real upstream CoNLL-U filename (fixing the bug where
`/ga_idt-ud-train.conllu` was hardcoded across all languages), with
deterministic Cornish UD seed fallback, `USE_LOCAL_SCRAPES=true` offline
CoNLL-U fixtures, and guaranteed `try/finally` temporary file cleanup.

Landing schema: `ciancheiltis.language.ud_treebanks`
- treebanks: (treebank_id, treebank_repo, language, iso_639_1, genre, conllu_filename, url, license, is_seed_fallback)
- sentences: (treebank_id, sent_id, language, text, tokens, metadata, source_mode)
"""
from __future__ import annotations

import os
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import dlt
import structlog
from dlt.sources import DltResource

from ._helpers import CONLLU_COLUMNS, get_http_client, parse_conllu_file

try:
    from cianfhoghlaim.dlt_common import use_local_scrapes as _tier1_use_local_scrapes
except ImportError:  # pragma: no cover
    _tier1_use_local_scrapes = None  # type: ignore[assignment]

logger = structlog.get_logger(__name__)


def _is_offline_mode() -> bool:
    if os.environ.get("USE_LOCAL_SCRAPES", "").strip().lower() in {"1", "true", "yes"}:
        return True
    if callable(_tier1_use_local_scrapes):
        return bool(_tier1_use_local_scrapes())
    return False


@dataclass(frozen=True)
class UDTreebankSpec:
    """Canonical Universal Dependencies specification for one Celtic language."""

    iso_639_3: str
    iso_639_1: str
    treebank_repo: str
    conllu_filename: str
    raw_url: str | None
    genre: str = "mixed"
    license: str = "CC BY-SA 4.0"
    is_seed_fallback: bool = False


UD_TREEBANK_SPECS: dict[str, UDTreebankSpec] = {
    "gle": UDTreebankSpec(
        iso_639_3="gle",
        iso_639_1="ga",
        treebank_repo="UD_Irish-IDT",
        conllu_filename="ga_idt-ud-train.conllu",
        raw_url="https://raw.githubusercontent.com/UniversalDependencies/UD_Irish-IDT/master/ga_idt-ud-train.conllu",
        genre="news,fiction,government",
    ),
    "cym": UDTreebankSpec(
        iso_639_3="cym",
        iso_639_1="cy",
        treebank_repo="UD_Welsh-CCG",
        conllu_filename="cy_ccg-ud-train.conllu",
        raw_url="https://raw.githubusercontent.com/UniversalDependencies/UD_Welsh-CCG/master/cy_ccg-ud-train.conllu",
        genre="grammar-examples,wiki,news",
    ),
    "gla": UDTreebankSpec(
        iso_639_3="gla",
        iso_639_1="gd",
        treebank_repo="UD_Scottish_Gaelic-ARCOSG",
        conllu_filename="gd_arcosg-ud-train.conllu",
        raw_url="https://raw.githubusercontent.com/UniversalDependencies/UD_Scottish_Gaelic-ARCOSG/master/gd_arcosg-ud-train.conllu",
        genre="spoken,fiction,news",
    ),
    "bre": UDTreebankSpec(
        iso_639_3="bre",
        iso_639_1="br",
        treebank_repo="UD_Breton-KEB",
        conllu_filename="br_keb-ud-test.conllu",
        raw_url="https://raw.githubusercontent.com/UniversalDependencies/UD_Breton-KEB/master/br_keb-ud-test.conllu",
        genre="grammar-examples,wiki",
    ),
    "mnx": UDTreebankSpec(
        iso_639_3="mnx",
        iso_639_1="gv",
        treebank_repo="UD_Manx-Cadhan",
        conllu_filename="gv_cadhan-ud-test.conllu",
        raw_url="https://raw.githubusercontent.com/UniversalDependencies/UD_Manx-Cadhan/master/gv_cadhan-ud-test.conllu",
        genre="bible,folklore,news",
    ),
    "cor": UDTreebankSpec(
        iso_639_3="cor",
        iso_639_1="kw",
        treebank_repo="UD_Cornish-SWFSeed",
        conllu_filename="kw_swf-ud-seed.conllu",
        raw_url=None,
        genre="grammar-examples,folklore",
        is_seed_fallback=True,
    ),
}

LANG_CODE_ALIASES: dict[str, str] = {
    "gle": "gle",
    "ga": "gle",
    "cym": "cym",
    "cy": "cym",
    "gla": "gla",
    "gd": "gla",
    "bre": "bre",
    "br": "bre",
    "mnx": "mnx",
    "gv": "mnx",
    "cor": "cor",
    "kw": "cor",
}

UD_BASE_URLS: dict[str, str] = {
    code: (
        spec.raw_url.rsplit("/", 1)[0]
        if spec.raw_url
        else "seed://ciancheiltis/UD_Cornish-SWFSeed"
    )
    for code, spec in UD_TREEBANK_SPECS.items()
}

UD_CONLLU_URLS: dict[str, str | None] = {
    alias: UD_TREEBANK_SPECS[canonical].raw_url
    for alias, canonical in LANG_CODE_ALIASES.items()
}

OFFLINE_CONLLU_FIXTURES: dict[str, str] = {
    "gle": (
        "# sent_id = ga_idt-seed-001\n"
        "# text = Tá an Ghaeilge beo i scoileanna na hÉireann.\n"
        "1\tTá\tbí\tVERB\tPresInd\tMood=Ind|Tense=Pres\t0\troot\t_\t_\n"
        "2\tan\tan\tDET\tArt\tDefinite=Def|Number=Sing|PronType=Art\t3\tdet\t_\t_\n"
        "3\tGhaeilge\tGaeilge\tPROPN\tNoun\tCase=Nom|Definite=Def|Form=Len|Gender=Fem|Number=Sing\t1\tnsubj\t_\t_\n"
        "4\tbeo\tbeo\tADJ\tPred\t_\t1\txcomp:pred\t_\t_\n"
        "5\ti\ti\tADP\tSimp\t_\t6\tcase\t_\t_\n"
        "6\tscoileanna\tscoil\tNOUN\tNoun\tCase=Nom|Definite=Def|Gender=Fem|Number=Plur\t1\tobl\t_\t_\n"
        "7\tna\tan\tDET\tArt\tCase=Gen|Definite=Def|Gender=Fem|Number=Sing|PronType=Art\t8\tdet\t_\t_\n"
        "8\thÉireann\tÉire\tPROPN\tNoun\tCase=Gen|Definite=Def|Form=HPref|Gender=Fem|Number=Sing\t6\tnmod\t_\tSpaceAfter=No\n"
        "9\t.\t.\tPUNCT\tPunct\t_\t1\tpunct\t_\t_\n\n"
    ),
    "cym": (
        "# sent_id = cy_ccg-seed-001\n"
        "# text = Mae'r iaith Gymraeg yn ffynnu yng Nghymru.\n"
        "1\tMae\tbod\tAUX\taux\tMood=Ind|Number=Sing|Person=3|Tense=Pres\t4\taux\t_\tSpaceAfter=No\n"
        "2\t'r\ty\tDET\tart\t_\t3\tdet\t_\t_\n"
        "3\tiaith\tiaith\tNOUN\tnoun\tGender=Fem|Number=Sing\t4\tnsubj\t_\t_\n"
        "4\tGymraeg\tCymraeg\tADJ\tpos\tGender=Fem|Mutation=SM|Number=Sing\t0\troot\t_\t_\n"
        "5\tyn\tyn\tPART\tpred\t_\t6\tcase\t_\t_\n"
        "6\tffynnu\tffynnu\tNOUN\tverbnoun\tNumber=Sing|VerbForm=Vnoun\t4\tobl\t_\t_\n"
        "7\tyng\tyn\tADP\tprep\t_\t8\tcase\t_\t_\n"
        "8\tNghymru\tCymru\tPROPN\tplace\tGender=Fem|Mutation=NM|Number=Sing\t6\tnmod\t_\tSpaceAfter=No\n"
        "9\t.\t.\tPUNCT\tpunct\t_\t4\tpunct\t_\t_\n\n"
    ),
    "gla": (
        "# sent_id = gd_arcosg-seed-001\n"
        "# text = Tha a' Ghàidhlig beò ann an Alba.\n"
        "1\tTha\tbi\tVERB\tV-p\tMood=Ind|Tense=Pres\t0\troot\t_\t_\n"
        "2\ta'\tan\tDET\tTd-sf\tDefinite=Def|Gender=Fem|Number=Sing\t3\tdet\t_\t_\n"
        "3\tGhàidhlig\tGàidhlig\tPROPN\tNn-sf\tCase=Nom|Gender=Fem|Number=Sing\t1\tnsubj\t_\t_\n"
        "4\tbeò\tbeò\tADJ\tAp\t_\t1\txcomp:pred\t_\t_\n"
        "5\tann\tann\tADP\tSp\t_\t7\tcase\t_\t_\n"
        "6\tan\tan\tADP\tSp\t_\t5\tfixed\t_\t_\n"
        "7\tAlba\tAlba\tPROPN\tNt\tCase=Dat|Gender=Fem|Number=Sing\t1\tobl\t_\tSpaceAfter=No\n"
        "8\t.\t.\tPUNCT\tFe\t_\t1\tpunct\t_\t_\n\n"
    ),
    "bre": (
        "# sent_id = br_keb-seed-001\n"
        "# text = Komz a ra brezhoneg e Breizh.\n"
        "1\tKomz\tkomz\tVERB\tvblex\tVerbForm=Inf\t0\troot\t_\t_\n"
        "2\ta\ta\tPART\tvpart\t_\t1\taux\t_\t_\n"
        "3\tra\tober\tAUX\tvblex\tMood=Ind|Number=Sing|Person=3|Tense=Pres\t1\taux\t_\t_\n"
        "4\tbrezhoneg\tbrezhoneg\tNOUN\tn\tGender=Masc|Number=Sing\t1\tobj\t_\t_\n"
        "5\te\te\tADP\tpr\t_\t6\tcase\t_\t_\n"
        "6\tBreizh\tBreizh\tPROPN\tnp\tNumber=Sing\t1\tobl\t_\tSpaceAfter=No\n"
        "7\t.\t.\tPUNCT\tsent\t_\t1\tpunct\t_\t_\n\n"
    ),
    "mnx": (
        "# sent_id = gv_cadhan-seed-001\n"
        "# text = Ta'n Ghaelg bio ayns Mannin.\n"
        "1\tTa\tbee\tVERB\t_\tMood=Ind|Tense=Pres\t0\troot\t_\tSpaceAfter=No\n"
        "2\t'n\tyn\tDET\t_\tDefinite=Def|Number=Sing|PronType=Art\t3\tdet\t_\t_\n"
        "3\tGhaelg\tGaelg\tPROPN\t_\tForm=Len|Gender=Fem|Number=Sing\t1\tnsubj\t_\t_\n"
        "4\tbio\tbio\tADJ\t_\t_\t1\txcomp:pred\t_\t_\n"
        "5\tayns\tayns\tADP\t_\t_\t6\tcase\t_\t_\n"
        "6\tMannin\tMannin\tPROPN\t_\t_\t1\tobl\t_\tSpaceAfter=No\n"
        "7\t.\t.\tPUNCT\t_\t_\t1\tpunct\t_\t_\n\n"
    ),
    "cor": (
        "# sent_id = kw_swf-seed-001\n"
        "# text = Yma Kernewek byw yn Kernow.\n"
        "1\tYma\tbos\tVERB\t_\tMood=Ind|Number=Sing|Person=3|Tense=Pres\t0\troot\t_\t_\n"
        "2\tKernewek\tKernewek\tPROPN\t_\tGender=Masc|Number=Sing\t1\tnsubj\t_\t_\n"
        "3\tbyw\tbyw\tADJ\t_\t_\t1\txcomp:pred\t_\t_\n"
        "4\tyn\tyn\tADP\t_\t_\t5\tcase\t_\t_\n"
        "5\tKernow\tKernow\tPROPN\t_\tGender=Fem|Number=Sing\t1\tobl\t_\tSpaceAfter=No\n"
        "6\t.\t.\tPUNCT\t_\t_\t1\tpunct\t_\t_\n\n"
    ),
}


def resolve_ud_treebank_spec(lang: str) -> UDTreebankSpec | None:
    """Resolve an ISO 639-1 (`ga`, `cy`, `gd`, `br`, `gv`, `kw`) or ISO 639-3 code to its `UDTreebankSpec`."""
    canonical = LANG_CODE_ALIASES.get(lang.strip().lower())
    if canonical is None:
        return None
    return UD_TREEBANK_SPECS[canonical]


def _parse_conllu_text(conllu_text: str) -> list[dict[str, Any]]:
    """Write `conllu_text` to a temporary file, parse via `parse_conllu_file`, and clean up in `finally`."""
    tmpfile: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".conllu",
            encoding="utf-8",
            delete=False,
        ) as tf:
            tf.write(conllu_text)
            tmpfile = tf.name
        return list(parse_conllu_file(tmpfile))
    finally:
        if tmpfile and os.path.exists(tmpfile):
            os.unlink(tmpfile)


def _sentence_to_row(
    spec: UDTreebankSpec,
    requested_lang: str,
    sent: dict[str, Any],
    *,
    index: int,
    source_mode: str,
) -> dict[str, Any]:
    meta = sent.get("metadata", {}) or {}
    sent_id = (
        meta.get("sent_id")
        or meta.get("id")
        or f"{spec.iso_639_1}_{index:04d}"
    )
    tokens = sent.get("tokens", []) or []
    text = meta.get("text") or " ".join(t.get("form", "") for t in tokens)
    return {
        "treebank_id": spec.treebank_repo,
        "sent_id": sent_id,
        "language": spec.iso_639_3,
        "requested_language": requested_lang,
        "iso_639_1": spec.iso_639_1,
        "text": text,
        "tokens": tokens,
        "metadata": meta,
        "source_mode": source_mode,
    }


@dlt.source(name="ud_parse")
def ud_parse_source(
    languages: list[str] | None = None,
) -> tuple[DltResource, DltResource]:
    """UD treebank loader for the 6 Celtic languages (`gle`, `cym`, `gla`, `bre`, `mnx`, `cor`).

    Accepts both ISO 639-3 (`gle`, `cym`, `gla`, `bre`, `mnx`, `cor`) and
    ISO 639-1 (`ga`, `cy`, `gd`, `br`, `gv`, `kw`) codes.
    """
    target_languages = list(UD_TREEBANK_SPECS.keys()) if languages is None else list(languages)

    @dlt.resource(
        name="treebanks",
        write_disposition="merge",
        primary_key=["treebank_id"],
    )
    def treebanks() -> Iterator[dict[str, Any]]:
        seen: set[str] = set()
        for lang in target_languages:
            spec = resolve_ud_treebank_spec(lang)
            if spec is None:
                logger.warning("ud.unsupported_lang", lang=lang)
                continue
            if spec.treebank_repo in seen:
                continue
            seen.add(spec.treebank_repo)
            yield {
                "treebank_id": spec.treebank_repo,
                "treebank_repo": spec.treebank_repo,
                "language": spec.iso_639_3,
                "iso_639_1": spec.iso_639_1,
                "genre": spec.genre,
                "conllu_filename": spec.conllu_filename,
                "url": spec.raw_url or f"seed://ciancheiltis/{spec.treebank_repo}/{spec.conllu_filename}",
                "license": spec.license,
                "is_seed_fallback": spec.is_seed_fallback,
            }

    @dlt.resource(
        name="sentences",
        write_disposition="merge",
        primary_key=["treebank_id", "sent_id"],
    )
    def sentences() -> Iterator[dict[str, Any]]:
        offline = _is_offline_mode()
        client = None if offline else get_http_client()
        seen_langs: set[str] = set()

        for lang in target_languages:
            spec = resolve_ud_treebank_spec(lang)
            if spec is None:
                logger.warning("ud.unsupported_lang", lang=lang)
                continue
            if spec.iso_639_3 in seen_langs:
                continue
            seen_langs.add(spec.iso_639_3)

            if offline or spec.is_seed_fallback or spec.raw_url is None:
                mode = "cornish_seed_fallback" if spec.is_seed_fallback and not offline else "local_scrape_fixture"
                fixture_text = OFFLINE_CONLLU_FIXTURES[spec.iso_639_3]
                parsed = _parse_conllu_text(fixture_text)
                for idx, sent in enumerate(parsed, start=1):
                    yield _sentence_to_row(spec, lang, sent, index=idx, source_mode=mode)
                continue

            try:
                assert client is not None
                resp = client.get(spec.raw_url, timeout=60)
                resp.raise_for_status()
                parsed = _parse_conllu_text(resp.text)
                for idx, sent in enumerate(parsed, start=1):
                    yield _sentence_to_row(
                        spec,
                        lang,
                        sent,
                        index=idx,
                        source_mode="remote_ud_github",
                    )
            except Exception as exc:
                logger.warning(
                    "ud.fetch_failed_falling_back_to_seed",
                    lang=spec.iso_639_3,
                    url=spec.raw_url,
                    error=str(exc),
                )
                fixture_text = OFFLINE_CONLLU_FIXTURES[spec.iso_639_3]
                for idx, sent in enumerate(_parse_conllu_text(fixture_text), start=1):
                    yield _sentence_to_row(
                        spec,
                        lang,
                        sent,
                        index=idx,
                        source_mode="seed_fallback_on_error",
                    )

    return treebanks(), sentences()


__all__ = [
    "CONLLU_COLUMNS",
    "LANG_CODE_ALIASES",
    "OFFLINE_CONLLU_FIXTURES",
    "UDTreebankSpec",
    "UD_BASE_URLS",
    "UD_CONLLU_URLS",
    "UD_TREEBANK_SPECS",
    "resolve_ud_treebank_spec",
    "ud_parse_source",
]
