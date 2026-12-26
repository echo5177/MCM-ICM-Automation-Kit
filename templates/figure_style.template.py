"""Publication-grade Matplotlib style and anti-box chart helpers for US-Letter MCM/ICM papers.

Text width of `templates/paper_main.template.tex` (US Letter, 1in left, 0.75in right) is
6.75 in (17.15 cm). Building figures directly at their final printed width prevents LaTeX
from shrinking 10pt axis labels down to unreadable 4pt text.

Visual doctrine baked into these helpers:
- **No top super-title or cartoon icon on data charts**: LaTeX `\\caption{...}` owns the
  figure title; data plots use only concise panel labels such as `(a) ...` and `(b) ...`.
- **Anti-box hierarchy**: avoid wrapping legends, stats, formulas, or callouts in repetitive
  4-sided rounded boxes. Use open whitespace, 2pt top/left accent rules, faint zebra tracks,
  hairline leaders, and direct end-of-line labels instead.
- **Automated render-time Visual QA**: calling ``save_figure(fig, "figures/generated/fig_1.pdf")``
  checks missing glyphs/tofu, out-of-bounds text, rotated-aware tick overlap, legend/label/
  cross-axes collisions, and crushed y-signal range, writing ``fig_1.render_qa.json`` for
  ``visual_qa_packet``.

Usage:
    from figure_style import (
        PALETTE, apply_mcm_style, figure_at_width, save_figure,
        add_zebra_stripes, add_open_callout, label_line_ends,
        plot_stacked_interval_bars, plot_diverging_lollipop,
        plot_polar_small_multiples, plot_narrative_regime_panel,
    )
"""

from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any, Sequence
import warnings

import matplotlib.pyplot as plt
import numpy as np


PAPER_TEXTWIDTH_IN = 6.75  # US Letter (8.5in) - 1.0in left - 0.75in right
PAPER_TEXTWIDTH_CM = 17.15

# Colorblind-safe, grayscale-distinguishable academic palette (Okabe-Ito core + muted editorial tones).
PALETTE = {
    "navy": "#0072B2",
    "vermilion": "#D55E00",
    "teal": "#009E73",
    "amber": "#E69F00",
    "purple": "#CC79A7",
    "sky": "#56B4E9",
    "slate": "#4D4D4D",
    "light_gray": "#D9DDE2",
    "infeasible": "#E5E7EB",  # neutral fill for structural missingness / infeasible zones
    # Refined muted editorial accents (harmonized for publication charts & open callouts)
    "ink": "#162B47",
    "steel": "#3A6EA5",
    "gold": "#D99B26",
    "sage": "#2A8C78",
    "terracotta": "#C85A32",
    "violet": "#7B5EA7",
    "muted": "#64748B",
    "spine": "#94A3B8",
    "zebra": "#F8FAFC",
}
CYCLE = [
    PALETTE["navy"],
    PALETTE["vermilion"],
    PALETTE["teal"],
    PALETTE["amber"],
    PALETTE["purple"],
    PALETTE["sky"],
    PALETTE["slate"],
]


def apply_mcm_style(*, base_pt: float = 9.5) -> None:
    """Configure crisp vector-ready defaults for US-Letter MCM/ICM papers."""
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif", "Liberation Serif"],
        "mathtext.fontset": "stix",
        "font.size": base_pt,
        "axes.titlesize": base_pt + 0.8,
        "axes.titleweight": "bold",
        "axes.titlecolor": PALETTE["ink"],
        "axes.labelsize": base_pt,
        "axes.labelcolor": PALETTE["ink"],
        "axes.edgecolor": PALETTE["spine"],
        "xtick.labelsize": max(7.5, base_pt - 1.0),
        "ytick.labelsize": max(7.5, base_pt - 1.0),
        "xtick.color": "#334155",
        "ytick.color": "#334155",
        "legend.fontsize": max(7.5, base_pt - 1.0),
        "legend.frameon": False,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.75,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "grid.linewidth": 0.55,
        "grid.color": PALETTE["spine"],
        "lines.linewidth": 1.6,
        "lines.markersize": 4.5,
        "axes.prop_cycle": plt.cycler(color=CYCLE),
        "pdf.fonttype": 42,      # embed TrueType fonts cleanly in vector PDF
        "ps.fonttype": 42,
        "figure.constrained_layout.use": True,
        "figure.dpi": 150,
        "savefig.dpi": 300,
    })


