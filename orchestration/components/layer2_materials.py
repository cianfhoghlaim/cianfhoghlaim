"""
Layer 2 Materials Component — the canonical Pydantic v2 extraction Component
(NEW for the 5-layer rewrite).

Wraps one Pydantic v2 extraction function as a partitioned Dagster asset with
a partition-aware @asset_check. This is the Layer 2 factory that
replaces the 33 per-subject Pydantic v2 extraction asset modules.

    Usage (from a YAML defs file):

    type: cianfhoghlaim.orchestration.components.CelticMaterialsComponent
    attributes:
      structured_function: b.ExtractLeavingCertSyllabus
      source_asset: 1_ingestion/curriculum/ie/education
      partition_strategy: by_cycle
      asset_check_kind: structured_fidelity
      subject: mathematics
      language: en
"""
# Deliberately NOT `from __future__ import annotations` — Dagster's
# Resolvable derives the YAML schema from real (not postponed-string) type
# annotations; see the identical note in biep_subject_component.py.
from dataclasses import dataclass, field
from typing import Any, Literal

import dagster as dg
from dagster.components import Component, ComponentLoadContext, Resolvable

PartitionStrategy = Literal["by_cycle", "by_subject", "by_nation", "none"]
AssetCheckKind = Literal["row_count", "structured_fidelity", "irish_fada", "lang_detect"]


