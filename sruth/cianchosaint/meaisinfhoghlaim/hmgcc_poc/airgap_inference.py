"""Air-Gapped Zone B Forensics Inference Wrapper (`airgap_inference.py`).

Enforces `ClearanceScope` (`INTERNAL` / `RESTRICTED` fail-closed zero cloud egress)
using `sruth.cianchosaint.agents.cianchosaint.security`:
  - Any attempt to pass an external cloud endpoint (OpenAI, Google AI Studio,
    Vertex AI, Anthropic, external HTTPS hosts) or a non-Gemma-4 cloud model ID
    in `INTERNAL` or `RESTRICTED` scope immediately raises `ClearanceViolationError`
    before any network socket is opened.
  - When local Tier-3 Unsloth Studio Gemma 4 (`http://localhost:8888/v1`) is
    reachable, queries it via loopback OpenAI-compatible JSON completion to
    enrich the structured forensic explanation.
  - When `:8888` is offline (standard CI / air-gapped edge laptop without daemon),
    gracefully falls back to deterministic structured report synthesis in < 1 ms
    for 100% offline execution.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

from sruth.cianchosaint.agents.cianchosaint.security import (
    ClearanceScope,
    ClearanceViolationError,
    clearance_context,
    get_clearance_policy,
    is_local_unsloth_endpoint,
    normalize_clearance_scope,
    validate_model_for_clearance,
)

from .models import (
    AirgappedInspectionReport,
    SyntheticXRayScan,
    VerificationArtifacts,
    XRayInspectionVerdict,
)
from .topological_verifier import MacroTopologicalVerifier

DEFAULT_LOCAL_UNSLOTH_URL = "http://localhost:8888/v1"
DEFAULT_LOCAL_GEMMA4_MODEL = "gemma-4-e4b"


def synthesize_deterministic_forensic_narrative(verdict: XRayInspectionVerdict) -> str:
    """Synthesize a grounded, non-hallucinating operator report from topological telemetry."""
    lines: list[str] = [
        f"[OFFICIAL // AIR-GAPPED INSPECTION REPORT] Scan ID: {verdict.scan_id}",
        (
            f"1. Make/Model Identification: Predicted '{verdict.predicted_make_model}' "
            f"({verdict.predicted_manufacturer}) at {verdict.make_model_confidence:.1%} confidence "
            f"(Declared Manifest: '{verdict.declared_make_model}', Match={verdict.make_model_match})."
        ),
        (
            f"2. Screening Disposition: {verdict.disposition.value} "
            f"(Overall Confidence={verdict.overall_confidence:.1%}, "
            f"Anomaly Score={verdict.anomaly_score:.3f}, "
            f"Graph Edit Distance={verdict.topological_graph_edit_distance})."
        ),
    ]
    if not verdict.findings and verdict.make_model_match:
        lines.append(
            "3. Physical & Topological Verification: Dual-energy Beer-Lambert attenuation and "
            "Z-effective spatial profiles across battery pouch, BMS IC, main PCB, RF shield can, "
            "security silicon, and camera module conform to golden OEM ECAD baseline. Clear to release."
        )
    else:
        if not verdict.make_model_match:
            lines.append(
                "3. Manifest Spoofing Alert: Internal PCB, battery, and camera macro-topology "
                f"contradict declared '{verdict.declared_make_model}' manifest — consistent with "
                "counterfeit housing / ODM board substitution."
            )
        for idx, finding in enumerate(verdict.findings, start=1):
            b = finding.bbox
            lines.append(
                f"   Finding {idx} [{finding.severity} / {finding.category.value}]: "
                f"bbox=({b.x_min},{b.y_min})-({b.x_max},{b.y_max}), "
                f"confidence={finding.confidence:.1%}, "
                f"delta_tau={finding.mean_residual_attenuation:+.3f}, "
                f"peak_delta_Z={finding.peak_z_effective_delta:+.1f}. {finding.rationale}"
            )
        lines.append(
            "4. Operator Action: Hold parcel for physical secondary inspection; review crimson "
            "bounding-box heatmap overlay and log event to Stroom OFFICIAL audit trail."
        )
    lines.append(
        f"5. Provenance & Governance: tier={verdict.provenance.license_tier.value}, "
        f"deliverable_to_hmgcc={verdict.provenance.deliverable_to_hmgcc}, "
        f"scope={verdict.clearance_scope}."
    )
    return "\n".join(lines)


class AirgappedForensicsInterpreter:
    """Zone-B air-gapped inspection engine enforcing `ClearanceScope` zero cloud egress."""

    def __init__(
        self,
        *,
        clearance_scope: ClearanceScope | str = ClearanceScope.INTERNAL,
        base_url: str | None = None,
        model_id: str = DEFAULT_LOCAL_GEMMA4_MODEL,
        verifier: MacroTopologicalVerifier | None = None,
        probe_timeout_seconds: float = 0.12,
    ) -> None:
        self.clearance_scope = normalize_clearance_scope(clearance_scope)
        self.base_url = base_url or os.getenv("UNSLOTH_BASE_URL", DEFAULT_LOCAL_UNSLOTH_URL)
        self.model_id = model_id
        self.verifier = verifier or MacroTopologicalVerifier()
        self.probe_timeout_seconds = probe_timeout_seconds

        # Fail-closed validation at construction time!
        self._enforce_egress_guard(
            scope=self.clearance_scope,
            target_url=self.base_url,
            target_model=self.model_id,
        )

    @staticmethod
    def _enforce_egress_guard(
        *,
        scope: ClearanceScope,
        target_url: str,
        target_model: str,
    ) -> None:
        """Raise `ClearanceViolationError` fail-closed if scope is INTERNAL/RESTRICTED and target is non-local."""
        if scope in (ClearanceScope.INTERNAL, ClearanceScope.RESTRICTED):
            if not is_local_unsloth_endpoint(target_url):
                msg = (
                    f"ClearanceScope.{scope.name} strictly forbids external cloud egress to {target_url!r}. "
                    "Air-gapped HMGCC hardware forensics must target local Tier-3 Unsloth Studio Gemma 4 (:8888)."
                )
                raise ClearanceViolationError(msg)
            validate_model_for_clearance(target_model, scope, base_url=target_url)

    def _query_local_gemma4(
        self,
        verdict: XRayInspectionVerdict,
    ) -> tuple[str | None, str | None]:
        """Query local Unsloth Studio Gemma 4 on `:8888/v1/chat/completions` if reachable."""
        self._enforce_egress_guard(
            scope=self.clearance_scope,
            target_url=self.base_url,
            target_model=self.model_id,
        )
        endpoint = self.base_url.rstrip("/") + "/chat/completions"
        self._enforce_egress_guard(
            scope=self.clearance_scope,
            target_url=endpoint,
            target_model=self.model_id,
        )
        payload = {
            "model": self.model_id,
            "temperature": 0.1,
            "max_tokens": 280,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are an air-gapped OFFICIAL UK customs & hardware forensics assistant. "
                        "Summarize the structured X-ray inspection telemetry factually in 4 concise bullet points "
                        "without inventing unmeasured micro-component details."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(verdict.model_dump(mode="json"), indent=2),
                },
            ],
        }
        req = urllib.request.Request(  # noqa: S310 - strictly guarded by is_local_unsloth_endpoint above
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {os.getenv('UNSLOTH_API_KEY', 'local-unsloth')}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=max(0.12, self.probe_timeout_seconds)) as resp:  # noqa: S310
                body = json.loads(resp.read().decode("utf-8"))
                choices = body.get("choices") or []
                if choices:
                    content = (choices[0].get("message") or {}).get("content")
                    if isinstance(content, str) and content.strip():
                        return (content.strip(), None)
                return (None, "Local Unsloth Studio returned empty completion; used deterministic fallback.")
        except (OSError, urllib.error.URLError, ValueError) as exc:
            return (None, f"Local Unsloth Studio request failed ({exc}); used deterministic fallback.")

    def inspect_scan(
        self,
        scan: SyntheticXRayScan,
        *,
        declared_model_id: str | None = None,
        attempt_local_llm: bool = True,
        override_scope: ClearanceScope | str | None = None,
        override_base_url: str | None = None,
        override_model_id: str | None = None,
    ) -> tuple[AirgappedInspectionReport, VerificationArtifacts]:
        """Run full air-gapped topological verification + optional local Gemma 4 narrative synthesis."""
        active_scope = (
            normalize_clearance_scope(override_scope)
            if override_scope is not None
            else self.clearance_scope
        )
        target_url = override_base_url if override_base_url is not None else self.base_url
        target_model = override_model_id if override_model_id is not None else self.model_id

        # Fail-closed RBAC & zero-cloud-egress check BEFORE any processing or I/O
        self._enforce_egress_guard(
            scope=active_scope,
            target_url=target_url,
            target_model=target_model,
        )

        with clearance_context(active_scope):
            policy = get_clearance_policy(
                active_scope,
                role="fast",
                unsloth_base_url=target_url,
            )
            artifacts = self.verifier.verify_scan(
                scan,
                declared_model_id=declared_model_id,
                clearance_scope=active_scope.value,
            )
            verdict = artifacts.verdict

            used_live_llm = False
            fallback_reason: str | None = None
            narrative: str | None = None

            if attempt_local_llm:
                temp_interpreter = (
                    self
                    if (
                        active_scope == self.clearance_scope
                        and target_url == self.base_url
                        and target_model == self.model_id
                    )
                    else AirgappedForensicsInterpreter(
                        clearance_scope=active_scope,
                        base_url=target_url,
                        model_id=target_model,
                        verifier=self.verifier,
                        probe_timeout_seconds=self.probe_timeout_seconds,
                    )
                )
                narrative, fallback_reason = temp_interpreter._query_local_gemma4(verdict)
                if narrative is not None:
                    used_live_llm = True
                    verdict = verdict.model_copy(
                        update={"inference_backend": f"local_unsloth_{target_model}"}
                    )
                    artifacts = VerificationArtifacts(
                        verdict=verdict,
                        residual_heatmap=artifacts.residual_heatmap,
                        z_effective_delta_map=artifacts.z_effective_delta_map,
                        anomaly_saliency_map=artifacts.anomaly_saliency_map,
                        annotated_overlay_rgb=artifacts.annotated_overlay_rgb,
                        observed_components=artifacts.observed_components,
                        observed_edges=artifacts.observed_edges,
                    )
            else:
                fallback_reason = "attempt_local_llm=False (pure deterministic offline mode)."

            if narrative is None:
                narrative = synthesize_deterministic_forensic_narrative(verdict)

            report = AirgappedInspectionReport(
                verdict=verdict,
                analyst_narrative=narrative,
                clearance_scope=active_scope.value,
                allow_cloud_egress=policy.allow_cloud_egress,
                target_endpoint=target_url,
                selected_model=target_model,
                used_live_local_gemma4=used_live_llm,
                fallback_reason=fallback_reason,
                metadata={
                    "policy_allowed_models": list(policy.allowed_models),
                    "zero_cloud_egress_enforced": not policy.allow_cloud_egress,
                },
            )
            return (report, artifacts)


def run_airgapped_inspection(
    scan: SyntheticXRayScan,
    *,
    declared_model_id: str | None = None,
    clearance_scope: ClearanceScope | str = ClearanceScope.INTERNAL,
    base_url: str | None = None,
    model_id: str = DEFAULT_LOCAL_GEMMA4_MODEL,
    attempt_local_llm: bool = True,
    **kwargs: Any,
) -> tuple[AirgappedInspectionReport, VerificationArtifacts]:
    """Convenience entrypoint for single-call air-gapped X-ray verification."""
    interpreter = AirgappedForensicsInterpreter(
        clearance_scope=clearance_scope,
        base_url=base_url,
        model_id=model_id,
        **kwargs,
    )
    return interpreter.inspect_scan(
        scan,
        declared_model_id=declared_model_id,
        attempt_local_llm=attempt_local_llm,
    )
