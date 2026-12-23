"""
CocoIndex v1 Conformance App - static AST linter for R1-R4 conformance across
active v1 CocoIndex Apps under `cocoindex_flows/`.

Rules enforced:
- **R1** — imports shared lifespan/context keys from `_shared._lifespan`
- **R2** — no new `coco.ContextKey[...]` declarations outside `_lifespan.py`
  without a sibling `# R2-exempt: <reason>` comment
- **R3** — declares a module-level CocoIndex v1 App (`app = coco.App(...)`,
  `*_app = coco.App(...)`, PascalCase `... = coco.App(...)`, module-level
  `_make_app()` factory returning `coco.App(...)`, or `@coco.AppConfig(...)`)
- **R4** — declares at least one `@coco.fn` / `@coco.fn(...)` processor
"""
from __future__ import annotations

import ast
import asyncio
import datetime
import pathlib
import textwrap
from dataclasses import dataclass, field
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]

    COCOINDEX_AVAILABLE = True
except ImportError:  # pragma: no cover
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    COCOINDEX_AVAILABLE = False

from .._shared._lifespan import (  # noqa: E402
    LANCE_DB,
    shared_lifespan,  # noqa: F401
)

# ============================================================================
# Data model
# ============================================================================


@dataclass
class ConformanceReport:
    """Per-App conformance result."""

    app_name: str
    r1_pass: bool
    r2_pass: bool
    r3_pass: bool
    r4_pass: bool
    violations: list[str] = field(default_factory=list)
    file_path: str = ""
    checked_at: datetime.datetime = field(
        default_factory=lambda: datetime.datetime.now(datetime.UTC)
    )

    @property
    def all_pass(self) -> bool:
        return self.r1_pass and self.r2_pass and self.r3_pass and self.r4_pass

    @property
    def all_passed(self) -> bool:
        return self.all_pass

    def to_dict(self) -> dict[str, Any]:
        return {
            "app_name": self.app_name,
            "file_path": self.file_path,
            "r1_pass": self.r1_pass,
            "r2_pass": self.r2_pass,
            "r3_pass": self.r3_pass,
            "r4_pass": self.r4_pass,
            "all_pass": self.all_pass,
            "violations": self.violations,
            "checked_at": self.checked_at.isoformat(),
        }


class ConformanceSummary(list[ConformanceReport]):
    """List-compatible aggregate conformance report supporting `.summary()` and `.all_passed`."""

    @property
    def reports(self) -> list[ConformanceReport]:
        return list(self)

    @property
    def total_apps(self) -> int:
        return len(self)

    @property
    def passing_apps(self) -> int:
        return sum(1 for r in self if r.all_pass)

    @property
    def failing_apps(self) -> int:
        return self.total_apps - self.passing_apps

    @property
    def all_passed(self) -> bool:
        return self.total_apps > 0 and self.failing_apps == 0

    @property
    def all_pass(self) -> bool:
        return self.all_passed

    def __getitem__(self, key: Any) -> Any:  # type: ignore[override]
        if isinstance(key, str):
            data = self.to_dict()
            aliases = {
                "passed": data["passing_apps"],
                "failed": data["failing_apps"],
                "total": data["total_apps"],
            }
            if key in aliases:
                return aliases[key]
            if key in data:
                return data[key]
            raise KeyError(key)
        return super().__getitem__(key)

    def to_dict(self) -> dict[str, Any]:
        return conformance_summary(list(self))

    def summary(self) -> str:
        data = self.to_dict()
        lines = [
            "CocoIndex v1 Conformance Report",
            "===============================",
            f"Total Apps:   {data['total_apps']}",
            f"Passing:      {data['passing_apps']}",
            f"Failing:      {data['failing_apps']}",
            (
                f"Failures by rule: R1={data['by_rule']['r1']}, "
                f"R2={data['by_rule']['r2']}, R3={data['by_rule']['r3']}, "
                f"R4={data['by_rule']['r4']}"
            ),
            "",
            "Per-App results:",
        ]
        for r in self:
            status = "PASS" if r.all_pass else "FAIL"
            lines.append(f"  [{status}] {r.app_name}")
            for v in r.violations:
                lines.append(f"          - {v}")
        return "\n".join(lines)


# ============================================================================
# Conformance rules (static AST linter)
# ============================================================================

R1_EXEMPT_APPS: set[str] = set()

NON_APP_FILES: set[str] = {
    "__init__.py",
    "_lifespan.py",
    "cocoindex_v1_conformance.py",
}


def _parse_python(path: pathlib.Path) -> ast.Module | None:
    try:
        return ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError as e:  # pragma: no cover
        logger.warning("syntax_error_skipping", path=str(path), error=str(e))
        return None