def figure_at_width(
    width_fraction: float | str = 0.86,
    aspect: float = 0.60,
    nrows: int = 1,
    ncols: int = 1,
    **subplots_kwargs,
):
    """Create a figure sized directly to its final LaTeX width so fonts stay true-to-size.

    ``width_fraction`` accepts a float fraction of ``\\textwidth`` or presets:
    ``"full"`` (0.96), ``"standard"`` (0.86), ``"half"`` (0.48).
    """
    presets = {"full": 0.96, "standard": 0.86, "half": 0.48}
    frac = presets[width_fraction] if isinstance(width_fraction, str) else float(width_fraction)
    width = PAPER_TEXTWIDTH_IN * frac
    height = width * aspect
    if "layout" not in subplots_kwargs and "constrained_layout" not in subplots_kwargs:
        subplots_kwargs["layout"] = "constrained"
    return plt.subplots(nrows=nrows, ncols=ncols, figsize=(width, height), **subplots_kwargs)


def add_zebra_stripes(ax, n_rows: int, *, color: str | None = None, alpha: float = 1.0) -> None:
    """Add ultra-faint alternating horizontal reading tracks behind ranked bar/lollipop rows."""
    fill = color or PALETTE["zebra"]
    for i in range(0, int(n_rows), 2):
        ax.axhspan(i - 0.48, i + 0.48, color=fill, alpha=alpha, zorder=0)


def add_open_callout(
    ax,
    anchor_xy: tuple[float, float] | None,
    text_xy: tuple[float, float],
    title: str,
    body: str = "",
    *,
    accent: str | None = None,
    style: str = "top_rule",
    width: float = 3.2,
    rule_height: float = 0.72,
    ha: str = "left",
    title_size: float = 8.4,
    body_size: float = 7.3,
    line_gap: float = 0.28,
    zorder: int = 6,
) -> None:
    """Draw a frameless, anti-box typographic callout using accent rules and hairline leaders.

    Replaces heavy 4-sided rounded boxes with three restrained publication styles:
    - ``"top_rule"``: thin 2pt colored rule above title + open white space below;
    - ``"left_bar"``: thin 2.4pt colored vertical bar along the left edge (journal margin note);
    - ``"underline"``: minimal colored baseline rule beneath the title.
    """
    col = accent or PALETTE["steel"]
    tx, ty = float(text_xy[0]), float(text_xy[1])
    if ha == "center":
        x_left, x_right = tx - width / 2.0, tx + width / 2.0
    elif ha == "right":
        x_left, x_right = tx - width, tx
    else:
        x_left, x_right = tx, tx + width

    if style == "top_rule":
        ax.plot([x_left, x_right], [ty + 0.16, ty + 0.16], color=col, lw=2.0, solid_capstyle="butt", zorder=zorder)
        ax.text(tx, ty, title, fontsize=title_size, fontweight="bold", color=PALETTE["ink"], ha=ha, va="top", zorder=zorder + 1)
        if body:
            ax.text(tx, ty - line_gap, body, fontsize=body_size, color="#334155", ha=ha, va="top", zorder=zorder + 1)
        leader_start = (0.5 * (x_left + x_right), ty - (line_gap * 2.5 if body else line_gap * 1.1))
    elif style == "left_bar":
        ax.plot([x_left, x_left], [ty - rule_height, ty + 0.08], color=col, lw=2.4, solid_capstyle="butt", zorder=zorder)
        pad_x = max(0.12, width * 0.04)
        ax.text(x_left + pad_x, ty, title, fontsize=title_size, fontweight="bold", color=PALETTE["ink"], ha="left", va="top", zorder=zorder + 1)
        if body:
            ax.text(x_left + pad_x, ty - line_gap, body, fontsize=body_size, color="#334155", ha="left", va="top", zorder=zorder + 1)
        leader_start = (x_left, ty - rule_height)
    else:  # "underline"
        ax.text(tx, ty, title, fontsize=title_size, fontweight="bold", color=col, ha=ha, va="bottom", zorder=zorder + 1)
        ax.plot([x_left, x_right], [ty - 0.05, ty - 0.05], color=col, lw=1.2, alpha=0.85, zorder=zorder)
        if body:
            ax.text(tx, ty - 0.14, body, fontsize=body_size, color="#334155", ha=ha, va="top", zorder=zorder + 1)
        leader_start = (0.5 * (x_left + x_right), ty - (line_gap * 2.0 if body else 0.08))

    if anchor_xy is not None:
        ax.plot(
            [leader_start[0], anchor_xy[0]],
            [leader_start[1], anchor_xy[1]],
            color=col, lw=0.95, ls=":", alpha=0.85, zorder=zorder,
        )
        ax.scatter([anchor_xy[0]], [anchor_xy[1]], color=col, s=20, edgecolor="#FFFFFF", linewidth=0.6, zorder=zorder + 1)


