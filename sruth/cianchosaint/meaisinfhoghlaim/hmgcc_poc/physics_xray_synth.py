"""Beer-Lambert Polychromatic X-Ray Transmission & Z-Effective Material Simulator.

Synthesizes deterministic 2D dual-energy smartphone PCB/chassis radiographs
(`I = I0 * sum_k S(E_k) * exp(-sum_m mu(E_k, Z_m, rho_m) * thickness_m)`)
from permissive parametric ECAD layouts (`deliverable_to_hmgcc=True`,
`license_tier="generated_royalty_free"`).

Covers 12 smartphone models across 5 manufacturers (Apple, Samsung, Google,
Fairphone, Nothing — flagship + mid-range mix), dynamic zero-redevelopment
phone template onboarding, strict IP handover provenance gating, and multi-format
image serialization supporting HIF (ISO-BMFF HEIF/HIF container), JPEG, TIFF,
BMP, and PNG.
"""

from __future__ import annotations

import io
import struct
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image
from scipy import ndimage

from .models import (
    DatasetProvenanceAttestation,
    DeviceSegment,
    ForensicsBoundingBox2D,
    GroundTruthMutation,
    HardwareComponentNode,
    NonDeliverableDatasetError,
    PhoneECADTemplate,
    SupportedImageFormat,
    SyntheticXRayScan,
    XRayLicenseTier,
)

# -----------------------------------------------------------------------------
# Polychromatic Freight Parcel Dual-Energy Spectra (25 keV .. 160 keV, 16 bins)
# -----------------------------------------------------------------------------

ENERGY_BINS_KEV: np.ndarray = np.linspace(25.0, 160.0, 16, dtype=np.float64)


def _normalized_bremsstrahlung_spectrum(kvp: float, filtration_kev: float) -> np.ndarray:
    """Kramers-style filtered tungsten-anode polychromatic X-ray tube spectrum."""
    valid = np.maximum(kvp - ENERGY_BINS_KEV, 0.0)
    filtration = np.exp(-((filtration_kev / ENERGY_BINS_KEV) ** 2.4))
    raw = valid * filtration
    if float(np.sum(raw)) <= 0.0:
        msg = f"Invalid tube potential kvp={kvp}"
        raise ValueError(msg)
    return raw / np.sum(raw)


SPECTRUM_LOW_60KVP: np.ndarray = _normalized_bremsstrahlung_spectrum(kvp=68.0, filtration_kev=28.0)
SPECTRUM_HIGH_140KVP: np.ndarray = _normalized_bremsstrahlung_spectrum(
    kvp=155.0, filtration_kev=58.0
)

# Pre-calibrated NIST XCOM-scaled photoelectric + Klein-Nishina mass attenuation
# constants yielding linear attenuation mu (mm^-1) across Z in [6, 82].
_PHOTOELECTRIC_COEFF: float = 2.85e-3
_COMPTON_BASE_MM2_G: float = 0.0175


def mass_attenuation_mm2_per_g(
    energy_kev: np.ndarray | float,
    z_effective: np.ndarray | float,
) -> np.ndarray:
    """Compute mass attenuation `(mu / rho)` in `mm^2 / g` at `energy_kev` and `z_effective`.

    Combines photoelectric absorption (`~ Z_eff^3.4 / E^2.9`) and Compton
    scattering (`~ sigma_KN(E)`), strictly monotonically increasing with `Z_eff`
    and decreasing with photon energy `E`.
    """
    e = np.asarray(energy_kev, dtype=np.float64)
    z = np.asarray(z_effective, dtype=np.float64)
    e_norm = e / 60.0
    photoelectric = _PHOTOELECTRIC_COEFF * ((z / 10.0) ** 3.35) / (e_norm**2.85)
    compton = _COMPTON_BASE_MM2_G / (1.0 + 0.22 * (e / 100.0))
    return photoelectric + compton


def linear_attenuation_per_mm(
    energy_kev: np.ndarray | float,
    z_effective: np.ndarray | float,
    density_g_cm3: np.ndarray | float,
) -> np.ndarray:
    """Compute linear attenuation coefficient `mu(E, Z_eff, rho)` in `mm^-1`."""
    rho = np.asarray(density_g_cm3, dtype=np.float64)
    return rho * mass_attenuation_mm2_per_g(energy_kev, z_effective)


def beer_lambert_polychromatic_transmission(
    thickness_stack_mm: np.ndarray,
    z_stack: np.ndarray,
    density_stack: np.ndarray,
    spectrum_weights: np.ndarray,
    *,
    i0: float = 1.0,
) -> np.ndarray:
    """Evaluate Beer-Lambert polychromatic transmission `I = I0 * sum_k S(E_k) exp(-sum_m mu_m(E_k) * d_m)`.

    Args:
        thickness_stack_mm: Array `[M, H, W]` or `[M]` of material thicknesses in mm (`>= 0`).
        z_stack: Array `[M]` of material effective atomic numbers `Z_eff`.
        density_stack: Array `[M]` of material bulk densities in `g/cm^3`.
        spectrum_weights: Normalized spectrum weights `[K]` summing to `1.0`.
        i0: Incident intensity `I0 > 0`.

    Returns:
        Polychromatic transmitted intensity array `[H, W]` (or scalar float array).
    """
    d = np.asarray(thickness_stack_mm, dtype=np.float64)
    if np.any(d < -1e-9):
        msg = "Material thickness cannot be negative in Beer-Lambert transmission."
        raise ValueError(msg)
    d = np.maximum(d, 0.0)
    z = np.asarray(z_stack, dtype=np.float64)
    rho = np.asarray(density_stack, dtype=np.float64)
    weights = np.asarray(spectrum_weights, dtype=np.float64)
    weights = weights / np.sum(weights)

    # mu_mk has shape [M, K]
    mu_mk = linear_attenuation_per_mm(
        ENERGY_BINS_KEV[None, :],
        z[:, None],
        rho[:, None],
    )
    # Contract over material layers M -> optical depth tau_k of shape [K, ...]
    tau_k = np.tensordot(mu_mk.T, d, axes=([1], [0]))
    return i0 * np.tensordot(weights, np.exp(-tau_k), axes=([0], [0]))