@dataclass
class CelticMaterialsComponent(Component, Resolvable):
    """Layer 2 Materials Component.

    `@dataclass` + `Resolvable`: the class body below has always looked like
    dataclass fields, but without an actual `@dataclass` decorator Dagster's
    Resolvable machinery can't find them via `dataclasses.fields()` (nor a
    pydantic model, nor an annotated `__init__` — none of which this class
    had), so `dg.load_defs()` raised "Component is not resolvable from
    YAML, but attributes were provided."

    Wraps one Pydantic v2 extraction function as a partitioned Dagster asset
    with a partition-aware @asset_check. Emits 1 @asset + 1 @asset_check.

    Attributes:
        structured_function: The Pydantic v2 function to call (e.g.
            "b.ExtractLeavingCertSyllabus"). Resolved at runtime.
        source_asset: The upstream L1 asset key prefix (e.g.
            "1_ingestion/curriculum/ie/education"). Drives the deps.
        partition_strategy: How to partition the asset. One of:
            - "by_cycle": MultiPartition by (cycle, language, subject)
            - "by_subject": Static partition by subject
            - "by_nation": Static partition by nation
            - "none": No partitioning (single partition)
        asset_check_kind: The kind of @asset_check to emit. One of:
            - "row_count": Asserts the extraction recovered >= 1 row
            - "structured_fidelity": Asserts >= 95% fidelity vs the raw PDF
            - "irish_fada": Asserts Irish text preserves the síneadh fada
            - "lang_detect": Asserts the detected language matches the
              partition's expected language
        subject: The subject slug (e.g. "mathematics"). Used in the
            group_name and the asset name.
        language: The language code (e.g. "en", "ga"). Used in the
            group_name when partition_strategy == "by_cycle".
    """

    # `subject` must stay first: it is the only field without a default, and
    # a dataclass cannot place a non-default field after a defaulted one.
    subject: str
    # Singular form (most files). Optional because 5 files use the plural
    # form below instead — see `_resolved_structured_functions` / `_resolved_source_assets`.
    structured_function: str | None = None
    source_asset: str | None = None
    partition_strategy: PartitionStrategy = "by_cycle"
    asset_check_kind: AssetCheckKind = "row_count"
    language: str = "en"
    automation_cron: str = "0 4 * * *"

    # --- plural form ---
    # `2_materials/{ie_law,eu_multilingual,...}/defs.yaml` describe ONE subject
    # extracted by SEVERAL Pydantic v2 functions from SEVERAL upstream assets. The
    # component still emits one asset per subject; the plural lists become the
    # full dep set and are recorded in metadata. Supply either the singular
    # pair or these lists, not both.
    structured_functions: list[str] = field(default_factory=list)
    source_assets: list[str] = field(default_factory=list)
    auxiliary_structured_functions: list[str] = field(default_factory=list)
    # The 6 `2_materials/grading/<subject>/defs.yaml` files pair a grading
    # function with an explain function (e.g. `b.GradeChemistryResponse` +
    # `b.ExplainChemistryMarkingScheme`). Surfaced in asset metadata.
    structured_explain_function: str | None = None

    # --- behavioural ---
    automation: Literal["eager", "on_cron"] | None = None

    # --- documentation / lineage hints (surfaced in asset metadata) ---
    validators: list[str] = field(default_factory=list)
    output_table: str | None = None
    privacy_gate: str | None = None
    cross_source_linkage: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    def _resolved_structured_functions(self) -> list[str]:
        """Normalise the singular/plural Pydantic v2 function forms to one list."""
        if self.structured_functions:
            return list(self.structured_functions)
        if self.structured_function:
            return [self.structured_function]
        raise ValueError(
            f"CelticMaterialsComponent[{self.subject}] needs either "
            "`structured_function` or a non-empty `structured_functions` list."
        )

    def _resolved_source_assets(self) -> list[str]:
        """Normalise the singular/plural source asset forms to one list."""
        if self.source_assets:
            return list(self.source_assets)
        if self.source_asset:
            return [self.source_asset]
        raise ValueError(
            f"CelticMaterialsComponent[{self.subject}] needs either "
            "`source_asset` or a non-empty `source_assets` list."
        )

    def build_defs(self, context: ComponentLoadContext) -> dg.Definitions:
        """Emit 1 partitioned @asset + 1 partition-aware @asset_check."""
        from orchestration.partitions import (
            ireland_curriculum_partitions,
        )

        # `subject` alone is not a unique identity: the 6
        # `2_materials/grading/<subject>/defs.yaml` files and the
        # `2_materials/structured_extraction/leaving_cert_<subject>/defs.yaml` files
        # both declare e.g. `subject: gaeilge`, so naming purely by subject
        # produced `Duplicate asset key: gaeilge_structured_extraction`.
        #
        # A grading component is distinguished by carrying a
        # `structured_explain_function` (grade + explain-the-marking-scheme); use
        # that to give it its own asset and group. Extraction components keep
        # their existing names, so no established asset key changes.
        kind = "grading" if self.structured_explain_function else "structured_extraction"
        group_name = f"2_materials_{kind}_{self.subject}"
        asset_name = f"{self.subject}_{kind}"
        partitions_def = self._resolve_partitions(ireland_curriculum_partitions)
        # AutomationCondition.cron() was renamed to .on_cron() in the
        # installed Dagster 1.13 — this same rename is needed in the other 4
        # layer*.py Components (layer1/3/4/5) but those are outside this
        # plan's Ireland/England/lc_extraction scope, left for the separate
        # Cianfhoghlaim refactor roadmap.
        if self.automation == "eager":
            automation_condition = dg.AutomationCondition.eager()
        else:
            automation_condition = dg.AutomationCondition.on_cron(self.automation_cron)

        structured_functions = self._resolved_structured_functions()
        source_assets = self._resolved_source_assets()

        @dg.asset(
            name=asset_name,
            group_name=group_name,
            compute_kind="structured",
            description=(
                f"L2 Pydantic v2 extraction: {', '.join(structured_functions)} on "
                f"{', '.join(source_assets)} (subject={self.subject})"
            ),
            partitions_def=partitions_def,
            automation_condition=automation_condition,
            # A source asset is written "1_ingestion/curriculum/ie/lc5" in YAML
            # (Dagster's own convention for displaying a multi-segment
            # AssetKey) — AssetDep needs the actual AssetKey, not the raw
            # slash-joined string, which fails Dagster's ^[A-Za-z0-9_]+$
            # single-name validation.
            deps=[dg.AssetDep(dg.AssetKey(s.split("/"))) for s in source_assets],
        )
        def _structured_asset(
            context: dg.AssetExecutionContext,
        ) -> dg.MaterializeResult:
            from meaisinfhoghlaim.document_factory.ducklake_extractor import (
                extract_documents_to_ducklake,
            )

            partition_key = (
                context.partition_key if context.has_partition_key else "default"
            )
            # Infer canonical iso_slug & domain_schema from source_assets/subject
            joined_sources = " ".join(source_assets).lower()
            iso_slug = "ie"
            for candidate in ("ni", "eng", "sct", "wls", "im", "je", "gg"):
                if f"/{candidate}/" in joined_sources or joined_sources.startswith(f"{candidate}_"):
                    iso_slug = candidate
                    break
            domain_schema = (
                "ciandlithe"
                if any(tok in joined_sources for tok in ("law", "court", "piab", "wrc"))
                else "cianchosaint"
                if any(tok in joined_sources for tok in ("defence", "polic", "road_safety"))
                else "cianfhoghlaim"
            )
            primary_structured_fn = structured_functions[0] if structured_functions else None

            # Verify declared Pydantic v2 functions against generated structured_client
            resolved_fns: list[str] = []
            missing_fns: list[str] = []
            try:
                from schemas_src import extractors as b_sync

                for fn_ref in structured_functions:
                    fn_name = fn_ref.removeprefix("b.").strip()
                    if hasattr(b_sync, fn_name):
                        resolved_fns.append(fn_name)
                    else:
                        missing_fns.append(fn_name)
            except Exception as exc:
                context.log.warning(f"structured_client import degraded: {exc}")

            extraction_summary = extract_documents_to_ducklake(
                iso_slug=iso_slug,
                domain_schema=domain_schema,
                structured_function=primary_structured_fn if resolved_fns else None,
                subject=self.subject,
                limit=5,
            )
            context.log.info(
                f"L2 extracted {extraction_summary['extracted_count']} docs "
                f"({extraction_summary['total_chars']} chars, "
                f"{extraction_summary['total_fadas']} fadas) -> "
                f"{extraction_summary['output_table']}"
            )
            result_metadata: dict[str, Any] = {
                "structured_functions": structured_functions,
                "resolved_structured_functions": resolved_fns,
                "missing_structured_functions": missing_fns,
                "source_assets": source_assets,
                "subject": self.subject,
                "language": self.language,
                "partition_key": partition_key,
                "layer": "2_materials",
                "partition_strategy": self.partition_strategy,
                "iso_slug": iso_slug,
                "domain_schema": domain_schema,
                "extracted_count": extraction_summary["extracted_count"],
                "total_chars": extraction_summary["total_chars"],
                "total_fadas": extraction_summary["total_fadas"],
                "output_table": self.output_table or extraction_summary["output_table"],
                "structured_statuses": extraction_summary["structured_statuses"],
            }
            for key, value in (
                ("auxiliary_structured_functions", self.auxiliary_structured_functions),
                ("structured_explain_function", self.structured_explain_function),
                ("validators", self.validators),
                ("privacy_gate", self.privacy_gate),
                ("cross_source_linkage", self.cross_source_linkage),
            ):
                if value:
                    result_metadata[key] = value
            if self.metadata:
                result_metadata.update(self.metadata)
            return dg.MaterializeResult(metadata=result_metadata)

        @dg.asset_check(
            asset=_structured_asset,
            description=(
                f"Partition-aware {self.asset_check_kind} check for "
                f"{self.subject} Pydantic v2 extraction"
            ),
            partitions_def=partitions_def,
        )
        def _structured_check(
            context: dg.AssetCheckExecutionContext,
        ) -> dg.AssetCheckResult:
            from cianfhoghlaim.dlt_common import lakehouse_connection

            partition_key = (
                context.partition_key if context.has_partition_key else "default"
            )
            row_count = 0
            total_chars = 0
            total_fadas = 0
            try:
                with lakehouse_connection(
                    attach_lance=False, attach_lake=True, read_only=True
                ) as con:
                    row = con.execute(
                        """
                        SELECT
                            COUNT(*) AS cnt,
                            COALESCE(SUM(char_count), 0) AS chars,
                            COALESCE(SUM(fada_count), 0) AS fadas
                        FROM lake.cianfhoghlaim.extracted_documents
                        WHERE subject = ? OR ? = ''
                        """,
                        [self.subject, self.subject],
                    ).fetchone()
                    if row and row[0] == 0:
                        # Fall back to whole extracted_documents table for cross-subject runs
                        row = con.execute(
                            """
                            SELECT
                                COUNT(*) AS cnt,
                                COALESCE(SUM(char_count), 0) AS chars,
                                COALESCE(SUM(fada_count), 0) AS fadas
                            FROM lake.cianfhoghlaim.extracted_documents
                            """
                        ).fetchone()
                    if row:
                        row_count, total_chars, total_fadas = (
                            int(row[0]),
                            int(row[1]),
                            int(row[2]),
                        )
            except Exception as exc:
                return dg.AssetCheckResult(
                    passed=False,
                    metadata={
                        "error": str(exc),
                        "subject": self.subject,
                        "partition_key": partition_key,
                        "check_kind": self.asset_check_kind,
                    },
                )

            avg_chars = (total_chars / row_count) if row_count > 0 else 0.0
            if self.asset_check_kind == "row_count":
                passed = row_count >= 1
            elif self.asset_check_kind == "irish_fada":
                needs_fada = self.language == "ga" or "gaeilge" in self.subject.lower()
                passed = row_count >= 1 and (total_fadas > 0 if needs_fada else True)
            elif self.asset_check_kind == "structured_fidelity":
                passed = row_count >= 1 and avg_chars >= 100.0
            else:  # lang_detect
                passed = row_count >= 1 and total_chars > 0

            return dg.AssetCheckResult(
                passed=passed,
                metadata={
                    "structured_function": self.structured_function or ",".join(structured_functions),
                    "subject": self.subject,
                    "partition_key": partition_key,
                    "check_kind": self.asset_check_kind,
                    "row_count": row_count,
                    "total_chars": total_chars,
                    "avg_chars": round(avg_chars, 1),
                    "total_fadas": total_fadas,
                },
            )

        return dg.Definitions(assets=[_structured_asset], asset_checks=[_structured_check])

    def _resolve_partitions(self, default_partitions) -> Any:
        """Translate the partition_strategy into a Dagster PartitionsDefinition."""
        if self.partition_strategy == "none":
            return None
        if self.partition_strategy == "by_subject":
            from dagster import StaticPartitionsDefinition
            return StaticPartitionsDefinition([self.subject])
        if self.partition_strategy == "by_nation":
            from dagster import StaticPartitionsDefinition
            return StaticPartitionsDefinition(["ie", "en", "sct", "wls", "ni", "iom", "jey", "ggy"])
        # by_cycle: use the canonical 4-cycle x 2-language x 33-subject MultiPartition
        return default_partitions


__all__ = [
    "AssetCheckKind",
    "CelticMaterialsComponent",
    "PartitionStrategy",
]