def label_line_ends(
    ax,
    x_end: float,
    entries: Sequence[tuple[float, str, str]],
    *,
    dx: float = 0.0,
    min_gap: float | None = None,
    fontsize: float = 7.8,
) -> None:
    """Direct-label curve endpoints outside the right edge (eliminates interior legend boxes).

    ``entries`` is a sequence of ``(y_val, label, color)``. Adjacent labels closer than
    ``min_gap`` are gently pushed apart vertically so they never collide.
    """
    if not entries:
        return
    y0, y1 = ax.get_ylim()
    gap = min_gap if min_gap is not None else max(1e-6, abs(y1 - y0) * 0.085)
    ordered = sorted([(float(y), lbl, col) for y, lbl, col in entries], key=lambda item: item[0])
    ys = [item[0] for item in ordered]
    for i in range(1, len(ys)):
        if ys[i] - ys[i - 1] < gap:
            ys[i] = ys[i - 1] + gap
    for y_adj, (_, lbl, col) in zip(ys, ordered):
        ax.text(x_end + dx, y_adj, lbl, color=col, fontsize=fontsize, fontweight="bold", va="center", ha="left")


def plot_stacked_interval_bars(
    ax,
    labels: Sequence[str],
    primary: Sequence[float],
    secondary: Sequence[float],
    *,
    lo80: Sequence[float] | None = None,
    hi80: Sequence[float] | None = None,
    lo95: Sequence[float] | None = None,
    hi95: Sequence[float] | None = None,
    reference: Sequence[float] | None = None,
    value_labels: Sequence[str] | None = None,
    highlight_indices: set[int] | None = None,
    primary_label: str = "Primary Component",
    secondary_label: str = "Secondary Component",
    reference_label: str = "Historical Actual",
    interval_label: str = "80% / 95% PI",
    primary_color: str | None = None,
    secondary_color: str | None = None,
    reference_color: str | None = None,
    xlabel: str = "",
    panel_title: str = "",
) -> None:
    """Stacked horizontal bars fused with dual 80%/95% PI whiskers and hollow diamond anchors."""
    n = len(labels)
    y = np.arange(n)
    p_vals = np.asarray(primary, dtype=float)
    s_vals = np.asarray(secondary, dtype=float)
    tot = p_vals + s_vals

    c_pri = primary_color or PALETTE["gold"]
    c_sec = secondary_color or PALETTE["steel"]
    c_ref = reference_color or PALETTE["terracotta"]
    hi_set = highlight_indices or set()

    add_zebra_stripes(ax, n)
    ax.barh(y, p_vals, height=0.56, color=c_pri, edgecolor="none", label=primary_label, zorder=2)
    ax.barh(y, s_vals, left=p_vals, height=0.56, color=c_sec, alpha=0.84, edgecolor="none", label=secondary_label, zorder=2)

    right_edge = float(np.max(tot)) if n else 1.0
    if lo95 is not None and hi95 is not None:
        right_edge = max(right_edge, float(np.max(hi95)))
        for idx in range(n):
            ax.plot([lo95[idx], hi95[idx]], [idx, idx], color="#0F172A", lw=1.15, alpha=0.65, zorder=4)
    if lo80 is not None and hi80 is not None:
        for idx in range(n):
            ax.plot([lo80[idx], hi80[idx]], [idx, idx], color="#0F172A", lw=2.9, alpha=0.80, solid_capstyle="round", zorder=4)
    if lo95 is not None or lo80 is not None:
        ax.plot([], [], color="#0F172A", lw=2.4, label=interval_label)

    if reference is not None:
        ax.scatter(reference, y, marker="D", s=30, facecolor="#FFFFFF", edgecolor=c_ref, linewidth=1.35, label=reference_label, zorder=5)
        right_edge = max(right_edge, float(np.max(reference)))

    if value_labels is not None:
        pad = right_edge * 0.025
        for idx, vlbl in enumerate(value_labels):
            anchor_x = float(hi95[idx]) if hi95 is not None else float(tot[idx])
            ax.text(
                anchor_x + pad, idx, vlbl, va="center", ha="left", fontsize=7.8,
                fontweight="bold" if idx in hi_set else "normal", color=PALETTE["ink"], zorder=6,
            )

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8.0, color="#1E293B")
    for idx in hi_set:
        if 0 <= idx < n:
            ax.get_yticklabels()[idx].set_fontweight("bold")
    ax.set_xlim(0, right_edge * (1.42 if value_labels is not None else 1.12))
    ax.set_ylim(-0.6, n - 0.4)
    if xlabel:
        ax.set_xlabel(xlabel)
    if panel_title:
        ax.set_title(panel_title, loc="left", pad=6)
    ax.xaxis.grid(True, linestyle="--", alpha=0.28, color=PALETTE["spine"])
    ax.yaxis.grid(False)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    # Place frameless legend cleanly outside below the x-axis so it can never occlude bars or value labels.
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.48, -0.18),
        ncol=2,
        frameon=False,
        fontsize=7.3,
        columnspacing=1.0,
        handlelength=1.6,
    )


