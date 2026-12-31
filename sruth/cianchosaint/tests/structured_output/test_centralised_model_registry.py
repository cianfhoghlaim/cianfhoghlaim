"""Smoke test for the centralised MODEL_REGISTRY structured-output client surface.

Verifies:
- The 4 providers load with the correct MODEL_REGISTRY-resolved models
- The 4 provider names match the canonical chain order
- The {{ registry.<family>.<role> }} placeholders are substituted correctly
- The Tier 4 provider uses google_ai_ultra (not openai_compatible)
- The helper exposes configure_client_registry() returning a StructuredClientRegistry
"""

from __future__ import annotations

import sys
from pathlib import Path

_CIANCHOSAINT_ROOT = Path(__file__).resolve().parents[2]
_MONOREPO_ROOT = _CIANCHOSAINT_ROOT.parents[1]
for _p in (str(_MONOREPO_ROOT), str(_CIANCHOSAINT_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cianfhoghlaim.model_registry import model_for  # noqa: E402
from cianfhoghlaim.structured_output import StructuredClientRegistry  # noqa: E402

try:
    from sruth.cianchosaint.schemas_src._shared.model_registry_helper import (  # noqa: E402
        CLIENT_EMERGENCY,
        CLIENT_FALLBACK,
        CLIENT_LAST_RESORT,
        CLIENT_PRIMARY,
        _substitute_registry_placeholders,
        configure_client_registry,
        get_model_for_tier,
        load_resolved_provider_configs,
    )
except ImportError:
    from schemas_src._shared.model_registry_helper import (  # noqa: E402
        CLIENT_EMERGENCY,
        CLIENT_FALLBACK,
        CLIENT_LAST_RESORT,
        CLIENT_PRIMARY,
        _substitute_registry_placeholders,
        configure_client_registry,
        get_model_for_tier,
        load_resolved_provider_configs,
    )


def assert_eq(actual: object, expected: object, label: str) -> bool:
    if actual == expected:
        print(f"  PASS: {label} == {expected!r}")
        return True
    print(f"  FAIL: {label}: expected {expected!r}, got {actual!r}")
    return False


def assert_truthy(value: object, label: str) -> bool:
    if value:
        print(f"  PASS: {label} is truthy")
        return True
    print(f"  FAIL: {label} is falsy")
    return False


def test_providers_load_with_model_registry_resolved_models() -> None:
    configs = load_resolved_provider_configs()
    expected_models = {
        "unsloth_studio": model_for("text_llm", "default"),
        "litellm": model_for("text_llm", "default"),
        "minimax_token_plan": model_for("text_llm", "token_plan_primary"),
        "gemini_api": model_for("text_llm", "strong_hosted"),
    }
    assert len(configs) == 4
    for cfg in configs:
        assert cfg.model == expected_models[cfg.name]
        assert get_model_for_tier(cfg.name) == expected_models[cfg.name]


def test_provider_chain_order_is_canonical() -> None:
    configs = load_resolved_provider_configs()
    assert [c.name for c in configs] == [
        "unsloth_studio",
        "litellm",
        "minimax_token_plan",
        "gemini_api",
    ]


def test_registry_placeholder_substitution() -> None:
    default_llm = model_for("text_llm", "default")
    token_plan_llm = model_for("text_llm", "token_plan_primary")
    strong_hosted_llm = model_for("text_llm", "strong_hosted")
    default_embedder = model_for("embedder", "default")

    test_cases = [
        ("{{ registry.text_llm.default }}", default_llm),
        ("{{ registry.text_llm.token_plan_primary }}", token_plan_llm),
        ("{{ registry.text_llm.strong_hosted }}", strong_hosted_llm),
        ("{{ registry.embedder.default }}", default_embedder),
        (
            "model is {{ registry.text_llm.default }} (canonical chokepoint)",
            f"model is {default_llm} (canonical chokepoint)",
        ),
        ("gemma-4-26b-a4b", "gemma-4-26b-a4b"),
    ]
    for template, expected in test_cases:
        assert _substitute_registry_placeholders(template) == expected


def test_tier4_last_resort_uses_google_ai_backend() -> None:
    registry = configure_client_registry()
    last_resort_chain = registry.clients[CLIENT_LAST_RESORT]
    assert len(last_resort_chain) == 1
    spec = last_resort_chain[0]
    assert spec.backend == "google_ai_ultra"
    assert spec.backend != "openai_compatible"


def test_configure_client_registry_returns_structured_client_registry() -> None:
    registry = configure_client_registry()
    assert isinstance(registry, StructuredClientRegistry)
    assert registry.list_clients() == sorted(
        [CLIENT_PRIMARY, CLIENT_FALLBACK, CLIENT_EMERGENCY, CLIENT_LAST_RESORT]
    )


def main() -> int:
    print("=" * 60)
    print("cianchosaint-structured-centralised-model-registry smoke test")
    print("=" * 60)

    all_pass = True

    print("\n[1] The 4 providers load with the correct MODEL_REGISTRY-resolved models")
    configs = load_resolved_provider_configs()
    expected_models = {
        "unsloth_studio": model_for("text_llm", "default"),
        "litellm": model_for("text_llm", "default"),
        "minimax_token_plan": model_for("text_llm", "token_plan_primary"),
        "gemini_api": model_for("text_llm", "strong_hosted"),
    }
    for cfg in configs:
        all_pass &= assert_eq(cfg.model, expected_models[cfg.name], f"{cfg.name} resolved model")

    print("\n[2] The 4 provider names match the canonical chain order")
    all_pass &= assert_eq(
        [c.name for c in configs],
        ["unsloth_studio", "litellm", "minimax_token_plan", "gemini_api"],
        "canonical provider chain order",
    )

    print("\n[3] The {{ registry.<family>.<role> }} placeholders are substituted correctly")
    all_pass &= assert_eq(
        _substitute_registry_placeholders("{{ registry.text_llm.default }}"),
        model_for("text_llm", "default"),
        "text_llm.default substitution",
    )

    print("\n[4] The Tier 4 provider uses google_ai_ultra (not openai_compatible)")
    registry = configure_client_registry()
    last_resort_spec = registry.clients[CLIENT_LAST_RESORT][0]
    all_pass &= assert_eq(last_resort_spec.backend, "google_ai_ultra", "LastResort backend")

    print("\n[5] configure_client_registry() returns a StructuredClientRegistry with 4 clients")
    all_pass &= assert_truthy(
        isinstance(registry, StructuredClientRegistry),
        "configure_client_registry() returns StructuredClientRegistry",
    )
    all_pass &= assert_eq(
        registry.list_clients(),
        sorted([CLIENT_PRIMARY, CLIENT_FALLBACK, CLIENT_EMERGENCY, CLIENT_LAST_RESORT]),
        "StructuredClientRegistry has 4 named clients",
    )

    print("\n" + "=" * 60)
    if all_pass:
        print("ALL ASSERTIONS PASSED")
        return 0
    print("SOME ASSERTIONS FAILED")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
