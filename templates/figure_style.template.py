"""Publication-grade Matplotlib style matched to the Kit's US-Letter LaTeX paper width.

Text width of `templates/paper_main.template.tex` (US Letter, 1in left, 0.75in right) is
6.75 in (17.15 cm). Building figures directly at their final printed width prevents LaTeX
from shrinking 10pt axis labels down to unreadable 4pt text.

Usage:
    from figure_style import PALETTE, apply_mcm_style, figure_at_width, save_figure

    apply_mcm_style()
    fig, ax = figure_at_width(width_fraction=0.86, aspect=0.58)
    ...
    save_figure(fig, "figures/generated/fig_1.pdf")
"""

from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt


PAPER_TEXTWIDTH_IN = 6.75  # US Letter (8.5in) - 1.0in left - 0.75in right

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


def apply_mcm_style() -> None:
    """Configure crisp vector-ready defaults for MCM/ICM papers."""
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif", "Liberation Serif"],
        "mathtext.fontset": "stix",
        "font.size": 9.5,
        "axes.titlesize": 10.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 9.5,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "legend.fontsize": 8.5,
        "legend.frameon": False,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.8,
        "axes.grid": True,
        "grid.alpha": 0.28,
        "grid.linestyle": "--",
        "grid.linewidth": 0.6,
        "lines.linewidth": 1.6,
        "lines.markersize": 4.5,
        "axes.prop_cycle": plt.cycler(color=CYCLE),
        "pdf.fonttype": 42,      # embed TrueType fonts cleanly in vector PDF
        "ps.fonttype": 42,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.04,
        "figure.dpi": 150,
        "savefig.dpi": 300,
    })


def figure_at_width(
    width_fraction: float = 0.86,
    aspect: float = 0.60,
    nrows: int = 1,
    ncols: int = 1,
    **subplots_kwargs,
):
    """Create a figure sized directly to `width_fraction * \\textwidth` so fonts stay true-to-size."""
    width = PAPER_TEXTWIDTH_IN * width_fraction
    height = width * aspect
    return plt.subplots(nrows=nrows, ncols=ncols, figsize=(width, height), **subplots_kwargs)


def save_figure(fig, path: str | Path, *, also_png: bool = False) -> Path:
    """Save figure (prefer .pdf vector for LaTeX; optionally emit a .png preview alongside)."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    if also_png and out.suffix.lower() != ".png":
        fig.savefig(out.with_suffix(".png"), dpi=300)
    plt.close(fig)
    return out