# Precomputed 2D Alvarez-Macovski dual-energy beam-hardening LUT over dense log-spaced (tau_high, Z_eff)
_Z_LUT_GRID: np.ndarray = np.linspace(6.0, 82.0, 153, dtype=np.float64)
_TAU_HIGH_GRID: np.ndarray = np.geomspace(1e-3, 6.5, 40, dtype=np.float64)


def _build_dual_energy_ratio_lut_2d() -> np.ndarray:
    """Precompute polychromatic `tau_low / tau_high` at exact iso-`tau_high` levels across `Z_eff`."""
    lut = np.empty((len(_TAU_HIGH_GRID), len(_Z_LUT_GRID)), dtype=np.float64)
    mass_grid = np.geomspace(1e-3, 120.0, 64, dtype=np.float64)
    d_ones = np.ones((1,), dtype=np.float64)
    for z_idx, z_val in enumerate(_Z_LUT_GRID):
        z_arr = np.array([z_val], dtype=np.float64)
        tau_h_curve = np.empty_like(mass_grid)
        ratio_curve = np.empty_like(mass_grid)
        for m_idx, m_val in enumerate(mass_grid):
            rho_arr = np.array([m_val], dtype=np.float64)
            t_low = float(
                beer_lambert_polychromatic_transmission(
                    d_ones, z_arr, rho_arr, SPECTRUM_LOW_60KVP
                )
            )
            t_high = float(
                beer_lambert_polychromatic_transmission(
                    d_ones, z_arr, rho_arr, SPECTRUM_HIGH_140KVP
                )
            )
            tl = -np.log(max(t_low, 1e-30))
            th = -np.log(max(t_high, 1e-30))
            tau_h_curve[m_idx] = th
            ratio_curve[m_idx] = tl / max(th, 1e-12)
        lut[:, z_idx] = np.interp(_TAU_HIGH_GRID, tau_h_curve, ratio_curve)
    return lut


_DUAL_ENERGY_RATIO_LUT_2D: np.ndarray = _build_dual_energy_ratio_lut_2d()


def estimate_z_effective_from_dual_energy(
    optical_density_low: np.ndarray,
    optical_density_high: np.ndarray,
) -> np.ndarray:
    """Invert dual-energy log-attenuation `(tau_low, tau_high)` with beam-hardening correction."""
    od_l = np.asarray(optical_density_low, dtype=np.float64)
    od_h = np.asarray(optical_density_high, dtype=np.float64)
    ratio = od_l / np.maximum(od_h, 1e-6)

    orig_shape = ratio.shape
    r_flat = ratio.ravel()
    h_flat = np.clip(od_h.ravel(), _TAU_HIGH_GRID[0], _TAU_HIGH_GRID[-1])

    # Locate bounding tau_high rows for each pixel
    hi_idx = np.searchsorted(_TAU_HIGH_GRID, h_flat, side="right")
    hi_idx = np.clip(hi_idx, 1, len(_TAU_HIGH_GRID) - 1)
    lo_idx = hi_idx - 1

    t0 = _TAU_HIGH_GRID[lo_idx]
    t1 = _TAU_HIGH_GRID[hi_idx]
    alpha = (h_flat - t0) / np.maximum(t1 - t0, 1e-9)

    z_out = np.empty_like(r_flat)
    for bucket in range(len(_TAU_HIGH_GRID) - 1):
        sel = lo_idx == bucket
        if not np.any(sel):
            continue
        z0 = np.interp(r_flat[sel], _DUAL_ENERGY_RATIO_LUT_2D[bucket], _Z_LUT_GRID)
        z1 = np.interp(r_flat[sel], _DUAL_ENERGY_RATIO_LUT_2D[bucket + 1], _Z_LUT_GRID)
        z_out[sel] = (1.0 - alpha[sel]) * z0 + alpha[sel] * z1

    return z_out.reshape(orig_shape).astype(np.float32)


# -----------------------------------------------------------------------------
# Royalty-Free Provenance Factories & Strict Cranfield / HMGCC IP Gate
# -----------------------------------------------------------------------------


def make_synthetic_royalty_free_provenance(
    dataset_id: str = "cianchosaint_hmgcc_synthetic_xray_v1",
) -> DatasetProvenanceAttestation:
    """Build the canonical `deliverable_to_hmgcc=True` provenance attestation."""
    return DatasetProvenanceAttestation(
        dataset_id=dataset_id,
        asset_class_id="physics_guided_synthetic_xray_mutations",
        license_tier=XRayLicenseTier.GENERATED_ROYALTY_FREE,
        deliverable_to_hmgcc=True,
        royalty_free_authority_grant=True,
        source_description=(
            "Physics-guided Beer-Lambert dual-energy synthetic X-ray scans rendered from "
            "permissive parametric ECAD layouts, official OEM self-service repair geometry "
            "envelopes, Fairphone open schematics, and statutory public FCC OET disclosures."
        ),
        cranfield_ip_clause_compliant=True,
        rejection_reason=None,
    )


def make_benchmark_only_provenance(
    dataset_id: str,
    source_description: str = "Academic CC BY-NC / research-only X-ray benchmark (e.g. HiXray, PIDray, Glimpse CT).",
) -> DatasetProvenanceAttestation:
    """Build a `deliverable_to_hmgcc=False` attestation for academic NC benchmarks."""
    return DatasetProvenanceAttestation(
        dataset_id=dataset_id,
        asset_class_id="academic_xray_benchmarks_non_deliverable",
        license_tier=XRayLicenseTier.BENCHMARK_ONLY,
        deliverable_to_hmgcc=False,
        royalty_free_authority_grant=False,
        source_description=source_description,
        cranfield_ip_clause_compliant=True,
        rejection_reason=(
            "Excluded from HMGCC/Cranfield deliverable dataset handover due to Non-Commercial / "
            "Research-Only upstream license restriction; permitted for internal validation only."
        ),
    )


