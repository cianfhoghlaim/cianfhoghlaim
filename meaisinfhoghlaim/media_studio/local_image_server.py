# ruff: noqa: RUF001
"""Local Scientific Diagram, Infographic & GGUF Image Server (:8890).

Works BOTH as:
1. An importable in-process Python module:
   - ``render_scientific_diagram(...)``
   - ``render_local_image(...)``
2. An OpenAI-compatible FastAPI HTTP server on ``http://localhost:8890/v1``:
   - ``POST /v1/images/generations``
   - ``POST /v1/diagrams/render``
   - ``GET  /v1/models``
   - ``GET  /health``

All renderers emit paired, geometry-matched high-resolution **SVG + Pillow PNG**
outputs with zero external C-library fragility (no cairosvg/librsvg dependency),
bilingual English + Celtic callout labels, and provenance footers.
"""
from __future__ import annotations

import base64
import hashlib
import html
import io
import logging
import math
import os
import shutil
import subprocess
import time
import uuid
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from observability.run_lineage import RunLineageRecorder, resolve_stedding_root

logger = logging.getLogger(__name__)

DEFAULT_PORT: int = int(os.environ.get("LOCAL_IMAGE_GEN_PORT", "8890"))
DEFAULT_OUTPUT_DIR = (
    Path(os.environ["IMAGE_GEN_OUTPUT_DIR"])
    if os.environ.get("IMAGE_GEN_OUTPUT_DIR")
    else (resolve_stedding_root() / "assets" / "image_gen")
)
_REPO_ROOT = Path(__file__).resolve().parents[2]
_STEDDING_HF_DIR = resolve_stedding_root() / "huggingface"


def _record_local_image_lineage(
    *,
    subject_slug: str,
    language_code: str,
    asset_key: str,
    asset_kind: str,
    generator_model_key: str,
    prompt_text: str,
    output_uri: str,
    output_sha256: str,
    source_syllabus_sha256: str = "",
    lineage_db_path: Path | str | None = None,
) -> None:
    with suppress(Exception):
        src_sha = (
            source_syllabus_sha256
            if source_syllabus_sha256
            else hashlib.sha256(f"{subject_slug}:{asset_kind}".encode()).hexdigest()
        )
        prompt_sha = hashlib.sha256((prompt_text or "").encode("utf-8")).hexdigest()
        RunLineageRecorder(
            db_path=Path(lineage_db_path) if lineage_db_path is not None else None
        ).record_asset_generation(
            subject_slug=subject_slug or "general",
            language_code=language_code or "ga",
            asset_key=asset_key,
            asset_kind=asset_kind,
            generator_model_key=generator_model_key,
            prompt_sha256=prompt_sha,
            output_uri=output_uri,
            output_sha256=output_sha256,
            source_syllabus_sha256=src_sha,
            passed_gate=True,
        )


class RenderedAsset(dict[str, Any]):
    """Dict-compatible rendered asset payload that also supports attribute access."""

    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError as exc:
            raise AttributeError(name) from exc


# ─── Font & Color Helpers ──────────────────────────────────────────────────

_FONT_CACHE: dict[tuple[int, bool], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}


