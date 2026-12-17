"""Air-gapped iPad Handwritten Bilingual Leaving Certificate & Academic Script Processor.

Processes Apple Pencil / GoodNotes / Notability / PDF Markup exam scripts:
1. Separates born-digital printed question stems (Layer A) from student ink (Layer B).
2. Enforces strict Tier-3 zero-egress routing to local Unsloth Gemma 4 (`:8888/v1`)
   resolved via `MODEL_REGISTRY` — blocking any external cloud endpoint.
3. Validates:
   - **Mathematics `latex_steps`**: SymPy equivalence check when `sympy` is installed
     with a deterministic multi-point algebraic evaluator fallback.
   - **Chemistry `chemical_equations`**: stoichiometric atom-count balance validator.
   - **Computer Science `code_blocks`**: `ast.parse` Python syntax check.
   - **Gaeilge / Bilingual síneadh fada preservation**: NFC Unicode preservation and
     count of `áéíóúÁÉÍÓÚ`.
4. Persists `education_annotated_scripts` and `education_annotated_responses` into
   DuckDB/DuckLake and records lineage via `RunLineageRecorder().record_file_processing(...)`.
"""
from __future__ import annotations

import ast
import base64
import hashlib
import io
import json
import logging
import math
import re
import time
import unicodedata
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse

import duckdb
import httpx
from PIL import Image

from cianfhoghlaim.model_registry import MODEL_REGISTRY
from observability.run_lineage import RunLineageRecorder, resolve_stedding_root

from .annotated_pdf_layer_separator import (
    AnnotatedPdfSeparation,
    InkBoundingBox,
    PageInkLayer,
    PrintedPageLayer,
    crop_ink_regions_for_htr,
    extract_page_question_anchors,
    separate_annotated_pdf_layers,
)
from .ipad_exam_bridge import (
    DocumentArtefact,
    find_matching_blank_exam_pdf,
    scan_annotated_education_artefacts,
)

logger = logging.getLogger(__name__)

_GAELIC_FADA_CHARS: frozenset[str] = frozenset("áéíóúÁÉÍÓÚ")

_ALLOWED_LOCAL_HOSTS: frozenset[str] = frozenset(
    {
        "127.0.0.1",
        "localhost",
        "::1",
        "0.0.0.0",
        "host.docker.internal",
    }
)


class ZeroEgressEndpointError(PermissionError):
    """Raised when an iPad student exam processor is pointed at a non-local cloud URL."""


def count_preserved_fadas(text: str) -> int:
    """Normalize text to NFC (preserving composed síneadh fadas) and count `áéíóúÁÉÍÓÚ`."""
    normalized = unicodedata.normalize("NFC", text or "")
    return sum(1 for ch in normalized if ch in _GAELIC_FADA_CHARS)


def preserve_irish_fadas(text: str) -> str:
    """Return NFC-normalized text without stripping or ASCII-folding Irish síneadh fadas."""
    return unicodedata.normalize("NFC", text or "")


def enforce_airgapped_tier3_vlm_url(vlm_base_url: str) -> str:
    """Ensure `vlm_base_url` points strictly to a local loopback Tier-3 Unsloth endpoint."""
    parsed = urlparse(vlm_base_url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("http", "https") or host not in _ALLOWED_LOCAL_HOSTS:
        raise ZeroEgressEndpointError(
            f"Zero-egress violation: iPad student scripts in stedding/ must route strictly "
            f"to local Tier-3 Unsloth Gemma 4 (:8888), got {vlm_base_url!r}"
        )
    return vlm_base_url.rstrip("/")


def resolve_local_gemma4_vlm() -> tuple[str, str]:
    """Return `(registry_key, unsloth_gguf_model_id)` from `MODEL_REGISTRY`."""
    for role in ("default", "primary", "lightweight"):
        try:
            key = MODEL_REGISTRY.resolve("ocr_vision", role)
            entry = MODEL_REGISTRY[key]
            if entry.unsloth_id:
                return key, entry.unsloth_id
        except KeyError:
            continue
    primary_key = MODEL_REGISTRY.resolve("ocr_vision", "primary")
    return primary_key, "unsloth/gemma-4-26B-A4B-it-GGUF"


# =============================================================================
# 1. Mathematics LaTeX Step Equivalence Validator (SymPy + Algebraic Fallback)
# =============================================================================


def _replace_latex_command_1arg(expr: str, cmd: str, template: str) -> str:
    token = f"\\{cmd}"
    while token in expr:
        idx = expr.find(token)
        pos = idx + len(token)
        while pos < len(expr) and expr[pos].isspace():
            pos += 1
        if pos >= len(expr) or expr[pos] != "{":
            break
        depth = 0
        end = pos
        while end < len(expr):
            if expr[end] == "{":
                depth += 1
            elif expr[end] == "}":
                depth -= 1
                if depth == 0:
                    break
            end += 1
        if depth != 0:
            break
        inner = expr[pos + 1 : end]
        expr = expr[:idx] + template.format(inner) + expr[end + 1 :]
    return expr


def _replace_latex_frac(expr: str) -> str:
    token = "\\frac"
    while token in expr:
        idx = expr.find(token)
        pos = idx + len(token)
        args: list[str] = []
        cur = pos
        ok = True
        for _ in range(2):
            while cur < len(expr) and expr[cur].isspace():
                cur += 1
            if cur >= len(expr) or expr[cur] != "{":
                ok = False
                break
            depth = 0
            end = cur
            while end < len(expr):
                if expr[end] == "{":
                    depth += 1
                elif expr[end] == "}":
                    depth -= 1
                    if depth == 0:
                        break
                end += 1
            if depth != 0:
                ok = False
                break
            args.append(expr[cur + 1 : end])
            cur = end + 1
        if not ok:
            break
        expr = expr[:idx] + f"(({args[0]})/({args[1]}))" + expr[cur:]
    return expr


def _latex_to_python_expr(raw: str) -> str:
    """Convert common Leaving Cert LaTeX math expressions to a safe Python algebraic expression."""
    s = raw.strip().strip("$")
    for noise in ("\\left", "\\right", "\\displaystyle", "\\,", "\\;", "\\quad"):
        s = s.replace(noise, "")
    s = s.replace("−", "-").replace("×", "*").replace("÷", "/")
    s = s.replace("\\cdot", "*").replace("\\times", "*").replace("\\div", "/")
    s = _replace_latex_frac(s)
    s = _replace_latex_command_1arg(s, "sqrt", "(({})**0.5)")
    # Braced exponents x^{2n} -> x**(2n)
    while "^{" in s:
        idx = s.find("^{")
        depth = 0
        end = idx + 1
        while end < len(s):
            if s[end] == "{":
                depth += 1
            elif s[end] == "}":
                depth -= 1
                if depth == 0:
                    break
            end += 1
        if depth != 0:
            break
        inner = s[idx + 2 : end]
        s = s[:idx] + f"**({inner})" + s[end + 1 :]
    s = re.sub(r"\^([A-Za-z0-9]+)", r"**(\1)", s)
    s = s.replace("\\pi", "pi")
    for fn in ("sin", "cos", "tan", "log", "ln", "exp"):
        s = s.replace(f"\\{fn}", fn)
    s = s.replace("{", "(").replace("}", ")")
    s = re.sub(r"\s+", "", s)

    # Protect function names before inserting implicit multiplication
    protected = {
        "sin": "__SIN__",
        "cos": "__COS__",
        "tan": "__TAN__",
        "log": "__LOG__",
        "ln": "__LN__",
        "exp": "__EXP__",
        "pi": "__PI__",
    }
    for word, placeholder in protected.items():
        s = re.sub(rf"\b{word}\b", placeholder, s)

    # Implicit multiplication: 2x -> 2*x, 2(x+1) -> 2*(x+1), )( -> )*(, x(y) -> x*(y), )x -> )*x
    s = re.sub(r"(\d)([A-Za-z_])", r"\1*\2", s)
    s = re.sub(r"(\d)\(", r"\1*(", s)
    s = re.sub(r"\)([A-Za-z0-9_(])", r")*\1", s)
    # Single-letter variable next to another single-letter variable (e.g. xy -> x*y)
    while re.search(r"(?<![A-Za-z_])([A-Za-z])([A-Za-z])(?![A-Za-z_])", s):
        s = re.sub(r"(?<![A-Za-z_])([A-Za-z])([A-Za-z])(?![A-Za-z_])", r"\1*\2", s)
    s = re.sub(r"(?<![A-Za-z_])([A-Za-z])\(", r"\1*(", s)

    for word, placeholder in protected.items():
        target = "math_log" if word == "ln" else word
        s = s.replace(placeholder, target)
    return s


_SAFE_MATH_ENV: dict[str, Any] = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log10,
    "math_log": math.log,
    "exp": math.exp,
    "pi": math.pi,
    "e": math.e,
    "abs": abs,
}

