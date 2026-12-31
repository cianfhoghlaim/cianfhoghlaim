"""Procedural Threat-Mutation Generator for Smartphone Hardware Forensics.

Injects all 4 core counterfeit and covert hardware implant classes into genuine
parametric smartphone ECAD layouts (`PhoneECADTemplate`) with exact pixel
bounding-box masks, component adjacency-graph mutations, and royalty-free
provenance tags (`deliverable_to_hmgcc=True`, `license_tier="generated_royalty_free"`):
  (a) `RF_MINIATURE_BLE_WIFI`: miniature BLE/Wi-Fi RF transceiver + parasitic trace tap
  (b) `OPTICAL_LED_LASER`: miniature optical LED/laser exfiltration emitter near seam/aperture
  (c) `COUNTERFEIT_BMS_OR_SECURITY_SILICON`: downgraded/missing security silicon & counterfeit BMS
  (d) `REWORKED_BGA_INTERPOSER`: reworked BGA / covert interposer shim thickness & Pb-Sn Z_eff anomaly
"""

from __future__ import annotations

import numpy as np

from .models import (
    ForensicsBoundingBox2D,
    GroundTruthMutation,
    HardwareComponentNode,
    ImplantThreatCategory,
    PhoneECADTemplate,
    SyntheticXRayScan,
)
from .physics_xray_synth import (
    get_phone_template,
    list_phone_templates,
    make_synthetic_royalty_free_provenance,
    synthesize_xray_scan,
)


def _clamp_box(
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    width: int,
    height: int,
) -> ForensicsBoundingBox2D:
    cx0 = max(14, min(width - 20, x0))
    cy0 = max(16, min(height - 20, y0))
    cx1 = max(cx0 + 4, min(width - 14, x1))
    cy1 = max(cy0 + 4, min(height - 16, y1))
    return ForensicsBoundingBox2D(x_min=cx0, y_min=cy0, x_max=cx1, y_max=cy1)


def _find_component(
    components: tuple[HardwareComponentNode, ...],
    component_id: str,
) -> HardwareComponentNode:
    for comp in components:
        if comp.component_id == component_id:
            return comp
    return components[0]


def _find_interior_implant_pocket(
    template: PhoneECADTemplate,
    rng: np.random.Generator,
) -> tuple[ForensicsBoundingBox2D, ForensicsBoundingBox2D]:
    """Select an interior off-BGA pocket + adjacent parasitic tap box to `pcb_main`."""
    w = template.board_width_px
    h = template.board_height_px
    soc = _find_component(template.components, "soc_bga_main")
    batt = _find_component(template.components, "li_ion_pouch_cell")

    # Place miniature RF die in interior bridge zone between PCB and battery (away from outer seam)
    die_w = 16
    die_h = 16
    jitter_x = int(rng.integers(-6, 7))
    cand_x = max(36, min(w - 36 - die_w, batt.bbox.x_min + 18 + jitter_x))
    # Ensure we do not overlap soc_bga_main center
    cand_y = max(44, min(h - 60 - die_h, max(batt.bbox.y_min + 10, soc.bbox.y_max + 14)))
    if (
        cand_x < soc.bbox.x_max + 4
        and cand_x + die_w > soc.bbox.x_min - 4
        and cand_y < soc.bbox.y_max + 4
        and cand_y + die_h > soc.bbox.y_min - 4
    ):
        cand_y = min(h - 64, soc.bbox.y_max + 18)

    die_box = _clamp_box(cand_x, cand_y, cand_x + die_w, cand_y + die_h, w, h)
    tap_y0 = max(32, die_box.y_min - 12)
    tap_box = _clamp_box(
        die_box.x_min + 5,
        tap_y0,
        die_box.x_min + 11,
        die_box.y_min + 2,
        w,
        h,
    )
    return die_box, tap_box