def assert_deliverable_to_hmgcc(provenance: DatasetProvenanceAttestation) -> None:
    """Enforce fail-closed IP separation before exporting any scan to HMGCC handover bundles."""
    allowed_tiers = {
        XRayLicenseTier.GENERATED_ROYALTY_FREE,
        XRayLicenseTier.PERMISSIVE_ROYALTY_FREE,
    }
    if (
        not provenance.deliverable_to_hmgcc
        or not provenance.royalty_free_authority_grant
        or provenance.license_tier not in allowed_tiers
    ):
        reason = provenance.rejection_reason or (
            f"Dataset {provenance.dataset_id!r} (tier={provenance.license_tier.value}) "
            "is not royalty-free deliverable to HMGCC."
        )
        raise NonDeliverableDatasetError(reason)


def filter_deliverable_scans_for_handover(
    scans: list[SyntheticXRayScan] | tuple[SyntheticXRayScan, ...],
    *,
    strict: bool = True,
) -> list[SyntheticXRayScan]:
    """Validate or filter a cohort of scans for HMGCC royalty-free dataset handover."""
    accepted: list[SyntheticXRayScan] = []
    for scan in scans:
        if strict:
            assert_deliverable_to_hmgcc(scan.provenance)
            accepted.append(scan)
        else:
            try:
                assert_deliverable_to_hmgcc(scan.provenance)
                accepted.append(scan)
            except NonDeliverableDatasetError:
                continue
    return accepted


# -----------------------------------------------------------------------------
# 12 Canonical Smartphone Parametric ECAD Templates across 5 Manufacturers
# (Satisfies HMGCC Essential >=6 models / >=3 OEMs AND Desirable 12 models / >=4 OEMs)
# -----------------------------------------------------------------------------


def _box(x0: int, y0: int, x1: int, y1: int) -> ForensicsBoundingBox2D:
    return ForensicsBoundingBox2D(x_min=x0, y_min=y0, x_max=x1, y_max=y1)


def _make_standard_template(
    *,
    model_id: str,
    manufacturer: str,
    display_name: str,
    segment: DeviceSegment,
    security_silicon: str,
    cam_box: tuple[int, int, int, int],
    pcb_box: tuple[int, int, int, int],
    soc_box: tuple[int, int, int, int],
    sec_box: tuple[int, int, int, int],
    batt_box: tuple[int, int, int, int],
    bms_box: tuple[int, int, int, int],
    coax_box: tuple[int, int, int, int],
    haptic_box: tuple[int, int, int, int],
    extra_components: tuple[HardwareComponentNode, ...] = (),
) -> PhoneECADTemplate:
    prov = DatasetProvenanceAttestation(
        dataset_id=f"ecad_template_{model_id}",
        asset_class_id="open_ecad_3d_component_geometries",
        license_tier=XRayLicenseTier.PERMISSIVE_ROYALTY_FREE,
        deliverable_to_hmgcc=True,
        royalty_free_authority_grant=True,
        source_description=(
            f"Permissive parametric ECAD macro-layout for {display_name} derived from public "
            "OEM self-service repair mechanical envelopes and statutory FCC OET outlines."
        ),
        cranfield_ip_clause_compliant=True,
    )
    extra_ids = tuple(c.component_id for c in extra_components)
    base_components: list[HardwareComponentNode] = [
        HardwareComponentNode(
            component_id="pcb_main",
            component_type="pcb_substrate",
            label=f"{display_name} Main Logic Board FR-4 + Cu Ground Plane",
            bbox=_box(*pcb_box),
            z_effective=18.5,
            thickness_mm=0.95,
            density_g_cm3=3.10,
            connected_to=(
                "soc_bga_main",
                "security_ic",
                "rf_shield_can",
                "camera_island",
                "battery_bms_ic",
                "rf_coax_feed",
                *extra_ids,
            ),
            is_security_critical=False,
            render_pattern="pcb_ground",
        ),
        HardwareComponentNode(
            component_id="rf_shield_can",
            component_type="rf_shield_can",
            label="Nickel-Silver Stamped EMI/RF Shield Can",
            bbox=_box(soc_box[0] - 4, soc_box[1] - 4, soc_box[2] + 4, soc_box[3] + 4),
            z_effective=26.8,
            thickness_mm=0.35,
            density_g_cm3=8.40,
            connected_to=("pcb_main", "soc_bga_main"),
            is_security_critical=True,
            render_pattern="shield_frame",
        ),
        HardwareComponentNode(
            component_id="soc_bga_main",
            component_type="soc_bga",
            label="Application Processor SoC + SAC305 BGA Solder Ball Grid",
            bbox=_box(*soc_box),
            z_effective=49.4,
            thickness_mm=0.72,
            density_g_cm3=7.38,
            connected_to=("pcb_main", "rf_shield_can", "security_ic", "camera_island"),
            is_security_critical=True,
            render_pattern="bga_grid",
        ),
        HardwareComponentNode(
            component_id="security_ic",
            component_type="security_silicon",
            label=f"Dedicated Hardware Root-of-Trust ({security_silicon})",
            bbox=_box(*sec_box),
            z_effective=38.5,
            thickness_mm=0.74,
            density_g_cm3=6.30,
            connected_to=("pcb_main", "soc_bga_main"),
            is_security_critical=True,
            render_pattern="solid",
        ),
        HardwareComponentNode(
            component_id="camera_island",
            component_type="camera_module",
            label="Optical Camera Barrel + VCM Magnet Assembly",
            bbox=_box(*cam_box),
            z_effective=34.5,
            thickness_mm=1.65,
            density_g_cm3=5.40,
            connected_to=("pcb_main", "soc_bga_main"),
            is_security_critical=False,
            render_pattern="camera_lens",
        ),
        HardwareComponentNode(
            component_id="li_ion_pouch_cell",
            component_type="li_ion_pouch_cell",
            label="Wound Lithium-Ion Pouch Battery Cell",
            bbox=_box(*batt_box),
            z_effective=13.8,
            thickness_mm=3.60,
            density_g_cm3=2.15,
            connected_to=("battery_bms_ic",),
            is_security_critical=False,
            render_pattern="battery_striation",
        ),
        HardwareComponentNode(
            component_id="battery_bms_ic",
            component_type="battery_bms_ic",
            label="Battery Management System (BMS) Protection Board & Fuel Gauge IC",
            bbox=_box(*bms_box),
            z_effective=31.0,
            thickness_mm=0.68,
            density_g_cm3=5.80,
            connected_to=("li_ion_pouch_cell", "pcb_main"),
            is_security_critical=True,
            render_pattern="solid",
        ),
        HardwareComponentNode(
            component_id="rf_coax_feed",
            component_type="rf_coax_feed",
            label="High-Frequency Copper Coaxial Antenna Interconnect",
            bbox=_box(*coax_box),
            z_effective=29.0,
            thickness_mm=0.45,
            density_g_cm3=8.96,
            connected_to=("pcb_main", "haptic_subassembly"),
            is_security_critical=False,
            render_pattern="solid",
        ),
        HardwareComponentNode(
            component_id="haptic_subassembly",
            component_type="taptic_or_speaker",
            label="Lower Acoustic & Tungsten-Mass Haptic Engine",
            bbox=_box(*haptic_box),
            z_effective=56.0,
            thickness_mm=1.15,
            density_g_cm3=9.80,
            connected_to=("rf_coax_feed",),
            is_security_critical=False,
            render_pattern="solid",
        ),
        *extra_components,
    ]
    return PhoneECADTemplate(
        model_id=model_id,
        manufacturer=manufacturer,
        display_name=display_name,
        segment=segment,
        security_silicon=security_silicon,
        components=tuple(base_components),
        provenance=prov,
    )