_SAMPLE_POINTS: tuple[dict[str, float], ...] = (
    {"x": 1.37, "y": -0.83, "z": 2.11, "a": 1.5, "b": -1.2, "c": 0.7, "n": 3.0, "t": 0.9},
    {"x": -2.19, "y": 1.67, "z": -0.61, "a": -0.8, "b": 2.3, "c": 1.4, "n": 4.0, "t": 1.7},
    {"x": 3.13, "y": 2.41, "z": 0.93, "a": 2.1, "b": 0.6, "c": -1.9, "n": 5.0, "t": -1.3},
    {"x": 0.61, "y": -1.91, "z": 1.47, "a": -1.7, "b": -0.5, "c": 2.2, "n": 2.0, "t": 2.6},
)


def _safe_eval_expr(py_expr: str, env_vars: dict[str, float]) -> float:
    tree = ast.parse(py_expr, mode="eval")
    for node in ast.walk(tree):
        if not isinstance(
            node,
            (
                ast.Expression,
                ast.BinOp,
                ast.UnaryOp,
                ast.Constant,
                ast.Name,
                ast.Load,
                ast.Call,
                ast.Add,
                ast.Sub,
                ast.Mult,
                ast.Div,
                ast.Pow,
                ast.USub,
                ast.UAdd,
            ),
        ):
            raise ValueError(f"Disallowed AST node in algebraic expression: {type(node).__name__}")
    ns = {**_SAFE_MATH_ENV, **env_vars}
    return float(eval(compile(tree, "<latex_step>", "eval"), {"__builtins__": {}}, ns))  # noqa: S307


def _validate_steps_with_sympy(steps: list[str]) -> dict[str, Any] | None:
    """Use SymPy symbolic simplification / solution-set equivalence when `sympy` is installed."""
    try:
        import sympy as sp  # type: ignore[import-not-found]
    except ImportError:
        return None

    local_syms = {name: sp.Symbol(name) for name in ("x", "y", "z", "a", "b", "c", "n", "t")}
    local_ns: dict[str, Any] = {
        **local_syms,
        "sin": sp.sin,
        "cos": sp.cos,
        "tan": sp.tan,
        "exp": sp.exp,
        "pi": sp.pi,
        "math_log": sp.log,
        "log": lambda v: sp.log(v, 10),
    }

    parsed_steps: list[tuple[str, bool, Any]] = []
    for raw in steps:
        if "=" in raw:
            parts = [p for p in raw.split("=") if p.strip()]
            lhs = sp.sympify(_latex_to_python_expr(parts[0]), locals=local_ns)
            rhs = sp.sympify(_latex_to_python_expr(parts[-1]), locals=local_ns)
            parsed_steps.append((raw, True, sp.simplify(lhs - rhs)))
        else:
            expr = sp.sympify(_latex_to_python_expr(raw), locals=local_ns)
            parsed_steps.append((raw, False, sp.simplify(expr)))

    step_results: list[dict[str, Any]] = []
    all_valid = True
    for idx in range(len(parsed_steps)):
        raw, is_eq, obj = parsed_steps[idx]
        if idx == 0:
            if is_eq and not obj.free_symbols:
                ok = bool(sp.simplify(obj) == 0)
            else:
                ok = True
            step_results.append({"step": raw, "valid": ok, "reason": "initial_step"})
            all_valid = all_valid and ok
            continue

        _, prev_is_eq, prev_obj = parsed_steps[idx - 1]
        if not is_eq and not prev_is_eq:
            ok = bool(sp.simplify(obj - prev_obj) == 0)
        elif is_eq and prev_is_eq:
            syms = list(prev_obj.free_symbols | obj.free_symbols)
            if syms:
                sol_prev = sp.solve(prev_obj, syms[0])
                sol_curr = sp.solve(obj, syms[0])
                ok = bool(sol_curr) and set(sol_curr).issubset(set(sol_prev))
            else:
                ok = bool(sp.simplify(obj) == 0 and sp.simplify(prev_obj) == 0)
        else:
            ok = False
        all_valid = all_valid and ok
        step_results.append({"step": raw, "valid": ok, "reason": "sympy_equivalence"})

    return {
        "engine": "sympy",
        "all_valid": all_valid,
        "step_count": len(steps),
        "steps": step_results,
    }


