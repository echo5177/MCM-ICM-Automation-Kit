"""Tests for render-time Matplotlib Visual QA and visual_qa_packet receipt auditing."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
KIT_DIR = REPO_ROOT / "MCM_Workflow_Automation_Kit"
if str(KIT_DIR) not in sys.path:
    sys.path.insert(0, str(KIT_DIR))

from mcm_workflow_kit.config import load_config
from mcm_workflow_kit.figure_render_qa import (
    RenderQAReport,
    audit_matplotlib_figure,
    load_render_qa_receipts,
    receipt_path_for_figure,
    write_render_qa_receipt,
)
from mcm_workflow_kit.visual_qa_packet import run_visual_qa


def test_clean_matplotlib_figure_passes_render_qa() -> None:
    mpl = pytest.importorskip("matplotlib")
    mpl.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(5.5, 3.2), constrained_layout=True)
    ax.plot([0, 1, 2, 3], [10.0, 22.0, 18.0, 31.0], label="Model A")
    ax.set_xlabel("Time (h)")
    ax.set_ylabel("Load (MW)")
    ax.set_title("Clean Test Trajectory")
    ax.legend()

    report = audit_matplotlib_figure(fig, figure_name="clean.pdf")
    plt.close(fig)

    assert report.status == "pass"
    assert report.glyph_warnings == []
    assert report.out_of_bounds_texts == []
    assert report.tick_overlaps == []
    assert report.signal_range_warnings == []


def test_missing_glyph_triggers_render_qa_fail() -> None:
    mpl = pytest.importorskip("matplotlib")
    mpl.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(5.0, 3.0), constrained_layout=True)
    ax.plot([0, 1, 2], [1, 2, 3])
    # Emoji / rare CJK glyph missing from DejaVu Serif / Times New Roman triggers Matplotlib glyph warning.
    ax.set_title("Status \U0001F98A \u246a", fontfamily="DejaVu Serif")

    report = audit_matplotlib_figure(fig, figure_name="tofu.pdf")
    plt.close(fig)

    assert report.status == "fail"
    assert report.glyph_warnings, "Expected Matplotlib missing-glyph warning to be captured"


def test_out_of_bounds_text_triggers_warn() -> None:
    mpl = pytest.importorskip("matplotlib")
    mpl.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(4.5, 3.0))
    ax.plot([0, 1], [0, 1])
    fig.text(1.04, 0.5, "CLIPPED_RIGHT_EDGE_ANNOTATION")

    report = audit_matplotlib_figure(fig, figure_name="oob.pdf")
    plt.close(fig)

    assert report.status == "warn"
    assert any("CLIPPED_RIGHT_EDGE" in item for item in report.out_of_bounds_texts)


def test_overlapping_ticks_trigger_warn() -> None:
    mpl = pytest.importorskip("matplotlib")
    mpl.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(3.2, 2.4))
    xs = list(range(12))
    ax.plot(xs, xs)
    ax.set_xticks(xs)
    ax.set_xticklabels([f"Category_{i:02d}_LongLabel" for i in xs])

    report = audit_matplotlib_figure(fig, figure_name="ticks.pdf")
    plt.close(fig)

    assert report.status == "warn"
    assert report.tick_overlaps


def test_crushed_signal_range_triggers_warn_and_opt_out_works() -> None:
    mpl = pytest.importorskip("matplotlib")
    mpl.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(5.0, 3.0), constrained_layout=True)
    ax.plot([0, 1, 2], [1.0, 1.5, 2.0])
    ax.set_ylim(0.0, 1000.0)

    warn_report = audit_matplotlib_figure(fig, figure_name="crushed.pdf")
    ok_report = audit_matplotlib_figure(fig, figure_name="crushed.pdf", min_signal_ratio=None)
    plt.close(fig)

    assert warn_report.status == "warn"
    assert warn_report.signal_range_warnings
    assert ok_report.signal_range_warnings == []


def test_figure_style_template_saves_pdf_png_and_receipt(tmp_path: Path) -> None:
    mpl = pytest.importorskip("matplotlib")
    mpl.use("Agg")

    style_path = REPO_ROOT / "templates" / "figure_style.template.py"
    spec = importlib.util.spec_from_file_location("mcm_figure_style_test", style_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    mod.apply_mcm_style()
    fig, ax = mod.figure_at_width("standard", aspect=0.58, constrained_layout=True)
    ax.plot([1, 2, 3, 4], [2.0, 4.5, 3.8, 6.2])
    ax.set_xlabel("Iteration")
    ax.set_ylabel("Score")
    out_pdf = tmp_path / "figures" / "generated" / "sample_plot.pdf"
    mod.save_figure(fig, out_pdf, also_png=True, audit=True)

    assert out_pdf.is_file()
    assert out_pdf.with_suffix(".png").is_file()
    receipt = receipt_path_for_figure(out_pdf)
    assert receipt.is_file()
    loaded = load_render_qa_receipts([tmp_path / "figures" / "generated"])
    assert len(loaded) == 1
    assert loaded[0][1]["status"] == "pass"


def test_visual_qa_packet_surfaces_render_qa_receipt_failures(tmp_path: Path) -> None:
    fig_dir = tmp_path / "figures" / "generated"
    fig_dir.mkdir(parents=True)
    bad = RenderQAReport(
        figure="fig_bad.pdf",
        status="fail",
        width_in=5.5,
        height_in=3.2,
        dpi=150,
        glyph_warnings=["Glyph 9322 missing from font(s) DejaVu Serif."],
        out_of_bounds_texts=["ax0.title 'Long' clips canvas (right=12.0px)"],
    )
    write_render_qa_receipt(bad, fig_dir / "fig_bad.pdf")

    cfg = load_config(KIT_DIR / "workflow_config.json").with_overrides(
        paper_pdf="paper/main.pdf",
        figures_dirs=("figures/generated",),
    )
    res = run_visual_qa(tmp_path, cfg)
    assert res.status == "fail"
    assert any("missing-glyph" in m.message and m.level == "fail" for m in res.messages)
    assert any("clipped text" in m.message and m.level == "warn" for m in res.messages)
    assert any("fig_bad.render_qa.json" in p for p in res.render_qa_receipts)
