"""Zero-Egress-Aware System-1 Closed-Set Decision Triage for DuckLake & LanceDB.

Supports three operational tiers with primitive-specific **tri-band routing**:
  1. **Zone-A (Public)**: TypeSafe AI ``jev-1.16.0`` (LTSafe, ``/v1/systemone``)
     and MotherDuck SQL ``prompt_jev()`` -> Google ``gemini-decision-2``
     (``POST /v1beta/decisions``) -> System-2 Pydantic v2 escalation.
  2. **Zone-B (``stedding/`` Air-Gapped)**: Local ``/v1/systemone`` server
     (``LOCAL_SYSTEM1_URL``, default ``http://127.0.0.1:8892/v1/systemone``,
     e.g., Ollama ``pplx-decider-flash`` or MLX ``kev.serve``) with
     ``httpx.Client(trust_env=False)`` -> local Unsloth Studio Gemma 4
     (``UNSLOTH_BASE_URL``, default ``http://127.0.0.1:8888/v1``).
  3. **Offline / CI Heuristic**: Deterministic lexical triage when offline,
     in ``dry_run=True``, or when no API/local endpoint is configured.

Routing invariants:
  - ``noul`` carries **no** ``.confidence`` field in TypeSafe Jev; ``p=0.04``
    means 96%-confident NO. Tri-band gating uses ``[noul_no_max, noul_yes_min]``
    (default ``0.30..0.70``) with symmetric certainty ``1 - 2*min(p, 1-p)``.
  - ``choice`` uses spread confidence ``(K*p_top - 1)/(K - 1)`` plus
    ``min_action_prob`` and optional **Companion Noul** OOD guard.
  - Per-language post-hoc temperature priors (``DEFAULT_LANG_TEMPERATURES``)
    temper overconfidence on low-resource Celtic languages (``ga, cy, gd, br, gv, kw``).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

import httpx

QuestionKind = Literal["noul", "choice", "score"]
TriageMode = QuestionKind
BackendKind = Literal[
    "typesafe_jev",
    "motherduck_jev",
    "gemini_decisions",
    "gemini_decisions_v2",
    "local_systemone_zone_b",
    "local_gemma4",
    "offline_heuristic",
]

ZONE_B_FALLBACK_MARKERS: tuple[str, ...] = (
    "stedding",
    "dlithe_vault",
    "chosaint_vault",
    "identity",
)

# Post-hoc per-language temperature priors (>1.0 tempers OOD overconfidence;
# refit empirically via Colab notebooks 07/08 calibration harness).
DEFAULT_LANG_TEMPERATURES: dict[str, float] = {
    "en": 1.00,
    "ga": 1.15,  # Irish
    "cy": 1.15,  # Welsh
    "gd": 1.25,  # Scottish Gaelic
    "br": 1.25,  # Breton
    "gv": 1.40,  # Manx
    "kw": 1.45,  # Cornish (multi-orthography variance)
    "sco": 1.25,  # Scots
    "uls": 1.25,  # Ulster Scots
    "nrf": 1.25,  # Channel Islands Norman
}


def is_zone_b_private(source_path: str | Path | None) -> bool:
    """Return True if ``source_path`` resolves inside a Zone-B vault directory."""
    if not source_path:
        return False
    try:
        from cianfhoghlaim.model_registry.offline_registry import (
            is_zone_b_private as _reg_is_zone_b,
        )

        return _reg_is_zone_b(source_path)
    except Exception:
        raw = os.fspath(source_path).strip()
        if not raw:
            return False
        raw_parts = {p.lower() for p in Path(raw.replace("\\", "/")).parts if p not in ("", ".")}
        if any(m in raw_parts for m in ZONE_B_FALLBACK_MARKERS):
            return True
        try:
            resolved_parts = {
                p.lower() for p in Path(raw).expanduser().resolve(strict=False).parts
            }
            return any(m in resolved_parts for m in ZONE_B_FALLBACK_MARKERS)
        except OSError:
            return False


@dataclass(frozen=True)
class QuestionThresholdPolicy:
    """Primitive-specific tri-band confidence & escalation policy."""

    kind: QuestionKind
    noul_no_max: float = 0.30
    noul_yes_min: float = 0.70
    min_confidence: float = 0.75
    min_action_prob: float = 0.70
    companion_noul_min: float = 0.50


@dataclass
class TriageDecisionRecord:
    """Normalized System-1 decision record with provenance & calibration fields."""

    row_id: str = ""
    mode: TriageMode = "choice"
    decision: str | bool | float = ""
    confidence: float = 0.0
    backend: BackendKind = "offline_heuristic"
    escalate_to_system2: bool = False
    answer: Any = None
    jev_confidence: float = 0.0
    jev_backend: str = ""
    jev_model_version: str = ""
    jev_prompt_hash: str = ""
    escalated_to_system2: bool = False
    probabilities: dict[str, float] = field(default_factory=dict)
    companion_noul_prob: float | None = None

    def __post_init__(self) -> None:
        if self.answer is None:
            self.answer = self.decision
        elif self.decision == "" and self.answer is not None:
            self.decision = self.answer
        if self.jev_confidence == 0.0 and self.confidence != 0.0:
            self.jev_confidence = self.confidence
        elif self.confidence == 0.0 and self.jev_confidence != 0.0:
            self.confidence = self.jev_confidence
        if not self.jev_backend:
            self.jev_backend = self.backend
        if self.escalated_to_system2 and not self.escalate_to_system2:
            self.escalate_to_system2 = True
        elif self.escalate_to_system2 and not self.escalated_to_system2:
            self.escalated_to_system2 = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# Backward-compatible alias for earlier callers & tests.
TriageDecision = TriageDecisionRecord


def _temperature_scale_prob(p: float, temperature: float) -> float:
    """Apply logit temperature scaling to a binary probability."""
    if temperature == 1.0:
        return p
    eps = 1e-6
    p_clamped = min(max(p, eps), 1.0 - eps)
    logit = math.log(p_clamped / (1.0 - p_clamped))
    return 1.0 / (1.0 + math.exp(-logit / temperature))


def _temperature_scale_dist(probs: dict[str, float], temperature: float) -> dict[str, float]:
    """Apply temperature scaling to a categorical probability distribution."""
    if temperature == 1.0 or not probs:
        return dict(probs)
    eps = 1e-9
    scaled = {k: math.exp(math.log(max(float(v), eps)) / temperature) for k, v in probs.items()}
    total = sum(scaled.values())
    if total <= 0:
        return dict(probs)
    return {k: v / total for k, v in scaled.items()}


def _compute_prompt_hash(model_id: str, question_schema: dict[str, Any]) -> str:
    canonical = json.dumps(
        {"model": model_id, "q": question_schema},
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def _format_sql_value(val: Any) -> str:
    if isinstance(val, str):
        return f"'{val.replace(chr(39), chr(39) * 2)}'"
    if isinstance(val, bool):
        return "TRUE" if val else "FALSE"
    if isinstance(val, list):
        return "[" + ", ".join(_format_sql_value(v) for v in val) + "]"
    if isinstance(val, dict):
        inner = ", ".join(f"{k}: {_format_sql_value(v)}" for k, v in val.items())
        return "{" + inner + "}"
    return str(val)


def build_motherduck_prompt_jev_sql(
    *,
    table_name: str,
    id_column: str,
    text_column: str,
    prompt: str,
    mode: TriageMode = "choice",
    choices: list[str] | None = None,
    questions: dict[str, dict[str, Any]] | None = None,
    companion_noul_prompt: str | None = None,
    limit: int | None = None,
) -> str:
    """Build a MotherDuck SQL query invoking ``prompt_jev()`` for System-1 triage.

    Note: MotherDuck's built-in ``prompt_jev()`` tracks ``jev-latest`` and has no
    cross-query cache. For pinned ``jev-1.16.0`` + persistent Disk TSV caching in
    Colab, use ``querio_jev`` and materialize results into DuckLake tables.
    """
    safe_prompt = prompt.replace("'", "''")
    if questions is not None or companion_noul_prompt is not None:
        q_dict: dict[str, dict[str, Any]] = dict(questions or {})
        if not q_dict:
            if mode == "choice":
                opts = choices or ["actionable", "context_only", "noise"]
                q_dict["primary_choice"] = {
                    "type": "choice",
                    "instructions": prompt,
                    "criteria": {opt: opt.replace("_", " ") for opt in opts},
                }
            elif mode == "noul":
                q_dict["primary_noul"] = {"type": "noul", "instructions": prompt}
            else:
                q_dict["primary_score"] = {"type": "score", "instructions": prompt}
        if companion_noul_prompt:
            q_dict["does_any_option_fit"] = {
                "type": "noul",
                "instructions": companion_noul_prompt,
            }
        fn_call = f"prompt_jev({text_column}, questions := {_format_sql_value(q_dict)})"
    elif mode == "choice":
        opts = choices or ["actionable", "context_only", "noise"]
        opts_sql = ", ".join(f"'{c.replace(chr(39), chr(39) * 2)}'" for c in opts)
        fn_call = (
            f"prompt_jev({text_column}, '{safe_prompt}', "
            f"type := 'choice', choices := [{opts_sql}])"
        )
    elif mode == "noul":
        fn_call = f"prompt_jev({text_column}, '{safe_prompt}', type := 'noul')"
    else:
        fn_call = f"prompt_jev({text_column}, '{safe_prompt}', type := 'score')"

    limit_clause = f"\nLIMIT {int(limit)}" if limit is not None else ""
    return (
        f"-- WARNING: MotherDuck prompt_jev() tracks jev-latest; materialize into DuckLake.\n"
        f"SELECT\n"
        f"    {id_column} AS row_id,\n"
        f"    {fn_call} AS jev_result\n"
        f"FROM {table_name}"
        f"{limit_clause};"
    )


def _resolve_unsloth_base_url() -> str:
    return (
        os.environ.get("UNSLOTH_BASE_URL")
        or os.environ.get("UNSLOTH_API_BASE")
        or "http://127.0.0.1:8888/v1"
    )


class System1DecisionTriage:
    """Zero-egress-aware System-1 router with tri-band confidence & T_lang calibration."""

    def __init__(
        self,
        *,
        preferred_backend: BackendKind | Literal["auto"] = "auto",
        escalation_threshold: float = 0.72,
        typesafe_model: str = "jev-1.16.0",
        gemini_model: str | None = None,
        local_system1_url: str | None = None,
        local_system1_model: str = "pplx-decider-flash",
        local_gemma4_url: str | None = None,
    ) -> None:
        self.preferred_backend = preferred_backend
        self.escalation_threshold = escalation_threshold
        self.typesafe_model = typesafe_model
        self.gemini_model = gemini_model or os.environ.get(
            "GEMINI_DECISIONS_MODEL", "gemini-decision-2"
        )
        # Default :8892 avoids colliding with paddleocr-vl-1.6 on :8891.
        self.local_system1_url = local_system1_url or os.environ.get(
            "LOCAL_SYSTEM1_URL", "http://127.0.0.1:8892/v1/systemone"
        )
        self.local_system1_model = local_system1_model
        base = _resolve_unsloth_base_url().rstrip("/")
        self.local_gemma4_url = local_gemma4_url or (
            base if base.endswith("/chat/completions") else f"{base}/chat/completions"
        )

    @staticmethod
    def is_zone_b_private(source_path: str | Path | None) -> bool:
        return is_zone_b_private(source_path)

    @staticmethod
    def compute_prompt_hash(model_id: str, question_schema: dict[str, Any]) -> str:
        return _compute_prompt_hash(model_id, question_schema)

    def resolve_backend(self, *, source_path: Path | str | None = None) -> BackendKind:
        if is_zone_b_private(source_path):
            # Hard GEMINI.md zero-egress boundary: Zone-B vaults never leave localhost.
            if os.environ.get("LOCAL_SYSTEM1_URL"):
                return "local_systemone_zone_b"
            if os.environ.get("UNSLOTH_BASE_URL") or os.environ.get("UNSLOTH_API_BASE"):
                return "local_gemma4"
            return "offline_heuristic"
        if self.preferred_backend != "auto":
            return self.preferred_backend
        if os.environ.get("TYPESAFE_API_KEY"):
            return "typesafe_jev"
        if os.environ.get("MOTHERDUCK_TOKEN"):
            return "motherduck_jev"
        if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
            return "gemini_decisions_v2"
        return "offline_heuristic"

    def evaluate_certainty_and_gate(
        self,
        raw_ans: dict[str, Any],
        policy: QuestionThresholdPolicy,
        iso_lang: str = "en",
        *,
        companion_noul_prob: float | None = None,
    ) -> tuple[Any, float, dict[str, float], bool]:
        """Apply T_lang temperature scaling and primitive-specific tri-band gating."""
        temp = DEFAULT_LANG_TEMPERATURES.get(iso_lang.lower(), 1.25)

        if policy.kind == "noul":
            # TypeSafe Jev noul carries NO .confidence key; derive certainty around 0.50.
            p_yes = _temperature_scale_prob(float(raw_ans["noul"]), temp)
            certainty = 1.0 - 2.0 * min(p_yes, 1.0 - p_yes)
            needs_escalation = policy.noul_no_max < p_yes < policy.noul_yes_min
            return (
                p_yes >= policy.noul_yes_min,
                round(certainty, 4),
                {"true": round(p_yes, 4), "false": round(1.0 - p_yes, 4)},
                needs_escalation,
            )

        if policy.kind == "choice":
            probs = _temperature_scale_dist(dict(raw_ans.get("probabilities", {})), temp)
            winner = max(probs, key=probs.get) if probs else raw_ans.get("choice")
            p_top = float(probs.get(winner, 0.0)) if winner is not None else 0.0
            k = max(len(probs), 2)
            spread_conf = max(0.0, min(1.0, (k * p_top - 1.0) / (k - 1.0)))

            # Companion Noul OOD guard prevents forced false positives on boilerplate rows.
            if companion_noul_prob is not None:
                p_comp = _temperature_scale_prob(float(companion_noul_prob), temp)
                if p_comp < policy.companion_noul_min:
                    in_uncertain_band = policy.noul_no_max < p_comp < policy.noul_yes_min
                    return (
                        "non_outcome_boilerplate",
                        round(1.0 - 2.0 * min(p_comp, 1.0 - p_comp), 4),
                        {kk: round(vv, 4) for kk, vv in probs.items()},
                        in_uncertain_band,
                    )

            needs_escalation = (spread_conf < policy.min_confidence) or (
                p_top < policy.min_action_prob
            )
            return (
                winner,
                round(spread_conf, 4),
                {kk: round(vv, 4) for kk, vv in probs.items()},
                needs_escalation,
            )

        probs = _temperature_scale_dist(dict(raw_ans.get("probabilities", {})), temp)
        if probs:
            expected_score = sum(float(idx) * p for idx, p in probs.items())
        else:
            expected_score = float(raw_ans["score"])
        raw_conf = float(raw_ans.get("confidence", 0.0)) / temp
        needs_escalation = raw_conf < policy.min_confidence
        return (
            round(expected_score, 4),
            round(raw_conf, 4),
            {kk: round(vv, 4) for kk, vv in probs.items()},
            needs_escalation,
        )

    def triage_single(
        self,
        state: str | dict[str, Any],
        question_id: str,
        question_schema: dict[str, Any],
        policy: QuestionThresholdPolicy,
        source_path: str | Path | None = None,
        iso_lang: str = "en",
        companion_schema: dict[str, Any] | None = None,
    ) -> TriageDecisionRecord:
        """Evaluate a single item against TypeSafe Jev, Gemini Decision 2, or Zone-B local."""
        questions: dict[str, Any] = {question_id: question_schema}
        if companion_schema is not None:
            questions["__companion_noul__"] = companion_schema

        if is_zone_b_private(source_path):
            prompt_hash = self.compute_prompt_hash(self.local_system1_model, question_schema)
            with httpx.Client(timeout=5.0, trust_env=False) as client:
                resp = client.post(
                    self.local_system1_url,
                    json={
                        "model": self.local_system1_model,
                        "state": state,
                        "questions": questions,
                    },
                )
                resp.raise_for_status()
                payload = resp.json()
            raw_ans = payload["answers"][question_id]
            comp_raw = payload["answers"].get("__companion_noul__")
            comp_p = float(comp_raw["noul"]) if isinstance(comp_raw, dict) and "noul" in comp_raw else None
            val, conf, probs, escalate = self.evaluate_certainty_and_gate(
                raw_ans, policy, iso_lang, companion_noul_prob=comp_p
            )
            model_ver = str(payload.get("model", self.local_system1_model))
            return TriageDecisionRecord(
                mode=policy.kind,
                decision=val,
                answer=val,
                confidence=conf,
                jev_confidence=conf,
                backend="local_systemone_zone_b",
                jev_backend="local_systemone_zone_b",
                jev_model_version=model_ver,
                jev_prompt_hash=prompt_hash,
                escalate_to_system2=escalate,
                escalated_to_system2=escalate,
                probabilities=probs,
                companion_noul_prob=comp_p,
            )

        api_key = os.environ.get("TYPESAFE_API_KEY", "").strip()
        if api_key:
            prompt_hash = self.compute_prompt_hash(self.typesafe_model, question_schema)
            with httpx.Client(timeout=10.0) as client:
                resp = client.post(
                    "https://api.typesafe.ai/v1/systemone",
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "model": self.typesafe_model,
                        "state": state,
                        "questions": questions,
                    },
                )
                resp.raise_for_status()
                payload = resp.json()
            raw_ans = payload["answers"][question_id]
            comp_raw = payload["answers"].get("__companion_noul__")
            comp_p = float(comp_raw["noul"]) if isinstance(comp_raw, dict) and "noul" in comp_raw else None
            val, conf, probs, escalate = self.evaluate_certainty_and_gate(
                raw_ans, policy, iso_lang, companion_noul_prob=comp_p
            )
            model_ver = str(payload.get("model", self.typesafe_model))
            return TriageDecisionRecord(
                mode=policy.kind,
                decision=val,
                answer=val,
                confidence=conf,
                jev_confidence=conf,
                backend="typesafe_jev",
                jev_backend="typesafe_jev",
                jev_model_version=model_ver,
                jev_prompt_hash=prompt_hash,
                escalate_to_system2=escalate,
                escalated_to_system2=escalate,
                probabilities=probs,
                companion_noul_prob=comp_p,
            )

        from cianfhoghlaim.model_registry.google_ai_primitives import (
            GeminiDecisionsClassifier,
        )

        clf = GeminiDecisionsClassifier(model=self.gemini_model)
        prompt_hash = self.compute_prompt_hash(self.gemini_model, question_schema)
        input_payload = json.dumps(state) if isinstance(state, dict) else str(state)
        payload = clf.decide(
            input_payload=input_payload,
            questions=questions,
            source_path=source_path,
            allow_cloud=True,
        )
        raw_ans = payload["answers"][question_id]
        comp_raw = payload["answers"].get("__companion_noul__")
        comp_p = float(comp_raw["noul"]) if isinstance(comp_raw, dict) and "noul" in comp_raw else None
        val, conf, probs, escalate = self.evaluate_certainty_and_gate(
            raw_ans, policy, iso_lang, companion_noul_prob=comp_p
        )
        return TriageDecisionRecord(
            mode=policy.kind,
            decision=val,
            answer=val,
            confidence=conf,
            jev_confidence=conf,
            backend="gemini_decisions_v2",
            jev_backend="gemini_decisions_v2",
            jev_model_version=self.gemini_model,
            jev_prompt_hash=prompt_hash,
            escalate_to_system2=escalate,
            escalated_to_system2=escalate,
            probabilities=probs,
            companion_noul_prob=comp_p,
        )

    def triage_rows(
        self,
        rows: list[dict[str, Any]],
        *,
        id_field: str = "article_id",
        text_field: str = "title",
        prompt: str = "Classify relevance to Cianfhoghlaim multimodal lakehouse & agentic coding",
        mode: TriageMode = "choice",
        choices: list[str] | None = None,
        source_path: Path | str | None = None,
        iso_lang: str = "en",
        dry_run: bool = False,
    ) -> list[TriageDecisionRecord]:
        """Classify a batch of rows and flag uncertain items for System-2 escalation."""
        backend: BackendKind = (
            "offline_heuristic" if dry_run else self.resolve_backend(source_path=source_path)
        )
        valid_choices = choices or ["high_priority_engineering", "domain_intelligence", "background"]
        q_schema: dict[str, Any] = {"type": mode, "instructions": prompt}
        if mode == "choice":
            q_schema["criteria"] = {c: c.replace("_", " ") for c in valid_choices}

        if backend in ("gemini_decisions", "gemini_decisions_v2") and not dry_run:
            from cianfhoghlaim.model_registry.google_ai_primitives import (
                GeminiDecisionsClassifier,
            )

            clf = GeminiDecisionsClassifier(model=self.gemini_model)
            policy = QuestionThresholdPolicy(
                kind=mode,
                min_confidence=self.escalation_threshold,
            )
            prompt_hash = self.compute_prompt_hash(self.gemini_model, q_schema)
            out: list[TriageDecisionRecord] = []
            for row in rows:
                rid = str(row.get(id_field) or "")
                txt = str(row.get(text_field) or "")
                scores = clf.score_options(
                    context_text=txt[:2000],
                    question=prompt,
                    options=valid_choices,
                    source_path=source_path,
                    allow_cloud=True,
                )
                probs = {s.label: s.score for s in scores}
                top_label = scores[0].label if scores else valid_choices[0]
                top_score = float(scores[0].score) if scores else 0.0
                if mode == "noul":
                    val, conf, norm_probs, escalate = self.evaluate_certainty_and_gate(
                        {"noul": top_score}, policy, iso_lang
                    )
                else:
                    val, conf, norm_probs, escalate = self.evaluate_certainty_and_gate(
                        {"choice": top_label, "probabilities": probs}, policy, iso_lang
                    )
                out.append(
                    TriageDecisionRecord(
                        row_id=rid,
                        mode=mode,
                        decision=val,
                        answer=val,
                        confidence=conf,
                        jev_confidence=conf,
                        backend="gemini_decisions_v2",
                        jev_backend="gemini_decisions_v2",
                        jev_model_version=self.gemini_model,
                        jev_prompt_hash=prompt_hash,
                        escalate_to_system2=escalate,
                        escalated_to_system2=escalate,
                        probabilities=norm_probs,
                    )
                )
            return out

        # Deterministic fast local System-1 triage (works offline and in CI)
        prompt_hash = self.compute_prompt_hash("offline_heuristic", q_schema)
        high_kw = (
            "jev",
            "prompt_jev",
            "motherduck",
            "ducklake",
            "duckdb",
            "lancedb",
            "cocoindex",
            "dlt",
            "gemma",
            "gemini",
            "antigravity",
            "adk",
            "mcp",
            "hmgcc",
            "x-ray",
            "psni",
            "garda",
            "gaois",
            "clarin",
        )
        policy = QuestionThresholdPolicy(
            kind=mode,
            min_confidence=self.escalation_threshold,
        )
        out_rows: list[TriageDecisionRecord] = []
        for row in rows:
            rid = str(row.get(id_field) or "")
            blob = f"{row.get(text_field, '')} {row.get('summary', '')}".lower()
            hits = sum(1 for kw in high_kw if kw in blob)
            if mode == "noul":
                p_yes = min(0.95, 0.20 + 0.25 * hits)
                decision, conf, probs, escalate = self.evaluate_certainty_and_gate(
                    {"noul": p_yes}, policy, iso_lang
                )
            elif mode == "score":
                conf = min(0.95, 0.50 + 0.12 * hits)
                decision = round(min(1.0, 0.25 + 0.2 * hits), 2)
                probs = {}
                escalate = conf < self.escalation_threshold
            else:
                if hits >= 2:
                    decision = valid_choices[0]
                    conf = min(0.95, 0.72 + 0.08 * hits)
                elif hits == 1:
                    decision = valid_choices[min(1, len(valid_choices) - 1)]
                    conf = 0.74
                else:
                    decision = valid_choices[-1]
                    conf = 0.62
                probs = {str(decision): round(conf, 4)}
                escalate = conf < self.escalation_threshold
            out_rows.append(
                TriageDecisionRecord(
                    row_id=rid,
                    mode=mode,
                    decision=decision,
                    answer=decision,
                    confidence=round(conf, 4),
                    jev_confidence=round(conf, 4),
                    backend=backend,
                    jev_backend=backend,
                    jev_model_version="offline_heuristic_v2",
                    jev_prompt_hash=prompt_hash,
                    escalate_to_system2=escalate,
                    escalated_to_system2=escalate,
                    probabilities=probs,
                )
            )
        return out_rows


__all__ = [
    "DEFAULT_LANG_TEMPERATURES",
    "BackendKind",
    "QuestionKind",
    "QuestionThresholdPolicy",
    "System1DecisionTriage",
    "TriageDecision",
    "TriageDecisionRecord",
    "TriageMode",
    "_temperature_scale_dist",
    "_temperature_scale_prob",
    "build_motherduck_prompt_jev_sql",
    "is_zone_b_private",
]
