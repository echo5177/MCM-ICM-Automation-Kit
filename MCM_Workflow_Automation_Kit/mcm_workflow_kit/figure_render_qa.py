"""Render-time Matplotlib Visual QA and receipt reader.

Static regex checks on plotting scripts cannot detect problems that only emerge at
render time: missing font glyphs (tofu boxes), clipped text outside the figure canvas,
overlapping tick labels, or a data signal crushed into <5% of an oversized axis range.

This module provides:
1. ``audit_matplotlib_figure(fig, ...)`` — forces an in-memory PNG/PDF render, captures
   font/glyph warnings and logging, and measures exact rendered bounding boxes.
2. ``write_render_qa_receipt(report, out_path)`` — saves ``<stem>.render_qa.json`` next
   to the exported figure.
3. ``load_render_qa_receipts(figures_dirs)`` — pure-Python receipt loader consumed by
   ``visual_qa_packet`` without requiring matplotlib at gate-check time.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import io
import json
import logging
import math
from pathlib import Path
import re
from typing import Any, Iterable
import warnings

GLYPH_WARN_RE = re.compile(
    r"(missing from\b|Glyph\s+\d+|findfont:|Font family\b.*not found)",
    re.IGNORECASE,
)

RECEIPT_SUFFIX = ".render_qa.json"


@dataclass(frozen=True)
class RenderQAReport:
    figure: str
    status: str  # "pass" | "warn" | "fail"
    width_in: float
    height_in: float
    dpi: int
    glyph_warnings: list[str] = field(default_factory=list)
    out_of_bounds_texts: list[str] = field(default_factory=list)
    tick_overlaps: list[str] = field(default_factory=list)
    text_collisions: list[str] = field(default_factory=list)
    signal_range_warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class _LogCaptureHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        self.records: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        msg = self.format(record)
        if msg:
            self.records.append(msg)


def _in_limits(value: float, lo: float, hi: float) -> bool:
    a, b = (lo, hi) if lo <= hi else (hi, lo)
    pad = max(1e-9, abs(b - a) * 1e-6)
    return (a - pad) <= value <= (b + pad)


def _visible_tick_labels(ax, axis_name: str) -> list[Any]:
    if not getattr(ax, "axison", True):
        return []
    axis_obj = ax.xaxis if axis_name == "x" else ax.yaxis
    if not axis_obj.get_visible():
        return []
    if axis_name == "x":
        ticks = ax.get_xticks()
        labels = ax.get_xticklabels()
        lo, hi = ax.get_xlim()
    else:
        ticks = ax.get_yticks()
        labels = ax.get_yticklabels()
        lo, hi = ax.get_ylim()
    visible: list[Any] = []
    for tick_val, label in zip(ticks, labels):
        if not label.get_visible():
            continue
        if not label.get_text().strip():
            continue
        try:
            v = float(tick_val)
        except (TypeError, ValueError):
            continue
        if _in_limits(v, float(lo), float(hi)):
            visible.append(label)
    return visible


def _collect_checked_texts(fig) -> list[tuple[str, Any]]:
    items: list[tuple[str, Any]] = []
    seen: set[int] = set()

    def _add(role: str, artist: Any) -> None:
        if artist is None or id(artist) in seen:
            return
        if not artist.get_visible():
            return
        if not str(artist.get_text()).strip():
            return
        seen.add(id(artist))
        items.append((role, artist))

    suptitle = getattr(fig, "_suptitle", None)
    _add("suptitle", suptitle)
    for t in getattr(fig, "texts", []):
        _add("fig_text", t)

    for idx, ax in enumerate(fig.axes):
        if not ax.get_visible():
            continue
        prefix = f"ax{idx}"
        _add(f"{prefix}.title", ax.title)
        ax_on = getattr(ax, "axison", True)
        if ax_on and ax.xaxis.get_visible():
            _add(f"{prefix}.xlabel", ax.xaxis.label)
        if ax_on and ax.yaxis.get_visible():
            _add(f"{prefix}.ylabel", ax.yaxis.label)
        for t in ax.texts:
            _add(f"{prefix}.text", t)
        for t in _visible_tick_labels(ax, "x"):
            _add(f"{prefix}.xtick", t)
        for t in _visible_tick_labels(ax, "y"):
            _add(f"{prefix}.ytick", t)
        legend = ax.get_legend()
        if legend is not None and legend.get_visible():
            for t in legend.get_texts():
                _add(f"{prefix}.legend", t)
            _add(f"{prefix}.legend_title", legend.get_title())
    return items


def _oriented_text_corners(lbl: Any, renderer: Any) -> list[tuple[float, float]] | None:
    """Return the 4 display-pixel corners of a (possibly rotated) Text artist."""
    bb = lbl.get_window_extent(renderer=renderer)
    if bb.width <= 0 or bb.height <= 0:
        return None
    rot = float(lbl.get_rotation() or 0.0) % 360.0
    mod90 = rot % 90.0
    if mod90 <= 5.0 or mod90 >= 85.0:
        return [(bb.x0, bb.y0), (bb.x1, bb.y0), (bb.x1, bb.y1), (bb.x0, bb.y1)]

    text = str(lbl.get_text())
    lines = text.splitlines() or [text]
    prop = lbl.get_fontproperties()
    ismath = bool(lbl.get_usetex() or ("$" in text and text.count("$") >= 2))
    try:
        dims = [
            renderer.get_text_width_height_descent(line, prop, ismath=ismath)
            for line in lines
        ]
        w = max(float(d[0]) for d in dims)
        h = sum(float(d[1]) for d in dims)
    except Exception:  # noqa: BLE001 - fall back to axis-aligned bbox on exotic mathtext
        return [(bb.x0, bb.y0), (bb.x1, bb.y0), (bb.x1, bb.y1), (bb.x0, bb.y1)]
    if w <= 0 or h <= 0:
        return [(bb.x0, bb.y0), (bb.x1, bb.y0), (bb.x1, bb.y1), (bb.x0, bb.y1)]

    cx = 0.5 * (bb.x0 + bb.x1)
    cy = 0.5 * (bb.y0 + bb.y1)
    rad = math.radians(rot)
    ux, uy = math.cos(rad), math.sin(rad)
    vx, vy = -uy, ux
    hw, hh = 0.5 * w, 0.5 * h
    return [
        (cx - hw * ux - hh * vx, cy - hw * uy - hh * vy),
        (cx + hw * ux - hh * vx, cy + hw * uy - hh * vy),
        (cx + hw * ux + hh * vx, cy + hw * uy + hh * vy),
        (cx - hw * ux + hh * vx, cy - hw * uy + hh * vy),
    ]


def _obb_penetration_px(
    poly_a: list[tuple[float, float]],
    poly_b: list[tuple[float, float]],
) -> float:
    """2D Separating Axis Theorem penetration depth (>0 iff boxes overlap)."""
    min_overlap = float("inf")
    for poly in (poly_a, poly_b):
        for i in range(2):
            p0, p1 = poly[i], poly[i + 1]
            ex, ey = p1[0] - p0[0], p1[1] - p0[1]
            norm = math.hypot(ex, ey)
            if norm <= 1e-9:
                continue
            nx, ny = -ey / norm, ex / norm
            a_proj = [px * nx + py * ny for px, py in poly_a]
            b_proj = [px * nx + py * ny for px, py in poly_b]
            overlap = min(max(a_proj), max(b_proj)) - max(min(a_proj), min(b_proj))
            if overlap <= 0.0:
                return 0.0
            if overlap < min_overlap:
                min_overlap = overlap
    return 0.0 if min_overlap == float("inf") else min_overlap


def _check_tick_overlaps(fig, renderer, tol_px: float) -> list[str]:
    overlaps: list[str] = []
    for idx, ax in enumerate(fig.axes):
        if not ax.get_visible():
            continue

        x_items = []
        for lbl in _visible_tick_labels(ax, "x"):
            corners = _oriented_text_corners(lbl, renderer)
            if corners is not None:
                cx = sum(p[0] for p in corners) / 4.0
                x_items.append((cx, corners, lbl.get_text().strip()))
        x_items.sort(key=lambda item: item[0])
        for prev, curr in zip(x_items, x_items[1:]):
            pen = _obb_penetration_px(prev[1], curr[1])
            if pen > tol_px:
                overlaps.append(
                    f"ax{idx} x-tick overlap ({pen:.1f}px): {prev[2]!r} vs {curr[2]!r}"
                )

        y_items = []
        for lbl in _visible_tick_labels(ax, "y"):
            corners = _oriented_text_corners(lbl, renderer)
            if corners is not None:
                cy = sum(p[1] for p in corners) / 4.0
                y_items.append((cy, corners, lbl.get_text().strip()))
        y_items.sort(key=lambda item: item[0])
        for prev, curr in zip(y_items, y_items[1:]):
            pen = _obb_penetration_px(prev[1], curr[1])
            if pen > tol_px:
                overlaps.append(
                    f"ax{idx} y-tick overlap ({pen:.1f}px): {prev[2]!r} vs {curr[2]!r}"
                )
    return overlaps


def _bbox_overlap_metrics(a: Any, b: Any) -> tuple[float, float, float]:
    """Return (overlap_width_px, overlap_height_px, overlap_area_ratio_vs_smaller)."""
    ow = min(float(a.x1), float(b.x1)) - max(float(a.x0), float(b.x0))
    oh = min(float(a.y1), float(b.y1)) - max(float(a.y0), float(b.y0))
    if ow <= 0.0 or oh <= 0.0:
        return 0.0, 0.0, 0.0
    area_a = max(1.0, float(a.width) * float(a.height))
    area_b = max(1.0, float(b.width) * float(b.height))
    return ow, oh, (ow * oh) / min(area_a, area_b)


def _check_text_collisions(fig, renderer, tol_px: float = 2.0) -> list[str]:
    """Detect annotations occluded by legends, colliding with axis labels/titles,
    overlapping each other, or colliding across sibling/inset axes."""
    collisions: list[str] = []
    # Collect (owner_tag, role_label, snippet, bbox) across all axes and fig-level texts
    # for cross-axes / inset collision detection.
    global_items: list[tuple[str, str, str, Any]] = []

    suptitle = getattr(fig, "_suptitle", None)
    if suptitle is not None and suptitle.get_visible() and str(suptitle.get_text()).strip():
        sbb = suptitle.get_window_extent(renderer=renderer)
        if sbb.width > 0 and sbb.height > 0:
            global_items.append(("fig", "suptitle", str(suptitle.get_text()).strip().replace("\n", " ")[:36], sbb))
    for t in getattr(fig, "texts", []):
        if t is suptitle or not t.get_visible() or not str(t.get_text()).strip():
            continue
        fbb = t.get_window_extent(renderer=renderer)
        if fbb.width > 0 and fbb.height > 0:
            global_items.append(("fig", "fig_text", str(t.get_text()).strip().replace("\n", " ")[:36], fbb))

    for idx, ax in enumerate(fig.axes):
        if not ax.get_visible():
            continue
        owner = f"ax{idx}"
        ax_texts: list[tuple[str, Any]] = []
        for t in ax.texts:
            if not t.get_visible():
                continue
            snippet = str(t.get_text()).strip().replace("\n", " ")[:36]
            if not snippet:
                continue
            bb = t.get_window_extent(renderer=renderer)
            if bb.width > 0 and bb.height > 0:
                ax_texts.append((snippet, bb))
                global_items.append((owner, f"{owner}.text", snippet, bb))

        # 1) Annotation vs. legend occlusion.
        legend = ax.get_legend()
        if legend is not None and legend.get_visible() and ax_texts:
            leg_bb = legend.get_window_extent(renderer=renderer)
            if leg_bb.width > 0 and leg_bb.height > 0:
                for snippet, tbb in ax_texts:
                    ow, oh, ratio = _bbox_overlap_metrics(tbb, leg_bb)
                    if ow > tol_px and oh > tol_px and ratio >= 0.15:
                        collisions.append(
                            f"ax{idx} text {snippet!r} overlaps legend ({ratio * 100:.0f}% occluded)"
                        )

        # 2) Annotation vs. axis labels, title, and tick labels (only when axes are shown).
        ax_on = getattr(ax, "axison", True)
        chrome_artists: list[tuple[str, Any]] = [("title", ax.title)]
        if ax_on and ax.xaxis.get_visible():
            chrome_artists.append(("xlabel", ax.xaxis.label))
            chrome_artists.extend(("xtick", t) for t in _visible_tick_labels(ax, "x"))
        if ax_on and ax.yaxis.get_visible():
            chrome_artists.append(("ylabel", ax.yaxis.label))
            chrome_artists.extend(("ytick", t) for t in _visible_tick_labels(ax, "y"))
        for role, artist in chrome_artists:
            if artist is None or not artist.get_visible() or not str(artist.get_text()).strip():
                continue
            cbb = artist.get_window_extent(renderer=renderer)
            if cbb.width <= 0 or cbb.height <= 0:
                continue
            csnip = str(artist.get_text()).strip().replace("\n", " ")[:30]
            if role in ("title", "xlabel", "ylabel"):
                global_items.append((owner, f"{owner}.{role}", csnip, cbb))
            for snippet, tbb in ax_texts:
                ow, oh, ratio = _bbox_overlap_metrics(tbb, cbb)
                if ow > tol_px and oh > tol_px and ratio >= 0.12:
                    collisions.append(
                        f"ax{idx} text {snippet!r} overlaps {role} {csnip!r}"
                    )

        # 3) Pairwise annotation-vs-annotation collisions within the same axes.
        for i in range(len(ax_texts)):
            snip_a, bb_a = ax_texts[i]
            for j in range(i + 1, len(ax_texts)):
                snip_b, bb_b = ax_texts[j]
                ow, oh, ratio = _bbox_overlap_metrics(bb_a, bb_b)
                if ow > max(3.0, tol_px) and oh > max(3.0, tol_px) and ratio >= 0.20:
                    collisions.append(
                        f"ax{idx} text overlap: {snip_a!r} vs {snip_b!r}"
                    )

    # 4) Cross-axes & inset collisions (e.g., inset subplot title hitting parent canvas text,
    # or adjacent sibling subplot titles touching/colliding horizontally).
    min_px = max(3.0, tol_px)
    for i in range(len(global_items)):
        own_a, role_a, snip_a, bb_a = global_items[i]
        for j in range(i + 1, len(global_items)):
            own_b, role_b, snip_b, bb_b = global_items[j]
            if own_a == own_b:
                continue
            ow, oh, ratio = _bbox_overlap_metrics(bb_a, bb_b)
            both_titles = role_a.endswith(".title") and role_b.endswith(".title")
            if both_titles:
                y_overlap = min(float(bb_a.y1), float(bb_b.y1)) - max(float(bb_a.y0), float(bb_b.y0))
                x_gap = max(float(bb_a.x0), float(bb_b.x0)) - min(float(bb_a.x1), float(bb_b.x1))
                if y_overlap > 0.0 and x_gap < 2.0:
                    collisions.append(
                        f"cross-axes title collision (gap={x_gap:.1f}px): {role_a} {snip_a!r} vs {role_b} {snip_b!r}"
                    )
                    continue
            if ow > min_px and oh > min_px and ratio >= 0.15:
                collisions.append(
                    f"cross-axes overlap: {role_a} {snip_a!r} vs {role_b} {snip_b!r}"
                )
    return collisions


def _check_signal_range(fig, min_signal_ratio: float | None) -> list[str]:
    if min_signal_ratio is None or min_signal_ratio <= 0:
        return []
    import math

    findings: list[str] = []
    for idx, ax in enumerate(fig.axes):
        if not ax.get_visible():
            continue
        if ax.get_yscale() != "linear":
            continue
        ys: list[float] = []
        for line in ax.get_lines():
            if not line.get_visible():
                continue
            vals = [float(v) for v in line.get_ydata() if v is not None and math.isfinite(float(v))]
            # Skip pure horizontal reference lines (constant across all points).
            if len(vals) >= 2 and (max(vals) - min(vals)) > 0:
                ys.extend(vals)
        # Also include scatter / PathCollection y-offsets so scatter-only axes are measured accurately.
        for coll in getattr(ax, "collections", []):
            if not coll.get_visible():
                continue
            get_offsets = getattr(coll, "get_offsets", None)
            if not callable(get_offsets):
                continue
            try:
                offsets = get_offsets()
                if offsets is not None and len(offsets) >= 2:
                    cvals = [
                        float(pt[1])
                        for pt in offsets
                        if len(pt) >= 2 and pt[1] is not None and math.isfinite(float(pt[1]))
                    ]
                    if len(cvals) >= 2 and (max(cvals) - min(cvals)) > 0:
                        ys.extend(cvals)
            except Exception:  # noqa: BLE001
                continue
        if len(ys) < 2:
            continue
        data_span = max(ys) - min(ys)
        y0, y1 = ax.get_ylim()
        axis_span = abs(float(y1) - float(y0))
        if axis_span <= 0:
            continue
        ratio = data_span / axis_span
        if ratio < min_signal_ratio:
            findings.append(
                f"ax{idx} y-signal covers only {ratio * 100:.1f}% of axis range "
                f"(threshold {min_signal_ratio * 100:.0f}%); consider inset zoom, log/broken scale, or tighter y-limits."
            )
    return findings


def audit_matplotlib_figure(
    fig,
    *,
    figure_name: str = "",
    dpi: int = 150,
    out_of_bounds_tol_px: float = 2.0,
    tick_overlap_tol_px: float = 1.0,
    min_signal_ratio: float | None = 0.05,
    check_pdf: bool = True,
) -> RenderQAReport:
    """Audit a live Matplotlib Figure during rendering for glyph, bounds, overlap, and range issues."""
    mpl_logger = logging.getLogger("matplotlib")
    fm_logger = logging.getLogger("matplotlib.font_manager")
    capture = _LogCaptureHandler()
    mpl_logger.addHandler(capture)
    fm_logger.addHandler(capture)

    raw_warnings: list[str] = []
    oob: list[str] = []
    overlaps: list[str] = []
    collisions: list[str] = []
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            fig.canvas.draw()
            renderer = fig.canvas.get_renderer()
            fig_bbox = fig.bbox
            for role, artist in _collect_checked_texts(fig):
                bb = artist.get_window_extent(renderer=renderer)
                if bb.width <= 0 or bb.height <= 0:
                    continue
                overflows: list[str] = []
                if bb.x0 < fig_bbox.x0 - out_of_bounds_tol_px:
                    overflows.append(f"left={fig_bbox.x0 - bb.x0:.1f}px")
                if bb.x1 > fig_bbox.x1 + out_of_bounds_tol_px:
                    overflows.append(f"right={bb.x1 - fig_bbox.x1:.1f}px")
                if bb.y0 < fig_bbox.y0 - out_of_bounds_tol_px:
                    overflows.append(f"bottom={fig_bbox.y0 - bb.y0:.1f}px")
                if bb.y1 > fig_bbox.y1 + out_of_bounds_tol_px:
                    overflows.append(f"top={bb.y1 - fig_bbox.y1:.1f}px")
                if overflows:
                    snippet = str(artist.get_text()).strip().replace("\n", " ")[:40]
                    oob.append(f"{role} {snippet!r} clips canvas ({', '.join(overflows)})")

            overlaps = _check_tick_overlaps(fig, renderer, tick_overlap_tol_px)
            collisions = _check_text_collisions(fig, renderer, out_of_bounds_tol_px)

            # Force full glyph rasterization (PNG) and vector font embedding (PDF).
            buf_png = io.BytesIO()
            fig.savefig(buf_png, format="png", dpi=dpi, bbox_inches=None)
            if check_pdf:
                buf_pdf = io.BytesIO()
                fig.savefig(buf_pdf, format="pdf", bbox_inches=None)
            for w in caught:
                raw_warnings.append(str(w.message))
    finally:
        mpl_logger.removeHandler(capture)
        fm_logger.removeHandler(capture)

    glyph_warnings: list[str] = []
    for msg in [*raw_warnings, *capture.records]:
        cleaned = " ".join(msg.split())
        if GLYPH_WARN_RE.search(cleaned) and cleaned not in glyph_warnings:
            glyph_warnings.append(cleaned)

    signal_warns = _check_signal_range(fig, min_signal_ratio)

    if glyph_warnings:
        status = "fail"
    elif oob or overlaps or collisions or signal_warns:
        status = "warn"
    else:
        status = "pass"

    w_in, h_in = fig.get_size_inches()
    return RenderQAReport(
        figure=figure_name,
        status=status,
        width_in=round(float(w_in), 3),
        height_in=round(float(h_in), 3),
        dpi=int(dpi),
        glyph_warnings=glyph_warnings,
        out_of_bounds_texts=oob,
        tick_overlaps=overlaps,
        text_collisions=collisions,
        signal_range_warnings=signal_warns,
    )


def receipt_path_for_figure(figure_path: str | Path) -> Path:
    path = Path(figure_path)
    return path.with_suffix(RECEIPT_SUFFIX)


def write_render_qa_receipt(report: RenderQAReport, figure_path: str | Path) -> Path:
    out = receipt_path_for_figure(figure_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


def load_render_qa_receipts(search_dirs: Iterable[Path]) -> list[tuple[Path, dict[str, Any]]]:
    """Load all ``*.render_qa.json`` receipts under the given figure directories."""
    results: list[tuple[Path, dict[str, Any]]] = []
    seen: set[Path] = set()
    for base in search_dirs:
        if not base.is_dir():
            continue
        for receipt in sorted(base.rglob(f"*{RECEIPT_SUFFIX}")):
            resolved = receipt.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            try:
                data = json.loads(receipt.read_text(encoding="utf-8-sig"))
                if isinstance(data, dict):
                    results.append((receipt, data))
            except (OSError, json.JSONDecodeError) as exc:
                results.append((receipt, {"status": "warn", "parse_error": str(exc)}))
    return results