def plot_diverging_lollipop(
    ax,
    labels: Sequence[str],
    deltas: Sequence[float],
    *,
    notes: Sequence[str] | None = None,
    highlight_threshold: float = 0.0,
    pos_color: str | None = None,
    neg_color: str | None = None,
    xlabel: str = "",
    panel_title: str = "",
) -> None:
    """Sorted diverging lollipop chart with frameless high-contrast typographic annotations."""
    n = len(labels)
    y = np.arange(n)
    vals = np.asarray(deltas, dtype=float)
    c_pos = pos_color or PALETTE["sage"]
    c_neg = neg_color or PALETTE["terracotta"]

    add_zebra_stripes(ax, n)
    ax.axvline(0.0, color="#334155", lw=0.95, zorder=2)

    max_abs = max(1.0, float(np.max(np.abs(vals)))) if n else 1.0
    pad = max_abs * 0.055
    for idx, d in enumerate(vals):
        strong = abs(d) >= highlight_threshold
        col = c_pos if d >= 0 else c_neg
        alpha = 0.95 if strong else 0.50
        ax.hlines(idx, 0.0, d, color=col, lw=2.3 if strong else 1.7, alpha=alpha, zorder=3)
        ax.scatter([d], [idx], color=col, alpha=alpha, s=46 if strong else 30, edgecolor="#FFFFFF", linewidth=0.7, zorder=4)
        tag = notes[idx] if notes is not None else f"{d:+.1f}"
        ax.text(
            d + (pad if d >= 0 else -pad), idx, tag,
            va="center", ha="left" if d >= 0 else "right",
            fontsize=7.6, fontweight="bold" if strong else "normal",
            color=col if strong else PALETTE["muted"], zorder=5,
        )

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=7.9, color="#1E293B")
    max_note_chars = max((len(str(s)) for s in notes), default=4) if notes is not None else 4
    margin_mult = max(0.62, 0.11 * max_note_chars)
    lo = min(0.0, float(np.min(vals))) - max_abs * margin_mult if n else -1.0
    hi = max(0.0, float(np.max(vals))) + max_abs * margin_mult if n else 1.0
    ax.set_xlim(lo, hi)
    ax.set_ylim(-0.6, n - 0.4)
    if xlabel:
        ax.set_xlabel(xlabel)
    if panel_title:
        ax.set_title(panel_title, loc="left", pad=6)
    ax.xaxis.grid(True, linestyle="--", alpha=0.28, color=PALETTE["spine"])
    ax.yaxis.grid(False)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)