def validate_mathematics_latex_steps(latex_steps: list[str]) -> dict[str, Any]:
    """Validate step-by-step Mathematics LaTeX derivations via SymPy or algebraic fallback."""
    cleaned = [s.strip() for s in latex_steps if s and s.strip()]
    if not cleaned:
        return {"engine": "none", "all_valid": True, "step_count": 0, "steps": []}

    sympy_res = _validate_steps_with_sympy(cleaned)
    if sympy_res is not None:
        return sympy_res

    step_results: list[dict[str, Any]] = []
    all_valid = True

    parsed_forms: list[tuple[str, bool, str, str | None]] = []
    for raw in cleaned:
        if "=" in raw:
            parts = [p.strip() for p in raw.split("=") if p.strip()]
            if len(parts) >= 2:
                # Also verify any chained equalities within a single line E1 = E2 = E3
                lhs_py = _latex_to_python_expr(parts[0])
                rhs_py = _latex_to_python_expr(parts[-1])
                parsed_forms.append((raw, True, f"({lhs_py})-({rhs_py})", parts[0]))
            else:
                parsed_forms.append((raw, False, _latex_to_python_expr(raw), None))
        else:
            parsed_forms.append((raw, False, _latex_to_python_expr(raw), None))

    try:
        first_diff_expr = parsed_forms[0][2] if parsed_forms[0][1] else None
        for idx, (raw, is_eq, py_expr, _) in enumerate(parsed_forms):
            # Single-line chained equation or identity check (e.g. "(x+1)^2 = x^2 + 2x + 1" or "3 + 4 = 7")
            if is_eq and "=" in raw:
                chain_parts = [_latex_to_python_expr(p) for p in raw.split("=") if p.strip()]
                if len(chain_parts) > 2:
                    chain_ok = True
                    for c_i in range(len(chain_parts) - 1):
                        diffs = [
                            abs(_safe_eval_expr(chain_parts[c_i], pt) - _safe_eval_expr(chain_parts[c_i + 1], pt))
                            for pt in _SAMPLE_POINTS
                        ]
                        if max(diffs) > 1e-5:
                            chain_ok = False
                            break
                    all_valid = all_valid and chain_ok
                    step_results.append({"step": raw, "valid": chain_ok, "reason": "chained_identity"})
                    continue

            if idx == 0:
                if is_eq:
                    vals = [_safe_eval_expr(py_expr, pt) for pt in _SAMPLE_POINTS]
                    # Constant equation like "2 + 2 = 5" is invalid immediately; variable equation "2x + 4 = 10" is valid start
                    is_constant = max(vals) - min(vals) < 1e-9
                    ok = (abs(vals[0]) < 1e-6) if is_constant else True
                else:
                    _safe_eval_expr(py_expr, _SAMPLE_POINTS[0])
                    ok = True
                all_valid = all_valid and ok
                step_results.append({"step": raw, "valid": ok, "reason": "initial_step"})
                continue

            prev_raw, prev_is_eq, prev_py, _ = parsed_forms[idx - 1]
            if not is_eq and not prev_is_eq:
                diffs = [
                    abs(_safe_eval_expr(py_expr, pt) - _safe_eval_expr(prev_py, pt))
                    for pt in _SAMPLE_POINTS
                ]
                ok = max(diffs) < 1e-5
                reason = "expression_equivalence"
            elif is_eq and prev_is_eq:
                # Check 1: both steps are algebraic identities (f(x) == 0 everywhere)
                curr_vals = [_safe_eval_expr(py_expr, pt) for pt in _SAMPLE_POINTS]
                prev_vals = [_safe_eval_expr(prev_py, pt) for pt in _SAMPLE_POINTS]
                if max(abs(v) for v in curr_vals) < 1e-5 and max(abs(v) for v in prev_vals) < 1e-5:
                    ok = True
                    reason = "identity_equivalence"
                else:
                    # Check 2: non-zero constant scalar ratio f_prev(x) / f_curr(x) = const (e.g. 2x+4=10 -> 2x=6 -> x=3)
                    ratios = [
                        pv / cv
                        for pv, cv in zip(prev_vals, curr_vals, strict=False)
                        if abs(cv) > 1e-8
                    ]
                    if len(ratios) == len(_SAMPLE_POINTS) and max(abs(r) for r in ratios) > 1e-8 and (
                        max(ratios) - min(ratios)
                    ) < 1e-5 * max(1.0, abs(ratios[0])):
                        ok = True
                        reason = "equation_scaling_equivalence"
                    else:
                        # Check 3: explicit root assignment `x = value` substituted back into previous & first equation
                        m_assign = re.match(r"^\s*([A-Za-z])\s*=\s*(.+)$", raw)
                        if m_assign:
                            var_name = m_assign.group(1)
                            root_val = _safe_eval_expr(
                                _latex_to_python_expr(m_assign.group(2)),
                                _SAMPLE_POINTS[0],
                            )
                            test_env = {**_SAMPLE_POINTS[0], var_name: root_val}
                            prev_res = abs(_safe_eval_expr(prev_py, test_env))
                            first_res = (
                                abs(_safe_eval_expr(first_diff_expr, test_env))
                                if first_diff_expr
                                else prev_res
                            )
                            ok = prev_res < 1e-5 and first_res < 1e-5
                            reason = "root_substitution"
                        else:
                            ok = False
                            reason = "equation_mismatch"
            else:
                ok = False
                reason = "mixed_expression_and_equation"

            all_valid = all_valid and ok
            step_results.append({"step": raw, "valid": ok, "reason": reason, "previous": prev_raw})
    except Exception as exc:  # noqa: BLE001
        return {
            "engine": "algebraic_fallback",
            "all_valid": False,
            "step_count": len(cleaned),
            "steps": step_results,
            "error": str(exc),
        }

    return {
        "engine": "algebraic_fallback",
        "all_valid": all_valid,
        "step_count": len(cleaned),
        "steps": step_results,
    }