def _is_coco_app_call(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "App"
    )


def _functions_returning_coco_app(tree: ast.Module) -> set[str]:
    fn_names: set[str] = set()
    for node in _iter_module_scope_stmts(tree.body):
        if isinstance(node, ast.FunctionDef):
            for sub in ast.walk(node):
                if isinstance(sub, ast.Return) and sub.value is not None and _is_coco_app_call(sub.value):
                    fn_names.add(node.name)
                    break
    return fn_names


def _iter_module_scope_stmts(stmts: list[ast.stmt]) -> list[ast.stmt]:
    out: list[ast.stmt] = []
    for stmt in stmts:
        out.append(stmt)
        if isinstance(stmt, (ast.If, ast.Try)):
            out.extend(_iter_module_scope_stmts(stmt.body))
            if hasattr(stmt, "orelse"):
                out.extend(_iter_module_scope_stmts(stmt.orelse))
            if isinstance(stmt, ast.Try):
                for handler in stmt.handlers:
                    out.extend(_iter_module_scope_stmts(handler.body))
                out.extend(_iter_module_scope_stmts(stmt.finalbody))
    return out


def _is_valid_app_var_name(name: str) -> bool:
    if name.startswith("_"):
        return False
    return (
        name == "app"
        or name.endswith("_app")
        or name.endswith("_embedding")
        or (name[0].isupper() and any(ch.islower() for ch in name))
    )


def _has_v1_app_declaration(tree: ast.Module) -> bool:
    ok, _ = _check_r3(tree, "")
    return ok


def _check_r1(tree: ast.Module, source: str) -> tuple[bool, str]:
    """R1 — imports shared lifespan / context keys from `_shared._lifespan` (or `_shared`)."""
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ImportFrom)
            and node.module
            and (
                node.module.endswith("_shared._lifespan")
                or node.module.endswith("_shared")
                or node.module in ("_lifespan", "_shared")
            )
        ):
            imported = {alias.name for alias in node.names}
            if imported & {
                "shared_lifespan",
                "shared_lifespan_ctx",
                "register_lifespan_provider",
                "lifespan",
                "LANCE_DB",
                "EMBEDDER",
                "COCOINDEX_AVAILABLE",
            }:
                return True, ""
    if "_shared._lifespan" in source:
        return True, ""
    return False, "R1 FAIL — no import from `_shared._lifespan`"


def _check_r2(tree: ast.Module, source: str) -> tuple[bool, str]:
    """R2 — no new ContextKeys without `# R2-exempt: <reason>` comment."""
    violations: list[str] = []
    lines = source.splitlines()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id.isupper()
        ):
            val = node.value
            is_ck = False
            if isinstance(val, ast.Call):
                func = val.func
                if (isinstance(func, ast.Attribute) and func.attr == "ContextKey") or (
                    isinstance(func, ast.Subscript)
                    and isinstance(func.value, ast.Attribute)
                    and func.value.attr == "ContextKey"
                ):
                    is_ck = True
            if is_ck:
                line = node.lineno - 1
                comment_lines: list[str] = []
                idx = line - 1
                while idx >= 0 and lines[idx].strip().startswith("#"):
                    comment_lines.append(lines[idx])
                    idx -= 1
                if "# R2-exempt:" in "\n".join(comment_lines):
                    continue
                violations.append(
                    f"R2 FAIL — ContextKey `{node.targets[0].id}` "
                    f"on line {node.lineno} lacks `# R2-exempt:` comment"
                )
    if violations:
        return False, "; ".join(violations)
    return True, ""


APPROVED_APP_BUILDER_CALLS: set[str] = {
    "build_bi_education_app",
    "build_cohort_education_app",
    "build_corpus_app",
    "build_ie_law_app",
    "build_jurisdiction_education_app",
    "build_vernacular_app",
}