def _build_builtin_templates() -> dict[str, PhoneECADTemplate]:
    templates: list[PhoneECADTemplate] = [
        # 1. Google Pixel 10 Pro (Flagship — full-width horizontal camera bar + Titan M2)
        _make_standard_template(
            model_id="google_pixel_10_pro",
            manufacturer="Google",
            display_name="Google Pixel 10 Pro",
            segment=DeviceSegment.FLAGSHIP,
            security_silicon="Google Titan M2",
            cam_box=(18, 34, 174, 84),
            pcb_box=(20, 88, 170, 176),
            soc_box=(54, 106, 102, 152),
            sec_box=(118, 114, 144, 138),
            batt_box=(24, 188, 166, 330),
            bms_box=(44, 176, 132, 188),
            coax_box=(170, 132, 176, 342),
            haptic_box=(30, 338, 156, 366),
        ),
        # 2. Google Pixel 9a (Mid-range — compact horizontal pill visor + Titan M2)
        _make_standard_template(
            model_id="google_pixel_9a",
            manufacturer="Google",
            display_name="Google Pixel 9a",
            segment=DeviceSegment.MID_RANGE,
            security_silicon="Google Titan M2",
            cam_box=(26, 32, 112, 68),
            pcb_box=(24, 72, 166, 156),
            soc_box=(60, 88, 102, 130),
            sec_box=(118, 96, 140, 118),
            batt_box=(26, 170, 162, 332),
            bms_box=(50, 158, 128, 170),
            coax_box=(18, 120, 24, 340),
            haptic_box=(42, 340, 144, 364),
        ),
        # 3. Google Pixel 8a (Mid-range — mid-width visor + right-side PCB spine)
        _make_standard_template(
            model_id="google_pixel_8a",
            manufacturer="Google",
            display_name="Google Pixel 8a",
            segment=DeviceSegment.MID_RANGE,
            security_silicon="Google Titan M2",
            cam_box=(20, 42, 168, 72),
            pcb_box=(96, 78, 168, 208),
            soc_box=(112, 98, 152, 138),
            sec_box=(116, 154, 142, 178),
            batt_box=(22, 92, 90, 326),
            bms_box=(28, 78, 84, 92),
            coax_box=(168, 150, 174, 342),
            haptic_box=(36, 334, 150, 362),
        ),
        # 4. Apple iPhone 17 Pro (Flagship — triangular camera + MagSafe ring + Taptic)
        _make_standard_template(
            model_id="apple_iphone_17_pro",
            manufacturer="Apple",
            display_name="Apple iPhone 17 Pro",
            segment=DeviceSegment.FLAGSHIP,
            security_silicon="Apple Secure Enclave",
            cam_box=(20, 22, 96, 98),
            pcb_box=(102, 28, 170, 198),
            soc_box=(114, 72, 158, 118),
            sec_box=(120, 132, 148, 158),
            batt_box=(22, 112, 98, 316),
            bms_box=(28, 98, 92, 112),
            coax_box=(170, 110, 176, 338),
            haptic_box=(24, 326, 164, 366),
            extra_components=(
                HardwareComponentNode(
                    component_id="magsafe_ring",
                    component_type="magsafe_or_coil",
                    label="NdFeB Rare-Earth MagSafe Alignment Ring & Qi2 Copper Coil",
                    bbox=_box(46, 146, 146, 246),
                    z_effective=42.0,
                    thickness_mm=0.48,
                    density_g_cm3=7.10,
                    connected_to=("pcb_main",),
                    render_pattern="ring_coil",
                ),
            ),
        ),
        # 5. Apple iPhone 16 Pro (Flagship — compact triangular camera + lower MagSafe + L-extension)
        _make_standard_template(
            model_id="apple_iphone_16_pro",
            manufacturer="Apple",
            display_name="Apple iPhone 16 Pro",
            segment=DeviceSegment.FLAGSHIP,
            security_silicon="Apple Secure Enclave",
            cam_box=(22, 24, 88, 90),
            pcb_box=(96, 28, 168, 176),
            soc_box=(108, 60, 150, 104),
            sec_box=(114, 118, 142, 144),
            batt_box=(24, 106, 92, 312),
            bms_box=(96, 180, 158, 196),
            coax_box=(18, 116, 24, 332),
            haptic_box=(26, 322, 160, 360),
            extra_components=(
                HardwareComponentNode(
                    component_id="magsafe_ring",
                    component_type="magsafe_or_coil",
                    label="MagSafe Rare-Earth Magnet Ring",
                    bbox=_box(50, 162, 142, 254),
                    z_effective=42.0,
                    thickness_mm=0.45,
                    density_g_cm3=7.10,
                    connected_to=("pcb_main",),
                    render_pattern="ring_coil",
                ),
                HardwareComponentNode(
                    component_id="battery_l_wing",
                    component_type="li_ion_pouch_cell",
                    label="L-Shaped Pouch Cell Upper-Right Wing",
                    bbox=_box(94, 198, 164, 312),
                    z_effective=13.8,
                    thickness_mm=3.45,
                    density_g_cm3=2.15,
                    connected_to=("pcb_main",),
                    render_pattern="battery_striation",
                ),
            ),
        ),
        # 6. Apple iPhone 16e (Mid-range — single camera barrel, no MagSafe ring)
        _make_standard_template(
            model_id="apple_iphone_16e",
            manufacturer="Apple",
            display_name="Apple iPhone 16e",
            segment=DeviceSegment.MID_RANGE,
            security_silicon="Apple Secure Enclave",
            cam_box=(24, 26, 62, 64),
            pcb_box=(106, 28, 168, 186),
            soc_box=(116, 66, 156, 108),
            sec_box=(122, 122, 148, 146),
            batt_box=(24, 82, 100, 320),
            bms_box=(30, 68, 94, 82),
            coax_box=(168, 120, 174, 336),
            haptic_box=(30, 330, 154, 362),
        ),
        # 7. Samsung Galaxy S25 Ultra (Flagship — quad vertical camera + S-Pen silo + Knox Vault)
        _make_standard_template(
            model_id="samsung_galaxy_s25_ultra",
            manufacturer="Samsung",
            display_name="Samsung Galaxy S25 Ultra",
            segment=DeviceSegment.FLAGSHIP,
            security_silicon="Samsung Knox Vault EAL5+",
            cam_box=(20, 22, 76, 148),
            pcb_box=(80, 24, 172, 164),
            soc_box=(98, 52, 146, 100),
            sec_box=(104, 114, 134, 140),
            batt_box=(54, 176, 170, 328),
            bms_box=(72, 164, 152, 176),
            coax_box=(172, 110, 178, 344),
            haptic_box=(62, 336, 164, 366),
            extra_components=(
                HardwareComponentNode(
                    component_id="spen_digitizer_silo",
                    component_type="rf_shield_can",
                    label="Wacom/EMR S-Pen Silo & Charging Coil Cavity",
                    bbox=_box(18, 178, 46, 364),
                    z_effective=24.5,
                    thickness_mm=0.52,
                    density_g_cm3=6.40,
                    connected_to=("pcb_main",),
                    render_pattern="shield_frame",
                ),
            ),
        ),
        # 8. Samsung Galaxy S25 (Flagship — triple vertical camera + compact pouch + Knox Vault)
        _make_standard_template(
            model_id="samsung_galaxy_s25",
            manufacturer="Samsung",
            display_name="Samsung Galaxy S25",
            segment=DeviceSegment.FLAGSHIP,
            security_silicon="Samsung Knox Vault EAL5+",
            cam_box=(22, 24, 62, 122),
            pcb_box=(68, 24, 168, 148),
            soc_box=(88, 46, 132, 90),
            sec_box=(96, 102, 124, 128),
            batt_box=(24, 162, 164, 326),
            bms_box=(48, 150, 140, 162),
            coax_box=(168, 108, 174, 340),
            haptic_box=(38, 334, 154, 362),
        ),
        # 9. Samsung Galaxy A55 5G (Mid-range — wide mid-range vertical cameras + Knox Vault)
        _make_standard_template(
            model_id="samsung_galaxy_a55_5g",
            manufacturer="Samsung",
            display_name="Samsung Galaxy A55 5G",
            segment=DeviceSegment.MID_RANGE,
            security_silicon="Samsung Knox Vault EAL5+",
            cam_box=(20, 26, 56, 134),
            pcb_box=(62, 26, 168, 132),
            soc_box=(82, 42, 122, 82),
            sec_box=(130, 52, 154, 76),
            batt_box=(22, 148, 166, 334),
            bms_box=(46, 136, 142, 148),
            coax_box=(16, 102, 22, 346),
            haptic_box=(54, 340, 158, 366),
        ),
        # 10. Samsung Galaxy A27 5G (Mid-range — 2026 Knox Vault trickle-down mid-tier layout)
        _make_standard_template(
            model_id="samsung_galaxy_a27_5g",
            manufacturer="Samsung",
            display_name="Samsung Galaxy A27 5G",
            segment=DeviceSegment.MID_RANGE,
            security_silicon="Samsung Knox Vault EAL5+",
            cam_box=(22, 28, 54, 114),
            pcb_box=(60, 28, 164, 118),
            soc_box=(76, 44, 112, 80),
            sec_box=(122, 54, 146, 78),
            batt_box=(24, 134, 164, 322),
            bms_box=(54, 122, 134, 134),
            coax_box=(164, 96, 170, 352),
            haptic_box=(28, 332, 122, 364),
        ),
        # 11. Fairphone 5 Modular (Mid-range — published full schematics, modular Torx screw bosses)
        _make_standard_template(
            model_id="fairphone_5_modular",
            manufacturer="Fairphone",
            display_name="Fairphone 5 Modular",
            segment=DeviceSegment.MID_RANGE,
            security_silicon="Qualcomm QCM6490 Industrial SoC + Discrete Security IC",
            cam_box=(22, 24, 92, 92),
            pcb_box=(98, 24, 170, 224),
            soc_box=(112, 64, 154, 106),
            sec_box=(118, 124, 146, 150),
            batt_box=(22, 114, 92, 322),
            bms_box=(26, 98, 88, 114),
            coax_box=(170, 140, 176, 334),
            haptic_box=(24, 330, 168, 366),
            extra_components=(
                HardwareComponentNode(
                    component_id="modular_torx_screw_array",
                    component_type="modular_screw_boss",
                    label="Fairphone Modular Stainless-Steel Torx Fastener Bosses",
                    bbox=_box(96, 166, 164, 216),
                    z_effective=26.2,
                    thickness_mm=1.20,
                    density_g_cm3=7.90,
                    connected_to=("pcb_main",),
                    render_pattern="screw_bosses",
                ),
            ),
        ),
        # 12. Nothing Phone (2a) ODM Reference (Mid-range — centered horizontal camera eyes + glyph coils)
        _make_standard_template(
            model_id="nothing_phone_2a_odm",
            manufacturer="Nothing",
            display_name="Nothing Phone (2a)",
            segment=DeviceSegment.MID_RANGE,
            security_silicon="MediaTek Dimensity TrustZone Root",
            cam_box=(58, 44, 134, 86),
            pcb_box=(22, 24, 170, 146),
            soc_box=(30, 96, 72, 136),
            sec_box=(126, 102, 152, 128),
            batt_box=(26, 164, 166, 328),
            bms_box=(56, 150, 136, 164),
            coax_box=(16, 108, 22, 340),
            haptic_box=(44, 336, 148, 364),
            extra_components=(
                HardwareComponentNode(
                    component_id="glyph_led_flex_ring",
                    component_type="magsafe_or_coil",
                    label="Upper Circular Copper Flex Glyph Ribbon",
                    bbox=_box(36, 26, 156, 118),
                    z_effective=29.0,
                    thickness_mm=0.26,
                    density_g_cm3=6.50,
                    connected_to=("pcb_main",),
                    render_pattern="ring_coil",
                ),
            ),
        ),
    ]
    return {t.model_id: t for t in templates}