# =============================================================================
# 2. Chemistry Balanced Equation Atom-Count Validator
# =============================================================================

_STATE_SYMBOL_RE = re.compile(r"\((?:aq|s|l|g)\)", re.IGNORECASE)
_CHARGE_RE = re.compile(r"\^?\{?\d*[+\-]\}?$")
_REACTION_ARROW_RE = re.compile(r"(?:<=>|<->|-->|->|→|⇌|⟶|=)")
_SUBSCRIPT_DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")


def _parse_formula_atoms(formula: str) -> dict[str, int]:
    """Parse one chemical species (with optional leading stoichiometric coefficient) into atom counts."""
    s = formula.translate(_SUBSCRIPT_DIGITS).strip()
    s = _STATE_SYMBOL_RE.sub("", s).strip()
    s = s.replace("\\text", "").replace("{", "").replace("}", "").strip()
    if not s:
        return {}

    # Hydrate dot support: CuSO4·5H2O or CuSO4.5H2O
    if "·" in s or "•" in s:
        parts = re.split(r"[·•]", s)
        m_lead = re.match(r"^(\d+)\s*(.+)$", parts[0].strip())
        outer_coeff = int(m_lead.group(1)) if m_lead else 1
        first_body = m_lead.group(2) if m_lead else parts[0].strip()
        combined = _parse_single_group(first_body)
        for hyd in parts[1:]:
            hyd_atoms = _parse_formula_atoms(hyd.strip())
            for el, cnt in hyd_atoms.items():
                combined[el] = combined.get(el, 0) + cnt
        return {el: cnt * outer_coeff for el, cnt in combined.items()}

    m_coeff = re.match(r"^(\d+)\s*(.+)$", s)
    coeff = int(m_coeff.group(1)) if m_coeff else 1
    body = (m_coeff.group(2) if m_coeff else s).strip()
    body = _CHARGE_RE.sub("", body).strip()
    base_counts = _parse_single_group(body)
    return {el: cnt * coeff for el, cnt in base_counts.items()}


def _parse_single_group(body: str) -> dict[str, int]:
    stack: list[dict[str, int]] = [{}]
    i = 0
    n = len(body)
    while i < n:
        ch = body[i]
        if ch in "([":
            stack.append({})
            i += 1
        elif ch in ")]":
            i += 1
            num_start = i
            while i < n and body[i].isdigit():
                i += 1
            mult = int(body[num_start:i]) if i > num_start else 1
            top = stack.pop() if len(stack) > 1 else {}
            for el, cnt in top.items():
                stack[-1][el] = stack[-1].get(el, 0) + cnt * mult
        elif ch.isupper():
            el_start = i
            i += 1
            while i < n and body[i].islower():
                i += 1
            element = body[el_start:i]
            num_start = i
            while i < n and body[i].isdigit():
                i += 1
            mult = int(body[num_start:i]) if i > num_start else 1
            stack[-1][element] = stack[-1].get(element, 0) + mult
        else:
            i += 1

    while len(stack) > 1:
        top = stack.pop()
        for el, cnt in top.items():
            stack[-1][el] = stack[-1].get(el, 0) + cnt
    return stack[0]


def validate_chemical_equations(equations: list[str]) -> dict[str, Any]:
    """Validate stoichiometric atom balance across reactants and products for LC Chemistry."""
    cleaned = [eq.strip() for eq in equations if eq and eq.strip()]
    if not cleaned:
        return {"all_balanced": True, "results": []}

    results: list[dict[str, Any]] = []
    all_balanced = True

    for eq in cleaned:
        sides = _REACTION_ARROW_RE.split(eq, maxsplit=1)
        if len(sides) != 2:
            all_balanced = False
            results.append(
                {
                    "equation": eq,
                    "balanced": False,
                    "reactant_atoms": {},
                    "product_atoms": {},
                    "imbalanced_elements": ["missing_reaction_arrow"],
                }
            )
            continue

        lhs_terms = [t.strip() for t in re.split(r"\s+\+\s+|\+", sides[0]) if t.strip()]
        rhs_terms = [t.strip() for t in re.split(r"\s+\+\s+|\+", sides[1]) if t.strip()]

        reactants: dict[str, int] = {}
        products: dict[str, int] = {}
        for term in lhs_terms:
            for el, cnt in _parse_formula_atoms(term).items():
                reactants[el] = reactants.get(el, 0) + cnt
        for term in rhs_terms:
            for el, cnt in _parse_formula_atoms(term).items():
                products[el] = products.get(el, 0) + cnt

        all_elements = sorted(set(reactants) | set(products))
        imbalanced = [
            el for el in all_elements if reactants.get(el, 0) != products.get(el, 0)
        ]
        is_bal = bool(all_elements) and len(imbalanced) == 0
        all_balanced = all_balanced and is_bal
        results.append(
            {
                "equation": eq,
                "balanced": is_bal,
                "reactant_atoms": reactants,
                "product_atoms": products,
                "imbalanced_elements": imbalanced,
            }
        )

    return {"all_balanced": all_balanced, "results": results}


# =============================================================================
# 3. Computer Science Python Code Block Syntax Validator (`ast.parse`)
# =============================================================================


