"""Typed domain models for the HMGCC Co-Creation Condensed Proof-of-Concept Core Engine.

Mirrors the Pydantic v2 schema contracts in
`schemas_src/sruth/cianchosaint/processing/hmgcc_hardware_forensics.py`
(`HardwareComponentNode`, `CovertImplantFinding`, `XRayInspectionVerdict`,
`DatasetProvenanceAttestation`, `TwelveWeekReadinessScorecard`) while holding
in-memory NumPy arrays for multi-energy Beer-Lambert X-ray transmission maps,
residual heatmaps, and annotated visual overlays.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

import numpy as np
from pydantic import BaseModel, ConfigDict, Field


class ImplantThreatCategory(StrEnum):
    """Canonical counterfeit & covert hardware implant categories."""

    RF_MINIATURE_BLE_WIFI = "rf_miniature_ble_wifi_implant"
    OPTICAL_LED_LASER = "optical_led_laser_implant"
    COUNTERFEIT_BMS_OR_SECURITY_SILICON = "counterfeit_bms_or_security_silicon"
    REWORKED_BGA_INTERPOSER = "reworked_bga_interposer_shim"


class XRayLicenseTier(StrEnum):
    """Strict Cranfield / HMGCC Co-Creation dataset IP separation tiers."""

    GENERATED_ROYALTY_FREE = "generated_royalty_free"
    PERMISSIVE_ROYALTY_FREE = "permissive_royalty_free"
    BENCHMARK_ONLY = "benchmark_only"
    PROPRIETARY_SHOWCASE = "proprietary_showcase"


class InspectionDisposition(StrEnum):
    """Customs & security operator screening disposition."""

    GENUINE_PASS = "GENUINE_PASS"
    SUSPICIOUS_COUNTERFEIT = "SUSPICIOUS_COUNTERFEIT"
    COVERT_IMPLANT_DETECTED = "COVERT_IMPLANT_DETECTED"
    MODEL_MISMATCH_COUNTERFEIT = "MODEL_MISMATCH_COUNTERFEIT"


class DeviceSegment(StrEnum):
    """Handset market tier (HMGCC brief requires representative flagship + mid-range mix)."""

    FLAGSHIP = "flagship"
    MID_RANGE = "mid_range"


class SupportedImageFormat(StrEnum):
    """Scanner & freight image formats required by the HMGCC Counterfeit Phone Finder brief."""

    HIF = "HIF"
    JPEG = "JPEG"
    TIFF = "TIFF"
    BMP = "BMP"
    PNG = "PNG"


class NonDeliverableDatasetError(ValueError):
    """Raised when a non-royalty-free / benchmark-only asset is exported for HMGCC handover."""


class ForensicsBoundingBox2D(BaseModel):
    """2D pixel bounding box `[x_min, y_min, x_max, y_max)` in registered board coordinates."""

    model_config = ConfigDict(frozen=True)

    x_min: int = Field(ge=0)
    y_min: int = Field(ge=0)
    x_max: int = Field(gt=0)
    y_max: int = Field(gt=0)

    @property
    def width(self) -> int:
        return max(0, self.x_max - self.x_min)

    @property
    def height(self) -> int:
        return max(0, self.y_max - self.y_min)

    @property
    def area(self) -> int:
        return self.width * self.height

    @property
    def center(self) -> tuple[float, float]:
        return ((self.x_min + self.x_max) * 0.5, (self.y_min + self.y_max) * 0.5)

    def iou(self, other: ForensicsBoundingBox2D) -> float:
        """Compute Intersection-over-Union (IoU) with `other`."""
        ix0 = max(self.x_min, other.x_min)
        iy0 = max(self.y_min, other.y_min)
        ix1 = min(self.x_max, other.x_max)
        iy1 = min(self.y_max, other.y_max)
        inter = max(0, ix1 - ix0) * max(0, iy1 - iy0)
        if inter == 0:
            return 0.0
        union = self.area + other.area - inter
        return float(inter) / float(max(union, 1))


class HardwareComponentNode(BaseModel):
    """Macro-component node in a smartphone PCB / chassis ECAD topology graph."""

    model_config = ConfigDict(frozen=True)

    component_id: str
    component_type: str
    label: str
    bbox: ForensicsBoundingBox2D
    z_effective: float = Field(gt=0.0, le=92.0)
    thickness_mm: float = Field(ge=0.0, le=25.0)
    density_g_cm3: float = Field(gt=0.0, le=25.0)
    connected_to: tuple[str, ...] = ()
    is_security_critical: bool = False
    expected_in_golden: bool = True
    render_pattern: str = "solid"


class DatasetProvenanceAttestation(BaseModel):
    """IP provenance & royalty-free handover eligibility attestation."""

    model_config = ConfigDict(frozen=True)

    dataset_id: str
    asset_class_id: str
    license_tier: XRayLicenseTier
    deliverable_to_hmgcc: bool
    royalty_free_authority_grant: bool
    source_description: str
    cranfield_ip_clause_compliant: bool
    rejection_reason: str | None = None


class PhoneECADTemplate(BaseModel):
    """Permissive parametric ECAD layout template for a genuine smartphone model."""

    model_config = ConfigDict(frozen=True)

    model_id: str
    manufacturer: str
    display_name: str
    segment: DeviceSegment
    security_silicon: str
    board_width_px: int = 192
    board_height_px: int = 384
    substrate_thickness_mm: float = 0.85
    chassis_thickness_mm: float = 0.60
    components: tuple[HardwareComponentNode, ...]
    provenance: DatasetProvenanceAttestation

    def adjacency_edges(self) -> tuple[tuple[str, str], ...]:
        """Return sorted undirected macro-topological edges `(u, v)` with `u <= v`."""
        edges: set[tuple[str, str]] = set()
        valid_ids = {c.component_id for c in self.components}
        for comp in self.components:
            for dst in comp.connected_to:
                if dst in valid_ids and dst != comp.component_id:
                    u, v = sorted((comp.component_id, dst))
                    edges.add((u, v))
        return tuple(sorted(edges))


class GroundTruthMutation(BaseModel):
    """Exact ground-truth metadata for a procedurally injected threat or counterfeit mutation."""

    model_config = ConfigDict(frozen=True)

    mutation_id: str
    category: ImplantThreatCategory
    description: str
    bbox: ForensicsBoundingBox2D
    affected_component_ids: tuple[str, ...] = ()
    injected_edges: tuple[tuple[str, str], ...] = ()
    removed_component_ids: tuple[str, ...] = ()
    delta_z_effective: float = 0.0
    delta_thickness_mm: float = 0.0


class CovertImplantFinding(BaseModel):
    """Attributed anomaly finding produced by the Macro-Topological X-Ray Verifier."""

    model_config = ConfigDict(frozen=True)

    finding_id: str
    category: ImplantThreatCategory
    severity: str
    confidence: float = Field(ge=0.0, le=1.0)
    bbox: ForensicsBoundingBox2D
    mean_residual_attenuation: float
    peak_z_effective_delta: float
    affected_components: tuple[str, ...] = ()
    anomalous_graph_edges: tuple[str, ...] = ()
    rationale: str


class XRayInspectionVerdict(BaseModel):
    """Structured inspection verdict aligned with Pydantic v2 `XRayInspectionVerdict`."""

    model_config = ConfigDict(frozen=True)

    scan_id: str
    declared_make_model: str
    predicted_make_model: str
    predicted_manufacturer: str
    make_model_confidence: float = Field(ge=0.0, le=1.0)
    make_model_match: bool
    is_anomalous: bool
    disposition: InspectionDisposition
    overall_confidence: float = Field(ge=0.0, le=1.0)
    anomaly_score: float = Field(ge=0.0, le=1.0)
    registration_shift_px: tuple[float, float] = (0.0, 0.0)
    registration_rotation_deg: float = 0.0
    topological_graph_edit_distance: int = Field(ge=0)
    findings: tuple[CovertImplantFinding, ...] = ()
    visual_explanation_summary: str
    provenance: DatasetProvenanceAttestation
    clearance_scope: str = "internal"
    inference_backend: str = "deterministic_offline_topological_v1"
    latency_ms: float = Field(ge=0.0, default=0.0)
    osint_ceiling_enforced: bool = True
    licence_posture: str = (
        "ADR-004 Option C Royalty-Free Authority Dataset Licence / BUSL-1.1 v2 Platform"
    )
    analyst_review_required: bool = True


class TwelveWeekSprintMilestone(BaseModel):
    """4-week Agile sprint milestone mapping PoC modules to TRL 5/6 contract deliverables."""

    model_config = ConfigDict(frozen=True)

    sprint_number: int = Field(ge=1, le=3)
    weeks_label: str
    poc_module_origin: str
    target_trl: int = Field(ge=1, le=9)
    deliverables: tuple[str, ...]
    acceptance_metric: str


class TwelveWeekReadinessScorecard(BaseModel):
    """12-Week Conversion Readiness Scorecard for HMGCC Co-Creation Stage 1 & Stage 2."""

    model_config = ConfigDict(frozen=True)

    challenge_title: str = "Counterfeit phone finder"
    stage1_deadline: str = "2027-01-14"
    stage2_deadline: str = "2027-02-04"
    budget_cap_gbp: int = 60000
    current_poc_trl: int = 4
    target_12week_trl: int = 6
    supported_phone_models_count: int
    supported_manufacturers_count: int
    supported_image_formats: tuple[str, ...]
    validation_classification_accuracy: float = Field(ge=0.0, le=1.0)
    implant_detection_f1: float = Field(ge=0.0, le=1.0)
    mean_scan_latency_ms: float = Field(ge=0.0)
    airgap_zero_cloud_egress_verified: bool
    royalty_free_dataset_handover_verified: bool
    zero_redevelopment_model_onboarding: bool = True
    sprint_milestones: tuple[TwelveWeekSprintMilestone, ...]
    osint_ceiling_enforced: bool = True
    licence_posture: str = (
        "Exclusive Provider IP + Non-Exclusive Royalty-Free Authority Licence (HMGCC/Cranfield)"
    )
    analyst_review_required: bool = True


@dataclass(frozen=True)
class SyntheticXRayScan:
    """Multi-energy synthetic Beer-Lambert smartphone X-ray scan + ECAD ground truth."""

    scan_id: str
    model_id: str
    declared_model_id: str
    manufacturer: str
    segment: DeviceSegment
    low_energy_transmission: np.ndarray
    high_energy_transmission: np.ndarray
    optical_density_low: np.ndarray
    optical_density_high: np.ndarray
    z_effective_map: np.ndarray
    components: tuple[HardwareComponentNode, ...]
    adjacency_edges: tuple[tuple[str, str], ...]
    provenance: DatasetProvenanceAttestation
    applied_pose_shift_px: tuple[float, float] = (0.0, 0.0)
    applied_rotation_deg: float = 0.0
    ground_truth_mutations: tuple[GroundTruthMutation, ...] = ()
    ground_truth_mask: np.ndarray = field(
        default_factory=lambda: np.zeros((384, 192), dtype=bool)
    )

    @property
    def is_ground_truth_anomalous(self) -> bool:
        return bool(self.ground_truth_mutations) or (self.model_id != self.declared_model_id)

    def to_uint8_radiograph(self) -> np.ndarray:
        """Convert dual-energy transmission into an 8-bit grayscale radiograph `[H, W]`."""
        blended = 0.65 * self.low_energy_transmission + 0.35 * self.high_energy_transmission
        clipped = np.clip(blended, 0.0, 1.0)
        return np.round(clipped * 255.0).astype(np.uint8)


@dataclass(frozen=True)
class VerificationArtifacts:
    """Full output bundle from `MacroTopologicalVerifier.verify_scan`."""

    verdict: XRayInspectionVerdict
    residual_heatmap: np.ndarray
    z_effective_delta_map: np.ndarray
    anomaly_saliency_map: np.ndarray
    annotated_overlay_rgb: np.ndarray
    observed_components: tuple[HardwareComponentNode, ...]
    observed_edges: tuple[tuple[str, str], ...]


class PoCBenchmarkReport(BaseModel):
    """Empirical benchmark metrics across golden + mutated threat cohorts."""

    model_config = ConfigDict(frozen=True)

    total_scans: int
    golden_scans: int
    mutated_scans: int
    true_positives: int
    true_negatives: int
    false_positives: int
    false_negatives: int
    precision: float = Field(ge=0.0, le=1.0)
    recall: float = Field(ge=0.0, le=1.0)
    f1_score: float = Field(ge=0.0, le=1.0)
    false_positive_rate: float = Field(ge=0.0, le=1.0)
    make_model_accuracy: float = Field(ge=0.0, le=1.0)
    mean_bbox_iou: float = Field(ge=0.0, le=1.0)
    mean_latency_ms: float = Field(ge=0.0)
    p95_latency_ms: float = Field(ge=0.0)
    total_runtime_seconds: float = Field(ge=0.0)
    memory_footprint_mb: float = Field(ge=0.0)
    royalty_free_attestation_passed: bool
    per_category_recall: dict[str, float]
    supported_models: tuple[str, ...]
    supported_manufacturers: tuple[str, ...]


class AirgappedInspectionReport(BaseModel):
    """Air-gapped Zone B narrative + verdict output enforcing `ClearanceScope`."""

    model_config = ConfigDict(frozen=True)

    verdict: XRayInspectionVerdict
    analyst_narrative: str
    clearance_scope: str
    allow_cloud_egress: bool
    target_endpoint: str
    selected_model: str
    used_live_local_gemma4: bool
    fallback_reason: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