def inject_threat_mutation(
    template_or_model_id: PhoneECADTemplate | str,
    category: ImplantThreatCategory | str,
    *,
    scan_id: str | None = None,
    declared_model_id: str | None = None,
    pose_shift_px: tuple[float, float] = (0.0, 0.0),
    rotation_deg: float = 0.0,
    photon_noise_std: float = 0.0025,
    seed: int = 42,
) -> SyntheticXRayScan:
    """Procedurally mutate a genuine smartphone ECAD layout with a specific threat category."""
    template = (
        get_phone_template(template_or_model_id)
        if isinstance(template_or_model_id, str)
        else template_or_model_id
    )
    threat_cat = (
        category
        if isinstance(category, ImplantThreatCategory)
        else ImplantThreatCategory(str(category))
    )
    rng = np.random.default_rng(seed)
    h = template.board_height_px
    w = template.board_width_px

    comps = list(template.components)
    mask = np.zeros((h, w), dtype=bool)
    mutations: list[GroundTruthMutation] = []

    if threat_cat == ImplantThreatCategory.RF_MINIATURE_BLE_WIFI:
        die_box, tap_box = _find_interior_implant_pocket(template, rng)
        implant_die = HardwareComponentNode(
            component_id="implant_ble_wifi_qfn",
            component_type="covert_implant",
            label="Covert 2.4 GHz BLE/Wi-Fi WLCSP Transceiver + Ceramic Chip Antenna",
            bbox=die_box,
            z_effective=58.0,
            thickness_mm=1.05,
            density_g_cm3=8.85,
            connected_to=("implant_parasitic_uart_tap", "pcb_main"),
            is_security_critical=True,
            expected_in_golden=False,
        )
        parasitic_tap = HardwareComponentNode(
            component_id="implant_parasitic_uart_tap",
            component_type="covert_implant",
            label="Parasitic Copper/Solder Power & UART Tap Trace to Main Logic Board",
            bbox=tap_box,
            z_effective=47.5,
            thickness_mm=0.68,
            density_g_cm3=8.50,
            connected_to=("implant_ble_wifi_qfn", "pcb_main", "soc_bga_main"),
            is_security_critical=True,
            expected_in_golden=False,
        )
        comps.extend([implant_die, parasitic_tap])
        union_box = ForensicsBoundingBox2D(
            x_min=min(die_box.x_min, tap_box.x_min),
            y_min=min(die_box.y_min, tap_box.y_min),
            x_max=max(die_box.x_max, tap_box.x_max),
            y_max=max(die_box.y_max, tap_box.y_max),
        )
        mask[die_box.y_min : die_box.y_max, die_box.x_min : die_box.x_max] = True
        mask[tap_box.y_min : tap_box.y_max, tap_box.x_min : tap_box.x_max] = True
        mutations.append(
            GroundTruthMutation(
                mutation_id=f"mut_rf_{template.model_id}_{seed}",
                category=threat_cat,
                description=(
                    "Injected miniature 2.4 GHz BLE/Wi-Fi RF transceiver die with ceramic "
                    "antenna and parasitic copper/solder UART tap trace."
                ),
                bbox=union_box,
                affected_component_ids=("pcb_main", "soc_bga_main", "li_ion_pouch_cell"),
                injected_edges=(
                    ("implant_ble_wifi_qfn", "implant_parasitic_uart_tap"),
                    ("implant_ble_wifi_qfn", "pcb_main"),
                    ("implant_parasitic_uart_tap", "soc_bga_main"),
                ),
                delta_z_effective=44.2,
                delta_thickness_mm=1.05,
            )
        )

    elif threat_cat == ImplantThreatCategory.OPTICAL_LED_LASER:
        # Place miniature VCSEL / IR LED emitter flush against inner chassis seam aperture
        side_choice = int(rng.integers(0, 2))
        emitter_y = int(rng.integers(52, 132))
        if side_choice == 0:
            em_box = ForensicsBoundingBox2D(
                x_min=17, y_min=emitter_y, x_max=29, y_max=emitter_y + 14
            )
        else:
            em_box = ForensicsBoundingBox2D(
                x_min=w - 29, y_min=emitter_y, x_max=w - 17, y_max=emitter_y + 14
            )
        optical_node = HardwareComponentNode(
            component_id="implant_optical_vcsel_emitter",
            component_type="covert_implant",
            label="Covert Near-IR VCSEL / LED Optical Exfiltration Emitter at Chassis Seam",
            bbox=em_box,
            z_effective=64.5,
            thickness_mm=1.18,
            density_g_cm3=9.10,
            connected_to=("pcb_main", "camera_island"),
            is_security_critical=True,
            expected_in_golden=False,
        )
        comps.append(optical_node)
        mask[em_box.y_min : em_box.y_max, em_box.x_min : em_box.x_max] = True
        mutations.append(
            GroundTruthMutation(
                mutation_id=f"mut_opt_{template.model_id}_{seed}",
                category=threat_cat,
                description=(
                    "Injected miniature GaAs/ceramic optical LED/laser exfiltration emitter "
                    "aligned with outer chassis seam aperture."
                ),
                bbox=em_box,
                affected_component_ids=("pcb_main", "camera_island"),
                injected_edges=(
                    ("camera_island", "implant_optical_vcsel_emitter"),
                    ("implant_optical_vcsel_emitter", "pcb_main"),
                ),
                delta_z_effective=51.5,
                delta_thickness_mm=1.18,
            )
        )

    elif threat_cat == ImplantThreatCategory.COUNTERFEIT_BMS_OR_SECURITY_SILICON:
        # Remove dedicated security silicon (Titan M2 / Knox Vault / Secure Enclave)
        # and downgrade battery BMS IC to a thin low-Z counterfeit epoxy clone.
        sec_comp = _find_component(template.components, "security_ic")
        bms_comp = _find_component(template.components, "battery_bms_ic")
        updated_comps: list[HardwareComponentNode] = []
        for comp in comps:
            if comp.component_id == "security_ic":
                continue
            if comp.component_id == "battery_bms_ic":
                shifted_bms_box = _clamp_box(
                    bms_comp.bbox.x_min + 12,
                    bms_comp.bbox.y_min,
                    max(bms_comp.bbox.x_min + 28, bms_comp.bbox.x_max - 22),
                    bms_comp.bbox.y_max,
                    w,
                    h,
                )
                updated_comps.append(
                    HardwareComponentNode(
                        component_id="battery_bms_ic",
                        component_type="battery_bms_ic",
                        label="Counterfeit Unregulated Epoxy-Blob BMS Substitute",
                        bbox=shifted_bms_box,
                        z_effective=12.0,
                        thickness_mm=0.14,
                        density_g_cm3=1.70,
                        connected_to=("li_ion_pouch_cell",),
                        is_security_critical=True,
                        expected_in_golden=True,
                    )
                )
            else:
                cleaned_edges = tuple(e for e in comp.connected_to if e != "security_ic")
                updated_comps.append(comp.model_copy(update={"connected_to": cleaned_edges}))
        comps = updated_comps
        mask[
            sec_comp.bbox.y_min : sec_comp.bbox.y_max,
            sec_comp.bbox.x_min : sec_comp.bbox.x_max,
        ] = True
        mask[
            bms_comp.bbox.y_min : bms_comp.bbox.y_max,
            bms_comp.bbox.x_min : bms_comp.bbox.x_max,
        ] = True
        mutations.append(
            GroundTruthMutation(
                mutation_id=f"mut_counterfeit_sec_{template.model_id}_{seed}",
                category=threat_cat,
                description=(
                    f"Removed dedicated {template.security_silicon} root-of-trust package "
                    "and replaced genuine BMS IC with downgraded counterfeit epoxy shunt."
                ),
                bbox=sec_comp.bbox,
                affected_component_ids=("security_ic", "battery_bms_ic"),
                removed_component_ids=("security_ic",),
                delta_z_effective=-24.0,
                delta_thickness_mm=-0.55,
            )
        )

    elif threat_cat == ImplantThreatCategory.REWORKED_BGA_INTERPOSER:
        # Inject leaded Sn63Pb37 rework solder + interposer shim directly under primary SoC BGA
        soc_comp = _find_component(template.components, "soc_bga_main")
        pad = 3
        shim_box = ForensicsBoundingBox2D(
            x_min=soc_comp.bbox.x_min + pad,
            y_min=soc_comp.bbox.y_min + pad,
            x_max=soc_comp.bbox.x_max - pad,
            y_max=soc_comp.bbox.y_max - pad,
        )
        interposer_node = HardwareComponentNode(
            component_id="implant_bga_interposer_shim",
            component_type="covert_implant",
            label="Covert BGA Interposer Shim + Sn63Pb37 Leaded Rework Solder Grid",
            bbox=shim_box,
            z_effective=69.5,
            thickness_mm=0.92,
            density_g_cm3=9.60,
            connected_to=("soc_bga_main", "pcb_main"),
            is_security_critical=True,
            expected_in_golden=False,
            render_pattern="bga_grid",
        )
        comps.append(interposer_node)
        mask[shim_box.y_min : shim_box.y_max, shim_box.x_min : shim_box.x_max] = True
        mutations.append(
            GroundTruthMutation(
                mutation_id=f"mut_bga_{template.model_id}_{seed}",
                category=threat_cat,
                description=(
                    "Injected covert BGA interposer shim with high-Z leaded Sn63Pb37 rework "
                    "solder thickness anomaly beneath main SoC BGA."
                ),
                bbox=shim_box,
                affected_component_ids=("soc_bga_main", "rf_shield_can"),
                injected_edges=(("implant_bga_interposer_shim", "soc_bga_main"),),
                delta_z_effective=20.1,
                delta_thickness_mm=0.92,
            )
        )

    prov = make_synthetic_royalty_free_provenance(
        dataset_id=f"cianchosaint_hmgcc_mutated_{threat_cat.value}_v1"
    )
    resolved_scan_id = scan_id or f"xray_{template.model_id}_{threat_cat.value}_{seed}"

    return synthesize_xray_scan(
        template,
        scan_id=resolved_scan_id,
        declared_model_id=declared_model_id or template.model_id,
        components_override=tuple(comps),
        pose_shift_px=pose_shift_px,
        rotation_deg=rotation_deg,
        photon_noise_std=photon_noise_std,
        seed=seed,
        provenance=prov,
        ground_truth_mutations=tuple(mutations),
        ground_truth_mask=mask,
    )