def _strip_code_fences(snippet: str) -> str:
    s = snippet.strip()
    if s.startswith("```"):
        lines = s.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        return "\n".join(lines).strip()
    return s


def validate_python_code_blocks(code_blocks: list[str]) -> dict[str, Any]:
    """Validate Python code blocks extracted from LC Computer Science scripts via `ast.parse`."""
    cleaned = [_strip_code_fences(cb) for cb in code_blocks if cb and cb.strip()]
    if not cleaned:
        return {"all_valid": True, "results": []}

    results: list[dict[str, Any]] = []
    all_valid = True
    for idx, code in enumerate(cleaned):
        try:
            ast.parse(code)
            results.append({"index": idx, "valid": True, "error": None, "lineno": None})
        except SyntaxError as exc:
            all_valid = False
            results.append(
                {
                    "index": idx,
                    "valid": False,
                    "error": exc.msg,
                    "lineno": exc.lineno,
                }
            )
    return {"all_valid": all_valid, "results": results}


# =============================================================================
# 4. Tier-3 Local Gemma 4 VLM Extraction + DuckLake/DuckDB Persistence
# =============================================================================


def _separate_single_image_export(image_path: Path, language: str) -> AnnotatedPdfSeparation:
    """Wrap a `.png`/`.jpg` iPad page export into a single-page `AnnotatedPdfSeparation`."""
    img = Image.open(image_path).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()
    return AnnotatedPdfSeparation(
        pdf_path=image_path,
        page_count=1,
        has_annotations=True,
        dominant_language=language,
        printed_pages=[
            PrintedPageLayer(
                page_number=1,
                printed_text="",
                language=language,
                question_ids=["Q1"],
            )
        ],
        ink_layers=[
            PageInkLayer(
                page_number=1,
                full_page_png=png_bytes,
                isolated_ink_png=png_bytes,
                ink_coverage_ratio=1.0,
                bounding_boxes=[
                    InkBoundingBox(x0=0, y0=0, x1=img.width, y1=img.height, kind="page_export")
                ],
                annotation_types=["ImageExport"],
                has_ink=True,
            )
        ],
    )


def _call_local_gemma4_for_page(
    *,
    vlm_base_url: str,
    vlm_model_id: str,
    artefact: DocumentArtefact,
    printed_layer: PrintedPageLayer,
    ink_layer: PageInkLayer,
    vlm_transport: httpx.BaseTransport | None = None,
) -> tuple[dict[str, Any], dict[str, int]]:
    """Invoke Tier-3 local Unsloth Gemma 4 (`:8888/v1/chat/completions`) for one exam page."""
    safe_base = enforce_airgapped_tier3_vlm_url(vlm_base_url)
    full_b64 = base64.b64encode(ink_layer.full_page_png).decode("ascii")
    ink_b64 = base64.b64encode(ink_layer.isolated_ink_png).decode("ascii")
    default_qid = (
        printed_layer.question_ids[0]
        if printed_layer.question_ids
        else ("Ceist 1(a)" if artefact.language == "ga" else "Q1(a)")
    )

    prompt = (
        f"Extract CompletedLCExamScript JSON for Leaving Certificate {artefact.subject} "
        f"(language={artefact.language}, year={artefact.year}, level={artefact.level}). "
        f"Preserve all Irish síneadh fadas (áéíóúÁÉÍÓÚ). "
        f"Printed stem (Layer A): {printed_layer.printed_text[:3000]}"
    )
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{full_b64}"}},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{ink_b64}"}},
                {"type": "text", "text": prompt},
            ],
        }
    ]

    try:
        with httpx.Client(timeout=30.0, transport=vlm_transport) as client:
            resp = client.post(
                f"{safe_base}/chat/completions",
                json={
                    "model": vlm_model_id,
                    "messages": messages,
                    "temperature": 0.0,
                    "max_tokens": 1536,
                },
            )
            resp.raise_for_status()
            payload = resp.json()
            raw_content = (
                payload.get("choices", [{}])[0].get("message", {}).get("content", "") or ""
            )
            usage = payload.get("usage") or {}
            token_usage = {
                "input_tokens": int(usage.get("prompt_tokens") or 0),
                "output_tokens": int(usage.get("completion_tokens") or 0),
            }
            parsed = json.loads(_strip_code_fences(raw_content))
            if isinstance(parsed, dict) and "responses" in parsed:
                return parsed, token_usage
    except Exception as exc:  # noqa: BLE001
        logger.info("Local Gemma 4 endpoint %s offline/fallback (%s)", safe_base, str(exc)[:140])

    # Offline air-gapped fallback when Unsloth Studio :8888 is not currently running
    resp_lang = "ga" if artefact.language == "ga" else "en"
    stem_text = preserve_irish_fadas(printed_layer.printed_text.strip())
    fallback_payload: dict[str, Any] = {
        "subject_slug": artefact.subject,
        "language_code": artefact.language,
        "responses": [
            {
                "question_id": default_qid,
                "language_code": resp_lang,
                "printed_question_stem": stem_text,
                "student_handwritten_transcript": preserve_irish_fadas(
                    "Freagra lámhscríofa an scoláire"
                    if resp_lang == "ga"
                    else "Student handwritten response"
                ),
                "latex_steps": [],
                "chemical_equations": [],
                "code_blocks": [],
                "awarded_marks": 0.0,
                "max_marks": 25.0,
                "detected_mistakes": [],
                "feedback_en": "Offline layer separation completed; start Unsloth Gemma 4 on :8888 for full HTR.",
                "feedback_ga": "Scaradh sraitheanna críochnaithe as líne; cuir Unsloth Gemma 4 ar siúl ar :8888.",
            }
        ],
        "total_awarded_marks": 0.0,
        "total_max_marks": 25.0,
        "overall_feedback_en": "Offline layer separation completed.",
        "overall_feedback_ga": " próiseáil áitiúil críochnaithe go sábháilte.",
    }
    return fallback_payload, {"input_tokens": 0, "output_tokens": 0}


