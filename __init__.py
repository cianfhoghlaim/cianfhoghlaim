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
* ``baml_src/``           — BAML 0.226.3 extraction contracts and 3-tier
  Gemini -> Vertex -> Unsloth Gemma 4 client routing (``baml_client/``,
  ``baml_client_ts/``).
* ``cocoindex_flows/``    — CocoIndex 1.3 vector/graph apps using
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
  active BAML, Dagster, Hatch, Ruff/Mypy, and CocoIndex passes.
"""

__path__ = __import__("pkgutil").extend_path(__path__, __name__)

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
)
__status__ = "active (4-pillar monorepo; sruth/* bounded; _dormant_international quarantined)"