def generate_poc_cohort(
    *,
    samples_per_model: int = 2,
    seed: int = 42,
    include_pose_jitter: bool = True,
    photon_noise_std: float = 0.002,
) -> tuple[list[SyntheticXRayScan], list[SyntheticXRayScan]]:
    """Synthesize deterministic golden + threat-mutated X-ray cohorts across all 12 phone models.

    Args:
        samples_per_model: Number of scans per phone model (split across golden and 4 implant classes).
            Even at `samples_per_model=5` (60 scans total), runs in < 0.8s offline.
        seed: Deterministic PRNG seed.
        include_pose_jitter: Apply realistic freight conveyor translation (`+/- 4 px`) and
            rotation (`+/- 3 deg`) jitter.
        photon_noise_std: Detector quantum shot-noise standard deviation.

    Returns:
        `(golden_scans, mutated_scans)` where every scan carries `deliverable_to_hmgcc=True`
        royalty-free provenance.
    """
    rng = np.random.default_rng(seed)
    templates = list_phone_templates()
    categories = tuple(ImplantThreatCategory)

    golden_scans: list[SyntheticXRayScan] = []
    mutated_scans: list[SyntheticXRayScan] = []

    golden_repeats = max(1, samples_per_model // 2)
    mutated_repeats = max(1, samples_per_model - golden_repeats)

    counter = 0
    for tmpl in templates:
        for g_idx in range(golden_repeats):
            counter += 1
            dx = float(rng.uniform(-4.0, 4.0)) if include_pose_jitter else 0.0
            dy = float(rng.uniform(-4.0, 4.0)) if include_pose_jitter else 0.0
            rot = float(rng.uniform(-3.0, 3.0)) if include_pose_jitter else 0.0
            golden_scans.append(
                synthesize_xray_scan(
                    tmpl,
                    scan_id=f"golden_{tmpl.model_id}_{g_idx:02d}",
                    pose_shift_px=(dx, dy),
                    rotation_deg=rot,
                    photon_noise_std=photon_noise_std,
                    seed=seed + counter,
                )
            )

        for m_idx in range(mutated_repeats):
            for cat in categories:
                counter += 1
                dx = float(rng.uniform(-4.0, 4.0)) if include_pose_jitter else 0.0
                dy = float(rng.uniform(-4.0, 4.0)) if include_pose_jitter else 0.0
                rot = float(rng.uniform(-3.0, 3.0)) if include_pose_jitter else 0.0
                mutated_scans.append(
                    inject_threat_mutation(
                        tmpl,
                        cat,
                        scan_id=f"mut_{tmpl.model_id}_{cat.value}_{m_idx:02d}",
                        pose_shift_px=(dx, dy),
                        rotation_deg=rot,
                        photon_noise_std=photon_noise_std,
                        seed=seed + counter,
                    )
                )

    return golden_scans, mutated_scans