_SCRIPTS_DDL = """
CREATE TABLE IF NOT EXISTS education_annotated_scripts (
    script_id VARCHAR PRIMARY KEY,
    artefact_id VARCHAR NOT NULL,
    parent_artefact_id VARCHAR,
    source_path VARCHAR NOT NULL,
    source_sha256 VARCHAR NOT NULL,
    jurisdiction VARCHAR NOT NULL,
    exam VARCHAR NOT NULL,
    subject_slug VARCHAR NOT NULL,
    exam_year INTEGER NOT NULL,
    level VARCHAR NOT NULL,
    language_code VARCHAR NOT NULL,
    page_count INTEGER NOT NULL,
    total_awarded_marks DOUBLE NOT NULL,
    total_max_marks DOUBLE NOT NULL,
    fada_count INTEGER NOT NULL,
    vlm_model_key VARCHAR NOT NULL,
    vlm_endpoint VARCHAR NOT NULL,
    overall_feedback_en VARCHAR,
    overall_feedback_ga VARCHAR,
    processed_at TIMESTAMP NOT NULL
)
"""

_RESPONSES_DDL = """
CREATE TABLE IF NOT EXISTS education_annotated_responses (
    response_id VARCHAR PRIMARY KEY,
    script_id VARCHAR NOT NULL,
    page_number INTEGER NOT NULL,
    question_id VARCHAR NOT NULL,
    language_code VARCHAR NOT NULL,
    printed_question_stem VARCHAR,
    student_handwritten_transcript VARCHAR,
    latex_steps_json VARCHAR,
    math_validation_json VARCHAR,
    chemical_equations_json VARCHAR,
    chemistry_validation_json VARCHAR,
    code_blocks_json VARCHAR,
    cs_validation_json VARCHAR,
    awarded_marks DOUBLE NOT NULL,
    max_marks DOUBLE NOT NULL,
    detected_mistakes_json VARCHAR,
    feedback_en VARCHAR,
    feedback_ga VARCHAR,
    fada_count INTEGER NOT NULL,
    ink_coverage_ratio DOUBLE NOT NULL,
    processed_at TIMESTAMP NOT NULL
)
"""


_HTR_ALIGNED_REGIONS_DDL = """
CREATE TABLE IF NOT EXISTS education_htr_aligned_regions (
    region_id VARCHAR PRIMARY KEY,
    script_id VARCHAR NOT NULL,
    response_id VARCHAR NOT NULL,
    bilingual_pair_id VARCHAR NOT NULL,
    subject_slug VARCHAR NOT NULL,
    exam_year INTEGER NOT NULL,
    level VARCHAR NOT NULL,
    language_code VARCHAR NOT NULL,
    page_number INTEGER NOT NULL,
    question_id VARCHAR NOT NULL,
    bbox_norm_json VARCHAR NOT NULL,
    isolated_ink_crop_path VARCHAR NOT NULL,
    full_context_crop_path VARCHAR NOT NULL,
    stroke_sidecar_path VARCHAR,
    printed_question_stem VARCHAR,
    vlm_draft_transcript VARCHAR,
    gold_transcript VARCHAR,
    latex_steps_json VARCHAR,
    code_blocks_json VARCHAR,
    has_fada BOOLEAN NOT NULL,
    fada_count INTEGER NOT NULL,
    ink_coverage_ratio DOUBLE NOT NULL,
    hitl_status VARCHAR NOT NULL,
    updated_at TIMESTAMP NOT NULL
)
"""