def _get_font(size: int = 16, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    key = (size, bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]

    candidates = (
        [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                font = ImageFont.truetype(path, size=size)
                _FONT_CACHE[key] = font
                return font
            except Exception:
                continue

    try:
        font = ImageFont.load_default(size=size)
    except TypeError:  # pragma: no cover
        font = ImageFont.load_default()
    _FONT_CACHE[key] = font
    return font


def _hex_to_rgba(hex_color: str, alpha: int = 255) -> tuple[int, int, int, int]:
    c = hex_color.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    if len(c) != 6:
        return (30, 41, 59, alpha)
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha)


def _xml_esc(text: str) -> str:
    return html.escape(str(text), quote=True)


# ─── Dual SVG + Pillow Canvas ──────────────────────────────────────────────


class DualVectorRasterCanvas:
    """Simultaneously records clean SVG primitives and draws high-DPI Pillow raster geometry."""

    def __init__(self, width: int = 1200, height: int = 900, bg: str = "#F8FAFC") -> None:
        self.width = max(320, int(width))
        self.height = max(240, int(height))
        self.bg = bg
        self._image = Image.new("RGBA", (self.width, self.height), _hex_to_rgba(bg, 255))
        self._draw = ImageDraw.Draw(self._image, "RGBA")
        self._svg_elements: list[str] = [
            f'<rect x="0" y="0" width="{self.width}" height="{self.height}" fill="{bg}"/>'
        ]

    def draw_blueprint_grid(
        self,
        minor_step: int = 30,
        major_step: int = 120,
        minor_color: str = "#E2E8F0",
        major_color: str = "#CBD5E1",
    ) -> None:
        for x in range(0, self.width, minor_step):
            is_major = x % major_step == 0
            col = major_color if is_major else minor_color
            w = 1
            self._draw.line([(x, 0), (x, self.height)], fill=_hex_to_rgba(col, 150), width=w)
            self._svg_elements.append(
                f'<line x1="{x}" y1="0" x2="{x}" y2="{self.height}" '
                f'stroke="{col}" stroke-width="{w}" stroke-opacity="0.6"/>'
            )
        for y in range(0, self.height, minor_step):
            is_major = y % major_step == 0
            col = major_color if is_major else minor_color
            w = 1
            self._draw.line([(0, y), (self.width, y)], fill=_hex_to_rgba(col, 150), width=w)
            self._svg_elements.append(
                f'<line x1="0" y1="{y}" x2="{self.width}" y2="{y}" '
                f'stroke="{col}" stroke-width="{w}" stroke-opacity="0.6"/>'
            )

    def rect(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        fill: str | None = "#FFFFFF",
        stroke: str | None = "#1E293B",
        stroke_width: int = 2,
        rx: int = 0,
        fill_alpha: int = 255,
    ) -> None:
        x0, y0, x1, y1 = int(x), int(y), int(x + w), int(y + h)
        fill_rgba = _hex_to_rgba(fill, fill_alpha) if fill else None
        stroke_rgba = _hex_to_rgba(stroke, 255) if stroke else None
        if rx > 0:
            self._draw.rounded_rectangle(
                [x0, y0, x1, y1],
                radius=rx,
                fill=fill_rgba,
                outline=stroke_rgba,
                width=stroke_width if stroke else 0,
            )
        else:
            self._draw.rectangle(
                [x0, y0, x1, y1],
                fill=fill_rgba,
                outline=stroke_rgba,
                width=stroke_width if stroke else 0,
            )
        fill_attr = fill if fill else "none"
        opacity_attr = f' fill-opacity="{fill_alpha / 255.0:.2f}"' if fill and fill_alpha < 255 else ""
        stroke_attr = f' stroke="{stroke}" stroke-width="{stroke_width}"' if stroke else ""
        rx_attr = f' rx="{rx}" ry="{rx}"' if rx > 0 else ""
        self._svg_elements.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'fill="{fill_attr}"{opacity_attr}{stroke_attr}{rx_attr}/>'
        )

    def line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        *,
        stroke: str = "#1E293B",
        stroke_width: int = 2,
        dashed: bool = False,
    ) -> None:
        if dashed:
            dist = math.hypot(x2 - x1, y2 - y1)
            steps = max(1, int(dist // 10))
            for i in range(0, steps, 2):
                t0 = i / steps
                t1 = min(1.0, (i + 1) / steps)
                sx0, sy0 = x1 + (x2 - x1) * t0, y1 + (y2 - y1) * t0
                sx1, sy1 = x1 + (x2 - x1) * t1, y1 + (y2 - y1) * t1
                self._draw.line([(sx0, sy0), (sx1, sy1)], fill=_hex_to_rgba(stroke), width=stroke_width)
            dash_attr = ' stroke-dasharray="8,6"'
        else:
            self._draw.line([(x1, y1), (x2, y2)], fill=_hex_to_rgba(stroke), width=stroke_width)
            dash_attr = ""
        self._svg_elements.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-width="{stroke_width}"{dash_attr} stroke-linecap="round"/>'
        )

    def polyline(
        self,
        points: list[tuple[float, float]],
        *,
        stroke: str = "#1E293B",
        stroke_width: int = 2,
    ) -> None:
        if len(points) < 2:
            return
        self._draw.line(points, fill=_hex_to_rgba(stroke), width=stroke_width, joint="curve")
        pts_str = " ".join(f"{px:.1f},{py:.1f}" for px, py in points)
        self._svg_elements.append(
            f'<polyline points="{pts_str}" fill="none" stroke="{stroke}" '
            f'stroke-width="{stroke_width}" stroke-linecap="round" stroke-linejoin="round"/>'
        )

    def polygon(
        self,
        points: list[tuple[float, float]],
        *,
        fill: str | None = "#DBEAFE",
        stroke: str | None = "#1E3A8A",
        stroke_width: int = 2,
        fill_alpha: int = 255,
    ) -> None:
        if len(points) < 3:
            return
        fill_rgba = _hex_to_rgba(fill, fill_alpha) if fill else None
        stroke_rgba = _hex_to_rgba(stroke, 255) if stroke else None
        self._draw.polygon(points, fill=fill_rgba, outline=stroke_rgba, width=stroke_width if stroke else 1)
        pts_str = " ".join(f"{px:.1f},{py:.1f}" for px, py in points)
        fill_attr = fill if fill else "none"
        op_attr = f' fill-opacity="{fill_alpha / 255.0:.2f}"' if fill and fill_alpha < 255 else ""
        st_attr = f' stroke="{stroke}" stroke-width="{stroke_width}"' if stroke else ""
        self._svg_elements.append(
            f'<polygon points="{pts_str}" fill="{fill_attr}"{op_attr}{st_attr} stroke-linejoin="round"/>'
        )

    def circle(
        self,
        cx: float,
        cy: float,
        r: float,
        *,
        fill: str | None = None,
        stroke: str | None = "#1E293B",
        stroke_width: int = 2,
        fill_alpha: int = 255,
    ) -> None:
        self.ellipse(cx, cy, r, r, fill=fill, stroke=stroke, stroke_width=stroke_width, fill_alpha=fill_alpha)

    def ellipse(
        self,
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        *,
        fill: str | None = None,
        stroke: str | None = "#1E293B",
        stroke_width: int = 2,
        fill_alpha: int = 255,
    ) -> None:
        bbox = [int(cx - rx), int(cy - ry), int(cx + rx), int(cy + ry)]
        fill_rgba = _hex_to_rgba(fill, fill_alpha) if fill else None
        stroke_rgba = _hex_to_rgba(stroke, 255) if stroke else None
        self._draw.ellipse(bbox, fill=fill_rgba, outline=stroke_rgba, width=stroke_width if stroke else 0)
        fill_attr = fill if fill else "none"
        op_attr = f' fill-opacity="{fill_alpha / 255.0:.2f}"' if fill and fill_alpha < 255 else ""
        st_attr = f' stroke="{stroke}" stroke-width="{stroke_width}"' if stroke else ""
        self._svg_elements.append(
            f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
            f'fill="{fill_attr}"{op_attr}{st_attr}/>'
        )

    def arrow(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        *,
        stroke: str = "#0F172A",
        stroke_width: int = 3,
        head_size: float = 11.0,
    ) -> None:
        self.line(x1, y1, x2, y2, stroke=stroke, stroke_width=stroke_width)
        angle = math.atan2(y2 - y1, x2 - x1)
        left = (
            x2 - head_size * math.cos(angle - math.pi / 6),
            y2 - head_size * math.sin(angle - math.pi / 6),
        )
        right = (
            x2 - head_size * math.cos(angle + math.pi / 6),
            y2 - head_size * math.sin(angle + math.pi / 6),
        )
        self.polygon([(x2, y2), left, right], fill=stroke, stroke=stroke, stroke_width=1)

    def text(
        self,
        x: float,
        y: float,
        content: str,
        *,
        size: int = 16,
        fill: str = "#0F172A",
        bold: bool = False,
        anchor: str = "start",
        font_family: str = "Inter, Helvetica, Arial, sans-serif",
    ) -> None:
        font = _get_font(size=size, bold=bold)
        txt = str(content)
        bbox = self._draw.textbbox((0, 0), txt, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        draw_x = x
        svg_anchor = "start"
        if anchor == "middle":
            draw_x = x - tw / 2
            svg_anchor = "middle"
        elif anchor == "end":
            draw_x = x - tw
            svg_anchor = "end"
        self._draw.text((draw_x, y - th * 0.15), txt, fill=_hex_to_rgba(fill), font=font)
        weight = "700" if bold else "400"
        svg_y = y + size * 0.78
        self._svg_elements.append(
            f'<text x="{x:.1f}" y="{svg_y:.1f}" fill="{fill}" font-size="{size}" '
            f'font-weight="{weight}" font-family="{font_family}" text-anchor="{svg_anchor}">'
            f"{_xml_esc(txt)}</text>"
        )

    def badge(
        self,
        x: float,
        y: float,
        label: str,
        *,
        bg: str = "#0F172A",
        fg: str = "#F8FAFC",
        border: str | None = None,
        size: int = 13,
        pad_x: int = 12,
        pad_y: int = 6,
    ) -> float:
        font = _get_font(size=size, bold=True)
        bbox = self._draw.textbbox((0, 0), label, font=font)
        tw = bbox[2] - bbox[0]
        w = tw + pad_x * 2
        h = size + pad_y * 2
        self.rect(x, y, w, h, fill=bg, stroke=border or bg, stroke_width=1, rx=8)
        self.text(x + w / 2, y + pad_y - 1, label, size=size, fill=fg, bold=True, anchor="middle")
        return w

    def bilingual_callout(
        self,
        target_x: float,
        target_y: float,
        box_x: float,
        box_y: float,
        label_en: str,
        label_vernacular: str = "",
        *,
        accent: str = "#0284C7",
        box_w: float = 250,
    ) -> None:
        box_h = 54 if label_vernacular else 36
        anchor_x = box_x if box_x > target_x else box_x + box_w
        anchor_y = box_y + box_h / 2
        elbow_x = (target_x + anchor_x) / 2
        self.polyline(
            [(target_x, target_y), (elbow_x, anchor_y), (anchor_x, anchor_y)],
            stroke=accent,
            stroke_width=2,
        )
        self.circle(target_x, target_y, 4.5, fill=accent, stroke="#FFFFFF", stroke_width=1)
        self.rect(
            box_x,
            box_y,
            box_w,
            box_h,
            fill="#FFFFFF",
            stroke=accent,
            stroke_width=2,
            rx=8,
            fill_alpha=245,
        )
        self.rect(box_x, box_y, 6, box_h, fill=accent, stroke=None, rx=3)
        self.text(box_x + 14, box_y + 7, label_en, size=14, fill="#0F172A", bold=True)
        if label_vernacular:
            self.text(box_x + 14, box_y + 28, label_vernacular, size=13, fill="#0369A1", bold=False)

    def header_banner(
        self,
        title: str,
        subtitle: str,
        subject_badge: str,
        *,
        accent: str = "#0F172A",
        highlight: str = "#0284C7",
    ) -> None:
        self.rect(24, 20, self.width - 48, 86, fill=accent, stroke=highlight, stroke_width=2, rx=12)
        self.rect(24, 20, 12, 86, fill=highlight, stroke=None, rx=4)
        self.text(52, 36, title, size=24, fill="#F8FAFC", bold=True)
        self.text(52, 70, subtitle, size=14, fill="#94A3B8", bold=False)
        self.badge(
            self.width - 24 - max(170, len(subject_badge) * 9),
            38,
            subject_badge.upper(),
            bg=highlight,
            fg="#FFFFFF",
            size=13,
        )

    def provenance_footer(self, footer_text: str) -> None:
        y0 = self.height - 48
        self.rect(24, y0, self.width - 48, 32, fill="#0F172A", stroke="#334155", stroke_width=1, rx=6)
        self.text(
            40,
            y0 + 8,
            footer_text,
            size=12,
            fill="#CBD5E1",
            font_family="Menlo, Consolas, monospace",
        )
        self.text(
            self.width - 40,
            y0 + 8,
            "CIANFHOGHLAIM • BILINGUAL SYLLABUS STUDIO",
            size=11,
            fill="#38BDF8",
            bold=True,
            anchor="end",
        )

    def to_svg(self) -> str:
        inner = "\n  ".join(self._svg_elements)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" '
            f'width="{self.width}" height="{self.height}">\n  {inner}\n</svg>\n'
        )

    def to_png_bytes(self) -> bytes:
        buf = io.BytesIO()
        self._image.save(buf, format="PNG", optimize=False)
        return buf.getvalue()


# ─── Label & Provenance Normalizers ────────────────────────────────────────


def _pair_labels(
    defaults: list[tuple[str, str]],
    labels_en: list[str] | dict[str, str] | None,
    labels_vernacular: list[str] | dict[str, str] | None,
) -> list[tuple[str, str]]:
    en_list: list[str] = []
    ga_list: list[str] = []
    if isinstance(labels_en, dict):
        en_list = [str(v) for v in labels_en.values()]
    elif isinstance(labels_en, list):
        en_list = [str(v) for v in labels_en]

    if isinstance(labels_vernacular, dict):
        ga_list = [str(v) for v in labels_vernacular.values()]
    elif isinstance(labels_vernacular, list):
        ga_list = [str(v) for v in labels_vernacular]

    paired: list[tuple[str, str]] = []
    total = max(len(defaults), len(en_list))
    for i in range(total):
        def_en, def_ga = defaults[i] if i < len(defaults) else (f"Component {i + 1}", f"Comhpháirt {i + 1}")
        en = en_list[i] if i < len(en_list) and en_list[i] else def_en
        ga = ga_list[i] if i < len(ga_list) and ga_list[i] else def_ga
        paired.append((en, ga))
    return paired


def _format_provenance(
    provenance_footer: str,
    source_pdf_sha256: str,
    page_number: int | None,
    subject: str,
    diagram_kind: str,
) -> str:
    if provenance_footer.strip():
        if source_pdf_sha256 and source_pdf_sha256[:12] not in provenance_footer:
            p_str = f" • p.{page_number}" if page_number is not None else ""
            return f"{provenance_footer.strip()} | sha256:{source_pdf_sha256[:12]}{p_str}"
        return provenance_footer.strip()
    sha_short = (
        source_pdf_sha256[:12]
        if source_pdf_sha256
        else hashlib.sha256(f"{subject}:{diagram_kind}".encode()).hexdigest()[:12]
    )
    page_part = f"p.{page_number}" if page_number is not None else "p.1"
    return f"PROVENANCE • source_pdf_sha256:{sha_short} • {page_part} • {subject.upper()} / {diagram_kind}"


# ─── Chemistry Apparatus Blueprint Renderers ───────────────────────────────


def _render_chemistry_titration(
    canvas: DualVectorRasterCanvas,
    title: str,
    labels: list[tuple[str, str]],
    apparatus: list[dict[str, Any]] | None,
) -> None:
    canvas.header_banner(
        title or "Acid–Base Volumetric Titration / Toirtmheascadh Aigéad–Bun",
        "LC Chemistry Mandatory Experiment Blueprint • Bilingual EN / GA Callouts",
        "CHEMISTRY • TITRATION",
        accent="#0F172A",
        highlight="#0284C7",
    )

    # Bench surface & white ceramic tile
    canvas.line(120, 770, 1080, 770, stroke="#475569", stroke_width=4)
    canvas.rect(470, 748, 220, 22, fill="#FFFFFF", stroke="#64748B", stroke_width=2, rx=4)

    # Retort stand base, vertical steel rod & bosshead clamp
    canvas.rect(340, 750, 140, 20, fill="#334155", stroke="#0F172A", stroke_width=2, rx=3)
    canvas.rect(388, 160, 14, 590, fill="#64748B", stroke="#1E293B", stroke_width=2)
    canvas.rect(384, 310, 185, 14, fill="#475569", stroke="#0F172A", stroke_width=2, rx=3)
    canvas.rect(558, 298, 34, 38, fill="#94A3B8", stroke="#1E293B", stroke_width=2, rx=5)

    # Burette tube, liquid column, curved meniscus, graduation ticks & stopcock
    bx, by, bw, bh = 564, 155, 22, 340
    canvas.rect(bx, by, bw, bh, fill="#F0F9FF", stroke="#0369A1", stroke_width=2, fill_alpha=210)
    # Titrant solution fill + curved meniscus
    canvas.rect(bx + 2, by + 65, bw - 4, bh - 67, fill="#BAE6FD", stroke=None, fill_alpha=210)
    canvas.ellipse(bx + bw / 2, by + 65, (bw - 4) / 2, 5, fill="#38BDF8", stroke="#0284C7", stroke_width=2)
    for tick_y in range(by + 20, by + bh - 15, 16):
        tick_len = 11 if ((tick_y - by) // 16) % 5 == 0 else 6
        canvas.line(bx + 2, tick_y, bx + 2 + tick_len, tick_y, stroke="#0C4A6E", stroke_width=1)

    # Stopcock valve + narrow burette jet + falling titrant droplet
    canvas.polygon([(bx, by + bh), (bx + bw, by + bh), (bx + 15, by + bh + 46), (bx + 7, by + bh + 46)], fill="#E0F2FE", stroke="#0369A1", stroke_width=2)
    canvas.rect(bx - 16, by + bh + 14, bw + 32, 10, fill="#0284C7", stroke="#0F172A", stroke_width=2, rx=4)
    canvas.circle(bx + bw + 14, by + bh + 19, 7, fill="#0EA5E9", stroke="#0F172A", stroke_width=2)
    canvas.circle(bx + bw / 2, by + bh + 60, 4, fill="#38BDF8", stroke="#0284C7", stroke_width=1)

    # Conical (Erlenmeyer) flask on white tile with pink phenolphthalein indicator tint
    cx = bx + bw / 2
    # Indicator liquid polygon inside conical flask
    canvas.polygon(
        [(cx - 50, 675), (cx + 50, 675), (cx + 76, 742), (cx - 76, 742)],
        fill="#FBCFE8",
        stroke="#DB2777",
        stroke_width=1,
        fill_alpha=225,
    )
    canvas.ellipse(cx, 675, 50, 7, fill="#F9A8D4", stroke="#DB2777", stroke_width=1)
    # Conical flask glass outline
    canvas.polyline(
        [
            (cx - 18, 575),
            (cx - 18, 615),
            (cx - 80, 744),
            (cx + 80, 744),
            (cx + 18, 615),
            (cx + 18, 575),
        ],
        stroke="#0F172A",
        stroke_width=3,
    )
    canvas.ellipse(cx, 575, 20, 5, fill="#FFFFFF", stroke="#0F172A", stroke_width=2)

    # Bilingual Callouts
    canvas.bilingual_callout(bx + bw, by + 65, 720, 155, labels[0][0], labels[0][1], accent="#0284C7", box_w=390)
    canvas.bilingual_callout(bx + bw, by + 180, 720, 240, labels[1][0], labels[1][1], accent="#0369A1", box_w=390)
    canvas.bilingual_callout(bx + bw + 16, by + bh + 19, 720, 485, labels[2][0], labels[2][1], accent="#0EA5E9", box_w=390)
    canvas.bilingual_callout(cx + 56, 650, 720, 585, labels[3][0], labels[3][1], accent="#DB2777", box_w=390)
    canvas.bilingual_callout(cx + 68, 708, 720, 670, labels[4][0], labels[4][1], accent="#BE185D", box_w=390)
    canvas.bilingual_callout(395, 317, 65, 280, labels[5][0], labels[5][1], accent="#475569", box_w=275)
    canvas.bilingual_callout(490, 758, 65, 695, labels[6][0], labels[6][1], accent="#64748B", box_w=275)

    if apparatus:
        names = ", ".join(str(a.get("name_en") or a.get("name") or "") for a in apparatus[:5] if a)
        if names:
            canvas.badge(65, 130, f"Apparatus Spec: {names[:62]}", bg="#E0F2FE", fg="#0C4A6E", border="#0284C7", size=12)


def _render_chemistry_distillation(
    canvas: DualVectorRasterCanvas,
    title: str,
    labels: list[tuple[str, str]],
) -> None:
    canvas.header_banner(
        title or "Simple & Liebig Condenser Distillation / Driogadh le Comhdhlúthadán Liebig",
        "LC Chemistry Apparatus Blueprint • Thermal Separation & Cooling Jacket Flow",
        "CHEMISTRY • DISTILLATION",
        accent="#0F172A",
        highlight="#EA580C",
    )
    canvas.line(80, 770, 1120, 770, stroke="#475569", stroke_width=4)

    # Tripod & Heating Mantle / Bunsen Heat Source
    fx, fy = 300, 540
    canvas.rect(235, 635, 130, 135, fill="#F1F5F9", stroke="#334155", stroke_width=2, rx=6)
    canvas.polygon([(285, 635), (300, 595), (315, 635)], fill="#F97316", stroke="#EA580C", stroke_width=2)
    canvas.polygon([(292, 635), (300, 608), (308, 635)], fill="#FACC15", stroke=None)

    # Round-bottom flask + boiling solution + anti-bumping granules
    canvas.circle(fx, fy, 74, fill="#FFF7ED", stroke="#0F172A", stroke_width=3)
    canvas.ellipse(fx, fy + 20, 68, 42, fill="#FED7AA", stroke="#EA580C", stroke_width=1, fill_alpha=220)
    for gx in (-22, -6, 12, 24):
        canvas.circle(fx + gx, fy + 52, 4, fill="#78350F", stroke=None)
    # Still head neck + thermometer adapter
    canvas.rect(fx - 16, 330, 32, 140, fill="#F8FAFC", stroke="#0F172A", stroke_width=3)
    canvas.rect(fx - 5, 195, 10, 195, fill="#FFFFFF", stroke="#334155", stroke_width=2)
    canvas.circle(fx, 392, 9, fill="#DC2626", stroke="#7F1D1D", stroke_width=2)
    canvas.line(fx, 235, fx, 390, stroke="#DC2626", stroke_width=3)

    # Sloped Liebig Condenser inner tube + outer cooling water jacket
    x1, y1 = fx + 16, 365
    x2, y2 = 815, 555
    # Outer water jacket polygon
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    nx, ny = -dy / length * 26, dx / length * 26
    jacket_pts = [
        (x1 + 55 + nx, y1 + 13 + ny),
        (x2 - 55 + nx, y2 - 13 + ny),
        (x2 - 55 - nx, y2 - 13 - ny),
        (x1 + 55 - nx, y1 + 13 - ny),
    ]
    canvas.polygon(jacket_pts, fill="#BAE6FD", stroke="#0284C7", stroke_width=3, fill_alpha=200)
    # Inner vapor/condensate tube
    canvas.line(x1, y1, x2, y2, stroke="#0F172A", stroke_width=8)
    canvas.line(x1, y1, x2, y2, stroke="#E0F2FE", stroke_width=4)

    # Cold Water IN (lower port) & Warm Water OUT (upper port) arrows
    in_px, in_py = x2 - 80 - nx, y2 - 19 - ny
    canvas.arrow(in_px + 10, in_py + 58, in_px, in_py, stroke="#0284C7", stroke_width=3)
    out_px, out_py = x1 + 85 + nx, y1 + 20 + ny
    canvas.arrow(out_px, out_py, out_px + 12, out_py - 58, stroke="#0EA5E9", stroke_width=3)

    # Receiving flask at right
    rx_c = 845
    canvas.polyline([(x2, y2), (rx_c, y2 + 35), (rx_c, 625)], stroke="#0F172A", stroke_width=4)
    canvas.polygon(
        [(rx_c - 44, 710), (rx_c + 44, 710), (rx_c + 64, 766), (rx_c - 64, 766)],
        fill="#E0F2FE",
        stroke="#0284C7",
        stroke_width=1,
    )
    canvas.polyline(
        [(rx_c - 16, 620), (rx_c - 16, 650), (rx_c - 66, 768), (rx_c + 66, 768), (rx_c + 16, 650), (rx_c + 16, 620)],
        stroke="#0F172A",
        stroke_width=3,
    )

    # Bilingual Callouts
    canvas.bilingual_callout(fx + 5, 225, 430, 155, labels[0][0], labels[0][1], accent="#DC2626", box_w=355)
    canvas.bilingual_callout(fx - 72, fy, 45, 415, labels[1][0], labels[1][1], accent="#EA580C", box_w=240)
    canvas.bilingual_callout(235, 675, 45, 665, labels[2][0], labels[2][1], accent="#D97706", box_w=240)
    canvas.bilingual_callout(585, 445, 765, 250, labels[3][0], labels[3][1], accent="#0284C7", box_w=375)
    canvas.bilingual_callout(out_px + 12, out_py - 58, 430, 235, labels[4][0], labels[4][1], accent="#0EA5E9", box_w=310)
    canvas.bilingual_callout(in_px + 10, in_py + 58, 450, 620, labels[5][0], labels[5][1], accent="#0369A1", box_w=315)
    canvas.bilingual_callout(rx_c + 55, 720, 885, 510, labels[6][0], labels[6][1], accent="#0F172A", box_w=275)


def _render_chemistry_gas_collection(
    canvas: DualVectorRasterCanvas,
    title: str,
    labels: list[tuple[str, str]],
) -> None:
    canvas.header_banner(
        title or "Gas Collection Over Water / Bailiú Gáis os cionn Uisce",
        "LC Chemistry Reaction & Downward Displacement of Water Blueprint",
        "CHEMISTRY • GAS COLLECTION",
        accent="#0F172A",
        highlight="#0D9488",
    )
    canvas.line(80, 770, 1120, 770, stroke="#475569", stroke_width=4)

    # Conical reaction flask at left
    fx = 280
    canvas.polygon([(fx - 56, 685), (fx + 56, 685), (fx + 78, 766), (fx - 78, 766)], fill="#CCFBF1", stroke="#0D9488", stroke_width=1)
    for bx_off, by_off in [(-20, 740), (5, 725), (18, 748), (-8, 705), (10, 695)]:
        canvas.circle(fx + bx_off, by_off, 5, fill="#FFFFFF", stroke="#0D9488", stroke_width=2)
    canvas.polyline(
        [(fx - 18, 555), (fx - 18, 600), (fx - 82, 768), (fx + 82, 768), (fx + 18, 600), (fx + 18, 555)],
        stroke="#0F172A",
        stroke_width=3,
    )
    # Rubber stopper
    canvas.polygon([(fx - 21, 535), (fx + 21, 535), (fx + 17, 562), (fx - 17, 562)], fill="#334155", stroke="#0F172A", stroke_width=2)

    # Water trough & beehive shelf at right
    tx, ty, tw, th = 600, 610, 380, 158
    canvas.rect(tx, ty + 35, tw, th - 35, fill="#BAE6FD", stroke=None, fill_alpha=210)
    canvas.polyline([(tx, ty), (tx, ty + th), (tx + tw, ty + th), (tx + tw, ty)], stroke="#0F172A", stroke_width=3)
    # Beehive shelf
    canvas.rect(755, 726, 80, 42, fill="#CBD5E1", stroke="#334155", stroke_width=2, rx=4)

    # Inverted graduated cylinder with trapped gas space at top + rising bubbles
    gx, gy, gw, gh = 767, 250, 56, 476
    canvas.rect(gx, gy, gw, gh, fill="#F8FAFC", stroke="#0F172A", stroke_width=3, rx=6)
    canvas.rect(gx + 3, gy + 135, gw - 6, gh - 135, fill="#7DD3FC", stroke=None, fill_alpha=210)
    canvas.line(gx + 3, gy + 135, gx + gw - 3, gy + 135, stroke="#0284C7", stroke_width=2)
    for tick_y in range(gy + 30, gy + gh - 20, 22):
        canvas.line(gx + 4, tick_y, gx + 18, tick_y, stroke="#0F172A", stroke_width=1)
    for by_b in (700, 640, 560, 470, 410):
        canvas.circle(gx + gw / 2, by_b, 5, fill="#FFFFFF", stroke="#0284C7", stroke_width=2)

    # Delivery tube from stopper into beehive shelf under cylinder
    canvas.polyline(
        [(fx, 535), (fx, 470), (520, 470), (520, 748), (795, 748), (795, 720)],
        stroke="#0D9488",
        stroke_width=5,
    )

    canvas.bilingual_callout(fx - 55, 695, 45, 310, labels[0][0], labels[0][1], accent="#0D9488", box_w=310)
    canvas.bilingual_callout(440, 470, 355, 225, labels[1][0], labels[1][1], accent="#0F766E", box_w=330)
    canvas.bilingual_callout(gx + gw, gy + 70, 865, 240, labels[2][0], labels[2][1], accent="#0284C7", box_w=295)
    canvas.bilingual_callout(gx + gw, gy + 260, 865, 360, labels[3][0], labels[3][1], accent="#0369A1", box_w=295)
    canvas.bilingual_callout(tx + tw - 20, ty + 80, 865, 490, labels[4][0], labels[4][1], accent="#334155", box_w=295)


def _render_chemistry_calorimetry_or_generic(
    canvas: DualVectorRasterCanvas,
    title: str,
    diagram_kind: str,
    labels: list[tuple[str, str]],
    apparatus: list[dict[str, Any]] | None,
) -> None:
    canvas.header_banner(
        title or "Calorimetry & Mandatory Apparatus Blueprint / Calraiméadracht & Fearas",
        "LC Chemistry Structured Apparatus Layout • Bilingual EN / GA Specification",
        f"CHEMISTRY • {diagram_kind.upper()}",
        accent="#0F172A",
        highlight="#7C3AED",
    )

    if apparatus and len(apparatus) > 0:
        # Dynamic blueprint grid laying out every ChemistryMandatoryExperiment apparatus dict
        cols = min(3, max(1, len(apparatus)))
        card_w = (canvas.width - 120 - (cols - 1) * 28) / cols
        rows = math.ceil(len(apparatus) / cols)
        card_h = min(210, max(145, (canvas.height - 230 - (rows - 1) * 24) / max(1, rows)))

        for idx, item in enumerate(apparatus[:9]):
            r, c = divmod(idx, cols)
            x = 60 + c * (card_w + 28)
            y = 140 + r * (card_h + 24)
            name_en = str(item.get("name_en") or item.get("name") or item.get("item") or f"Apparatus {idx + 1}")
            name_ga = str(item.get("name_ga") or item.get("vernacular") or item.get("irish") or f"Fearas {idx + 1}")
            purpose = str(item.get("purpose") or item.get("role") or item.get("spec") or "Mandatory volumetric/thermal step")
            qty = str(item.get("quantity") or item.get("volume") or f"Step {idx + 1}")

            canvas.rect(x, y, card_w, card_h, fill="#FFFFFF", stroke="#7C3AED", stroke_width=2, rx=12)
            canvas.rect(x, y, card_w, 38, fill="#EDE9FE", stroke="#7C3AED", stroke_width=1, rx=10)
            canvas.badge(x + 12, y + 7, f"#{idx + 1} • {qty}", bg="#7C3AED", fg="#FFFFFF", size=11, pad_x=8, pad_y=4)
            # Mini vessel schematic icon inside card
            ix, iy = x + card_w - 46, y + 66
            canvas.circle(ix, iy + 24, 20, fill="#F5F3FF", stroke="#6D28D9", stroke_width=2)
            canvas.rect(ix - 6, iy - 8, 12, 18, fill="#DDD6FE", stroke="#6D28D9", stroke_width=2)

            canvas.text(x + 16, y + 50, name_en[:34], size=16, fill="#0F172A", bold=True)
            canvas.text(x + 16, y + 74, name_ga[:36], size=14, fill="#6D28D9", bold=False)
            canvas.text(x + 16, y + 104, purpose[:46], size=12, fill="#475569", bold=False)
            if c < cols - 1 and idx + 1 < len(apparatus):
                canvas.arrow(x + card_w + 4, y + card_h / 2, x + card_w + 24, y + card_h / 2, stroke="#7C3AED", stroke_width=2)
        return

    # Standard insulated double-cup calorimeter schematic
    cx = 520
    canvas.line(120, 770, 1080, 770, stroke="#475569", stroke_width=4)
    # Outer & inner insulated polystyrene / copper cups
    canvas.rect(cx - 135, 450, 270, 318, fill="#F1F5F9", stroke="#334155", stroke_width=3, rx=10)
    canvas.rect(cx - 105, 480, 210, 265, fill="#FFFFFF", stroke="#7C3AED", stroke_width=3, rx=8)
    canvas.rect(cx - 101, 565, 202, 176, fill="#DDD6FE", stroke=None, fill_alpha=220)
    # Insulated lid
    canvas.rect(cx - 150, 426, 300, 24, fill="#475569", stroke="#0F172A", stroke_width=2, rx=5)
    # Thermometer & glass stirrer
    canvas.rect(cx - 28, 200, 12, 485, fill="#FFFFFF", stroke="#0F172A", stroke_width=2)
    canvas.line(cx - 22, 265, cx - 22, 685, stroke="#DC2626", stroke_width=4)
    canvas.circle(cx - 22, 690, 10, fill="#DC2626", stroke="#7F1D1D", stroke_width=2)
    canvas.line(cx + 38, 225, cx + 38, 695, stroke="#0284C7", stroke_width=4)
    canvas.circle(cx + 38, 700, 14, fill=None, stroke="#0284C7", stroke_width=3)
    canvas.badge(72, 155, "ΔH = -m · c · ΔT  (Enthalpy of Neutralisation)", bg="#EDE9FE", fg="#5B21B6", border="#7C3AED", size=14)

    canvas.bilingual_callout(cx - 16, 260, 725, 210, labels[0][0], labels[0][1], accent="#DC2626", box_w=390)
    canvas.bilingual_callout(cx + 38, 290, 725, 310, labels[1][0], labels[1][1], accent="#0284C7", box_w=390)
    canvas.bilingual_callout(cx + 148, 438, 725, 420, labels[2][0], labels[2][1], accent="#475569", box_w=390)
    canvas.bilingual_callout(cx + 105, 620, 725, 555, labels[3][0], labels[3][1], accent="#7C3AED", box_w=390)


# ─── Computer Science Infographic & Hickman Data-Card Renderers ────────────


def _render_cs_infographic(
    canvas: DualVectorRasterCanvas,
    title: str,
    diagram_kind: str,
    labels: list[tuple[str, str]],
    nodes: list[dict[str, Any]] | None,
    pedagogy_badges: list[str] | None,
) -> None:
    kind_norm = diagram_kind.lower().replace("_", "")
    badges = pedagogy_badges or ["PRIMM: Predict", "Run & Investigate", "Modify & Make", "NCCA Strand 1–3"]

    canvas.header_banner(
        title or f"Computer Science Specification Infographic • {diagram_kind}",
        "Hickman Typographic Grid • Bilingual EN / GA Systems & Algorithmic Literacy",
        f"CS • {diagram_kind.upper()}",
        accent="#090D16",
        highlight="#10B981",
    )

    # Pedagogy / PRIMM badge rail
    bx = 40.0
    for b_text in badges[:5]:
        w = canvas.badge(bx, 122, b_text, bg="#ECFDF5", fg="#065F46", border="#10B981", size=12)
        bx += w + 12

    if "truthtable" in kind_norm:
        # Logic Gate schematic + Full Boolean Truth Table
        canvas.rect(48, 178, 440, 620, fill="#FFFFFF", stroke="#0F172A", stroke_width=2, rx=12)
        canvas.text(72, 200, "Boolean Logic Circuit / Ciorcad Boole", size=18, fill="#0F172A", bold=True)
        canvas.text(72, 228, "Q = (A ∧ B) ∨ (A ⊕ B)", size=16, fill="#059669", bold=True, font_family="Menlo, monospace")
        # Input wires & gate boxes
        canvas.line(85, 330, 195, 330, stroke="#0F172A", stroke_width=3)
        canvas.line(85, 385, 195, 385, stroke="#0F172A", stroke_width=3)
        canvas.text(62, 320, "A", size=18, fill="#0F172A", bold=True)
        canvas.text(62, 375, "B", size=18, fill="#0F172A", bold=True)
        canvas.rect(195, 310, 105, 95, fill="#D1FAE5", stroke="#059669", stroke_width=3, rx=22)
        canvas.text(247, 346, "AND / ∧", size=15, fill="#065F46", bold=True, anchor="middle")
        canvas.rect(195, 455, 105, 95, fill="#E0F2FE", stroke="#0284C7", stroke_width=3, rx=22)
        canvas.text(247, 491, "XOR / ⊕", size=15, fill="#075985", bold=True, anchor="middle")
        canvas.line(130, 330, 130, 480, stroke="#0284C7", stroke_width=2)
        canvas.line(130, 480, 195, 480, stroke="#0284C7", stroke_width=2)
        canvas.line(155, 385, 155, 525, stroke="#0284C7", stroke_width=2)
        canvas.line(155, 525, 195, 525, stroke="#0284C7", stroke_width=2)
        canvas.arrow(300, 358, 355, 415, stroke="#0F172A", stroke_width=3)
        canvas.arrow(300, 502, 355, 445, stroke="#0F172A", stroke_width=3)
        canvas.rect(355, 390, 95, 80, fill="#FEF3C7", stroke="#D97706", stroke_width=3, rx=18)
        canvas.text(402, 420, "OR / ∨", size=15, fill="#92400E", bold=True, anchor="middle")

        # Truth Table Grid at right
        tx, ty = 520, 178
        cols_hdr = ["A", "B", "¬A", "A ∧ B (AND)", "A ∨ B (OR)", "A ⊕ B (XOR)"]
        col_w = 104
        canvas.rect(tx, ty, col_w * len(cols_hdr), 56, fill="#0F172A", stroke="#0F172A", stroke_width=2, rx=6)
        for ci, ch in enumerate(cols_hdr):
            canvas.text(tx + ci * col_w + col_w / 2, ty + 18, ch, size=14, fill="#F8FAFC", bold=True, anchor="middle")
        rows_bits = [
            (0, 0, 1, 0, 0, 0),
            (0, 1, 1, 0, 1, 1),
            (1, 0, 0, 0, 1, 1),
            (1, 1, 0, 1, 1, 0),
        ]
        for ri, bits in enumerate(rows_bits):
            ry = ty + 64 + ri * 95
            for ci, bit in enumerate(bits):
                bg_c = "#D1FAE5" if bit == 1 else "#F8FAFC"
                fg_c = "#065F46" if bit == 1 else "#475569"
                canvas.rect(tx + ci * col_w, ry, col_w - 4, 86, fill=bg_c, stroke="#CBD5E1", stroke_width=2, rx=6)
                canvas.text(
                    tx + ci * col_w + (col_w - 4) / 2,
                    ry + 28,
                    str(bit),
                    size=24,
                    fill=fg_c,
                    bold=True,
                    anchor="middle",
                    font_family="Menlo, monospace",
                )
        return

    if "statemachine" in kind_norm:
        state_items = nodes or [
            {"id": "S0", "en": labels[0][0], "ga": labels[0][1]},
            {"id": "S1", "en": labels[1][0], "ga": labels[1][1]},
            {"id": "S2", "en": labels[2][0], "ga": labels[2][1]},
            {"id": "S3", "en": labels[3][0], "ga": labels[3][1]},
        ]
        centers = [(210, 390), (480, 275), (760, 390), (480, 565)]
        canvas.arrow(85, 390, 138, 390, stroke="#10B981", stroke_width=4)
        canvas.text(65, 355, "START / TÚS", size=12, fill="#059669", bold=True)
        for idx, st in enumerate(state_items[:4]):
            cx, cy = centers[idx]
            is_accept = idx == len(state_items[:4]) - 1
            canvas.circle(cx, cy, 70, fill="#FFFFFF", stroke="#0F172A", stroke_width=3)
            if is_accept:
                canvas.circle(cx, cy, 60, fill="#ECFDF5", stroke="#10B981", stroke_width=2)
            sid = str(st.get("id", f"S{idx}"))
            en = str(st.get("en") or st.get("label") or f"State {idx}")
            ga = str(st.get("ga") or st.get("vernacular") or f"Staid {idx}")
            canvas.badge(cx - 24, cy - 48, sid, bg="#0F172A", fg="#34D399", size=12, pad_x=10, pad_y=3)
            canvas.text(cx, cy - 6, en[:18], size=14, fill="#0F172A", bold=True, anchor="middle")
            canvas.text(cx, cy + 18, ga[:20], size=12, fill="#059669", anchor="middle")

        transitions = [
            (centers[0], centers[1], "clk / event_fetch"),
            (centers[1], centers[2], "decode_ok / díchódú"),
            (centers[2], centers[3], "commit / críochnaigh"),
            (centers[3], centers[0], "reset / athshocraigh"),
        ]
        for (x1, y1), (x2, y2), t_lbl in transitions:
            ang = math.atan2(y2 - y1, x2 - x1)
            sx, sy = x1 + 74 * math.cos(ang), y1 + 74 * math.sin(ang)
            ex, ey = x2 - 74 * math.cos(ang), y2 - 74 * math.sin(ang)
            canvas.arrow(sx, sy, ex, ey, stroke="#0284C7", stroke_width=3)
            mx, my = (sx + ex) / 2, (sy + ey) / 2 - 18
            canvas.badge(mx - 72, my, t_lbl, bg="#F0F9FF", fg="#0369A1", border="#0284C7", size=11, pad_x=8, pad_y=3)
        return

    if "taxonomy" in kind_norm:
        # Hickman-inspired Swiss Typographic Grid TaxonomyDataCard
        canvas.rect(40, 170, canvas.width - 80, 635, fill="#FFFFFF", stroke="#0F172A", stroke_width=3, rx=4)
        canvas.rect(40, 170, canvas.width - 80, 48, fill="#0F172A", stroke="#0F172A", stroke_width=1)
        canvas.text(60, 184, "CLASSIFICATION MATRIX // STRAND TAXONOMY DATA PAGE", size=14, fill="#34D399", bold=True, font_family="Menlo, monospace")
        canvas.text(canvas.width - 60, 184, "REF: NCCA-LC-CS-04", size=13, fill="#F8FAFC", bold=True, anchor="end", font_family="Menlo, monospace")

        quad_specs = [
            ("01 // COMPUTATIONAL THINKING", "Smaointeoireacht Ríomhaireachtúil", labels[0][0], labels[0][1], "#10B981"),
            ("02 // ALGORITHMS & COMPLEXITY", "Algartaim & Coimpléascacht O(n log n)", labels[1][0], labels[1][1], "#0284C7"),
            ("03 // SYSTEMS & ARCHITECTURE", "Ailtireacht Córas & Von Neumann", labels[2][0], labels[2][1], "#7C3AED"),
            ("04 // EVALUATION & ETHICS", "Meastóireacht, Sonraí & Eitic AI", labels[3][0], labels[3][1], "#EA580C"),
        ]
        cell_w = (canvas.width - 140) / 2
        cell_h = 245
        for idx, (hdr, sub_ga, item_en, item_ga, col) in enumerate(quad_specs):
            r, c = divmod(idx, 2)
            cx = 60 + c * (cell_w + 20)
            cy = 240 + r * (cell_h + 22)
            canvas.rect(cx, cy, cell_w, cell_h, fill="#F8FAFC", stroke="#0F172A", stroke_width=2, rx=6)
            canvas.rect(cx, cy, 10, cell_h, fill=col, stroke=None)
            canvas.text(cx + 26, cy + 18, hdr, size=14, fill=col, bold=True, font_family="Menlo, monospace")
            canvas.text(cx + 26, cy + 44, sub_ga, size=15, fill="#0F172A", bold=True)
            canvas.line(cx + 26, cy + 76, cx + cell_w - 20, cy + 76, stroke="#CBD5E1", stroke_width=2)
            canvas.text(cx + 26, cy + 96, f"• EN: {item_en}", size=15, fill="#1E293B", bold=True)
            canvas.text(cx + 26, cy + 128, f"• GA: {item_ga}", size=14, fill="#0369A1")
            canvas.badge(cx + 26, cy + 178, f"TIER-{idx + 1} VERIFIED", bg="#0F172A", fg="#F8FAFC", size=11)
        return

    # Default CS: ArchitectureFlow pipeline
    flow_nodes = nodes or [
        {"stage": "STAGE 01", "en": labels[0][0], "ga": labels[0][1], "color": "#0284C7"},
        {"stage": "STAGE 02", "en": labels[1][0], "ga": labels[1][1], "color": "#10B981"},
        {"stage": "STAGE 03", "en": labels[2][0], "ga": labels[2][1], "color": "#7C3AED"},
        {"stage": "STAGE 04", "en": labels[3][0], "ga": labels[3][1], "color": "#EA580C"},
    ]
    n = min(4, len(flow_nodes))
    box_w = 230
    gap = (canvas.width - 100 - n * box_w) / max(1, n - 1)
    for i, nd in enumerate(flow_nodes[:n]):
        nx = 50 + i * (box_w + gap)
        ny = 310
        col = str(nd.get("color", "#0284C7"))
        canvas.rect(nx, ny, box_w, 250, fill="#FFFFFF", stroke=col, stroke_width=3, rx=14)
        canvas.rect(nx, ny, box_w, 46, fill=col, stroke=col, stroke_width=1, rx=12)
        canvas.text(nx + box_w / 2, ny + 13, str(nd.get("stage", f"NODE {i + 1}")), size=14, fill="#FFFFFF", bold=True, anchor="middle", font_family="Menlo, monospace")
        canvas.text(nx + 18, ny + 76, str(nd.get("en", f"Module {i + 1}"))[:24], size=16, fill="#0F172A", bold=True)
        canvas.text(nx + 18, ny + 108, str(nd.get("ga", f"Modúl {i + 1}"))[:26], size=14, fill="#0369A1")
        canvas.line(nx + 18, ny + 148, nx + box_w - 18, ny + 148, stroke="#E2E8F0", stroke_width=2)
        canvas.text(nx + 18, ny + 168, "Deterministic I/O Contract", size=12, fill="#64748B")
        if i < n - 1:
            canvas.arrow(nx + box_w + 6, ny + 125, nx + box_w + gap - 6, ny + 125, stroke="#0F172A", stroke_width=3)


# ─── Mathematics Concept Visual Renderers ──────────────────────────────────


def _render_mathematics_visual(
    canvas: DualVectorRasterCanvas,
    title: str,
    diagram_kind: str,
    labels: list[tuple[str, str]],
    worked_steps: list[str] | None,
    formula_ref: str | None,
) -> None:
    kind_norm = diagram_kind.lower().replace("_", "")
    f_badge = formula_ref or (
        "SEC Formula Booklet • Tables p. 13–16 (Trigonometry)"
        if "circle" in kind_norm
        else "SEC Formula Booklet • Tables p. 25–26 (Calculus)"
    )
    canvas.header_banner(
        title or "Leaving Certificate Mathematics Visual Proof & Worked Callouts",
        "Coordinate Geometry, Calculus & Trigonometric Reasoning • Bilingual EN / GA",
        "MATHEMATICS • LC HL",
        accent="#0F172A",
        highlight="#2563EB",
    )
    canvas.badge(45, 122, f_badge, bg="#DBEAFE", fg="#1E3A8A", border="#2563EB", size=13)

    # Plot frame at left
    px, py, pw, ph = 55, 172, 650, 630
    canvas.rect(px, py, pw, ph, fill="#FFFFFF", stroke="#1E293B", stroke_width=2, rx=12)

    if "circle" in kind_norm:
        ox, oy, radius = px + pw / 2, py + ph / 2, 220
        canvas.arrow(px + 35, oy, px + pw - 35, oy, stroke="#334155", stroke_width=2)
        canvas.arrow(ox, py + ph - 35, ox, py + 35, stroke="#334155", stroke_width=2)
        canvas.circle(ox, oy, radius, fill="#EFF6FF", stroke="#1D4ED8", stroke_width=3, fill_alpha=120)
        theta = math.radians(38.0)
        tx = ox + radius * math.cos(theta)
        ty = oy - radius * math.sin(theta)
        # Shaded right triangle
        canvas.polygon([(ox, oy), (tx, oy), (tx, ty)], fill="#BFDBFE", stroke="#2563EB", stroke_width=2, fill_alpha=180)
        canvas.line(ox, oy, tx, ty, stroke="#DC2626", stroke_width=4)
        canvas.line(tx, oy, tx, ty, stroke="#059669", stroke_width=4)
        canvas.line(ox, oy, tx, oy, stroke="#2563EB", stroke_width=4)
        canvas.circle(tx, ty, 6, fill="#DC2626", stroke="#FFFFFF", stroke_width=2)
        canvas.text(tx + 14, ty - 14, "P(cos θ, sin θ)", size=15, fill="#0F172A", bold=True)
        canvas.text((ox + tx) / 2, oy + 14, "cos θ", size=15, fill="#1D4ED8", bold=True, anchor="middle")
        canvas.text(tx + 12, (oy + ty) / 2, "sin θ", size=15, fill="#059669", bold=True)
        canvas.text(ox + 42, oy - 24, "θ = 38°", size=14, fill="#DC2626", bold=True)
    else:
        # Calculus curve y = 0.18*(x - 1.2)^2 + 0.8 with shaded integral + tangent + secant
        ox, oy = px + 75, py + ph - 75
        scale_x, scale_y = 115.0, 95.0
        canvas.arrow(px + 35, oy, px + pw - 35, oy, stroke="#334155", stroke_width=2)
        canvas.arrow(ox, py + ph - 30, ox, py + 35, stroke="#334155", stroke_width=2)
        canvas.text(px + pw - 45, oy + 14, "x", size=16, fill="#0F172A", bold=True)
        canvas.text(ox - 22, py + 40, "f(x)", size=16, fill="#0F172A", bold=True)

        def f_val(xv: float) -> float:
            return 0.22 * (xv - 1.1) ** 2 + 0.75

        # Shaded definite integral over [a=0.8, b=3.6]
        a_x, b_x = 0.8, 3.6
        shade_pts: list[tuple[float, float]] = [(ox + a_x * scale_x, oy)]
        for step in range(36):
            xv = a_x + (b_x - a_x) * (step / 35.0)
            shade_pts.append((ox + xv * scale_x, oy - f_val(xv) * scale_y))
        shade_pts.append((ox + b_x * scale_x, oy))
        canvas.polygon(shade_pts, fill="#93C5FD", stroke="#2563EB", stroke_width=2, fill_alpha=155)

        # Full curve polyline
        curve_pts: list[tuple[float, float]] = []
        for step in range(70):
            xv = -0.3 + 4.8 * (step / 69.0)
            yv = f_val(xv)
            sy = oy - yv * scale_y
            if sy >= py + 25:
                curve_pts.append((ox + xv * scale_x, sy))
        canvas.polyline(curve_pts, stroke="#1D4ED8", stroke_width=4)

        # Tangent at x0 = 2.6
        x0 = 2.6
        y0 = f_val(x0)
        slope = 0.44 * (x0 - 1.1)
        t_x1, t_x2 = 1.1, 4.1
        canvas.line(
            ox + t_x1 * scale_x,
            oy - (y0 + slope * (t_x1 - x0)) * scale_y,
            ox + t_x2 * scale_x,
            oy - (y0 + slope * (t_x2 - x0)) * scale_y,
            stroke="#DC2626",
            stroke_width=3,
            dashed=True,
        )
        # Secant across [a_x, b_x]
        canvas.line(
            ox + a_x * scale_x,
            oy - f_val(a_x) * scale_y,
            ox + b_x * scale_x,
            oy - f_val(b_x) * scale_y,
            stroke="#059669",
            stroke_width=2,
        )
        canvas.circle(ox + x0 * scale_x, oy - y0 * scale_y, 6, fill="#DC2626", stroke="#FFFFFF", stroke_width=2)
        canvas.text(ox + 2.1 * scale_x, oy - 0.45 * scale_y, "∫ f(x) dx", size=18, fill="#1E3A8A", bold=True, anchor="middle")

    # Worked-step callouts panel at right
    steps = worked_steps or [
        f"1. {labels[0][0]} / {labels[0][1]}",
        f"2. {labels[1][0]} / {labels[1][1]}",
        f"3. {labels[2][0]} / {labels[2][1]}",
        "4. Verify units & Formula Booklet identity / Deimhnigh na haonaid",
    ]
    rx = 735
    canvas.rect(rx, 172, 420, 630, fill="#FFFFFF", stroke="#2563EB", stroke_width=2, rx=12)
    canvas.rect(rx, 172, 420, 52, fill="#1E3A8A", stroke="#1E3A8A", stroke_width=1, rx=10)
    canvas.text(rx + 22, 188, "WORKED STEPS // CÉIMEANNA OIBRITHE", size=15, fill="#FFFFFF", bold=True)

    for idx, step_txt in enumerate(steps[:4]):
        sy = 246 + idx * 134
        canvas.rect(rx + 20, sy, 380, 114, fill="#F8FAFC", stroke="#93C5FD", stroke_width=2, rx=10)
        canvas.badge(rx + 34, sy + 12, f"STEP {idx + 1} • CÉIM {idx + 1}", bg="#2563EB", fg="#FFFFFF", size=11, pad_x=9, pad_y=3)
        line1 = step_txt[:46]
        line2 = step_txt[46:92]
        canvas.text(rx + 34, sy + 48, line1, size=14, fill="#0F172A", bold=True)
        if line2:
            canvas.text(rx + 34, sy + 72, line2, size=13, fill="#334155")


# ─── Default Bilingual Vocabularies ────────────────────────────────────────

_DEFAULT_LABELS: dict[str, list[tuple[str, str]]] = {
    "titration": [
        ("Meniscus (read at eye level)", "Meinioscas (léigh ag leibhéal na súl)"),
        ("Graduated Burette (0.05 cm³)", "Buiréad Céimnithe (Titrant)"),
        ("PTFE Stopcock Valve", "Comhla Stopchóireála"),
        ("Conical Flask (Erlenmeyer)", "Fleascán Cónúil"),
        ("Indicator Endpoint Tint", "Dath Críochphointe an Táscaire"),
        ("Retort Stand & Bosshead Clamp", "Seastán & Teanntán Saotharlainne"),
        ("White Ceramic Tile", "Tíle Ceirmeach Bán"),
    ],
    "distillation": [
        ("Thermometer at Still-Head (B.P.)", "Teirmiméadar ag Barr an Fhleascáin"),
        ("Round-Bottom Flask & Granules", "Fleascán Tóin Chruinn & Gráinníní"),
        ("Heat Source / Mantle", "Foinse Teasa / Fallaing Théite"),
        ("Liebig Water-Cooled Condenser", "Comhdhlúthadán Uisce-Fhuaraithe Liebig"),
        ("Cooling Water OUT (Top)", "Uisce Fuaraithe AMACH (Barr)"),
        ("Cold Water IN (Counter-Flow)", "Uisce Fuar ISTEACH (Bun)"),
        ("Receiving Distillate Flask", "Fleascán Glactha an Driogáit"),
    ],
    "gas_collection": [
        ("Reaction Conical Flask", "Fleascán Imoibrithe Cónúil"),
        ("Glass Delivery Tube", "Feadán Seachadta Gloine"),
        ("Collected Gas Volume", "Toirt an Gháis Bhailithe"),
        ("Inverted Graduated Cylinder", "Sorcóir Céimnithe Inbhéartaithe"),
        ("Water Trough & Beehive Shelf", "Trach Uisce & Seilf Coirceoga"),
    ],
    "calorimetry": [
        ("Precision Thermometer (ΔT)", "Teirmiméadar Beachtais (ΔT)"),
        ("Stirrer Loop", "Corraitheoir Gloine"),
        ("Insulated Lid", "Clúdach Inslithe"),
        ("Double-Walled Polystyrene Cup", "Cupán Polaistiréin Dúbailte"),
    ],
    "cs": [
        ("Input Ingestion & Parsing", "Ionchur & Parsáil Sonraí"),
        ("Algorithmic Transform Stage", "Céim Chlaochlaithe Algartamach"),
        ("State & Memory Persistence", "Buanú Cuimhne & Staid"),
        ("Verified Output & Telemetry", "Aschur Deimhnithe & Teiliméadracht"),
    ],
    "mathematics": [
        ("Define function domain & axes", "Sainigh fearann na feidhme"),
        ("Evaluate derivative f'(x₀) tangent", "Ríomh fána an tadhlaí f'(x₀)"),
        ("Integrate shaded region ∫ f(x)dx", "Comhtháthaigh an limistéar ∫ f(x)dx"),
    ],
}


# ─── Public API 1: render_scientific_diagram ───────────────────────────────


def render_scientific_diagram(
    title: str = "Scientific Syllabus Diagram",
    subject: str = "chemistry",
    diagram_kind: str = "titration",
    *,
    apparatus: list[dict[str, Any]] | None = None,
    labels_en: list[str] | dict[str, str] | None = None,
    labels_vernacular: list[str] | dict[str, str] | None = None,
    vernacular_lang: str = "ga",
    nodes: list[dict[str, Any]] | None = None,
    edges: list[dict[str, Any]] | None = None,
    pedagogy_badges: list[str] | None = None,
    worked_steps: list[str] | None = None,
    formula_ref: str | None = None,
    source_pdf_sha256: str = "",
    page_number: int | None = None,
    provenance_footer: str = "",
    width: int = 1200,
    height: int = 900,
    output_dir: str | Path | None = None,
    asset_id: str | None = None,
) -> RenderedAsset:
    """Render a deterministic, high-resolution bilingual SVG + PNG syllabus diagram."""
    aid = asset_id or str(uuid.uuid4())
    out_dir = Path(output_dir) if output_dir is not None else DEFAULT_OUTPUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    canvas = DualVectorRasterCanvas(width=width, height=height, bg="#F8FAFC")
    canvas.draw_blueprint_grid(minor_step=30, major_step=120)

    subj_norm = (subject or "chemistry").strip().lower()
    kind_norm = (diagram_kind or "titration").strip()
    kind_key = kind_norm.lower().replace("-", "_").replace(" ", "_")

    if kind_key in ("architectureflow", "architecture_flow", "statemachine", "state_machine", "truthtable", "truth_table", "taxonomydatacard", "taxonomy_data_card") or subj_norm in ("computer_science", "cs", "computing"):
        labels = _pair_labels(_DEFAULT_LABELS["cs"], labels_en, labels_vernacular)
        _render_cs_infographic(canvas, title, kind_norm, labels, nodes, pedagogy_badges)
    elif kind_key in ("unit_circle", "unitcircle", "geometry", "calculus", "calculus_curve", "function_plot", "coordinate_plot", "maths", "mathematics") or subj_norm in ("mathematics", "maths", "math"):
        labels = _pair_labels(_DEFAULT_LABELS["mathematics"], labels_en, labels_vernacular)
        _render_mathematics_visual(canvas, title, kind_norm, labels, worked_steps, formula_ref)
    elif "distill" in kind_key:
        labels = _pair_labels(_DEFAULT_LABELS["distillation"], labels_en, labels_vernacular)
        _render_chemistry_distillation(canvas, title, labels)
    elif "gas" in kind_key:
        labels = _pair_labels(_DEFAULT_LABELS["gas_collection"], labels_en, labels_vernacular)
        _render_chemistry_gas_collection(canvas, title, labels)
    elif "calorim" in kind_key or "generic" in kind_key or (apparatus and "titrat" not in kind_key):
        labels = _pair_labels(_DEFAULT_LABELS["calorimetry"], labels_en, labels_vernacular)
        _render_chemistry_calorimetry_or_generic(canvas, title, kind_norm, labels, apparatus)
    else:
        labels = _pair_labels(_DEFAULT_LABELS["titration"], labels_en, labels_vernacular)
        _render_chemistry_titration(canvas, title, labels, apparatus)

    footer = _format_provenance(
        provenance_footer=provenance_footer,
        source_pdf_sha256=source_pdf_sha256,
        page_number=page_number,
        subject=subject,
        diagram_kind=diagram_kind,
    )
    canvas.provenance_footer(footer)

    svg_text = canvas.to_svg()
    png_bytes = canvas.to_png_bytes()
    sha256 = hashlib.sha256(png_bytes).hexdigest()

    png_path = out_dir / f"{aid}.png"
    svg_path = out_dir / f"{aid}.svg"
    png_path.write_bytes(png_bytes)
    svg_path.write_text(svg_text, encoding="utf-8")

    _record_local_image_lineage(
        subject_slug=subj_norm,
        language_code=vernacular_lang,
        asset_key=aid,
        asset_kind=f"scientific_diagram:{kind_norm}",
        generator_model_key="local/image/svg-diagram-bilingual",
        prompt_text=title,
        output_uri=str(png_path),
        output_sha256=sha256,
        source_syllabus_sha256=source_pdf_sha256,
    )

    return RenderedAsset(
        asset_id=aid,
        title=title,
        subject=subject,
        diagram_kind=diagram_kind,
        vernacular_lang=vernacular_lang,
        width=canvas.width,
        height=canvas.height,
        svg=svg_text,
        png_bytes=png_bytes,
        png_b64=base64.b64encode(png_bytes).decode("ascii"),
        png_path=str(png_path),
        svg_path=str(svg_path),
        file_path=str(png_path),
        sha256=sha256,
        size_bytes=len(png_bytes),
        labels_en=[en for en, _ in labels],
        labels_vernacular=[ga for _, ga in labels],
        provenance_footer=footer,
        renderer="scientific_svg_raster",
        stub=False,
        created_at=datetime.now(UTC).isoformat(),
    )


# ─── Local GGUF Metal Diffusion Hook & Procedural Celtic/Tuatha Raster ────


def _try_gguf_metal_diffusion(
    prompt: str,
    width: int,
    height: int,
    seed: int | None,
    out_png: Path,
) -> bool:
    """Attempt local Metal GGUF diffusion if sd-cli/mflux-generate AND local weights exist."""
    if os.environ.get("CIANFHOGHLAIM_DISABLE_GGUF_CLI", "").strip().lower() in ("1", "true", "yes"):
        return False
    if not _STEDDING_HF_DIR.exists():
        return False

    weight_files = list(_STEDDING_HF_DIR.glob("**/*.gguf")) + list(
        _STEDDING_HF_DIR.glob("**/*flux*.safetensors")
    )
    diffusion_weights = [
        w
        for w in weight_files
        if any(tok in w.name.lower() for tok in ("flux", "sdxl", "stable-diffusion", "z-image", "diffusion"))
    ]
    if not diffusion_weights:
        return False

    sd_cli = shutil.which("sd-cli")
    if sd_cli:
        cmd = [
            sd_cli,
            "-m",
            str(diffusion_weights[0]),
            "-p",
            prompt,
            "-W",
            str(width),
            "-H",
            str(height),
            "-o",
            str(out_png),
        ]
        if seed is not None:
            cmd.extend(["-s", str(seed)])
        try:
            subprocess.run(cmd, check=True, timeout=180, capture_output=True)
            if out_png.exists() and out_png.stat().st_size > 1024:
                return True
        except Exception as exc:
            logger.warning("sd_cli_generation_failed: %s", exc)

    mflux_cli = shutil.which("mflux-generate")
    if mflux_cli:
        cmd = [
            mflux_cli,
            "--prompt",
            prompt,
            "--width",
            str(width),
            "--height",
            str(height),
            "--output",
            str(out_png),
        ]
        if seed is not None:
            cmd.extend(["--seed", str(seed)])
        try:
            subprocess.run(cmd, check=True, timeout=180, capture_output=True)
            if out_png.exists() and out_png.stat().st_size > 1024:
                return True
        except Exception as exc:
            logger.warning("mflux_generation_failed: %s", exc)

    return False


def _palette_from_prompt(prompt: str, style: str | None) -> tuple[str, str, str, str]:
    text = f"{prompt} {style or ''}".lower()
    if any(k in text for k in ("moss", "emerald", "forest", "celtic", "tuatha", "gaeilge")):
        return ("#062019", "#0D9488", "#34D399", "#FDE68A")
    if any(k in text for k in ("sunset", "fire", "gold", "amber", "tower", "autumn")):
        return ("#1E1108", "#D97706", "#F59E0B", "#FEF3C7")
    if any(k in text for k in ("stone", "slate", "castle", "iron", "metal")):
        return ("#0F172A", "#475569", "#94A3B8", "#E2E8F0")
    if any(k in text for k in ("ocean", "sea", "water", "atlantic", "blue")):
        return ("#081C30", "#0284C7", "#38BDF8", "#E0F2FE")
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    palettes = [
        ("#111827", "#2563EB", "#60A5FA", "#FDE68A"),
        ("#1A102B", "#7C3AED", "#C084FC", "#F5D0FE"),
        ("#0A221C", "#059669", "#34D399", "#FEF08A"),
        ("#23120B", "#EA580C", "#FB923C", "#FFEDD5"),
    ]
    return palettes[digest[0] % len(palettes)]


def _render_procedural_celtic_emblem(
    prompt: str,
    style: str | None,
    width: int,
    height: int,
    seed: int | None,
    out_dir: Path,
    asset_id: str,
) -> RenderedAsset:
    bg_hex, primary_hex, accent_hex, gold_hex = _palette_from_prompt(prompt, style)
    canvas = DualVectorRasterCanvas(width=width, height=height, bg=bg_hex)

    digest = hashlib.sha256(f"{prompt}:{style}:{seed}".encode()).digest()
    cx, cy = canvas.width / 2, canvas.height / 2
    min_dim = min(canvas.width, canvas.height)

    # Subtle deterministic atmospheric bands & stone filigree grid
    canvas.draw_blueprint_grid(
        minor_step=max(24, min_dim // 24),
        major_step=max(96, min_dim // 6),
        minor_color=primary_hex,
        major_color=accent_hex,
    )

    # Outer & inner filigree frames
    pad = 28
    canvas.rect(pad, pad, canvas.width - 2 * pad, canvas.height - 2 * pad, fill=None, stroke=gold_hex, stroke_width=3, rx=16)
    canvas.rect(pad + 12, pad + 12, canvas.width - 2 * (pad + 12), canvas.height - 2 * (pad + 12), fill=None, stroke=accent_hex, stroke_width=2, rx=12)

    # Concentric interlaced Celtic rings & 12-fold rosette knotwork polygon chords
    outer_r = min_dim * 0.33
    mid_r = min_dim * 0.24
    inner_r = min_dim * 0.13
    canvas.circle(cx, cy, outer_r, fill=primary_hex, stroke=gold_hex, stroke_width=4, fill_alpha=90)
    canvas.circle(cx, cy, mid_r, fill=bg_hex, stroke=accent_hex, stroke_width=3, fill_alpha=180)

    n_spokes = 12 + (digest[1] % 5) * 2
    ring_pts: list[tuple[float, float]] = []
    for i in range(n_spokes):
        ang = (2 * math.pi * i) / n_spokes + (digest[2] / 255.0) * 0.5
        r_use = outer_r if i % 2 == 0 else mid_r * 0.85
        px = cx + r_use * math.cos(ang)
        py = cy + r_use * math.sin(ang)
        ring_pts.append((px, py))
        # Interlaced knot satellite medallions
        sat_x = cx + ((outer_r + mid_r) / 2) * math.cos(ang)
        sat_y = cy + ((outer_r + mid_r) / 2) * math.sin(ang)
        canvas.circle(sat_x, sat_y, min_dim * 0.038, fill=primary_hex, stroke=gold_hex, stroke_width=2, fill_alpha=210)
    ring_pts.append(ring_pts[0])
    canvas.polyline(ring_pts, stroke=gold_hex, stroke_width=3)
    canvas.circle(cx, cy, inner_r, fill=primary_hex, stroke=gold_hex, stroke_width=3, fill_alpha=235)

    # Central vertical Ogham stave & deterministic Ogham notches
    stave_top, stave_bot = cy - inner_r * 0.78, cy + inner_r * 0.78
    canvas.line(cx, stave_top, cx, stave_bot, stroke=gold_hex, stroke_width=3)
    n_notches = 7
    for ni in range(n_notches):
        ny = stave_top + (stave_bot - stave_top) * ((ni + 1) / (n_notches + 1))
        mode = digest[(ni + 3) % len(digest)] % 3
        span = inner_r * 0.36
        if mode == 0:
            canvas.line(cx - span, ny, cx, ny, stroke=accent_hex, stroke_width=2)
        elif mode == 1:
            canvas.line(cx, ny, cx + span, ny, stroke=accent_hex, stroke_width=2)
        else:
            canvas.line(cx - span * 0.8, ny - 5, cx + span * 0.8, ny + 5, stroke=gold_hex, stroke_width=2)

    # Clean cartouche caption banner
    cart_y = canvas.height - 118
    canvas.rect(48, cart_y, canvas.width - 96, 68, fill="#090D16", stroke=gold_hex, stroke_width=2, rx=10, fill_alpha=230)
    short_prompt = prompt.strip().replace("\n", " ")[:68]
    style_tag = f"STYLE: {(style or 'tuatha-emblem').upper()}"
    canvas.text(68, cart_y + 12, short_prompt, size=16, fill="#F8FAFC", bold=True)
    canvas.text(68, cart_y + 39, f"TUATHA PROCEDURAL VECTOR-RASTER • {style_tag}", size=12, fill=accent_hex, font_family="Menlo, monospace")

    svg_text = canvas.to_svg()
    png_bytes = canvas.to_png_bytes()
    sha256 = hashlib.sha256(png_bytes).hexdigest()

    png_path = out_dir / f"{asset_id}.png"
    svg_path = out_dir / f"{asset_id}.svg"
    png_path.write_bytes(png_bytes)
    svg_path.write_text(svg_text, encoding="utf-8")

    return RenderedAsset(
        asset_id=asset_id,
        prompt=prompt,
        style=style,
        width=canvas.width,
        height=canvas.height,
        svg=svg_text,
        png_bytes=png_bytes,
        png_b64=base64.b64encode(png_bytes).decode("ascii"),
        png_path=str(png_path),
        svg_path=str(svg_path),
        file_path=str(png_path),
        sha256=sha256,
        size_bytes=len(png_bytes),
        renderer="procedural_svg_raster",
        stub=False,
        created_at=datetime.now(UTC).isoformat(),
    )


def _infer_scientific_kind_from_prompt(prompt: str, role: str, model: str) -> tuple[str, str] | None:
    p = prompt.lower()
    if role == "svg_diagram" or "svg-diagram" in model:
        if "distill" in p:
            return ("chemistry", "distillation")
        if "gas" in p and ("collect" in p or "trough" in p):
            return ("chemistry", "gas_collection")
        if "calorim" in p:
            return ("chemistry", "calorimetry")
        if "truth table" in p or "boolean" in p:
            return ("computer_science", "TruthTable")
        if "state machine" in p or "automaton" in p:
            return ("computer_science", "StateMachine")
        if "taxonomy" in p or "hickman" in p:
            return ("computer_science", "TaxonomyDataCard")
        if "architecture" in p:
            return ("computer_science", "ArchitectureFlow")
        if "unit circle" in p or "trigonomet" in p:
            return ("mathematics", "unit_circle")
        if any(k in p for k in ("calculus", "integral", "tangent", "secant", "curve", "axis")):
            return ("mathematics", "calculus_curve")
        return ("chemistry", "titration")

    keyword_routes = [
        ("titration", ("chemistry", "titration")),
        ("burette", ("chemistry", "titration")),
        ("distillation", ("chemistry", "distillation")),
        ("liebig", ("chemistry", "distillation")),
        ("gas collection", ("chemistry", "gas_collection")),
        ("calorimetry", ("chemistry", "calorimetry")),
        ("truth table", ("computer_science", "TruthTable")),
        ("state machine", ("computer_science", "StateMachine")),
        ("taxonomy data card", ("computer_science", "TaxonomyDataCard")),
        ("architecture flow", ("computer_science", "ArchitectureFlow")),
        ("unit circle", ("mathematics", "unit_circle")),
        ("definite integral", ("mathematics", "calculus_curve")),
    ]
    for kw, target in keyword_routes:
        if kw in p:
            return target
    return None


# ─── Public API 2: render_local_image ──────────────────────────────────────


def render_local_image(
    prompt: str,
    *,
    model: str = "local/image/flux2-dev",
    role: str = "default",
    style: str | None = None,
    width: int = 1024,
    height: int = 1024,
    seed: int | None = None,
    output_dir: str | Path | None = None,
    asset_id: str | None = None,
    diagram_kind: str | None = None,
    subject: str | None = None,
    apparatus: list[dict[str, Any]] | None = None,
    labels_en: list[str] | dict[str, str] | None = None,
    labels_vernacular: list[str] | dict[str, str] | None = None,
    provenance_footer: str = "",
) -> RenderedAsset:
    """Render an image locally via scientific SVG+PNG, Metal GGUF diffusion, or procedural Celtic raster."""
    aid = asset_id or str(uuid.uuid4())
    out_dir = Path(output_dir) if output_dir is not None else DEFAULT_OUTPUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    if diagram_kind is not None:
        return render_scientific_diagram(
            title=prompt[:80],
            subject=subject or "chemistry",
            diagram_kind=diagram_kind,
            apparatus=apparatus,
            labels_en=labels_en,
            labels_vernacular=labels_vernacular,
            provenance_footer=provenance_footer,
            width=width,
            height=height,
            output_dir=out_dir,
            asset_id=aid,
        )

    inferred = _infer_scientific_kind_from_prompt(prompt, role=role, model=model)
    if inferred is not None:
        inf_subj, inf_kind = inferred
        return render_scientific_diagram(
            title=prompt[:80],
            subject=subject or inf_subj,
            diagram_kind=inf_kind,
            apparatus=apparatus,
            labels_en=labels_en,
            labels_vernacular=labels_vernacular,
            provenance_footer=provenance_footer,
            width=width,
            height=height,
            output_dir=out_dir,
            asset_id=aid,
        )

    out_png = out_dir / f"{aid}.png"
    if _try_gguf_metal_diffusion(prompt=prompt, width=width, height=height, seed=seed, out_png=out_png):
        png_bytes = out_png.read_bytes()
        sha = hashlib.sha256(png_bytes).hexdigest()
        _record_local_image_lineage(
            subject_slug=subject or "general",
            language_code="ga",
            asset_key=aid,
            asset_kind=f"gguf_diffusion:{role}",
            generator_model_key=model,
            prompt_text=prompt,
            output_uri=str(out_png),
            output_sha256=sha,
        )
        return RenderedAsset(
            asset_id=aid,
            prompt=prompt,
            model=model,
            role=role,
            style=style,
            width=width,
            height=height,
            svg="",
            png_bytes=png_bytes,
            png_b64=base64.b64encode(png_bytes).decode("ascii"),
            png_path=str(out_png),
            svg_path="",
            file_path=str(out_png),
            sha256=sha,
            size_bytes=len(png_bytes),
            renderer="gguf_diffusion",
            stub=False,
            created_at=datetime.now(UTC).isoformat(),
        )

    res = _render_procedural_celtic_emblem(
        prompt=prompt,
        style=style,
        width=width,
        height=height,
        seed=seed,
        out_dir=out_dir,
        asset_id=aid,
    )
    res["model"] = model
    res["role"] = role
    _record_local_image_lineage(
        subject_slug=subject or "general",
        language_code="ga",
        asset_key=aid,
        asset_kind=f"procedural_celtic:{style or role}",
        generator_model_key=model,
        prompt_text=prompt,
        output_uri=str(res["png_path"]),
        output_sha256=str(res["sha256"]),
    )
    return res


# ─── FastAPI OpenAI-Compatible Server (:8890) ──────────────────────────────


def _parse_size(size_str: str | None) -> tuple[int, int]:
    if not size_str or "x" not in size_str.lower():
        return (1024, 1024)
    parts = size_str.lower().split("x", 1)
    try:
        return (max(256, int(parts[0])), max(256, int(parts[1])))
    except ValueError:
        return (1024, 1024)


from pydantic import BaseModel as _PydanticBaseModel  # noqa: E402
from pydantic import Field as _PydanticField  # noqa: E402


class ImageGenerationRequest(_PydanticBaseModel):
    model: str = "local/image/flux2-dev"
    prompt: str
    size: str = "1024x1024"
    n: int = _PydanticField(default=1, ge=1, le=8)
    response_format: str = "b64_json"
    style: str | None = None
    seed: int | None = None
    diagram_kind: str | None = None
    subject: str | None = None
    apparatus: list[dict[str, Any]] | None = None
    labels_en: list[str] | dict[str, str] | None = None
    labels_vernacular: list[str] | dict[str, str] | None = None
    provenance_footer: str = ""
    extra_body: dict[str, Any] | None = None


class ScientificDiagramRequest(_PydanticBaseModel):
    title: str = "Scientific Syllabus Diagram"
    subject: str = "chemistry"
    diagram_kind: str = "titration"
    apparatus: list[dict[str, Any]] | None = None
    labels_en: list[str] | dict[str, str] | None = None
    labels_vernacular: list[str] | dict[str, str] | None = None
    vernacular_lang: str = "ga"
    nodes: list[dict[str, Any]] | None = None
    pedagogy_badges: list[str] | None = None
    worked_steps: list[str] | None = None
    formula_ref: str | None = None
    source_pdf_sha256: str = ""
    page_number: int | None = None
    provenance_footer: str = ""
    width: int = 1200
    height: int = 900


def create_app() -> Any:
    """Create the FastAPI OpenAI-compatible local image server for :8890."""
    from fastapi import FastAPI

    api = FastAPI(
        title="Cianfhoghlaim Local Scientific Diagram & GGUF Image Server",
        version="1.0.0",
    )

    @api.get("/health")
    async def health() -> dict[str, Any]:
        return {"status": "ok", "service": "local_image_server", "port": DEFAULT_PORT}

    @api.get("/v1/models")
    async def list_models() -> dict[str, Any]:
        try:
            from cianfhoghlaim.model_registry import filter_models

            entries = filter_models(family="image_gen", available=True)
            data = [
                {"id": e.key, "object": "model", "owned_by": "cianfhoghlaim", "role": e.role}
                for e in entries
            ]
        except Exception:
            data = [{"id": "local/image/svg-diagram-bilingual", "object": "model"}]
        return {"object": "list", "data": data}

    @api.post("/v1/images/generations")
    async def images_generations(req: ImageGenerationRequest) -> dict[str, Any]:
        width, height = _parse_size(req.size)
        extra = req.extra_body or {}
        seed = req.seed if req.seed is not None else extra.get("seed")
        items: list[dict[str, Any]] = []
        last_renderer = "procedural_svg_raster"
        for idx in range(req.n):
            eff_seed = (seed + idx) if isinstance(seed, int) else idx
            rendered = render_local_image(
                prompt=req.prompt,
                model=req.model,
                style=req.style,
                width=width,
                height=height,
                seed=eff_seed,
                diagram_kind=req.diagram_kind or extra.get("diagram_kind"),
                subject=req.subject or extra.get("subject"),
                apparatus=req.apparatus or extra.get("apparatus"),
                labels_en=req.labels_en or extra.get("labels_en"),
                labels_vernacular=req.labels_vernacular or extra.get("labels_vernacular"),
                provenance_footer=req.provenance_footer or extra.get("provenance_footer", ""),
            )
            last_renderer = rendered["renderer"]
            items.append(
                {
                    "b64_json": rendered["png_b64"],
                    "url": f"file://{rendered['png_path']}",
                    "revised_prompt": req.prompt,
                    "renderer": rendered["renderer"],
                    "svg": rendered.get("svg", ""),
                    "sha256": rendered["sha256"],
                    "size_bytes": rendered["size_bytes"],
                }
            )
        return {
            "created": int(time.time()),
            "data": items,
            "renderer": last_renderer,
            "stub": False,
        }

    @api.post("/v1/diagrams/render")
    async def diagrams_render(req: ScientificDiagramRequest) -> dict[str, Any]:
        rendered = render_scientific_diagram(
            title=req.title,
            subject=req.subject,
            diagram_kind=req.diagram_kind,
            apparatus=req.apparatus,
            labels_en=req.labels_en,
            labels_vernacular=req.labels_vernacular,
            vernacular_lang=req.vernacular_lang,
            nodes=req.nodes,
            pedagogy_badges=req.pedagogy_badges,
            worked_steps=req.worked_steps,
            formula_ref=req.formula_ref,
            source_pdf_sha256=req.source_pdf_sha256,
            page_number=req.page_number,
            provenance_footer=req.provenance_footer,
            width=req.width,
            height=req.height,
        )
        out = dict(rendered)
        out.pop("png_bytes", None)
        return out

    return api


app = create_app()


__all__ = [
    "DEFAULT_OUTPUT_DIR",
    "DEFAULT_PORT",
    "DualVectorRasterCanvas",
    "RenderedAsset",
    "app",
    "create_app",
    "render_local_image",
    "render_scientific_diagram",
]


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=DEFAULT_PORT)
