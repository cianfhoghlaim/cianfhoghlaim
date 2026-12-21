"""Cianfhoghlaim Dagster 1.13+ DltLoadCollectionComponent with `|arg` & module resolvers.

Extends `dagster_dlt.DltLoadCollectionComponent` so vertical pipeline `defs.yaml`
files can declare:
- `pipeline: module:callable|arg` (e.g. `build_dlt_pipeline|dlt_sources.foo`)
- `source: dlt_sources.foo` (module path, `@dlt.source` factory, or `DltSource`)
- `translation: module.callable` (Python callable path or template)
- OR shorthand `dlt_source_module: dlt_sources.foo` without repeating `loads:`.
"""
# Deliberately NOT `from __future__ import annotations`: Dagster's `Resolvable`
# derives Pydantic YAML schemas from live runtime type objects rather than
# postponed string annotations.

import hashlib
import importlib
import inspect
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from types import ModuleType
from typing import Annotated, Any

import dagster as dg
import dlt
import structlog
from dagster import (
    AssetExecutionContext,
    AssetSpec,
    BackfillPolicy,
    ComponentLoadContext,
    PartitionsDefinition,
    Resolvable,
    Resolver,
)
from dagster.components.resolved.context import ResolutionContext
from dagster.components.resolved.core_models import (
    DailyPartitionsDefinitionModel,
    HourlyPartitionsDefinitionModel,
    MultiRunBackfillPolicyModel,
    SingleRunBackfillPolicyModel,
    StaticPartitionsDefinitionModel,
    TimeWindowPartitionsDefinitionModel,
    WeeklyPartitionsDefinitionModel,
    resolve_backfill_policy,
    resolve_partitions_def,
)
from dagster_dlt import DltLoadCollectionComponent
from dagster_dlt.asset_decorator import dlt_assets
from dagster_dlt.components.dlt_load_collection.component import DltComponentTranslator
from dagster_dlt.translator import DltResourceTranslatorData
from dlt import Pipeline
from dlt.extract.resource import DltResource
from dlt.extract.source import DltSource

from orchestration.pipelines._shared.dagster_dlt_integration import (
    build_dlt_pipeline,
    kcg_default_translation,
)

logger = structlog.get_logger(__name__)


def _sanitize_identifier(raw: str, max_len: int = 56) -> str:
    cleaned = re.sub(r"[^a-z0-9_]+", "_", raw.lower()).strip("_")
    if not cleaned:
        return "dlt_load"
    if cleaned[0].isdigit():
        cleaned = f"p_{cleaned}"
    if len(cleaned) > max_len:
        digest = hashlib.md5(cleaned.encode("utf-8")).hexdigest()[:8]
        cleaned = f"{cleaned[: max_len - 9].rstrip('_')}_{digest}"
    return cleaned


def _split_target_and_args(spec: str) -> tuple[str, list[str]]:
    parts = spec.split("|")
    return parts[0].strip(), [p.strip() for p in parts[1:] if p.strip()]


def _import_symbol_or_module(
    resolution_context: ResolutionContext | None,
    target_spec: str,
    *,
    prefer_module: bool = False,
) -> Any:
    if target_spec.startswith(".") and resolution_context is not None:
        ctx = ComponentLoadContext.from_resolution_context(resolution_context)
        target_spec = f"{ctx.defs_relative_module_name(ctx.path)}{target_spec}"

    if ":" in target_spec:
        mod_name, attr_name = target_spec.split(":", 1)
        mod = importlib.import_module(mod_name)
        return getattr(mod, attr_name)

    if prefer_module:
        try:
            return importlib.import_module(target_spec)
        except ModuleNotFoundError as exc:
            # Only fall through to attribute lookup if the parent module exists.
            if "." not in target_spec or exc.name != target_spec:
                raise

    if "." in target_spec:
        mod_name, attr_name = target_spec.rsplit(".", 1)
        try:
            mod = importlib.import_module(mod_name)
            if hasattr(mod, attr_name):
                return getattr(mod, attr_name)
        except ModuleNotFoundError:
            pass

    return importlib.import_module(target_spec)


def _make_placeholder_source(module_path: str, reason: str | None = None) -> DltSource:
    logger.warning(
        "dlt_load_collection_placeholder_source",
        module_path=module_path,
        reason=reason or "unresolved_dlt_source",
    )
    cleaned = module_path
    for prefix in ("dlt_sources.", "cianfhoghlaim.dlt_sources."):
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix):]
            break
    slug = _sanitize_identifier(cleaned)
    leaf = _sanitize_identifier(cleaned.rsplit(".", 1)[-1])

    @dlt.resource(name=leaf)
    def _placeholder_resource():
        if False:
            yield {}

    _placeholder_resource._factory_module = module_path  # type: ignore[attr-defined]

    @dlt.source(name=slug)
    def _placeholder_source():
        return (_placeholder_resource,)

    return _placeholder_source()


