"""gemini_hackathon_gradio._common — shared library for the 5 editorial studios."""

from gemini_hackathon_gradio._common.demo_recorder import (
    STAGE_LABELS,
    DemoSequence,
    DemoStep,
    record_interaction,
)
from gemini_hackathon_gradio._common.hf_hub_push import (
    build_user_dataset_repo_id,
    push_assets_to_hub,
)
from gemini_hackathon_gradio._common.hlml_emitter import (
    HLML_VERSION,
    emit_hlml_json,
    emit_hlml_pdf_bytes,
)
from gemini_hackathon_gradio._common.i18n import (
    I18N_STRINGS,
    LANG_NAMES,
    LANGS,
    get_lang,
    set_lang,
    translate,
)
from gemini_hackathon_gradio._common.pclm_emitter import (
    emit_pclm_pdf_bytes,
    emit_pclm_xml,
)
from gemini_hackathon_gradio._common.structured_client import (
    T1_API_KEY,
    T1_BASE_URL,
    T1_DEFAULT_MODEL,
    T2_API_KEY,
    T2_BASE_URL,
    T2_MODEL,
    T3_API_KEY,
    T3_BASE_URL,
    T3_FALLBACK_CHAIN,
    chat_complete,
    chat_complete_json,
    get_client_config,
)
from gemini_hackathon_gradio._common.structured_pydantic_bridge import (
    extract_via_llm,
    extract_with_fallback,
    fallback_regex,
    mirror_structured_schema,
    pydantic_to_structured_prompt_hint,
)

try:
    from gemini_hackathon_gradio._common.theme import (
        ALL_TOKENS,
        EDUCATION_PALETTE,
        GRADIO_CSS,
        HADES_PALETTE,
        SUBNATION_PALETTES,
        apply_education_theme,
        stage_class,
    )
except ImportError:
    GRADIO_CSS = None  # type: ignore[assignment]
    apply_education_theme = None  # type: ignore[assignment]
    stage_class = None  # type: ignore[assignment]
    try:
        from gemini_hackathon_gradio._common.theme import (
            ALL_TOKENS,
            EDUCATION_PALETTE,
            HADES_PALETTE,
            SUBNATION_PALETTES,
        )
    except ImportError:
        ALL_TOKENS = None  # type: ignore[assignment]
        EDUCATION_PALETTE = None  # type: ignore[assignment]
        HADES_PALETTE = None  # type: ignore[assignment]
        SUBNATION_PALETTES = None  # type: ignore[assignment]

try:
    from gemini_hackathon_gradio._common.anam_bonneagar import (
        _DEFAULT_FOOTER_STUB,
        render_anam_bonneagar_footer,
    )
except ImportError:
    _DEFAULT_FOOTER_STUB = None  # type: ignore[assignment]
    render_anam_bonneagar_footer = None  # type: ignore[assignment]


__all__ = [
    "ALL_TOKENS",
    "EDUCATION_PALETTE",
    "GRADIO_CSS",
    "HADES_PALETTE",
    "HLML_VERSION",
    "I18N_STRINGS",
    "LANGS",
    "LANG_NAMES",
    "STAGE_LABELS",
    "SUBNATION_PALETTES",
    "T1_API_KEY",
    "T1_BASE_URL",
    "T1_DEFAULT_MODEL",
    "T2_API_KEY",
    "T2_BASE_URL",
    "T2_MODEL",
    "T3_API_KEY",
    "T3_BASE_URL",
    "T3_FALLBACK_CHAIN",
    "_DEFAULT_FOOTER_STUB",
    "DemoSequence",
    "DemoStep",
    "apply_education_theme",
    "build_user_dataset_repo_id",
    "chat_complete",
    "chat_complete_json",
    "emit_hlml_json",
    "emit_hlml_pdf_bytes",
    "emit_pclm_pdf_bytes",
    "emit_pclm_xml",
    "extract_via_llm",
    "extract_with_fallback",
    "fallback_regex",
    "get_client_config",
    "get_lang",
    "mirror_structured_schema",
    "push_assets_to_hub",
    "pydantic_to_structured_prompt_hint",
    "record_interaction",
    "render_anam_bonneagar_footer",
    "set_lang",
    "stage_class",
    "translate",
]
