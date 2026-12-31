"""
Registry audit script for the `centralized-model-registry` capability.

Detects hardcoded **model names / model IDs** (not generic identifiers)
in Python files under `agents/`, `schemas_src/`, `notebooks/`, `web/`,
`orchestration/`, `spaces/`, and `meaisinfhoghlaim/` that are NOT routed through
`MODEL_REGISTRY`. Exits non-zero if any hardcoded string is found
(with --strict).

Usage:
    mise run lint:registry
    mise run lint:registry --strict

Part of: openspec/changes/2026-08-15-centralized-model-schema-registry-and-deployment-control-panel-v1

## How it works

The audit uses a tight whitelist of "model-family prefixes" + the
canonical MODEL_REGISTRY key set to detect real model string drift.
Generic identifiers like "schema-cli", "end-to-end", "5-layer" are
NOT matched because they don't start with a known family prefix.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# ─── Canonical MODEL_REGISTRY keys (must match the live registry) ────────────


_KNOWN_MODEL_KEYS: set[str] = {
    # Google AI Ultra / AI Studio / Vertex AI
    "gemini-4-carbon-aistudio", "gemini-4-neon-aistudio",
    "gemini-4-hydrogen-aistudio",
    "gemini-3.5-flash-aistudio", "gemini-3.5-flash", "gemini-3.5-flash-lite",
    "gemini-2.5-pro", "gemini-2.5-flash", "gemini-2.0-flash",
    "gemini-embedding-2-preview", "email_triage_gemini_2_5_pro",
    "vertex/gemini-3.5-flash", "vertex/gemini-2.5-pro", "vertex/gemini-2.5-flash",
    "vertex_ai/gemini-3.5-flash", "vertex_ai/gemini-2.5-pro", "vertex_ai/gemini-2.5-flash",
    "gemini/gemini-3.5-flash", "gemini/gemini-3.5-flash-lite",
    "gemini/gemini-2.5-pro", "gemini/gemini-2.5-flash", "gemini/gemini-2.0-flash",
    "gemini/gemini-embedding-2-preview",
    # Gemma 4 & Gemma family (Unsloth Studio / llama-swap / MLX)
    "gemma-4-26b-a4b", "gemma-4-12b", "gemma-4-e4b", "gemma-4-e2b",
    "gemma-4-E2B", "gemma-4-E4B", "gemma-4-12B", "gemma-4-26B-A4B",
    "gemma-4-26b-a4b-vision", "gemma-4-12b-vision", "gemma-4-e4b-vision",
    "gemma-4-26b-a4b-it", "gemma-4-12b-it", "gemma-4-e4b-it", "gemma-4-e2b-it",
    "gemma-3-27b-it", "gemma-3-12b-vision", "gemma-3-4b", "gemma-3-27b", "gemma-2-9b",
    "local/unsloth/gemma-4-26b-a4b", "local/unsloth/gemma-4-12b",
    "local/unsloth/gemma-4-e4b", "local/unsloth/gemma-4-e2b",
    "local/vision/gemma-4-26B-A4B", "local/vision/gemma-4-12B",
    "local/vision/gemma-4-E4B", "local/vision/gemma-4-E2B",
    "local/ocr/gemma-4-26B-A4B-vision", "comic-scholarship-vlm",
    "hades-boon-vlm", "media-descriptor-vlm", "sol-particle-companion-vlm",
    "syllabus-diagram-vlm", "xmen-scene-vlm",
    "gemma-4", "docling-grid-local",
    "embeddinggemma-300m", "local/unsloth/embeddinggemma-300m",
    "unsloth/EmbeddingGemma-300M", "google/embeddinggemma-300m",
    "google/embeddinggemma-2",
    "local/image/diffusiongemma-26b-a4b", "local/unsloth/diffusiongemma-26b-a4b",
    "unsloth/diffusiongemma-26B-A4B-it-GGUF", "google/diffusiongemma-26B-A4B-it",
    "google/gemma-4-E2B-it", "google/gemma-4-E4B-it",
    "google/gemma-4-12B-it", "google/gemma-4-26B-A4B-it",
    "unsloth/gemma-4-E2B-it-GGUF", "unsloth/gemma-4-E4B-it-GGUF",
    "unsloth/gemma-4-12b-it-GGUF", "unsloth/gemma-4-12B-it-GGUF",
    "unsloth/gemma-4-26B-A4B-it-GGUF",
    "unsloth/gemma-4-26B-A4B-it-GGUF:UD-Q4_K_XL",
    "unsloth/gemma-4-E4B-it-GGUF:UD-Q4_K_XL",
    "unsloth/gemma-3-4b-it-GGUF", "unsloth/gemma-3-27B-it-GGUF", "unsloth/gemma-2-9b",
    "google/gemma-3-4b-it", "google/gemma-3-12B-it", "google/gemma-3-27B-it",
    "google/gemma-2-9b", "google/gemma-2-9b-it",
    # OCR / Vision specialists & Irish
    "docling-serve", "dots-ocr", "granite-docling-258M", "internvl3-8b",
    "molmo2-4b", "molmo2-8b", "olmocr-2-7b-1025", "paddleocr-vl-1.6",
    "uccix-llama-3.1-8b", "uccix-llama2-13b", "uccix-mistral-24b", "unstract-api",
    "local/vision/molmo2-8b", "local/vision/molmo2-4b", "local/vision/olmocr-2-7b-1025",
    "local/vision/granite-docling-258M", "local/vision/dots-ocr",
    "local/vision/paddleocr-vl-1.6", "local/vision/uccix-mistral-24b",
    "local/vision/uccix-llama-3.1-8b",
    "ReliableAI/UCCIX-Mistral-24B", "ReliableAI/UCCIX-Llama-3.1-8B",
    "OpenGVLab/InternVL3_5-8B", "unsloth/InternVL3-8B-GGUF",
    "allenai/Molmo2-4B", "allenai/Molmo2-8B", "allenai/olmOCR-2-7B-1025",
    "PaddlePaddle/PaddleOCR-VL-1.6-GGUF",
    "ibm-granite/granite-docling-258M", "rednote-hilab/dots.ocr",
    # Embedder & Rerank
    "BAAI/bge-m3", "BAAI/bge-large-en-v1.5", "all-MiniLM-L6-v2",
    "jina-reranker-v2-base-multilingual", "rerank-v3.5", "gte-rerank-v2",
    # Image gen, Voice & Translation
    "local/image/flux2-dev", "local/image/z-image-turbo",
    "local/image/sdxl", "local/image/fibo",
    "local/image/svg-diagram-bilingual",
    "whisper-large", "wav2vec2-irish", "chatterbox", "chatterbox-ie-standard", "aba-tts",
    "unstract_json", "docling_response",
    "ResembleAI/chatterbox", "orpheus-tts-3b", "sesame-csm-1b",
    "opus-mt", "m2m100", "nllb",
    "Helsinki-NLP/opus-mt-{src}-{tgt}",
    "facebook/m2m100_418M", "facebook/nllb-200-distilled-600M",
    # Tombstoned legacy keys retained in MODEL_REGISTRY (available=False)
    "deepseek-ocr-2", "deepseek-ocr-2-legacy", "glm-4.6v-flash", "glm-4.6v-flash-legacy",
    "llama-3.2-vision-11b", "qwen3-vl-30b-a3b", "qwen3-vl-4b", "qwen3-vl-8b",
    "qwen3-vl-8b-instruct", "qwen3-vl-32b-instruct", "qwen3.6-27b-mtp",
    "qwen3.6-35b-a3b",
    "kimi-k2.6", "glm-5.1", "legacy-opencode-minimax-m2.5", "mimo-v2.5",
    "legacy-opencode-deepseek-v4-flash", "minimax-m2.5", "deepseek-v4-flash",
    "deepseek-v4-pro", "minimax-m3", "claude-sonnet-4-20250514", "gpt-4o-mini",
    "qwen3.7-plus", "qwen3-coder-next", "qwen3.8-27b", "qwen3.8-2.4t-a95b",
    "kimi-k2.7-code", "kimi-k3", "nemotron-3.5-lightning-30b-a3b",
    "muse-glimmer-30b", "magistral-small-2509", "qwen3-embedding-4b",
    "local/image/qwen-image", "local/image/qwen-image-2512",
    "Qwen/Qwen2.5-7B-Instruct", "meta-llama/Llama-3.1-8B-Instruct",
}


# ─── Family prefixes (separators: `,`, space, `=`, `(`, `[`, `"`, `'`) ─────


_PREFIXES = (
    # LLM families
    "gemini-", "gemma-", "claude-", "gpt-", "minimax-", "kimi-",
    "glm-", "mimo-", "deepseek-", "qwen", "llama-", "mistral-",
    "nllb", "opus-mt", "m2m100", "molmo", "internvl", "olmo",
    "starling", "yi-", "phi-", "mixtral-", "deepseek-ocr",
    # Provider prefixes (HF org/model)
    "BAAI/", "ResembleAI/", "ReliableAI/", "Helsinki-NLP/",
    "facebook/", "Qwen/", "google/", "meta-llama/", "allenai/",
    "OpenGVLab/", "unsloth/", "zai-org/", "PaddlePaddle/",
    "deepseek-ai/", "rednote-hilab/", "ibm-granite/",
    # LiteLLM aliases
    "local/vision/", "local/image/", "minimax",
    "anthropic/", "openai/", "opencode-go/",
    # Voice / ASR / TTS
    "whisper-", "wav2vec2-", "chatterbox", "aba-tts",
    # Embedder / Rerank
    "jina-", "rerank-", "gte-",
    # Sentence-transformers
    "sentence-transformers/",
    # Docling / Unstract
    "docling", "unstract",
    # Legacy models referenced in comments / regex patterns (the
    # canonical MODEL_REGISTRY marks these deprecated or removed;
    # the strings survive in non-runtime contexts like drift reports)
    "gemma-3-27b",
)

# Build a single regex: a quoted or bare token that starts with a prefix.
_PREFIX_ALT = "|".join(re.escape(p) for p in _PREFIXES)

# Capture a quoted model OR a bare-word model, anchored by a separator.
# The separator ensures we don't match substrings like "xgemini-foo".
_MODEL_LIKE_PATTERN = re.compile(
    r"(?:^|[\s=,(\[])"               # start anchor
    r"([\"\']?"                       # optional opening quote
    r"(?:" + _PREFIX_ALT + r")"       # the prefix
    r"[\w./\-]+"                       # the model name remainder
    r"[\"\']?"                         # optional closing quote
    r")"
)


# ─── Directories + skip rules ──────────────────────────────────────────────


_AUDIT_DIRS = [
    "agents",
    "schemas_src",
    "notebooks",
    "web",
    "orchestration",
    "spaces",
    "meaisinfhoghlaim",  # the OCR/HTR/alignment sub-package (per the 2026-07-30-drift-remediation-everything-bagel-v1 change)
]

# Compose YAML files to audit for hardcoded model strings (added
# 2026-08-15-lakehouse-memory-stack — Phase E gap G9 closure). Walked
# recursively under `bonneagar/stacks/*/compose*.yaml`.
_COMPOSE_AUDIT_GLOB = "bonneagar/stacks/*/compose*.yaml"

_SKIP_PATTERNS = [
    "*/model_registry.py",      # the registry itself
    "*/registry.py",            # the OCR/VLM registry (canonical home)
    "*/registry_audit.py",      # this file
    "*/registry_loader.py",
    "*/registry_api.py",
    "*/registry_linter.py",
    "*/test_*.py",
    "*/__pycache__/*",
    "*/.venv/*",
    "*/node_modules/*",
    "*/.next/*",
    "*/dist/*",
    "*/build/*",
    "*/_generated/*",
]


def _is_skipped(path: Path) -> bool:
    posix = path.as_posix()
    return any(Path(posix).match(pat) for pat in _SKIP_PATTERNS)


def _is_docstring_or_comment(line: str, src_lines: list[str], lineno: int) -> bool:
    """Rough check: skip lines in docstrings or starting with ``#``."""
    stripped_cur = line.lstrip()
    if stripped_cur.startswith(("#", '"""', "'''")):
        return True
    in_triple = False
    for prev_line in src_lines[: lineno - 1]:
        stripped = prev_line.split("#", 1)[0]
        for q in ('"""', "'''"):
            n = stripped.count(q)
            if n % 2 == 1:
                in_triple = not in_triple
        if in_triple:
            break
    return in_triple