def _is_approved_factory_call(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    fname = func.attr if isinstance(func, ast.Attribute) else (func.id if isinstance(func, ast.Name) else "")
    return fname in APPROVED_APP_BUILDER_CALLS


def _module_calls_approved_factory(tree: ast.Module) -> bool:
    return any(_is_approved_factory_call(n) for n in ast.walk(tree))


def _check_r3(tree: ast.Module, source: str) -> tuple[bool, str]:
    """R3 — module-level `app` / `*_app` / PascalCase `coco.App(...)` or approved App factory declaration."""
    app_factories = _functions_returning_coco_app(tree) | APPROVED_APP_BUILDER_CALLS
    uses_factory_loop = _module_calls_approved_factory(tree)
    for node in _iter_module_scope_stmts(tree.body):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                target_names: list[str] = []
                if isinstance(target, ast.Name):
                    target_names.append(target.id)
                elif isinstance(target, ast.Tuple):
                    target_names.extend(
                        elt.id for elt in target.elts if isinstance(elt, ast.Name)
                    )
                for tname in target_names:
                    if not _is_valid_app_var_name(tname):
                        continue
                    if _is_coco_app_call(node.value) or _is_approved_factory_call(node.value):
                        return True, ""
                    if (
                        isinstance(node.value, ast.Call)
                        and isinstance(node.value.func, ast.Name)
                        and node.value.func.id in app_factories
                    ):
                        return True, ""
                    if uses_factory_loop and isinstance(node.value, ast.Subscript):
                        return True, ""
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in node.decorator_list:
                if (
                    isinstance(dec, ast.Call)
                    and isinstance(dec.func, ast.Attribute)
                    and dec.func.attr in ("AppConfig", "App")
                    and _is_valid_app_var_name(node.name)
                ):
                    return True, ""
    return (
        False,
        "R3 FAIL — no module-level `app` / `*_app` / PascalCase `coco.App(...)`",
    )


def _check_r4(tree: ast.Module, source: str) -> tuple[bool, str]:
    """R4 — has at least one `@coco.fn` decorator (or delegates to an approved `@coco.fn` factory)."""
    if _module_calls_approved_factory(tree):
        return True, ""
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for decorator in node.decorator_list:
                if (
                    isinstance(decorator, ast.Call)
                    and isinstance(decorator.func, ast.Attribute)
                    and decorator.func.attr == "fn"
                ):
                    return True, ""
                if isinstance(decorator, ast.Attribute) and decorator.attr == "fn":
                    return True, ""
    return False, "R4 FAIL — no `@coco.fn` decorator found"


def _check_v1_anti_patterns(tree: ast.Module, source: str) -> list[str]:
    """Flag legacy/broken v0 & 1.3.1 anti-patterns."""
    violations: list[str] = []
    for node in ast.walk(tree):
        # Flag coco.CompiledApp base/attribute
        if isinstance(node, ast.Attribute) and node.attr == "CompiledApp":
            violations.append(
                f"ANTI-PATTERN FAIL — `CompiledApp` on line {node.lineno} (removed in cocoindex 1.3.1)"
            )
        # Flag @coco.flow or duplicate @coco.lifespan decorator outside _lifespan.py
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in node.decorator_list:
                is_flow = (
                    isinstance(dec, ast.Attribute) and dec.attr == "flow"
                ) or (
                    isinstance(dec, ast.Call)
                    and isinstance(dec.func, ast.Attribute)
                    and dec.func.attr == "flow"
                )
                if is_flow:
                    violations.append(
                        f"ANTI-PATTERN FAIL — `@coco.flow` on line {dec.lineno} (use `@coco.fn`)"
                    )
                is_lifespan = (
                    isinstance(dec, ast.Attribute) and dec.attr == "lifespan"
                ) or (
                    isinstance(dec, ast.Call)
                    and isinstance(dec.func, ast.Attribute)
                    and dec.func.attr == "lifespan"
                )
                if is_lifespan:
                    violations.append(
                        f"ANTI-PATTERN FAIL — `@coco.lifespan` on line {dec.lineno} clobbers `shared_lifespan` (use `register_lifespan_provider`)"
                    )
        # Flag direct `await coco.use_context(...)`
        if (
            isinstance(node, ast.Await)
            and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Attribute)
            and node.value.func.attr == "use_context"
        ):
            violations.append(
                f"ANTI-PATTERN FAIL — `await coco.use_context(...)` on line {node.lineno} (synchronous in 1.3.1)"
            )
        # Flag `_v0_flow_def_compat`
        if isinstance(node, ast.Name) and node.id == "_v0_flow_def_compat":
            violations.append(
                f"ANTI-PATTERN FAIL — legacy `_v0_flow_def_compat` on line {node.lineno}"
            )
        if isinstance(node, ast.FunctionDef) and node.name == "_v0_flow_def_compat":
            violations.append(
                f"ANTI-PATTERN FAIL — legacy `_v0_flow_def_compat` definition on line {node.lineno}"
            )
        # R6 (CocoIndex 1.4): flag walk_dir(refresh_interval=...), @coco.index,
        # bare coco.fn(batching=/max_batch_size=/runner=), and coco.App(refresh_interval=/name=).
        if isinstance(node, ast.Call):
            kws = {k.arg for k in node.keywords if k.arg}
            f = node.func
            fname = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")
            if fname == "walk_dir" and "refresh_interval" in kws:
                violations.append(
                    f"R6 FAIL — `walk_dir(refresh_interval=...)` on line {node.lineno} (use `rescan_interval=` or `live_walk`)"
                )
            if isinstance(f, ast.Attribute) and f.attr == "index" and isinstance(f.value, ast.Name) and f.value.id in {"coco", "cocoindex"}:
                violations.append(
                    f"R6 FAIL — `@coco.index` on line {node.lineno} does not exist in CocoIndex 1.4"
                )
            if isinstance(f, ast.Attribute) and f.attr == "fn" and isinstance(f.value, ast.Name) and f.value.id in {"coco", "cocoindex"}:
                bad = sorted(kws & {"batching", "max_batch_size", "runner"})
                if bad:
                    violations.append(
                        f"R6 FAIL — `coco.fn({', '.join(bad)}=)` on line {node.lineno} must be `coco.fn.as_async(...)`"
                    )
            if isinstance(f, ast.Attribute) and f.attr == "App" and isinstance(f.value, ast.Name) and f.value.id in {"coco", "cocoindex"}:
                bad = sorted(kws & {"refresh_interval", "name"})
                if bad:
                    violations.append(
                        f"R6 FAIL — `coco.App({', '.join(bad)}=)` on line {node.lineno} (use `coco.App(coco.AppConfig(name=...), main)`)"
                    )
    return violations


