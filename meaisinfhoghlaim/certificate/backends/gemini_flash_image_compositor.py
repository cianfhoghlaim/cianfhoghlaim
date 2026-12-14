"""Certificate image compositor backed by `MODEL_REGISTRY` + `ImageGenRouter`."""

from __future__ import annotations

import logging
import time
from typing import Any

from cianfhoghlaim.model_registry import MODEL_REGISTRY
from meaisinfhoghlaim.media_studio.routers.router import ImageGenBackend, ImageGenRouter

from . import CompositorResult, build_prompt_from_concept
from .compositor_base import _make_stub_result

logger = logging.getLogger(__name__)


def _default_image_model_key() -> str:
    try:
        return str(MODEL_REGISTRY.resolve("image_gen", "fibo"))
    except Exception:  # noqa: BLE001
        return "local/image/fibo"


class GeminiFlashImageCompositor:
    """OSS/registry-routed certificate image compositor via `ImageGenRouter`."""

    backend: str = "gemini_flash_image"
    model_key: str = _default_image_model_key()

    def __init__(self, router_backend: ImageGenBackend | None = None) -> None:
        self._router_backend = router_backend

    def is_available(self) -> bool:
        try:
            _ = ImageGenRouter.resolve_model
            return True
        except Exception:  # noqa: BLE001
            return False

    def render(self, *, concept: Any, seed: int | None = None) -> CompositorResult:
        started = time.monotonic()
        actual_seed = seed if seed is not None else int(time.time() * 1000) % (1 << 31)
        if not self.is_available():
            return _make_stub_result(self.backend, self.model_key, seed=actual_seed, duration_ms=0)

        prompt = build_prompt_from_concept(concept)
        try:
            router = ImageGenRouter(backend=self._router_backend)
            resolved_key = router.resolve_model("fibo")
            response = router.generate(
                prompt=prompt,
                role="fibo",
                size="1024x1024",
                n=1,
                extra_body={"seed": actual_seed},
            )
            duration_ms = int((time.monotonic() - started) * 1000)
            items = response.get("data") or []
            first = items[0] if items and isinstance(items[0], dict) else {}
            b64_img = first.get("b64_json")
            if isinstance(b64_img, str) and b64_img:
                return CompositorResult(
                    backend=self.backend,
                    model_key=resolved_key,
                    image_b64=b64_img,
                    seed=actual_seed,
                    duration_ms=duration_ms,
                    cost_usd=0.0,
                    success=True,
                    metadata={"model": resolved_key, "latency_ms": duration_ms},
                )
            stub = _make_stub_result(
                self.backend,
                resolved_key,
                seed=actual_seed,
                duration_ms=duration_ms,
            )
            return stub
        except Exception as exc:  # noqa: BLE001
            logger.warning("ImageGenRouter certificate render degraded to stub: %s", exc)
            duration_ms = int((time.monotonic() - started) * 1000)
            return _make_stub_result(
                self.backend,
                self.model_key,
                seed=actual_seed,
                duration_ms=duration_ms,
            )


__all__ = ["GeminiFlashImageCompositor"]