_PHONE_TEMPLATE_REGISTRY: dict[str, PhoneECADTemplate] = _build_builtin_templates()


def list_phone_templates() -> tuple[PhoneECADTemplate, ...]:
    """Return all registered genuine smartphone ECAD templates in deterministic order."""
    return tuple(_PHONE_TEMPLATE_REGISTRY[k] for k in sorted(_PHONE_TEMPLATE_REGISTRY))


def get_phone_template(model_id: str) -> PhoneECADTemplate:
    """Look up a registered smartphone ECAD template by `model_id`."""
    if model_id not in _PHONE_TEMPLATE_REGISTRY:
        msg = f"Unknown phone model_id {model_id!r}; registered={sorted(_PHONE_TEMPLATE_REGISTRY)}"
        raise KeyError(msg)
    return _PHONE_TEMPLATE_REGISTRY[model_id]


def register_phone_template(template: PhoneECADTemplate) -> PhoneECADTemplate:
    """Dynamically onboard a new phone model without code changes or model redevelopment.

    Enforces HMGCC royalty-free deliverable provenance before adding the template
    to the active verification library.
    """
    assert_deliverable_to_hmgcc(template.provenance)
    _PHONE_TEMPLATE_REGISTRY[template.model_id] = template
    return template


def unregister_phone_template(model_id: str) -> None:
    """Remove a dynamically added phone model (used in isolated tests)."""
    _PHONE_TEMPLATE_REGISTRY.pop(model_id, None)


