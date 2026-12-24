"""Publication-grade Matplotlib style matched to the Kit's US-Letter LaTeX paper width.

Text width of `templates/paper_main.template.tex` (US Letter, 1in left, 0.75in right) is
6.75 in (17.15 cm). Building figures directly at their final printed width prevents LaTeX
from shrinking 10pt axis labels down to unreadable 4pt text.

Calling ``save_figure(fig, "figures/generated/fig_1.pdf")`` automatically runs render-time
Visual QA (missing glyph / tofu detection, clipped out-of-bounds text, rotated-aware tick
overlap, legend/axis-label/annotation collisions, and crushed y-signal range) and writes
``fig_1.render_qa.json`` for the Kit's ``visual_qa_packet`` gate to inspect.

Usage:
    from figure_style import PALETTE, apply_mcm_style, figure_at_width, save_figure

    apply_mcm_style()
    fig, ax = figure_at_width(width_fraction=0.86, aspect=0.58)
    ...
    save_figure(fig, "figures/generated/fig_1.pdf")
"""

from __future__ import annotations

from pathlib import Path
import sys
import warnings

import matplotlib.pyplot as plt


PAPER_TEXTWIDTH_IN = 6.75  # US Letter (8.5in) - 1.0in left - 0.75in right
PAPER_TEXTWIDTH_CM = 17.15

# Okabe-Ito colorblind-safe, grayscale-distinguishable academic palette.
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
        "axes.titlesize": base_pt + 1.0,
        "axes.titleweight": "bold",
        "axes.labelsize": base_pt,
        "xtick.labelsize": max(7.5, base_pt - 1.0),
        "ytick.labelsize": max(7.5, base_pt - 1.0),
        "legend.fontsize": max(7.5, base_pt - 1.0),
        "legend.frameon": False,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.75,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "grid.linewidth": 0.55,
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
