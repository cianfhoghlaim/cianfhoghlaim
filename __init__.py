"""Cianfhoghlaim — Dec 2026 flattened polyglot monorepo root package.

The repository root IS the canonical ``cianfhoghlaim`` Python package (paired with
the 6 shared ``uv`` workspace packages under ``packages/*`` and strictly isolated
domain verticals under ``sruth/*``).

Canonical Layout
----------------

* ``packages/``           — Shared ``cianfhoghlaim.*`` Python workspace packages
  (``model-registry``, ``dlt-common``, ``agui-bridge``, ``observability``,
  ``theming``, ``fleet``).
* ``meaisinfhoghlaim/``   — Transferable ``LazyPDFFactory`` (``DocumentSource``),
  24-model VLM/OCR registry (``MODEL_REGISTRY``), 4-path OCR ensemble, alignment,
  and Unsloth training.
* ``dlt_sources/``        — ``dlt`` 1.33+ cache-first ingestion sources and
  DuckLake/MotherDuck/filesystem destinations.
* ``schemas_src/``        — Pydantic v2 (`StructuredModel` / `StructuredEnum`) and
  `@structured_extractor` contracts with 3-tier Gemini -> Vertex -> Unsloth
  Gemma 4 / HF Transformers client routing (``cianfhoghlaim.structured_output``).
* ``cocoindex_flows/``    — CocoIndex 1.4 vector/graph apps using
  ``google/embeddinggemma-2`` (768-d Matryoshka, ``bfloat16``) with ``BAAI/bge-m3``
  Celtic fallback.
* ``orchestration/``      — Dagster ``dg`` 1.13+ definitions (``dg.toml``),
  YAML Components, 5-stage ``defs/`` pipeline, and sensors.
* ``agents/``             — Google ADK 2.16+, Agno 3.3+, Antigravity SDK &
  Paseo client (``agents/antigravity_sdk/``), and runtime APIs.
* ``notebooks/``          — Dual-mode reactive Marimo 0.26+ notebooks and
  ``00_control_panel.py``.
* ``motherduck/``         — MotherDuck analytical SQL Dives and scheduled Flights.
* ``observability/``      — Langfuse v4, Logfire, MLflow 3, and structured logging.
* ``web/``                — Unified TanStack Start 1.0 app
  (``web/apps/cianfhoghlaim-nua/``), Hono + oRPC gateway, and ``web/packages/*``.
* ``bonneagar/``          — Two-host GitOps IaC, 108+ ``GOLD_STANDARD`` Docker
  Compose stacks, Komodo v2 Ed25519 PKI, Pangolin EE, and Infisical + Locket.
* ``sruth/``              — Bounded verticals (``cianchosaint``, ``ciandlithe``,
  ``ciancheiltis``, ``tuatha``, ``gemini_hackathon``); zero cross-``sruth`` imports.
* ``_dormant_international/`` — Quarantined non-British-Isles trees excluded from
  active structured-schema, Dagster, Hatch, Ruff/Mypy, and CocoIndex passes.
"""

__path__ = __import__("pkgutil").extend_path(__path__, __name__)


def _install_cocoindex_flows_alias() -> None:
    """Make ``cianfhoghlaim.cocoindex_flows[.x]`` the SAME module objects as
    ``cocoindex_flows[.x]``.

    The repo root is both the ``cianfhoghlaim`` package and a ``sys.path``
    entry, so without this alias a flow imported both ways is executed twice.
    Since CocoIndex 1.2 a second ``coco.ContextKey("cianfhoghlaim_lance_db")``
    raises ``AlreadyDeclaredError`` -- so the double load broke every flow
    imported via the prefixed path (docs, tests, notebooks).
    """
    import importlib
    import importlib.abc
    import importlib.util
    import sys

    prefix = f"{__name__}.cocoindex_flows"

    class _FlowsAlias(importlib.abc.MetaPathFinder, importlib.abc.Loader):
        def find_spec(self, fullname, path=None, target=None):
            if fullname == prefix or fullname.startswith(prefix + "."):
                return importlib.util.spec_from_loader(fullname, self)
            return None

        def create_module(self, spec):
            return importlib.import_module(spec.name.removeprefix(f"{__name__}."))

        def exec_module(self, module):
            return None  # already executed under its top-level name

    if not any(type(f).__name__ == "_FlowsAlias" for f in sys.meta_path):
        sys.meta_path.insert(0, _FlowsAlias())


_install_cocoindex_flows_alias()
del _install_cocoindex_flows_alias

__version__ = "0.4.0"
__plan__ = "dec-2026-4-pillar-monorepo (epics 01-10)"
__openspec_change__ = "epic-01-antigravity-gemini-gemma4-substrate"
__active_nations__ = ("ie", "en", "ni", "wls", "sct", "im", "je", "gg")
__active_languages__ = ("english", "gaeilge", "gaidhlig", "cymraeg", "gaelg", "kernewek", "brezhoneg", "ulster_scots")
__active_surfaces__ = (
    "education_biep_v3",
    "sruth/cianchosaint",
    "sruth/ciandlithe",
    "sruth/ciancheiltis",
    "sruth/tuatha",
    "sruth/gemini_hackathon",
)
__packages__ = (
    "cianfhoghlaim-model-registry",
    "cianfhoghlaim-dlt-common",
    "cianfhoghlaim-agui-bridge",
    "cianfhoghlaim-observability",
    "cianfhoghlaim-theming",
    "cianfhoghlaim-fleet",
    "cianfhoghlaim-codeolas",
)
__status__ = "active (4-pillar monorepo; sruth/* bounded; _dormant_international quarantined)"
