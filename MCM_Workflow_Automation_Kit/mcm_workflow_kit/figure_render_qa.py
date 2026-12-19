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
        _add(f"{prefix}.xlabel", ax.xaxis.label)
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


def _check_tick_overlaps(fig, renderer, tol_px: float) -> list[str]:
    overlaps: list[str] = []
    for idx, ax in enumerate(fig.axes):
        if not ax.get_visible():
            continue

        x_boxes = []
        for lbl in _visible_tick_labels(ax, "x"):
            bb = lbl.get_window_extent(renderer=renderer)
            if bb.width > 0 and bb.height > 0:
                x_boxes.append((bb.x0, bb.x1, bb.y0, bb.y1, lbl.get_text().strip()))
        x_boxes.sort(key=lambda item: item[0])
        for prev, curr in zip(x_boxes, x_boxes[1:]):
            vert_overlap = not (prev[3] <= curr[2] or curr[3] <= prev[2])
            if vert_overlap and (prev[1] - curr[0]) > tol_px:
                gap = prev[1] - curr[0]
                overlaps.append(
                    f"ax{idx} x-tick overlap ({gap:.1f}px): {prev[4]!r} vs {curr[4]!r}"
                )

        y_boxes = []
        for lbl in _visible_tick_labels(ax, "y"):
            bb = lbl.get_window_extent(renderer=renderer)
            if bb.width > 0 and bb.height > 0:
                y_boxes.append((bb.y0, bb.y1, bb.x0, bb.x1, lbl.get_text().strip()))
        y_boxes.sort(key=lambda item: item[0])
        for prev, curr in zip(y_boxes, y_boxes[1:]):
            horiz_overlap = not (prev[3] <= curr[2] or curr[3] <= prev[2])
            if horiz_overlap and (prev[1] - curr[0]) > tol_px:
                gap = prev[1] - curr[0]
                overlaps.append(
                    f"ax{idx} y-tick overlap ({gap:.1f}px): {prev[4]!r} vs {curr[4]!r}"
                )
    return overlaps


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
    elif oob or overlaps or signal_warns:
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