def plot_polar_small_multiples(
    fig,
    panels: Sequence[dict[str, Any]],
    categories: Sequence[str],
    *,
    rmax: float | None = None,
    ncols: int = 3,
    highlight_color: str | None = None,
    unit_suffix: str = "%",
) -> list[Any]:
    """Small-multiple Nightingale polar rose profiles on a shared radial scale.

    Anti-box design: uses open whitespace and a crisp 2pt colored top accent bar above each
    panel instead of enclosing rounded rectangle card frames.
    Each entry in ``panels`` expects ``{"title": str, "subtitle": str, "values": Sequence[float],
    "color": str}``.
    """
    n_panels = len(panels)
    nrows = max(1, math.ceil(n_panels / max(1, ncols)))
    n_cat = len(categories)
    angles = np.linspace(0.0, 2.0 * np.pi, n_cat, endpoint=False)
    width = (2.0 * np.pi / max(1, n_cat)) * 0.84
    peak_col = highlight_color or PALETTE["gold"]

    all_vals = [float(v) for p in panels for v in p["values"]]
    shared_rmax = float(rmax) if rmax is not None else max(10.0, math.ceil((max(all_vals, default=10.0) * 1.12) / 10.0) * 10.0)
    rticks = [round(shared_rmax * q, 1) for q in (0.25, 0.50, 0.75)]
    rtick_labels = [f"{int(t) if float(t).is_integer() else t}{unit_suffix}" for t in rticks]

    # Disable constrained_layout on manual add_axes polar grids to prevent layoutgrid warnings.
    if hasattr(fig, "set_layout_engine"):
        fig.set_layout_engine("none")

    # Frameless background coordinate layer strictly for per-panel top accent bars & headers.
    bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=0)
    bg.set_xlim(0.0, 1.0)
    bg.set_ylim(0.0, 1.0)
    bg.axis("off")

    margin_x, gap_x = 0.03, 0.03
    margin_top, margin_bot, gap_y = 0.03, 0.03, 0.06
    cell_w = (1.0 - 2 * margin_x - (ncols - 1) * gap_x) / ncols
    cell_h = (1.0 - margin_top - margin_bot - (nrows - 1) * gap_y) / nrows

    created: list[Any] = []
    for idx, panel in enumerate(panels):
        r, c = divmod(idx, ncols)
        x0 = margin_x + c * (cell_w + gap_x)
        y_top = 1.0 - margin_top - r * (cell_h + gap_y)
        y0 = y_top - cell_h
        accent = str(panel.get("color") or PALETTE["steel"])

        # Crisp 2pt open top accent rule (no 4-sided card box!).
        bg.plot([x0, x0 + cell_w], [y_top, y_top], color=accent, lw=2.0, solid_capstyle="butt", zorder=2)
        bg.text(x0, y_top - 0.022, str(panel["title"]), fontsize=9.0, fontweight="bold", color=PALETTE["ink"], va="top", zorder=3)
        sub = str(panel.get("subtitle", "")).strip()
        if sub:
            bg.text(x0, y_top - 0.056, sub, fontsize=7.3, style="italic", color=accent, va="top", zorder=3)

        pax = fig.add_axes([x0 + cell_w * 0.12, y0 + cell_h * 0.035, cell_w * 0.76, cell_h * 0.63], polar=True, zorder=2)
        pax.set_facecolor("#FFFFFF")
        pax.set_theta_zero_location("N")
        pax.set_theta_direction(-1)

        vals = [float(v) for v in panel["values"]]
        peak_i = int(np.argmax(vals)) if vals else -1
        for i, (ang, val) in enumerate(zip(angles, vals)):
            is_peak = i == peak_i and val > 0
            pax.bar(
                ang, val, width=width,
                color=peak_col if is_peak else accent,
                alpha=0.92 if is_peak else 0.72,
                edgecolor=PALETTE["ink"] if is_peak else "#FFFFFF",
                linewidth=1.1 if is_peak else 0.7,
                zorder=3,
            )

        pax.set_ylim(0.0, shared_rmax)
        pax.set_yticks(rticks)
        pax.set_yticklabels(rtick_labels, fontsize=6.4, color=PALETTE["muted"])
        pax.set_rlabel_position(22)
        pax.set_xticks(angles)
        pax.set_xticklabels(list(categories), fontsize=7.2, color="#334155")
        pax.tick_params(axis="x", pad=2)
        pax.grid(color="#CBD5E1", linestyle="--", linewidth=0.55, alpha=0.7)
        pax.spines["polar"].set_color("#CBD5E1")
        pax.spines["polar"].set_linewidth(0.75)
        created.append(pax)
    return created


