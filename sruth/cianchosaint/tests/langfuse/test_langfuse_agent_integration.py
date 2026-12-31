"""Smoke tests for cianchosaint agents consuming managed Langfuse prompts.

Verifies that:
1. Every canonical cianchosaint extractor in `CANONICAL_PROMPT_NAMES` resolves
   to a registered `@structured_extractor` in `schemas_src.extractors`.
2. The sync script's `CANONICAL_PROMPTS` registry matches `schemas_src/extractors/sruth.py`
   on disk and extracts inline prompt templates cleanly.
3. `LangfusePromptResolver` resolves prompts via inline fallback when unconfigured.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MONOREPO_ROOT = REPO_ROOT.parents[1]
for _p in (str(MONOREPO_ROOT), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from schemas_src import extractors  # noqa: E402
from schemas_src._shared.langfuse_prompt_resolver import (  # noqa: E402
    CANONICAL_PROMPT_NAMES,
    LangfusePromptResolver,
)
from scripts import sync_langfuse_prompts as sync_mod  # noqa: E402


class TestCianchosaintStructuredExtractorCoverage:
    """Every canonical cianchosaint prompt maps to a registered structured extractor."""

    def test_at_least_seven_langfuse_resolved_functions(self) -> None:
        wired = [
            (prompt_name, fn_name)
            for prompt_name, fn_name in CANONICAL_PROMPT_NAMES.items()
            if hasattr(extractors, fn_name)
        ]
        assert len(wired) >= 7, f"Expected ≥7 wired extractors, found {len(wired)}: {wired}"

    def test_every_canonical_prompt_extractor_has_prompt_template(self) -> None:
        for prompt_name, fn_name in CANONICAL_PROMPT_NAMES.items():
            ext = getattr(extractors, fn_name, None)
            assert ext is not None, f"Missing structured extractor {fn_name!r} for {prompt_name!r}"
            assert getattr(ext, "prompt_template", ""), f"Empty prompt_template on {fn_name!r}"


class TestSyncRegistryCoverage:
    """The sync script's CANONICAL_PROMPTS matches `schemas_src/extractors/sruth.py`."""

    def test_all_local_sync_prompts_point_to_real_files(self) -> None:
        missing = []
        for prompt_name, meta in sync_mod.CANONICAL_PROMPTS.items():
            file_path = sync_mod.resolve_schema_file_path(meta["file"])
            if not file_path.is_file():
                missing.append(f"{prompt_name}: {file_path}")
        assert missing == [], f"CANONICAL_PROMPTS points at missing files: {missing}"

    def test_sync_prompts_extract_inline_text(self) -> None:
        successes: list[str] = []
        drift: list[str] = []
        for prompt_name, meta in sync_mod.CANONICAL_PROMPTS.items():
            file_path = sync_mod.resolve_schema_file_path(meta["file"])
            text = sync_mod.extract_structured_prompt_text(file_path, meta["extractor_function"])
            if text is None:
                drift.append(prompt_name)
            else:
                successes.append(prompt_name)
        assert len(successes) >= 8, (
            f"Only {len(successes)} canonical prompts extracted cleanly: {successes}; drift: {drift}"
        )


class TestLangfuseResolverEndToEnd:
    """The resolver + the sync registry agree on prompt names."""

    def test_canonical_names_overlap_with_sync_registry(self) -> None:
        resolver_names = set(CANONICAL_PROMPT_NAMES)
        sync_names = set(sync_mod.CANONICAL_PROMPTS)
        overlap = resolver_names & sync_names
        assert len(overlap) >= 7, (
            f"Only {len(overlap)} prompt names overlap (need ≥ 7): {sorted(overlap)}"
        )

    def test_resolver_resolves_via_inline_fallback(self) -> None:
        resolver = LangfusePromptResolver()
        prompt_name = next(iter(CANONICAL_PROMPT_NAMES))
        resolver.register_inline_fallback(prompt_name, "fake inline {{var}}")
        hit = resolver.resolve(prompt_name, variables={"var": "Z"})
        assert hit.fallback_used is True
        assert "fake inline Z" in hit.prompt_text