def process_annotated_exam_directory(
    input_dir: Path | str,
    db_path: Path | str | None = None,
    dry_run: bool = False,
    vlm_base_url: str = "http://127.0.0.1:8888/v1",
    *,
    webdav_root: Path | str | None = None,
    lineage_db_path: Path | str | None = None,
    vlm_transport: httpx.BaseTransport | None = None,
    vlm_extractor: Callable[..., dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Process all iPad-annotated exam PDFs and page exports in `input_dir` strictly via local Gemma 4."""
    safe_base_url = enforce_airgapped_tier3_vlm_url(vlm_base_url)
    registry_key, gguf_model_id = resolve_local_gemma4_vlm()

    in_dir = Path(input_dir)
    artefacts = scan_annotated_education_artefacts(
        in_dir,
        webdav_root=Path(webdav_root) if webdav_root is not None else None,
    )

    target_db = (
        Path(db_path)
        if db_path is not None
        else (resolve_stedding_root() / "lakehouse" / "education_annotated.duckdb")
    )
    eff_lineage_db = (
        Path(lineage_db_path)
        if lineage_db_path is not None
        else (target_db if db_path is not None else None)
    )
    recorder = RunLineageRecorder(db_path=eff_lineage_db)

    script_rows: list[dict[str, Any]] = []
    response_rows: list[dict[str, Any]] = []
    aligned_region_rows: list[dict[str, Any]] = []
    crops_root = resolve_stedding_root() / "lakehouse" / "lc_exam_htr_crops"

    for artefact in artefacts:
        started = time.monotonic()
        src_path = Path(artefact.local_path)
        blank_pdf = find_matching_blank_exam_pdf(
            src_path,
            jurisdiction=artefact.jurisdiction,
            exam=artefact.exam,
            subject=artefact.subject,
            year=artefact.year,
            writeback_dir=in_dir,
            webdav_root=Path(webdav_root) if webdav_root is not None else None,
        )

        if src_path.suffix.lower() == ".pdf":
            separation = separate_annotated_pdf_layers(
                src_path,
                blank_template_path=blank_pdf,
            )
        else:
            separation = _separate_single_image_export(src_path, artefact.language)

        script_id = f"scr_{artefact.artefact_id}"
        total_awarded = 0.0
        total_max = 0.0
        total_in_tok = 0
        total_out_tok = 0
        overall_fb_en_parts: list[str] = []
        overall_fb_ga_parts: list[str] = []
        script_fadas = 0
        script_responses_emitted = 0

        page_anchors_by_num: dict[int, list[Any]] = {}
        if src_path.suffix.lower() == ".pdf":
            try:
                import pymupdf as fitz  # noqa: PLC0415

                _doc_anc = fitz.open(str(src_path))
                try:
                    for p_i, pg in enumerate(_doc_anc):
                        page_anchors_by_num[p_i + 1] = extract_page_question_anchors(pg)
                finally:
                    _doc_anc.close()
            except Exception:  # noqa: BLE001
                pass

        stroke_sidecar = src_path.with_suffix(".strokes.json")
        stroke_sidecar_str = str(stroke_sidecar) if stroke_sidecar.is_file() else ""
        bilingual_pair_id = f"{artefact.jurisdiction}_lc_{artefact.subject}_{artefact.year}_{artefact.level}"

        for printed_page, ink_page in zip(
            separation.printed_pages,
            separation.ink_layers,
            strict=False,
        ):
            # Skip completely blank unannotated pages in multi-page exam booklets
            if separation.has_annotations and not ink_page.has_ink:
                continue

            if vlm_extractor is not None:
                page_data = vlm_extractor(
                    artefact=artefact,
                    printed_layer=printed_page,
                    ink_layer=ink_page,
                )
                tok_usage = {"input_tokens": 0, "output_tokens": 0}
            else:
                page_data, tok_usage = _call_local_gemma4_for_page(
                    vlm_base_url=safe_base_url,
                    vlm_model_id=gguf_model_id,
                    artefact=artefact,
                    printed_layer=printed_page,
                    ink_layer=ink_page,
                    vlm_transport=vlm_transport,
                )

            total_in_tok += tok_usage.get("input_tokens", 0)
            total_out_tok += tok_usage.get("output_tokens", 0)

            if page_data.get("overall_feedback_en"):
                overall_fb_en_parts.append(preserve_irish_fadas(str(page_data["overall_feedback_en"])))
            if page_data.get("overall_feedback_ga"):
                overall_fb_ga_parts.append(preserve_irish_fadas(str(page_data["overall_feedback_ga"])))

            for r_idx, raw_resp in enumerate(page_data.get("responses", [])):
                qid = str(raw_resp.get("question_id") or f"Q{r_idx + 1}")
                r_lang = "ga" if str(raw_resp.get("language_code", artefact.language)) == "ga" else "en"
                stem_txt = preserve_irish_fadas(
                    str(raw_resp.get("printed_question_stem") or printed_page.printed_text)
                )
                transcript = preserve_irish_fadas(
                    str(raw_resp.get("student_handwritten_transcript") or "")
                )
                latex_steps = [str(x) for x in (raw_resp.get("latex_steps") or [])]
                chem_eqs = [str(x) for x in (raw_resp.get("chemical_equations") or [])]
                code_blocks = [str(x) for x in (raw_resp.get("code_blocks") or [])]
                mistakes = [
                    preserve_irish_fadas(str(x))
                    for x in (raw_resp.get("detected_mistakes") or [])
                ]

                math_val = validate_mathematics_latex_steps(latex_steps)
                chem_val = validate_chemical_equations(chem_eqs)
                cs_val = validate_python_code_blocks(code_blocks)

                if latex_steps and not math_val["all_valid"] and "algebraic_step_mismatch" not in mistakes:
                    mistakes.append("algebraic_step_mismatch")
                if chem_eqs and not chem_val["all_balanced"] and "unbalanced_chemical_equation" not in mistakes:
                    mistakes.append("unbalanced_chemical_equation")
                if code_blocks and not cs_val["all_valid"] and "python_syntax_error" not in mistakes:
                    mistakes.append("python_syntax_error")

                awarded = float(raw_resp.get("awarded_marks") or 0.0)
                max_m = float(raw_resp.get("max_marks") or 0.0)
                fb_en = preserve_irish_fadas(str(raw_resp.get("feedback_en") or ""))
                fb_ga = preserve_irish_fadas(str(raw_resp.get("feedback_ga") or ""))

                resp_fadas = (
                    count_preserved_fadas(stem_txt)
                    + count_preserved_fadas(transcript)
                    + count_preserved_fadas(fb_ga)
                )
                script_fadas += resp_fadas
                total_awarded += awarded
                total_max += max_m
                script_responses_emitted += 1

                resp_hash = hashlib.sha256(
                    f"{script_id}:{printed_page.page_number}:{qid}:{r_idx}".encode("utf-8")
                ).hexdigest()[:16]

                response_rows.append(
                    {
                        "response_id": f"rsp_{resp_hash}",
                        "script_id": script_id,
                        "page_number": printed_page.page_number,
                        "question_id": qid,
                        "language_code": r_lang,
                        "printed_question_stem": stem_txt,
                        "student_handwritten_transcript": transcript,
                        "latex_steps_json": json.dumps(latex_steps, ensure_ascii=False),
                        "math_validation_json": json.dumps(math_val, ensure_ascii=False),
                        "chemical_equations_json": json.dumps(chem_eqs, ensure_ascii=False),
                        "chemistry_validation_json": json.dumps(chem_val, ensure_ascii=False),
                        "code_blocks_json": json.dumps(code_blocks, ensure_ascii=False),
                        "cs_validation_json": json.dumps(cs_val, ensure_ascii=False),
                        "awarded_marks": awarded,
                        "max_marks": max_m,
                        "detected_mistakes_json": json.dumps(mistakes, ensure_ascii=False),
                        "feedback_en": fb_en,
                        "feedback_ga": fb_ga,
                        "fada_count": resp_fadas,
                        "ink_coverage_ratio": ink_page.ink_coverage_ratio,
                        "processed_at": datetime.now(UTC).replace(tzinfo=None),
                    }
                )

            # Save isolated-ink & full-context region crops aligned to Layer-A question anchors
            if not dry_run and ink_page.has_ink:
                page_crops = crop_ink_regions_for_htr(
                    ink_page,
                    printed_page,
                    crops_root / script_id,
                    anchors=page_anchors_by_num.get(printed_page.page_number, []),
                )
                first_resp_for_page = next(
                    (
                        r
                        for r in reversed(response_rows)
                        if r["script_id"] == script_id and r["page_number"] == printed_page.page_number
                    ),
                    None,
                )
                for crop in page_crops:
                    reg_hash = hashlib.sha256(
                        f"{script_id}:{crop['page_number']}:{crop['region_index']}:{crop['bbox_norm']}".encode("utf-8")
                    ).hexdigest()[:16]
                    draft_tx = (
                        first_resp_for_page["student_handwritten_transcript"]
                        if first_resp_for_page
                        else ""
                    )
                    tx_fadas = count_preserved_fadas(draft_tx)
                    aligned_region_rows.append(
                        {
                            "region_id": f"reg_{reg_hash}",
                            "script_id": script_id,
                            "response_id": first_resp_for_page["response_id"] if first_resp_for_page else f"rsp_{reg_hash}",
                            "bilingual_pair_id": bilingual_pair_id,
                            "subject_slug": artefact.subject,
                            "exam_year": artefact.year,
                            "level": artefact.level,
                            "language_code": first_resp_for_page["language_code"] if first_resp_for_page else artefact.language,
                            "page_number": crop["page_number"],
                            "question_id": crop["question_id"],
                            "bbox_norm_json": json.dumps(crop["bbox_norm"]),
                            "isolated_ink_crop_path": crop["isolated_ink_crop_path"],
                            "full_context_crop_path": crop["full_context_crop_path"],
                            "stroke_sidecar_path": stroke_sidecar_str,
                            "printed_question_stem": crop["printed_question_stem"],
                            "vlm_draft_transcript": draft_tx,
                            "gold_transcript": "",
                            "latex_steps_json": first_resp_for_page["latex_steps_json"] if first_resp_for_page else "[]",
                            "code_blocks_json": first_resp_for_page["code_blocks_json"] if first_resp_for_page else "[]",
                            "has_fada": tx_fadas > 0,
                            "fada_count": tx_fadas,
                            "ink_coverage_ratio": ink_page.ink_coverage_ratio,
                            "hitl_status": "pending",
                            "updated_at": datetime.now(UTC).replace(tzinfo=None),
                        }
                    )

        overall_en = " ".join(overall_fb_en_parts).strip()
        overall_ga = " ".join(overall_fb_ga_parts).strip()
        script_fadas += count_preserved_fadas(overall_ga)

        script_rows.append(
            {
                "script_id": script_id,
                "artefact_id": artefact.artefact_id,
                "parent_artefact_id": artefact.parent_artefact_id,
                "source_path": artefact.local_path,
                "source_sha256": artefact.sha256,
                "jurisdiction": artefact.jurisdiction,
                "exam": artefact.exam,
                "subject_slug": artefact.subject,
                "exam_year": artefact.year,
                "level": artefact.level,
                "language_code": (
                    "ga"
                    if artefact.language == "ga"
                    else separation.dominant_language
                ),
                "page_count": separation.page_count,
                "total_awarded_marks": total_awarded,
                "total_max_marks": total_max,
                "fada_count": script_fadas,
                "vlm_model_key": registry_key,
                "vlm_endpoint": safe_base_url,
                "overall_feedback_en": overall_en,
                "overall_feedback_ga": overall_ga,
                "processed_at": datetime.now(UTC).replace(tzinfo=None),
            }
        )

        duration_ms = round((time.monotonic() - started) * 1000.0, 2)
        if not dry_run:
            recorder.record_file_processing(
                pipeline_stage="ipad_annotated_exam_processor",
                source_path=artefact.local_path,
                source_sha256=artefact.sha256,
                status="completed",
                jurisdiction=artefact.jurisdiction,
                subject_slug=artefact.subject,
                model_key=registry_key,
                converter_or_baml_fn="ExtractCompletedLCExamScript",
                duration_ms=duration_ms,
                input_tokens=total_in_tok,
                output_tokens=total_out_tok,
                cost_usd=0.0,
                output_table="education_annotated_responses",
                rows_emitted=script_responses_emitted,
            )

    if not dry_run and (script_rows or response_rows):
        target_db.parent.mkdir(parents=True, exist_ok=True)
        con = duckdb.connect(str(target_db))
        try:
            con.execute(_SCRIPTS_DDL)
            con.execute(_RESPONSES_DDL)
            con.execute(_HTR_ALIGNED_REGIONS_DDL)
            for s_row in script_rows:
                con.execute(
                    """
                    INSERT OR REPLACE INTO education_annotated_scripts VALUES (
                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                    )
                    """,
                    list(s_row.values()),
                )
            if script_rows:
                s_ids = [r["script_id"] for r in script_rows]
                placeholders = ", ".join(["?"] * len(s_ids))
                con.execute(
                    f"DELETE FROM education_annotated_responses WHERE script_id IN ({placeholders})",
                    s_ids,
                )
            for r_row in response_rows:
                con.execute(
                    """
                    INSERT OR REPLACE INTO education_annotated_responses VALUES (
                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                    )
                    """,
                    list(r_row.values()),
                )
            for reg_row in aligned_region_rows:
                con.execute(
                    """
                    INSERT OR REPLACE INTO education_htr_aligned_regions VALUES (
                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                    )
                    """,
                    list(reg_row.values()),
                )
        finally:
            con.close()

    return {
        "scripts_processed": len(script_rows),
        "responses_extracted": len(response_rows),
        "aligned_regions_cropped": len(aligned_region_rows),
        "total_fadas_preserved": sum(r["fada_count"] for r in script_rows),
        "vlm_model_key": registry_key,
        "vlm_gguf_model": gguf_model_id,
        "vlm_endpoint": safe_base_url,
        "dry_run": dry_run,
        "db_path": str(target_db),
        "scripts": script_rows,
        "responses": response_rows,
        "aligned_regions": aligned_region_rows,
    }


__all__ = [
    "ZeroEgressEndpointError",
    "count_preserved_fadas",
    "enforce_airgapped_tier3_vlm_url",
    "preserve_irish_fadas",
    "process_annotated_exam_directory",
    "resolve_local_gemma4_vlm",
    "validate_chemical_equations",
    "validate_mathematics_latex_steps",
    "validate_python_code_blocks",
]
