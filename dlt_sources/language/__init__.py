"""Root compatibility shim for `dlt_sources.language`.

Bridges `sruth/ciancheiltis/dlt_sources/language/*.py` (plus the carved
`lexicographic`, `cultural_heritage`, and `local_archive` DLT sources) so
root Dagster orchestration (`generic_language_assets.py`) and root callers
importing `from dlt_sources.language import ...` or
`from dlt_sources.language.ud_parse import ...` resolve cleanly without
`ModuleNotFoundError`.
"""
from __future__ import annotations

from pathlib import Path
import sys

_REPO_ROOT = Path(__file__).resolve().parents[2]
_ROOT_OBS_DIR = _REPO_ROOT / "observability"
if "observability" in sys.modules and _ROOT_OBS_DIR.is_dir():
    _obs_pkg_path = getattr(sys.modules["observability"], "__path__", None)
    if _obs_pkg_path is not None and str(_ROOT_OBS_DIR) not in _obs_pkg_path:
        _obs_pkg_path.append(str(_ROOT_OBS_DIR))

_CIANCHEILTIS_LANG_DIR = _REPO_ROOT / "sruth" / "ciancheiltis" / "dlt_sources" / "language"
if _CIANCHEILTIS_LANG_DIR.is_dir():
    _lang_dir_str = str(_CIANCHEILTIS_LANG_DIR)
    if _lang_dir_str not in __path__:
        __path__.append(_lang_dir_str)

# Submodules loaded directly from `sruth/ciancheiltis/dlt_sources/language/*.py`
from . import (  # noqa: E402
    _helpers,
    clarin,
    eur_lex,
    lcga_exam_papers,
    ncca_syllabus,
    ud_parse,
    wikipedia_teanga,
)
from ._helpers import (  # noqa: E402
    CONLLU_COLUMNS,
    ISO_6393_GAELIC,
    WIKIPEDIA_API_BASE,
    compute_alignment_score,
    extract_sentences,
    get_http_client,
    get_iiif_dimensions,
    is_gaelic_lang,
    parse_conllu_file,
    parse_iiif_url,
    parse_tei_xml_transcription,
    validate_lang_code,
    wikipedia_search,
)
from .clarin import clarin_source  # noqa: E402
from .eur_lex import eur_lex_source  # noqa: E402
from .lcga_exam_papers import lcga_exam_papers_source  # noqa: E402
from .ncca_syllabus import ncca_syllabus_source  # noqa: E402
from .ud_parse import ud_parse_source  # noqa: E402
from .wikipedia_teanga import wikipedia_teanga_source  # noqa: E402

# Carved lexicographic + cultural_heritage + local_archive sources expected by
# `orchestration/defs/2_materials/language_pipelines/generic_language_assets.py`
from dlt_sources.cultural_heritage.celtic_mythology import celtic_mythology_source  # noqa: E402
from dlt_sources.cultural_heritage.duchas import duchas_source  # noqa: E402
from dlt_sources.cultural_heritage.duchas_images import duchas_images_source  # noqa: E402
from dlt_sources.cultural_heritage.gaois_combined import gaois_combined_source  # noqa: E402
from dlt_sources.cultural_heritage.heritage import ie_culture_heritage_source  # noqa: E402
from dlt_sources.cultural_heritage.hidden_heritages import hidden_heritages_source  # noqa: E402
from dlt_sources.cultural_heritage.hidden_heritages_extended import (  # noqa: E402
    hidden_heritages_extended_source,
)
from dlt_sources.lexicographic.ainm import ainm_source  # noqa: E402
from dlt_sources.lexicographic.canuint import canuint_source  # noqa: E402
from dlt_sources.lexicographic.canuint_audio import canuint_audio_source  # noqa: E402
from dlt_sources.lexicographic.canuint_dialect_summary import (  # noqa: E402
    canuint_dialect_summary_source,
)
from dlt_sources.lexicographic.canuint_search import canuint_search_source  # noqa: E402
from dlt_sources.lexicographic.canuint_word_alignment import (  # noqa: E402
    canuint_word_alignment_source,
)
from dlt_sources.lexicographic.gaelic_corpus_search import gaelic_corpus_search_source  # noqa: E402
from dlt_sources.lexicographic.logainm import logainm_source  # noqa: E402
from dlt_sources.lexicographic.tearma import tearma_source  # noqa: E402
from dlt_sources.lexicographic.tearma_search import tearma_search_source  # noqa: E402
from dlt_sources.lexicographic.universal_dependencies import ud_source  # noqa: E402
from dlt_sources.lexicographic.wordnet_ga import wordnet_ga_source  # noqa: E402
from dlt_sources.local_archive.local_documents_by_subject import (  # noqa: E402
    local_documents_by_subject_source,
)
from dlt_sources.local_archive.local_education_documents import (  # noqa: E402
    local_education_documents_source,
)

# Backwards-compatibility aliases consumed by `generic_language_assets.py`
gaois_source = gaois_combined_source
heritage_source = ie_culture_heritage_source
universal_dependencies_source = ud_source

__all__ = [
    "CONLLU_COLUMNS",
    "ISO_6393_GAELIC",
    "WIKIPEDIA_API_BASE",
    "_helpers",
    "ainm_source",
    "canuint_audio_source",
    "canuint_dialect_summary_source",
    "canuint_search_source",
    "canuint_source",
    "canuint_word_alignment_source",
    "celtic_mythology_source",
    "clarin",
    "clarin_source",
    "compute_alignment_score",
    "duchas_images_source",
    "duchas_source",
    "eur_lex",
    "eur_lex_source",
    "extract_sentences",
    "gaelic_corpus_search_source",
    "gaois_combined_source",
    "gaois_source",
    "get_http_client",
    "get_iiif_dimensions",
    "heritage_source",
    "hidden_heritages_extended_source",
    "hidden_heritages_source",
    "ie_culture_heritage_source",
    "is_gaelic_lang",
    "lcga_exam_papers",
    "lcga_exam_papers_source",
    "local_documents_by_subject_source",
    "local_education_documents_source",
    "logainm_source",
    "ncca_syllabus",
    "ncca_syllabus_source",
    "parse_conllu_file",
    "parse_iiif_url",
    "parse_tei_xml_transcription",
    "tearma_search_source",
    "tearma_source",
    "ud_parse",
    "ud_parse_source",
    "ud_source",
    "universal_dependencies_source",
    "validate_lang_code",
    "wikipedia_search",
    "wikipedia_teanga",
    "wikipedia_teanga_source",
    "wordnet_ga_source",
]