def _can_call_without_args(fn: Callable[..., Any]) -> bool:
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return True
    for param in sig.parameters.values():
        if (
            param.kind
            in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
                inspect.Parameter.KEYWORD_ONLY,
            )
            and param.default is inspect.Parameter.empty
        ):
            return False
    return True


def _stamp_source_module(src: DltSource, module_path: str) -> DltSource:
    clean_mod = module_path.split(":", 1)[0]
    try:
        for res in src.resources.values():
            if not getattr(res, "_factory_module", None):
                res._factory_module = clean_mod  # type: ignore[attr-defined]
    except Exception:
        pass
    return src


def _coerce_to_dlt_source(
    obj: Any,
    spec_path: str,
    call_args: list[str] | None = None,
) -> DltSource:
    args = call_args or []
    if isinstance(obj, DltSource):
        return _stamp_source_module(obj, spec_path)

    if isinstance(obj, DltResource):
        slug = _sanitize_identifier(spec_path.rsplit(".", 1)[-1])
        obj._factory_module = spec_path  # type: ignore[attr-defined]

        @dlt.source(name=slug)
        def _wrapped_res_source():
            return (obj,)

        return _stamp_source_module(_wrapped_res_source(), spec_path)

    if isinstance(obj, ModuleType):
        mod_name = getattr(obj, "__name__", spec_path)
        # 1. Existing DltSource attribute
        for name, val in vars(obj).items():
            if not name.startswith("_") and isinstance(val, DltSource):
                return _stamp_source_module(val, mod_name)

        # 2. @dlt.source factory callables in this module
        candidates: list[Callable[..., Any]] = []
        for name, val in vars(obj).items():
            if name.startswith("_") or isinstance(val, type) or not callable(val):
                continue
            val_type = type(val).__name__
            if (
                val_type == "SourceFactory"
                or hasattr(val, "_factory")
                or name.endswith("_source")
                or name == "source"
            ):
                candidates.append(val)

        for fn in candidates:
            if not args and not _can_call_without_args(fn):
                continue
            try:
                built = fn(*args)
                # Some factories return an inner @dlt.source callable
                if (
                    callable(built)
                    and not isinstance(built, (DltSource, DltResource))
                    and _can_call_without_args(built)
                ):
                    built = built()
                if isinstance(built, DltSource):
                    return _stamp_source_module(built, mod_name)
                if isinstance(built, DltResource):
                    return _coerce_to_dlt_source(built, mod_name)
            except Exception:
                continue

        # 3. Module-level DltResource objects
        resources = [
            val
            for name, val in vars(obj).items()
            if not name.startswith("_") and isinstance(val, DltResource)
        ]
        if resources:
            for r in resources:
                r._factory_module = mod_name  # type: ignore[attr-defined]
            slug = _sanitize_identifier(mod_name.replace("dlt_sources.", ""))

            @dlt.source(name=slug)
            def _mod_resources_source():
                return tuple(resources)

            return _stamp_source_module(_mod_resources_source(), mod_name)

        return _make_placeholder_source(mod_name, reason="no_callable_dlt_source_in_module")

    if callable(obj):
        try:
            call_variants: list[tuple[Any, ...]] = [tuple(args)]
            if args:
                try:
                    first_param = next(iter(inspect.signature(obj).parameters.values()), None)
                    ann = str(first_param.annotation) if first_param is not None else ""
                    if "list" in ann.lower() or "sequence" in ann.lower():
                        call_variants.insert(0, (list(args),))
                except (TypeError, ValueError):
                    pass
            for variant in call_variants:
                try:
                    built = obj(*variant)
                    if (
                        callable(built)
                        and not isinstance(built, (DltSource, DltResource))
                        and _can_call_without_args(built)
                    ):
                        built = built()
                    if isinstance(built, (DltSource, DltResource)):
                        return _coerce_to_dlt_source(built, spec_path)
                except Exception:
                    continue
        except Exception:
            pass

    return _make_placeholder_source(spec_path, reason="callable_failed_to_produce_dlt_source")


def _resolve_dlt_pipeline(resolution_context: ResolutionContext, spec: str) -> Pipeline:
    target_spec, args = _split_target_and_args(spec)
    obj = _import_symbol_or_module(resolution_context, target_spec, prefer_module=False)
    if isinstance(obj, Pipeline):
        return obj
    if callable(obj):
        result = obj(*args)
        if isinstance(result, Pipeline):
            return result
    return build_dlt_pipeline(args[0] if args else target_spec)


