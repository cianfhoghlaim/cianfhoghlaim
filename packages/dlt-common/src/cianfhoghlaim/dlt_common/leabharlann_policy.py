"""Read-only root resolver & deterministic privacy classifier for `/Users/cianmacandeisigh/dev/leabharlann/`.

Hard invariants enforced across all pipelines:
  1. `leabharlann/` is a READ-ONLY research corpus worktree — NEVER mutate or write inside it.
  2. `gemini_deep_research/{law,medical}/` and clinical/`neurogenesis` PDFs in `aigne/`
     are strictly `airgapped_vault` (`private=True`, Tier-3 local Unsloth Gemma 4 `:8888`
     only — NEVER sent to cloud LLM APIs, MotherDuck, or Git-tracked context briefs).
  3. Copyrighted textbooks (`mata/`) and academic PDFs (`zotero/`) are `local_reference`
     (`shippable=False` — full text stays in local `stedding/` DuckDB/LanceDB; only
     bibliographic metadata & our synthesized briefs are committed to Git).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

VaultTier = Literal["public_context", "local_reference", "osint_vertical", "airgapped_vault"]

_AIRGAPPED_AIGNE_KEYWORDS = (
    "neurogenesis",
    "madness",
    "breggin",
    "iatrogenic",
    "psychiatric",
    "antipsychotic",
    "fasoracetam",
    "bpc 157",
    "cannabidiol",
)


@dataclass(frozen=True)
class LeabharlannClassification:
    corpus: str
    rel_path: str
    tier: VaultTier
    private: bool
    allow_cloud_llm: bool
    allow_public_brief: bool
    target_quadrant: str


def resolve_leabharlann_root() -> Path:
    """Resolve the read-only `/Users/cianmacandeisigh/dev/leabharlann` worktree."""
    env = os.getenv("CIANFHOGHLAIM_LEABHARLANN_ROOT")
    if env:
        return Path(env).expanduser().resolve()
    # Repo is at /Users/.../dev/cianfhoghlaim; sibling read-only worktree is ../leabharlann
    repo_root = Path(__file__).resolve().parents[5]
    sibling = (repo_root.parent / "leabharlann").resolve()
    if sibling.is_dir():
        return sibling
    return Path("/Users/cianmacandeisigh/dev/leabharlann")


def assert_outside_leabharlann(target: Path) -> Path:
    """Hard write-guard: raise PermissionError if any output path resolves inside leabharlann/."""
    root = resolve_leabharlann_root()
    resolved = target.expanduser().resolve()
    try:
        resolved.relative_to(root)
    except ValueError:
        return resolved
    raise PermissionError(
        f"Refusing to write inside read-only leabharlann worktree: {resolved} (root={root})"
    )


def classify_leabharlann_path(path: Path, root: Path | None = None) -> LeabharlannClassification:
    """Deterministically classify a file under `leabharlann/` into its security tier & quadrant."""
    base = (root or resolve_leabharlann_root()).resolve()
    resolved = path.resolve()
    try:
        rel = resolved.relative_to(base)
    except ValueError:
        rel = Path(path.name)
    parts = [p.lower() for p in rel.parts]
    corpus = parts[0] if parts else "unknown"
    rel_str = rel.as_posix()
    low = rel_str.lower()

    if corpus == "gemini_deep_research":
        sub = parts[1] if len(parts) > 1 else ""
        if sub in ("law", "medical"):
            return LeabharlannClassification(
                corpus=corpus,
                rel_path=rel_str,
                tier="airgapped_vault",
                private=True,
                allow_cloud_llm=False,
                allow_public_brief=False,
                target_quadrant="sruth/ciandlithe",
            )
        if sub == "politics":
            return LeabharlannClassification(
                corpus=corpus,
                rel_path=rel_str,
                tier="osint_vertical",
                private=True,
                allow_cloud_llm=False,
                allow_public_brief=False,
                target_quadrant="sruth/cianchosaint",
            )
        quad = "sruth/tuatha" if sub == "culture" else "cianfhoghlaim"
        return LeabharlannClassification(
            corpus=corpus,
            rel_path=rel_str,
            tier="public_context",
            private=False,
            allow_cloud_llm=True,
            allow_public_brief=True,
            target_quadrant=quad,
        )

    if corpus == "aigne":
        if any(k in low for k in _AIRGAPPED_AIGNE_KEYWORDS):
            return LeabharlannClassification(
                corpus=corpus,
                rel_path=rel_str,
                tier="airgapped_vault",
                private=True,
                allow_cloud_llm=False,
                allow_public_brief=False,
                target_quadrant="sruth/ciandlithe",
            )
        return LeabharlannClassification(
            corpus=corpus,
            rel_path=rel_str,
            tier="local_reference",
            private=True,
            allow_cloud_llm=False,
            allow_public_brief=True,
            target_quadrant="cianfhoghlaim",
        )

    if corpus == "zotero":
        return LeabharlannClassification(
            corpus=corpus,
            rel_path=rel_str,
            tier="local_reference",
            private=True,
            allow_cloud_llm=False,
            allow_public_brief=True,
            target_quadrant="cianfhoghlaim",
        )
    if corpus == "gaeilge":
        return LeabharlannClassification(
            corpus=corpus,
            rel_path=rel_str,
            tier="local_reference",
            private=True,
            allow_cloud_llm=False,
            allow_public_brief=True,
            target_quadrant="sruth/ciancheiltis",
        )
    if corpus == "mata":
        return LeabharlannClassification(
            corpus=corpus,
            rel_path=rel_str,
            tier="local_reference",
            private=True,
            allow_cloud_llm=False,
            allow_public_brief=True,
            target_quadrant="cianfhoghlaim",
        )
    if corpus == "ollscoil_na_gaillimhe":
        return LeabharlannClassification(
            corpus=corpus,
            rel_path=rel_str,
            tier="local_reference",
            private=True,
            allow_cloud_llm=False,
            allow_public_brief=True,
            target_quadrant="cianfhoghlaim",
        )
    return LeabharlannClassification(
        corpus=corpus,
        rel_path=rel_str,
        tier="local_reference",
        private=True,
        allow_cloud_llm=False,
        allow_public_brief=False,
        target_quadrant="cianfhoghlaim",
    )


__all__ = [
    "LeabharlannClassification",
    "VaultTier",
    "assert_outside_leabharlann",
    "classify_leabharlann_path",
    "resolve_leabharlann_root",
]