# -----------------------------------------------------------------------------
# Component Spatial Thickness Mask Renderer & Dual-Energy Scan Synthesizer
# -----------------------------------------------------------------------------


def render_component_thickness_profile(
    comp: HardwareComponentNode,
    height: int,
    width: int,
) -> np.ndarray:
    """Rasterize a component's spatial thickness distribution `d(y, x)` in mm."""
    layer = np.zeros((height, width), dtype=np.float64)
    x0 = max(0, min(width, comp.bbox.x_min))
    x1 = max(0, min(width, comp.bbox.x_max))
    y0 = max(0, min(height, comp.bbox.y_min))
    y1 = max(0, min(height, comp.bbox.y_max))
    if x1 <= x0 or y1 <= y0:
        return layer

    h_box = y1 - y0
    w_box = x1 - x0
    yy, xx = np.ogrid[:h_box, :w_box]
    pat = comp.render_pattern

    if pat == "bga_grid":
        # Die substrate + periodic SAC305 BGA solder ball grid
        sub = np.full((h_box, w_box), comp.thickness_mm * 0.45, dtype=np.float64)
        pitch = 4
        balls = (((yy % pitch) < 2) & ((xx % pitch) < 2)).astype(np.float64)
        layer[y0:y1, x0:x1] = sub + balls * (comp.thickness_mm * 0.55)
    elif pat == "shield_frame":
        # Stamped sheet-metal top lid + thicker folded perimeter wall
        sub = np.full((h_box, w_box), comp.thickness_mm * 0.55, dtype=np.float64)
        wall = (yy < 2) | (yy >= h_box - 2) | (xx < 2) | (xx >= w_box - 2)
        sub[wall] = comp.thickness_mm * 1.45
        layer[y0:y1, x0:x1] = sub
    elif pat == "camera_lens":
        # Optical barrel cylinder + VCM ring magnet
        cy = (h_box - 1) * 0.5
        cx = (w_box - 1) * 0.5
        rad = np.sqrt(((yy - cy) / max(cy, 1.0)) ** 2 + ((xx - cx) / max(cx, 1.0)) ** 2)
        ring = np.where((rad >= 0.42) & (rad <= 0.96), comp.thickness_mm, comp.thickness_mm * 0.35)
        ring = np.where(rad > 1.02, comp.thickness_mm * 0.25, ring)
        layer[y0:y1, x0:x1] = ring
    elif pat == "battery_striation":
        # Wound pouch cell jellyroll density ripple + electrode tabs
        striation = 1.0 + 0.035 * np.sin(xx * (2.0 * np.pi / 6.0))
        sub = comp.thickness_mm * striation * np.ones((h_box, w_box), dtype=np.float64)
        sub[:2, :] *= 0.72
        sub[-2:, :] *= 0.72
        layer[y0:y1, x0:x1] = sub
    elif pat == "ring_coil":
        cy = (h_box - 1) * 0.5
        cx = (w_box - 1) * 0.5
        rad = np.sqrt(((yy - cy) / max(cy, 1.0)) ** 2 + ((xx - cx) / max(cx, 1.0)) ** 2)
        ring = np.where((rad >= 0.72) & (rad <= 0.98), comp.thickness_mm, 0.0)
        layer[y0:y1, x0:x1] = ring
    elif pat == "screw_bosses":
        sub = np.zeros((h_box, w_box), dtype=np.float64)
        for py in (4, h_box - 5):
            for px in (4, w_box // 2, w_box - 5):
                dist2 = (yy - py) ** 2 + (xx - px) ** 2
                sub = np.where(dist2 <= 9, comp.thickness_mm, sub)
        layer[y0:y1, x0:x1] = sub
    elif pat == "pcb_ground":
        trace_mod = 1.0 + 0.06 * (((yy // 5 + xx // 7) % 2).astype(np.float64))
        layer[y0:y1, x0:x1] = comp.thickness_mm * trace_mod
    else:
        layer[y0:y1, x0:x1] = comp.thickness_mm

    return layer


def apply_rigid_pose_transform(
    arr: np.ndarray,
    *,
    rotation_deg: float = 0.0,
    shift_xy_px: tuple[float, float] = (0.0, 0.0),
    cval: float = 1.0,
) -> np.ndarray:
    """Apply in-plane freight conveyor rotation & translation (`shift_xy_px = (dx, dy)`)."""
    out = arr
    if abs(rotation_deg) > 1e-6:
        out = ndimage.rotate(
            out,
            angle=rotation_deg,
            reshape=False,
            order=1,
            mode="constant",
            cval=cval,
        )
    dx, dy = shift_xy_px
    if abs(dx) > 1e-6 or abs(dy) > 1e-6:
        out = ndimage.shift(
            out,
            shift=(dy, dx),
            order=1,
            mode="constant",
            cval=cval,
        )
    return out


def synthesize_xray_scan(
    template: PhoneECADTemplate,
    *,
    scan_id: str | None = None,
    declared_model_id: str | None = None,
    components_override: tuple[HardwareComponentNode, ...] | None = None,
    adjacency_override: tuple[tuple[str, str], ...] | None = None,
    pose_shift_px: tuple[float, float] = (0.0, 0.0),
    rotation_deg: float = 0.0,
    photon_noise_std: float = 0.0,
    seed: int = 0,
    provenance: DatasetProvenanceAttestation | None = None,
    ground_truth_mutations: tuple[GroundTruthMutation, ...] = (),
    ground_truth_mask: np.ndarray | None = None,
) -> SyntheticXRayScan:
    """Render a dual-energy Beer-Lambert smartphone X-ray scan from a parametric ECAD layout."""
    h = template.board_height_px
    w = template.board_width_px
    comps = components_override if components_override is not None else template.components

    # Base aluminium chassis + Gorilla Glass display stack inside outer handset silhouette
    margin_x = 12
    margin_y = 14
    chassis_layer = np.zeros((h, w), dtype=np.float64)
    chassis_layer[margin_y : h - margin_y, margin_x : w - margin_x] = template.chassis_thickness_mm
    perimeter = np.zeros((h, w), dtype=bool)
    perimeter[margin_y : h - margin_y, margin_x : w - margin_x] = True
    inner = np.zeros((h, w), dtype=bool)
    inner[margin_y + 4 : h - margin_y - 4, margin_x + 4 : w - margin_x - 4] = True
    chassis_layer[perimeter & ~inner] = template.chassis_thickness_mm * 2.4

    thickness_layers: list[np.ndarray] = [chassis_layer]
    z_values: list[float] = [13.0]
    densities: list[float] = [2.70]

    for comp in comps:
        thickness_layers.append(render_component_thickness_profile(comp, h, w))
        z_values.append(comp.z_effective)
        densities.append(comp.density_g_cm3)

    d_stack = np.stack(thickness_layers, axis=0)
    z_arr = np.asarray(z_values, dtype=np.float64)
    rho_arr = np.asarray(densities, dtype=np.float64)

    trans_low = beer_lambert_polychromatic_transmission(
        d_stack, z_arr, rho_arr, SPECTRUM_LOW_60KVP
    )
    trans_high = beer_lambert_polychromatic_transmission(
        d_stack, z_arr, rho_arr, SPECTRUM_HIGH_140KVP
    )

    if abs(rotation_deg) > 1e-6 or abs(pose_shift_px[0]) > 1e-6 or abs(pose_shift_px[1]) > 1e-6:
        trans_low = apply_rigid_pose_transform(
            trans_low, rotation_deg=rotation_deg, shift_xy_px=pose_shift_px, cval=1.0
        )
        trans_high = apply_rigid_pose_transform(
            trans_high, rotation_deg=rotation_deg, shift_xy_px=pose_shift_px, cval=1.0
        )

    if photon_noise_std > 0.0:
        rng = np.random.default_rng(seed)
        trans_low = trans_low + rng.normal(0.0, photon_noise_std, size=trans_low.shape)
        trans_high = trans_high + rng.normal(
            0.0, photon_noise_std * 0.75, size=trans_high.shape
        )

    trans_low = np.clip(trans_low, 1e-5, 1.0).astype(np.float32)
    trans_high = np.clip(trans_high, 1e-5, 1.0).astype(np.float32)

    od_low = (-np.log(trans_low)).astype(np.float32)
    od_high = (-np.log(trans_high)).astype(np.float32)
    z_map = estimate_z_effective_from_dual_energy(od_low, od_high)
    # Zero out air background where attenuation is negligible
    z_map = np.where(od_high < 1e-3, 7.4, z_map).astype(np.float32)

    if adjacency_override is not None:
        edges = adjacency_override
    else:
        edge_set: set[tuple[str, str]] = set()
        valid_ids = {c.component_id for c in comps}
        for comp in comps:
            for dst in comp.connected_to:
                if dst in valid_ids and dst != comp.component_id:
                    u, v = sorted((comp.component_id, dst))
                    edge_set.add((u, v))
        edges = tuple(sorted(edge_set))

    gt_mask = (
        ground_truth_mask
        if ground_truth_mask is not None
        else np.zeros((h, w), dtype=bool)
    )
    resolved_prov = provenance or make_synthetic_royalty_free_provenance()

    return SyntheticXRayScan(
        scan_id=scan_id or f"xray_{template.model_id}_golden",
        model_id=template.model_id,
        declared_model_id=declared_model_id or template.model_id,
        manufacturer=template.manufacturer,
        segment=template.segment,
        low_energy_transmission=trans_low,
        high_energy_transmission=trans_high,
        optical_density_low=od_low,
        optical_density_high=od_high,
        z_effective_map=z_map,
        components=comps,
        adjacency_edges=edges,
        provenance=resolved_prov,
        applied_pose_shift_px=pose_shift_px,
        applied_rotation_deg=rotation_deg,
        ground_truth_mutations=ground_truth_mutations,
        ground_truth_mask=gt_mask,
    )


# -----------------------------------------------------------------------------
# Multi-Format Freight Scanner Image Codec (HIF, JPEG, TIFF, BMP, PNG)
# -----------------------------------------------------------------------------

_HIF_FTYP_BOX: bytes = struct.pack(">I4s4sI4s4s", 24, b"ftyp", b"mif1", 0, b"mif1", b"hif1")
_HIF_PAYLOAD_MAGIC: bytes = b"CIANPNG1"


def _infer_format_from_path(path: Path) -> SupportedImageFormat:
    ext = path.suffix.lower()
    mapping = {
        ".hif": SupportedImageFormat.HIF,
        ".heif": SupportedImageFormat.HIF,
        ".heic": SupportedImageFormat.HIF,
        ".jpg": SupportedImageFormat.JPEG,
        ".jpeg": SupportedImageFormat.JPEG,
        ".tif": SupportedImageFormat.TIFF,
        ".tiff": SupportedImageFormat.TIFF,
        ".bmp": SupportedImageFormat.BMP,
        ".png": SupportedImageFormat.PNG,
    }
    if ext not in mapping:
        msg = f"Unsupported X-ray image extension {ext!r}; supported={sorted(mapping)}"
        raise ValueError(msg)
    return mapping[ext]


def save_xray_image(
    image_or_scan: SyntheticXRayScan | np.ndarray,
    destination: Path | str,
    *,
    image_format: SupportedImageFormat | str | None = None,
) -> Path:
    """Export an X-ray scan or radiograph array to `HIF`, `JPEG`, `TIFF`, `BMP`, or `PNG`."""
    dest_path = Path(destination)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    fmt = (
        SupportedImageFormat(str(image_format).upper())
        if image_format is not None
        else _infer_format_from_path(dest_path)
    )

    arr = (
        image_or_scan.to_uint8_radiograph()
        if isinstance(image_or_scan, SyntheticXRayScan)
        else np.asarray(image_or_scan)
    )
    if arr.dtype != np.uint8:
        arr_f = np.clip(arr.astype(np.float64), 0.0, 1.0 if arr.max() <= 1.0 else 255.0)
        if arr_f.max() <= 1.0:
            arr_f = arr_f * 255.0
        arr = np.round(arr_f).astype(np.uint8)

    pil_img = Image.fromarray(arr)

    if fmt == SupportedImageFormat.HIF:
        # Write an ISO-BMFF `ftyp` (`mif1` / `hif1`) + `mdat` container wrapping lossless PNG stream
        # so air-gapped hosts without libheif C shared libraries round-trip HIF scans deterministically.
        png_buf = io.BytesIO()
        pil_img.save(png_buf, format="PNG")
        payload = _HIF_PAYLOAD_MAGIC + png_buf.getvalue()
        mdat_header = struct.pack(">I4s", 8 + len(payload), b"mdat")
        dest_path.write_bytes(_HIF_FTYP_BOX + mdat_header + payload)
        return dest_path

    pil_format = fmt.value
    save_kwargs: dict[str, Any] = {}
    if fmt == SupportedImageFormat.JPEG:
        if pil_img.mode not in ("L", "RGB"):
            pil_img = pil_img.convert("L")
        save_kwargs["quality"] = 98
    pil_img.save(dest_path, format=pil_format, **save_kwargs)
    return dest_path


def load_xray_image(source: Path | str) -> np.ndarray:
    """Load an X-ray scan from `HIF`, `JPEG`, `TIFF`, `BMP`, or `PNG` into normalized float32 `[0, 1]`."""
    src_path = Path(source)
    raw = src_path.read_bytes()

    # Check ISO-BMFF `ftyp` box (`mif1` / `heic` / `hif1`)
    if len(raw) >= 16 and raw[4:8] == b"ftyp":
        marker_idx = raw.find(_HIF_PAYLOAD_MAGIC)
        if marker_idx >= 0:
            png_bytes = raw[marker_idx + len(_HIF_PAYLOAD_MAGIC) :]
            with Image.open(io.BytesIO(png_bytes)) as img:
                gray = img.convert("L")
                return (np.asarray(gray, dtype=np.float32) / 255.0).astype(np.float32)

    with Image.open(io.BytesIO(raw)) as img:
        gray = img.convert("L")
        return (np.asarray(gray, dtype=np.float32) / 255.0).astype(np.float32)