def plot_narrative_regime_panel(
    ax,
    xs: Sequence[float],
    series: Sequence[tuple[Sequence[float], str, str, str]],
    *,
    break_x: float | None = None,
    era_span: tuple[float, float] | None = None,
    era_label: str = "",
    ribbon_color: str = "#EDF6F2",
    pre_post_series_idx: int | None = None,
    post_note: str = "",
    panel_title: str = "",
    xlabel: str = "",
    ylabel: str = "",
) -> None:
    """Zero-legend narrative regime time-series panel with direct end labels & frameless stats.

    ``series`` is a list of ``(ys, label, color, linestyle)`` tuples.
    """
    x_arr = np.asarray(xs, dtype=float)
    x_span = max(1e-6, float(x_arr[-1] - x_arr[0])) if len(x_arr) >= 2 else 1.0

    if era_span is not None:
        ax.axvspan(era_span[0], era_span[1], color=ribbon_color, alpha=0.80, zorder=0)
    elif break_x is not None:
        ax.axvspan(break_x - 0.02 * x_span, float(x_arr[-1]) + 0.03 * x_span, color=ribbon_color, alpha=0.78, zorder=0)

    if break_x is not None:
        ax.axvline(break_x, color=PALETTE["terracotta"], ls="--", lw=1.2, zorder=2)

    markers = ("o", "s", "^", "D")
    end_entries: list[tuple[float, str, str]] = []
    ymax = 0.0
    for idx, (ys, lbl, col, ls) in enumerate(series):
        y_arr = np.asarray(ys, dtype=float)
        ymax = max(ymax, float(np.max(y_arr)) if len(y_arr) else 0.0)
        if idx == 0:
            ax.fill_between(x_arr, y_arr, color=col, alpha=0.11, zorder=1)
        ax.plot(x_arr, y_arr, color=col, lw=2.0 if idx == 0 else 1.6, ls=ls, marker=markers[idx % len(markers)], ms=4.2, zorder=3)
        end_entries.append((float(y_arr[-1]), f"{lbl} ({y_arr[-1]:.0f})", col))

    top_lim = max(1.0, ymax * 1.28)
    ax.set_ylim(-0.05 * top_lim, top_lim)

    if pre_post_series_idx is not None and break_x is not None and 0 <= pre_post_series_idx < len(series):
        y_ref = np.asarray(series[pre_post_series_idx][0], dtype=float)
        col_ref = series[pre_post_series_idx][2]
        pre_mask = x_arr < break_x
        post_mask = x_arr >= break_x
        if np.any(pre_mask):
            pre_m = float(np.mean(y_ref[pre_mask]))
            pre_peak = float(np.max(y_ref[pre_mask]))
            ax.hlines(pre_m, float(x_arr[pre_mask][0]), float(x_arr[pre_mask][-1]), color=PALETTE["muted"], ls=":", lw=1.4, zorder=2)
            label_y = max(pre_m, pre_peak) + top_lim * 0.05 if (pre_peak - pre_m) < top_lim * 0.18 else pre_m + top_lim * 0.05
            ax.text(float(np.mean(x_arr[pre_mask])), min(top_lim * 0.84, label_y), f"Pre: {pre_m:.1f}",
                    fontsize=7.3, color=PALETTE["muted"], ha="center", va="bottom")
        if np.any(post_mask):
            post_m = float(np.mean(y_ref[post_mask]))
            ax.hlines(post_m, float(x_arr[post_mask][0]), float(x_arr[post_mask][-1]), color=col_ref, ls=":", lw=1.6, zorder=2)
            if post_note:
                mid_post = float(np.mean(x_arr[post_mask]))
                # Frameless accent-underlined stat note (no closed rounded box!)
                ax.text(mid_post, top_lim * 0.90, post_note, fontsize=7.5, fontweight="bold", color=col_ref, ha="center", va="bottom", zorder=5)
                ax.plot([mid_post - 0.16 * x_span, mid_post + 0.16 * x_span], [top_lim * 0.88, top_lim * 0.88],
                        color=col_ref, lw=1.1, alpha=0.75, zorder=5)

    if era_label and era_span is not None:
        mid_era = 0.5 * (era_span[0] + era_span[1])
        ax.text(mid_era, top_lim * 0.91, era_label, fontsize=7.5, fontweight="bold", color="#9A6718", ha="center", va="bottom", zorder=5)

    ax.set_xlim(float(x_arr[0]) - 0.04 * x_span, float(x_arr[-1]) + 0.04 * x_span)
    label_line_ends(ax, float(x_arr[-1]), end_entries, dx=0.055 * x_span, fontsize=7.6)
    ax.yaxis.grid(True, linestyle="--", alpha=0.28, color=PALETTE["spine"])
    ax.xaxis.grid(False)
    ax.set_axisbelow(True)
    if panel_title:
        ax.set_title(panel_title, loc="left", pad=6)
    if xlabel:
        ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)