def check_app_file(path: pathlib.Path) -> ConformanceReport:
    """Run all 4 conformance rules + anti-pattern checks on a single App file."""
    app_name = path.stem
    source = path.read_text(encoding="utf-8")
    tree = _parse_python(path)
    if tree is None:
        return ConformanceReport(
            app_name=app_name,
            file_path=str(path),
            r1_pass=False,
            r2_pass=False,
            r3_pass=False,
            r4_pass=False,
            violations=["SYNTAX ERROR — file could not be AST-parsed"],
        )

    r1_pass, r1_violation = (True, "") if app_name in R1_EXEMPT_APPS else _check_r1(tree, source)
    r2_pass, r2_violation = _check_r2(tree, source)
    r3_pass, r3_violation = _check_r3(tree, source)
    r4_pass, r4_violation = _check_r4(tree, source)
    anti_violations = _check_v1_anti_patterns(tree, source)
    if anti_violations:
        r4_pass = False

    violations = [
        v for v in (r1_violation, r2_violation, r3_violation, r4_violation) if v
    ] + anti_violations
    return ConformanceReport(
        app_name=app_name,
        file_path=str(path),
        r1_pass=r1_pass,
        r2_pass=r2_pass,
        r3_pass=r3_pass,
        r4_pass=r4_pass,
        violations=violations,
    )


def _extract_canonical_module(tree: ast.Module) -> str | None:
    """Return `__canonical_module__` string literal if declared in a legacy shim."""
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == "__canonical_module__"
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        ):
            return node.value.value
    return None


def check_module(module_path: str, *, _seen: set[str] | None = None) -> ConformanceReport:
    """Resolve a dotted Python module path to its source file and run R1-R4 checks.

    If `module_path` resolves to a legacy re-export shim declaring
    `__canonical_module__ = "cocoindex_flows...."`, follows `__canonical_module__`
    and validates the canonical CocoIndex 1.4 App module.
    """
    visited = _seen or set()
    cleaned = module_path
    if cleaned.startswith("cianfhoghlaim."):
        cleaned = cleaned[len("cianfhoghlaim.") :]
    if cleaned in visited:
        raise ValueError(f"Circular __canonical_module__ chain detected at {cleaned}")
    visited.add(cleaned)
    flows_root = pathlib.Path(__file__).resolve().parents[1]
    repo_root = flows_root.parent
    candidate = repo_root.joinpath(*cleaned.split("."))
    py_path = candidate.with_suffix(".py")
    if not py_path.exists() and (candidate / "__init__.py").exists():
        py_path = candidate / "__init__.py"
    tree = _parse_python(py_path)
    if tree is not None:
        canonical = _extract_canonical_module(tree)
        if canonical:
            return check_module(canonical, _seen=visited)
    return check_app_file(py_path)