def _resolve_dlt_source(resolution_context: ResolutionContext, spec: str) -> DltSource:
    target_spec, args = _split_target_and_args(spec)
    try:
        obj = _import_symbol_or_module(
            resolution_context,
            target_spec,
            prefer_module=(":" not in target_spec),
        )
    except Exception as exc:
        return _make_placeholder_source(target_spec, reason=f"{type(exc).__name__}: {exc}")
    return _coerce_to_dlt_source(obj, target_spec, args)


def _resolve_translation_fn(
    resolution_context: ResolutionContext,
    val: Any,
) -> Callable[[AssetSpec, DltResourceTranslatorData], AssetSpec] | None:
    if val is None:
        return kcg_default_translation
    if callable(val):
        return val
    if isinstance(val, str) and "{" not in val and ("." in val or ":" in val):
        try:
            fn = _import_symbol_or_module(resolution_context, val, prefer_module=False)
            if callable(fn):
                return fn
        except Exception:
            pass
    return kcg_default_translation


@dataclass
class CelticDltLoadSpecModel(Resolvable):
    """Dlt load spec supporting `module:callable|arg`, module-level sources, and Python translator callables."""

    pipeline: Annotated[
        Pipeline,
        Resolver(_resolve_dlt_pipeline, model_field_type=str),
    ]
    source: Annotated[
        DltSource,
        Resolver(_resolve_dlt_source, model_field_type=str),
    ]
    translation: Annotated[
        Callable[[AssetSpec, DltResourceTranslatorData], AssetSpec] | None,
        Resolver(_resolve_translation_fn, model_field_type=str | dict[str, Any] | None),
    ] = None
    partitions_def: Annotated[
        PartitionsDefinition | None,
        Resolver(
            resolve_partitions_def,
            model_field_type=HourlyPartitionsDefinitionModel
            | DailyPartitionsDefinitionModel
            | WeeklyPartitionsDefinitionModel
            | TimeWindowPartitionsDefinitionModel
            | StaticPartitionsDefinitionModel,
        ),
    ] = None
    backfill_policy: Annotated[
        BackfillPolicy | None,
        Resolver(
            resolve_backfill_policy,
            model_field_type=SingleRunBackfillPolicyModel | MultiRunBackfillPolicyModel,
        ),
    ] = None


@dataclass
class CelticDltLoadCollectionComponent(DltLoadCollectionComponent, Resolvable):
    """Cianfhoghlaim vertical-pipeline DLT load component (Dagster 1.13+)."""

    loads: Sequence[CelticDltLoadSpecModel] = field(default_factory=tuple)  # type: ignore[assignment]
    dlt_source_module: str | None = None

    def _effective_loads(self) -> Sequence[CelticDltLoadSpecModel]:
        if self.loads:
            return self.loads
        if self.dlt_source_module:
            try:
                mod = importlib.import_module(self.dlt_source_module)
                src = _coerce_to_dlt_source(mod, self.dlt_source_module)
            except Exception as exc:
                src = _make_placeholder_source(
                    self.dlt_source_module,
                    reason=f"{type(exc).__name__}: {exc}",
                )
            return (
                CelticDltLoadSpecModel(
                    pipeline=build_dlt_pipeline(self.dlt_source_module),
                    source=src,
                    translation=kcg_default_translation,
                ),
            )
        return ()

    def build_defs(self, context: ComponentLoadContext) -> dg.Definitions:
        output = []
        rel_slug = _sanitize_identifier(str(context.path.name))
        for idx, load in enumerate(self._effective_loads()):
            translator = DltComponentTranslator(self, load)  # type: ignore[arg-type]
            op_name = _sanitize_identifier(
                f"dlt_assets_{load.pipeline.dataset_name}_{load.source.name}_{rel_slug}_{idx}"
            )

            @dlt_assets(
                dlt_source=load.source,
                dlt_pipeline=load.pipeline,
                name=op_name,
                dagster_dlt_translator=translator,
                partitions_def=load.partitions_def,
                backfill_policy=load.backfill_policy,
            )
            def dlt_assets_def(context: AssetExecutionContext):
                yield from self.execute(context, self.dlt_pipeline_resource)

            output.append(dlt_assets_def)

        return dg.Definitions(assets=output)


__all__ = [
    "CelticDltLoadCollectionComponent",
    "CelticDltLoadSpecModel",
]