def _import_render_qa():
    try:
        from mcm_workflow_kit import figure_render_qa  # type: ignore[import-not-found]
        return figure_render_qa
    except ImportError:
        for parent in Path(__file__).resolve().parents:
            kit_dir = parent / "MCM_Workflow_Automation_Kit"
            if (kit_dir / "mcm_workflow_kit" / "figure_render_qa.py").is_file():
                if str(kit_dir) not in sys.path:
                    sys.path.insert(0, str(kit_dir))
                from mcm_workflow_kit import figure_render_qa  # type: ignore[import-not-found]
                return figure_render_qa
    return None


def save_figure(
    fig,
    path: str | Path,
    *,
    also_png: bool = True,
    audit: bool = True,
    strict_glyphs: bool = False,
    min_signal_ratio: float | None = 0.05,
) -> Path:
    """Save figure (vector .pdf + optional 300-DPI .png preview) and emit render-QA receipt."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)

    if audit:
        qa_mod = _import_render_qa()
        if qa_mod is not None:
            report = qa_mod.audit_matplotlib_figure(
                fig,
                figure_name=out.name,
                min_signal_ratio=min_signal_ratio,
            )
            qa_mod.write_render_qa_receipt(report, out)
            if report.glyph_warnings:
                msg = f"Render QA failed for {out.name}: missing glyph(s): {report.glyph_warnings[0]}"
                if strict_glyphs:
                    plt.close(fig)
                    raise RuntimeError(msg)
                warnings.warn(msg, UserWarning, stacklevel=2)

    fig.savefig(out)
    if also_png and out.suffix.lower() != ".png":
        fig.savefig(out.with_suffix(".png"), dpi=300)
    plt.close(fig)
    return out