def _discover_active_v1_app_files(search_root: pathlib.Path) -> list[pathlib.Path]:
    """Discover all active v1 CocoIndex App files under `search_root`."""
    candidates = sorted(search_root.rglob("*.py"))
    selected: list[pathlib.Path] = []
    for path in candidates:
        if "__pycache__" in path.parts or "_shared" in path.parts:
            continue
        if path.name in NON_APP_FILES or path.stem in R1_EXEMPT_APPS:
            continue
        if path.stem.startswith("_") or path.stem.startswith("test_"):
            continue
        try:
            source = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if "# not-a-flow:" in source:
            continue
        tree = _parse_python(path)
        if tree is None:
            continue
        if _has_v1_app_declaration(tree) or _check_v1_anti_patterns(tree, source):
            selected.append(path)
    return selected


def run_conformance_check_sync(
    repo_root: pathlib.Path | None = None,
) -> ConformanceSummary:
    """Synchronously walk all active v1 App modules and return a `ConformanceSummary`."""
    default_root = pathlib.Path(__file__).resolve().parents[1]
    target_root = pathlib.Path(repo_root) if repo_root is not None else default_root
    files = _discover_active_v1_app_files(target_root)
    return ConformanceSummary(check_app_file(p) for p in files)


async def run_conformance_check(
    repo_root: pathlib.Path | None = None,
) -> ConformanceSummary:
    """Async entrypoint compatible with `asyncio.run(run_conformance_check())` and `await`."""
    return run_conformance_check_sync(repo_root=repo_root)


def conformance_summary(reports: list[ConformanceReport]) -> dict[str, Any]:
    """Aggregate summary dictionary for Dagster asset_check metadata."""
    total = len(reports)
    passing = sum(1 for r in reports if r.all_pass)
    failing = total - passing
    by_rule: dict[str, int] = {"r1": 0, "r2": 0, "r3": 0, "r4": 0}
    for r in reports:
        if not r.r1_pass:
            by_rule["r1"] += 1
        if not r.r2_pass:
            by_rule["r2"] += 1
        if not r.r3_pass:
            by_rule["r3"] += 1
        if not r.r4_pass:
            by_rule["r4"] += 1
    return {
        "total_apps": total,
        "passing_apps": passing,
        "failing_apps": failing,
        "all_passed": total > 0 and failing == 0,
        "by_rule": by_rule,
        "reports": [r.to_dict() for r in reports],
    }


# ============================================================================
# CocoIndex v1 flow
# ============================================================================

if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def run_check_and_summarise(repo_root: pathlib.Path) -> dict[str, Any]:
        """Run the conformance check + return the summary."""
        reports = await run_conformance_check(repo_root)
        return conformance_summary(reports)

    @coco.fn
    async def cocoindex_v1_conformance_app_main(repo_root: pathlib.Path) -> None:
        """Log the conformance summary + emit a LanceDB history row."""
        summary = await run_check_and_summarise(repo_root)
        logger.info(
            "conformance_check_complete",
            total=summary["total_apps"],
            passing=summary["passing_apps"],
            failing=summary["failing_apps"],
        )

        target_table = await lancedb.mount_table_target(
            LANCE_DB,  # type: ignore[arg-type]
            table_name="conformance_check_history",
            table_schema=await lancedb.TableSchema.from_class(
                type(
                    "ConformanceHistoryRow",
                    (),
                    {
                        "id": int,
                        "checked_at": str,
                        "total_apps": int,
                        "passing_apps": int,
                        "failing_apps": int,
                    },
                ),
                primary_key=["id"],
            ),
        )
        target_table.declare_row(
            row=type(
                "ConformanceHistoryRow",
                (),
                {
                    "id": int(datetime.datetime.now(datetime.UTC).timestamp()),
                    "checked_at": datetime.datetime.now(datetime.UTC).isoformat(),
                    "total_apps": summary["total_apps"],
                    "passing_apps": summary["passing_apps"],
                    "failing_apps": summary["failing_apps"],
                },
            )()
        )

    DEFAULT_COCOINDEX_FLOWS_ROOT = pathlib.Path(__file__).resolve().parents[1]

    cocoindex_v1_conformance_app = coco.App(
        coco.AppConfig(name="CocoIndexV1Conformance"),
        cocoindex_v1_conformance_app_main,
        repo_root=DEFAULT_COCOINDEX_FLOWS_ROOT,
    )


def main() -> int:
    """Run the conformance check, print the summary, and exit non-zero on failure."""
    report = asyncio.run(run_conformance_check())
    print(textwrap.dedent(report.summary()).strip())
    return 0 if report.all_passed else 1


__all__ = [
    "COCOINDEX_AVAILABLE",
    "NON_APP_FILES",
    "R1_EXEMPT_APPS",
    "ConformanceReport",
    "ConformanceSummary",
    "check_app_file",
    "check_module",
    "conformance_summary",
    "main",
    "run_conformance_check",
    "run_conformance_check_sync",
]


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
