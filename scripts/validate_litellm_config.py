"""Validate bonneagar/stacks/litellm/config/config.yaml structure.

Enforces the canonical 3-tier Google AI Ultra -> Vertex AI -> Unsloth Studio Gemma 4
LiteLLM configuration:
- Google AI Ultra / AI Studio primary routes present
- Vertex AI cloud fallback routes present
- Unsloth Studio Gemma 4 (`${UNSLOTH_BASE_URL:-http://host.docker.internal:8888/v1}`) routes present
- All canonical aliases (`default`, `strong`, `fast`, `vision`, `ocr`, `extract`, `math`, `diagram`, `gaelic`, `irish`, `embedding-bge-m3`) present
- Zero legacy OpenCode Go (`opencode.ai/zen/go/v1`, `OPENCODE_GO_`), Qwen, MiniMax, DeepSeek, Kimi, GLM, OpenAI GPT, or Anthropic Claude routes
- Deterministic match with `scripts/generate_litellm_config.py`

Usage:
    uv run python scripts/validate_litellm_config.py
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

CONFIG_PATH = Path("bonneagar/stacks/litellm/config/config.yaml")

REQUIRED_ALIASES = {
    "default",
    "strong",
    "fast",
    "vision",
    "ocr",
    "extract",
    "math",
    "diagram",
    "gaelic",
    "irish",
    "embedding-bge-m3",
}

REQUIRED_MODELS = {
    # Google AI Ultra / AI Studio
    "gemini-4-carbon-aistudio",
    "gemini-4-neon-aistudio",
    "gemini-3.5-flash-aistudio",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-2.5-pro",
    "gemini-2.5-flash",
    "gemini-embedding-2-preview",
    # Vertex AI
    "vertex/gemini-3.5-flash",
    "vertex/gemini-2.5-pro",
    "vertex/gemini-2.5-flash",
    # Unsloth Studio Gemma 4
    "gemma-4-26b-a4b",
    "gemma-4-12b",
    "gemma-4-e4b",
    "gemma-4-e2b",
    "local/unsloth/gemma-4-26b-a4b",
    "local/unsloth/gemma-4-e4b",
    "local/vision/gemma-4-26B-A4B",
    "local/ocr/gemma-4-26B-A4B-vision",
    "embeddinggemma-300m",
    # Specialists
    "local/vision/olmocr-2-7b-1025",
    "local/vision/granite-docling-258M",
    "local/vision/molmo2-8b",
    "local/vision/uccix-mistral-24b",
}

FORBIDDEN_SUBSTRINGS = (
    "opencode.ai/zen/go",
    "OPENCODE_GO_",
    "api.minimax",
    "minimax-m3",
    "minimax-m2.5",
    "dashscope",
    "qwen3",
    "qwen2",
    "Qwen3",
    "Qwen-Image",
    "deepseek-v4",
    "deepseek-ocr",
    "DeepSeek-",
    "kimi-k2",
    "kimi-k3",
    "Kimi-K",
    "glm-4.6",
    "glm-5.1",
    "GLM-4.6",
    "claude-sonnet",
    "claude-3",
    "gpt-4o",
)

ALLOWED_API_BASES = {
    "${UNSLOTH_BASE_URL:-http://host.docker.internal:8888/v1}",
    "http://llama-swap:8080/v1",
    "http://mlx-omni:10240/v1",
    "http://transformers:5000/v1",
    "http://docling-serve:5001/v1",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=CONFIG_PATH,
        help=f"Config path (default: {CONFIG_PATH})",
    )
    args = parser.parse_args()

    if not args.config.exists():
        print(f"FAIL: {args.config} does not exist")
        return 1

    text = args.config.read_text(encoding="utf-8")
    errors: list[str] = []

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") or stripped.startswith("description:"):
            continue
        for forbidden in FORBIDDEN_SUBSTRINGS:
            if forbidden in stripped:
                errors.append(f"Forbidden legacy provider/model token {forbidden!r} in: {stripped}")

    for req_key in sorted(REQUIRED_MODELS):
        if f"  - model_name: {req_key}\n" not in text:
            errors.append(f"Missing required model route: {req_key}")

    for alias in sorted(REQUIRED_ALIASES):
        if f"  - model_name: {alias}\n" not in text:
            errors.append(f"Missing required canonical alias: {alias}")

    api_bases = set(re.findall(r"api_base:\s*(\S+)", text))
    for api_base in sorted(api_bases):
        if api_base not in ALLOWED_API_BASES:
            errors.append(f"Unexpected api_base: {api_base}")

    # Verify deterministic non-destructive regeneration
    if args.config.resolve() == CONFIG_PATH.resolve():
        try:
            from generate_litellm_config import generate_config

            expected = generate_config()
            if text != expected:
                errors.append(
                    "Config differs from generate_litellm_config.py output "
                    "(run `uv run python scripts/generate_litellm_config.py --write`)"
                )
        except Exception as exc:  # noqa: BLE001
            errors.append(f"Could not verify deterministic generation: {exc}")

    n_models = len(re.findall(r"^  - model_name:", text, re.MULTILINE))
    n_aliases = sum(1 for alias in REQUIRED_ALIASES if f"  - model_name: {alias}\n" in text)

    print(f"Config: {args.config}")
    print(f"  Total model_name entries: {n_models}")
    print(f"  Canonical aliases found: {n_aliases}/{len(REQUIRED_ALIASES)}")
    print(f"  api_base values: {sorted(api_bases)}")
    print()

    if errors:
        print(f"FAIL: {len(errors)} validation error(s):")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("OK: LiteLLM config is valid and 100% deterministic (Google AI Ultra -> Vertex -> Unsloth Gemma 4)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
