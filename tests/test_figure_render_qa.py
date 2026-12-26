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


def test_axis_off_hidden_ticks_do_not_trigger_oob_or_overlap() -> None:
    mpl = pytest.importorskip("matplotlib")
    mpl.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")
    ax.text(5.0, 3.0, "Stage 1: Pipeline Architecture", ha="center", va="center")

    report = audit_matplotlib_figure(fig, figure_name="workflow.pdf")
    plt.close(fig)

    assert report.status == "pass"
    assert report.out_of_bounds_texts == []
    assert report.tick_overlaps == []


def test_rotated_heatmap_tick_labels_avoid_aabb_false_positives() -> None:
    mpl = pytest.importorskip("matplotlib")
    mpl.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6.4, 3.6), constrained_layout=True)
    sports = [
        "Athletics", "Swimming", "Cycling", "Gymnastics", "Rowing", "Wrestling",
        "Judo", "Fencing", "Shooting", "Canoeing", "Diving", "Weightlift.",
    ]
    ax.imshow([[i + j for j in range(len(sports))] for i in range(4)], aspect="auto")
    ax.set_xticks(range(len(sports)))
    ax.set_xticklabels(sports, rotation=40, ha="right", fontsize=8)
    ax.set_yticks(range(4))
    ax.set_yticklabels(["USA", "CHN", "GBR", "AUS"], fontsize=8)

    report = audit_matplotlib_figure(fig, figure_name="heatmap.pdf")
    plt.close(fig)

    assert report.tick_overlaps == [], f"Unexpected false overlap on rotated heatmap ticks: {report.tick_overlaps}"


def test_legend_occlusion_and_axis_label_collision_detected(tmp_path: Path) -> None:
    mpl = pytest.importorskip("matplotlib")
    mpl.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(5.5, 3.2), constrained_layout=True)
    ax.barh([0, 1, 2], [3.0, 3.4, 4.5], label="Total RMSE")
    ax.set_ylabel("Inter-Olympiad Volatility (CV)")
    ax.legend(loc="center right")
    fig.canvas.draw()
    # Place one annotation directly inside the legend region and another colliding with ylabel.
    ax.text(4.0, 1.0, "3.36", ha="center", va="center")
    ylab_bb = ax.yaxis.label.get_window_extent(renderer=fig.canvas.get_renderer())
    ylab_data = ax.transData.inverted().transform(
        (0.5 * (ylab_bb.x0 + ylab_bb.x1), 0.5 * (ylab_bb.y0 + ylab_bb.y1))
    )
    ax.text(ylab_data[0], ylab_data[1], "FRA", ha="center", va="center", clip_on=False)

    report = audit_matplotlib_figure(fig, figure_name="collisions.pdf")
    plt.close(fig)

    assert report.status == "warn"
    assert any("legend" in msg for msg in report.text_collisions), report.text_collisions
    assert any("ylabel" in msg for msg in report.text_collisions), report.text_collisions

    # Also verify visual_qa_packet surfaces text_collisions from the JSON receipt.
    fig_dir = tmp_path / "figures" / "generated"
    fig_dir.mkdir(parents=True)
    write_render_qa_receipt(report, fig_dir / "collisions.pdf")
    cfg = load_config(KIT_DIR / "workflow_config.json").with_overrides(
        paper_pdf="paper/main.pdf",
        figures_dirs=("figures/generated",),
    )
    res = run_visual_qa(tmp_path, cfg)
    assert any("annotation/legend/axis-label" in m.message for m in res.messages)


def test_cross_axes_inset_title_collision_detected() -> None:
    mpl = pytest.importorskip("matplotlib")
    mpl.use("Agg")
    import matplotlib.pyplot as plt

    # Bad layout: inset title lands directly on top of parent canvas text.
    fig = plt.figure(figsize=(6.0, 4.0))
    ax = fig.add_axes([0.05, 0.05, 0.90, 0.90])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis("off")
    ax.text(5.0, 5.2, "Parent Bullet: Model Ladder Summary", ha="center", va="center", fontsize=10)
    inset = fig.add_axes([0.28, 0.20, 0.44, 0.30])
    inset.bar([0, 1], [3.0, 4.5])
    inset.set_title("Inset Title Colliding With Bullet", fontsize=10, pad=4)

    bad = audit_matplotlib_figure(fig, figure_name="inset_bad.pdf", min_signal_ratio=None)
    plt.close(fig)
    assert bad.status == "warn"
    assert any("cross-axes overlap" in msg for msg in bad.text_collisions), bad.text_collisions

    # Clean layout: parent text sits cleanly above the inset title.
    fig2 = plt.figure(figsize=(6.0, 4.0))
    ax2 = fig2.add_axes([0.05, 0.05, 0.90, 0.90])
    ax2.set_xlim(0, 10)
    ax2.set_ylim(0, 10)
    ax2.axis("off")
    ax2.text(5.0, 8.6, "Parent Bullet: Cleanly Above Inset", ha="center", va="center", fontsize=10)
    inset2 = fig2.add_axes([0.28, 0.14, 0.44, 0.36])
    inset2.bar([0, 1], [3.0, 4.5])
    inset2.set_title("Clean Inset Title", fontsize=9, pad=4)

    ok = audit_matplotlib_figure(fig2, figure_name="inset_ok.pdf", min_signal_ratio=None)
    plt.close(fig2)
    assert ok.text_collisions == [], ok.text_collisions