def _normalize(match: str) -> str:
    return match.strip().strip("\"'")


def audit_file(path: Path) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except (OSError, UnicodeDecodeError):
        return findings

    src_lines = text.splitlines()
    for lineno, line in enumerate(src_lines, start=1):
        if _is_docstring_or_comment(line, src_lines, lineno):
            continue
        for match in _MODEL_LIKE_PATTERN.finditer(line):
            candidate = _normalize(match.group(1))
            if candidate in _KNOWN_MODEL_KEYS:
                continue
            # Length sanity
            if len(candidate) < 6 or len(candidate) > 120:
                continue
            # Filter: must contain at least one separator (-/./:) OR a digit
            # (model IDs almost always have these — filters out generic
            # identifiers like "non-representational").
            if not any(c in candidate for c in "-./:") and any(
                c.isdigit() for c in candidate
            ):
                continue
            findings.append({
                "file": str(path),
                "lineno": lineno,
                "line": line.strip()[:120],
                "match": candidate,
            })
    return findings


def audit_repo(repo_root: Path) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    for dir_name in _AUDIT_DIRS:
        dir_path = repo_root / dir_name
        if not dir_path.exists():
            continue
        for path in dir_path.rglob("*.py"):
            if _is_skipped(path):
                continue
            findings.extend(audit_file(path))

    # NEW 2026-08-15-lakehouse-memory-stack — audit compose YAML files
    # for hardcoded model strings in ENV-VAR VALUES. Closes gap G9.
    # Targeted detection: only flag lines that look like
    #   LLM_MODEL: gemini-2.5-pro
    #   OPENAI_MODEL: gpt-4o-mini
    # i.e. where the LHS is a known model-selection env-var key.
    # This avoids false positives on container names like
    # `services.llama-swap.image: llama-swap:latest` that match the
    # `llama-` prefix but are service identifiers, not model strings.
    import re as _re

    _COMPOSE_ENV_VAR_KEYS = (
        # LLM selection
        r"LLM_MODEL\b",
        r"OPENAI_MODEL\b",
        r"ANTHROPIC_MODEL\b",
        r"COGNEE_LLM_MODEL\b",
        r"COGNEE_EMBEDDING_MODEL\b",
        r"LITELLM_MODEL\b",
        r"LITELLM_LLM_MODEL\b",
        r"LITELLM_EMBEDDING_MODEL\b",
        r"DEFAULT_MODEL\b",
        # LiteLLM routing keyword
        r"COGNEE_LLM\b",
        # OCR/VLM routing
        r"OCR_ROUTER_DEFAULT_BACKEND\b",
        # Embedder selection
        r"EMBEDDING_MODEL\b",
        r"OPENAI_EMBEDDING_MODEL\b",
        r"COHERE_EMBEDDING_MODEL\b",
    )
    _COMPOSE_MODEL_LINE = _re.compile(
        r"^\s*(?:-\s*)?(?:" + "|".join(_COMPOSE_ENV_VAR_KEYS) + r")\s*[:=]\s*"
        r"[\"\']?"
        r"(?P<model>(?:" + _PREFIX_ALT + r")[\w./\-]+)"
        r"[\"\']?"
        r"\s*$"
    )

    for pattern in (_COMPOSE_AUDIT_GLOB,):
        for compose_path in repo_root.glob(pattern):
            if not compose_path.is_file():
                continue
            try:
                text = compose_path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            for line_no, line in enumerate(text.splitlines(), 1):
                stripped = line.strip()
                if stripped.startswith("#"):
                    continue
                m = _COMPOSE_MODEL_LINE.search(line)
                if not m:
                    continue
                if m.group("model") in _KNOWN_MODEL_KEYS:
                    continue
                findings.append(
                    {
                        "file": str(compose_path.relative_to(repo_root)),
                        "lineno": line_no,
                        "match": m.group("model"),
                        "kind": "compose_yaml",
                    }
                )
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo-root",
        default=str(Path(__file__).resolve().parent.parent),
    )
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    findings = audit_repo(repo_root)

    drift_findings: list[dict[str, object]] = []
    drift_script = Path(__file__).resolve().parent / "lint_drift_docs.py"
    if drift_script.exists():
        import subprocess
        try:
            subprocess.run(
                [sys.executable, str(drift_script), "--json", "--dry-run"],
                cwd=str(repo_root),
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
        except subprocess.TimeoutExpired:
            drift_findings.append({"warning": "lint_drift_docs timed out"})
    if drift_findings:
        findings = findings + drift_findings  # type: ignore[operator]

    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    elif not findings:
        print("Found 0 hardcoded model strings in audited files")
    else:
        print(f"Found {len(findings)} potential hardcoded model string(s):")
        by_file: dict[str, list[dict[str, object]]] = {}
        for f in findings:
            file_path = str(f["file"])
            by_file.setdefault(file_path, []).append(f)
        for file_path, file_findings in sorted(by_file.items()):
            print(f"\n  {file_path} ({len(file_findings)} finding(s)):")
            for f in file_findings[:5]:
                print(f"    :{f['lineno']}: {f['match']!r}")
            if len(file_findings) > 5:
                print(f"    ... and {len(file_findings) - 5} more")

    return 1 if (findings and args.strict) else 0


if __name__ == "__main__":
    sys.exit(main())