def test_anti_box_figure_style_helpers_render_clean(tmp_path: Path) -> None:
    mpl = pytest.importorskip("matplotlib")
    mpl.use("Agg")
    import matplotlib.pyplot as plt

    style_path = REPO_ROOT / "templates" / "figure_style.template.py"
    spec = importlib.util.spec_from_file_location("mcm_figure_style_helpers_test", style_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.apply_mcm_style()

    # 1) Stacked interval bars + diverging lollipop (no super-title, no icons, no pill boxes)
    fig1, (ax1, ax2) = mod.figure_at_width("full", aspect=0.52, ncols=2)
    mod.plot_stacked_interval_bars(
        ax1,
        labels=["FRA", "AUS", "CHN", "USA"],
        primary=[14, 18, 32, 56],
        secondary=[31, 39, 57, 97],
        lo80=[38, 49, 76, 134],
        hi80=[52, 65, 103, 173],
        lo95=[32, 43, 66, 120],
        hi95=[59, 72, 115, 190],
        reference=[64, 53, 91, 126],
        value_labels=["45 (14G)", "57 (18G)", "89 (32G)", "153 (56G)"],
        highlight_indices={3},
        xlabel="Projected Medals",
        panel_title="(a) Forecast & Intervals",
    )
    mod.plot_diverging_lollipop(
        ax2,
        labels=["FRA", "GBR", "AUS", "USA"],
        deltas=[-18.6, -3.3, 3.7, 26.9],
        notes=["-18.6 (96%)", "-3.3 (61%)", "+3.7 (60%)", "+26.9 (94%)"],
        highlight_threshold=3.5,
        xlabel="Delta vs. 2024",
        panel_title="(b) Largest Movers",
    )
    out1 = tmp_path / "exp3_clean.pdf"
    mod.save_figure(fig1, out1, also_png=False, audit=True, min_signal_ratio=None)

    # 2) Polar small multiples (open top accent bars, zero card boxes)
    fig2 = plt.figure(figsize=(6.5, 4.2))
    mod.plot_polar_small_multiples(
        fig2,
        panels=[
            {"title": "USA", "subtitle": "HHI 0.150", "values": [27, 21, 9, 5, 4, 6], "color": mod.PALETTE["steel"]},
            {"title": "AUS", "subtitle": "HHI 0.183", "values": [38, 8, 2, 11, 1, 5], "color": mod.PALETTE["gold"]},
            {"title": "JPN", "subtitle": "HHI 0.115", "values": [9, 3, 10, 2, 22, 14], "color": mod.PALETTE["violet"]},
        ],
        categories=["Swim", "Track", "Gym", "Cycl", "Judo", "Wrest"],
        rmax=40.0,
        ncols=3,
    )
    out2 = tmp_path / "exp4_clean.pdf"
    mod.save_figure(fig2, out2, also_png=False, audit=True, min_signal_ratio=None)

    # 3) Narrative regime panel + open callout (zero interior legend, zero boxes)
    fig3, ax3 = mod.figure_at_width("standard", aspect=0.58)
    mod.plot_narrative_regime_panel(
        ax3,
        xs=[1988, 1992, 1996, 2000, 2004, 2008, 2012, 2016, 2020, 2024],
        series=[([0, 1, 2, 4, 4, 14, 12, 12, 12, 10], "GBR", mod.PALETTE["sage"], "-")],
        break_x=2008,
        pre_post_series_idx=0,
        post_note="Post mean: 12.0 (+8.5 res.)",
        panel_title="(a) British Cycling Regime Shift",
        xlabel="Year",
        ylabel="Medals",
    )
    mod.add_open_callout(
        ax3,
        anchor_xy=(2008, 14),
        text_xy=(1990, 13.5),
        title="Regime Break",
        body="Non-host surge",
        accent=mod.PALETTE["terracotta"],
        style="left_bar",
        width=6.0,
        rule_height=2.2,
        line_gap=1.1,
    )
    out3 = tmp_path / "exp5_clean.pdf"
    mod.save_figure(fig3, out3, also_png=False, audit=True, min_signal_ratio=None)

    loaded = load_render_qa_receipts([tmp_path])
    assert len(loaded) == 3
    for receipt_path, data in loaded:
        assert data["status"] == "pass", f"{receipt_path.name} failed render QA: {data}"
