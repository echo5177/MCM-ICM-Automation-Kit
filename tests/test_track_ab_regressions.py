"""Regression tests derived from the isolated 2026 MCM Problem A & B rehearsals (Issue #5)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import pytest

from mcm_workflow_kit.ai_use_checker import run_ai_use_checks
from mcm_workflow_kit.config import WorkflowConfig
from mcm_workflow_kit.data_auditor import build_data_audit
from mcm_workflow_kit.diagram_checker import run_diagram_checks
from mcm_workflow_kit.figure_render_qa import audit_matplotlib_figure
from mcm_workflow_kit.model_ladder_checker import read_ladder
from mcm_workflow_kit.orchestrator import run_workflow
from mcm_workflow_kit.param_ledger import run_param_ledger_checks
from mcm_workflow_kit.requirement_checker import KINDS, find_section, tex_sections
from mcm_workflow_kit.source_role_checker import evaluate_rows
from mcm_workflow_kit.submission_checker import (
    ai_report_location,
    check_control_numbers,
    pages_before_ai_report,
    references_start,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_ai_use_checker_reports_csv_overflow_cleanly(tmp_path: Path) -> None:
    """Track A Defect #2: unquoted comma in ai_use_log.csv must fail cleanly, not crash."""
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "ai_use_log.csv").write_text(
        "tool,version,purpose,used_for,verified_by\n"
        "Gemini,2.5,modeling, drafting,Section 3,human check\n",
        encoding="utf-8",
    )
    cfg = WorkflowConfig.from_mapping({"ai_tools_used": True})
    res = run_ai_use_checks(tmp_path, cfg)
    assert res.status == "fail"
    assert any("unquoted commas" in m.message for m in res.messages)


def test_param_ledger_reports_csv_overflow_cleanly(tmp_path: Path) -> None:
    """Track B Defect #1: unquoted comma in LaTeX symbol must fail cleanly, not crash."""
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "param_ledger.csv").write_text(
        "symbol,meaning,value,unit,origin,source,used_in,sensitivity,note\n"
        "m_{\\mathrm{pay},i},Payload mass,150,t,statement,SRC_PROB_B,R1,yes,ok\n",
        encoding="utf-8",
    )
    cfg = WorkflowConfig.from_mapping({"param_ledger_required": True})
    res = run_param_ledger_checks(tmp_path, cfg)
    assert res.status == "fail"
    assert any("unquoted commas" in m.message for m in res.messages)


def test_model_ladder_reports_csv_overflow_in_bad_rows(tmp_path: Path) -> None:
    """Systemic CSV overflow guard for model_ladder_checker."""
    ladder = tmp_path / "model_ladder.csv"
    ladder.write_text(
        "req_id,rung,model,metric,value,higher_is_better,kept,note\n"
        "R1,0,Linear, constant power,RMSE,1.2,no,no,baseline\n",
        encoding="utf-8",
    )
    rungs, missing, bad = read_ladder(ladder)
    assert not missing
    assert not rungs
    assert len(bad) == 1
    assert "unquoted comma" in bad[0]


def test_data_auditor_warns_and_skips_non_tabular_files(tmp_path: Path) -> None:
    """Track A Defect #3 & Track B Defect #2: .pdf/.zip in raw_data_files must not crash."""
    raw = tmp_path / "data" / "raw"
    raw.mkdir(parents=True)
    (raw / "2026_MCM_Problem_A.pdf").write_bytes(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\nbinary\n")
    (raw / "sites.csv").write_text("site,lat\nFL,28.5\nTX,26.0\n", encoding="utf-8")

    res = build_data_audit(tmp_path, ["data/raw/2026_MCM_Problem_A.pdf", "data/raw/sites.csv"])
    assert res.status == "warn"
    assert len(res.files) == 1
    assert res.files[0]["path"] == "data/raw/sites.csv"
    assert any("Skipped non-tabular file" in m.message for m in res.messages)


def test_source_role_checker_allows_explicit_parameter_source_pdf() -> None:
    """Track A False Positive #4: explicit parameter_source PDF mentioning 'capacity' must pass."""
    cfg = WorkflowConfig.from_mapping({"external_data_required": False})
    rows = [
        {
            "source_id": "SRC_ANDROWATTS",
            "source_type": "external",
            "role": "parameter_source",
            "dataset_name": "AndroWatts Pixel 8 Power Measurement Paper",
            "local_path": "data/raw/external/androwatts_2025.pdf",
            "license_or_terms": "CC-BY-4.0",
            "why_needed": "Nominal battery capacity and hardware rail power specs",
            "paper_usage": "Calibrate subsystem power parameters and nominal capacity",
        }
    ]
    msgs, _ = evaluate_rows(rows, cfg)
    assert not any(m.level == "fail" for m in msgs)

    # A markdown card with the same claim must still FAIL.
    card_row = dict(rows[0], local_path="data/raw/external/androwatts_source.md")
    msgs_card, _ = evaluate_rows([card_row], cfg)
    assert any(m.level == "fail" for m in msgs_card)


def test_submission_checker_ignores_zenodo_doi_7digit_numbers() -> None:
    """Track A False Positive #5: Zenodo DOI 10.5281/zenodo.6405084 must not trigger stray-number warning."""
    pages = [
        "Problem Chosen\nA\n2026 MCM/ICM Summary Sheet\nTeam Control Number\n2690101\nSummary\nText",
        "Team 2690101 Page 2\nReferences\n[1] Zenodo dataset https://doi.org/10.5281/zenodo.6405084\n",
    ]
    tex = r"\newcommand{\Team}{2690101}\url{https://doi.org/10.5281/zenodo.6405084}"
    cfg = WorkflowConfig.from_mapping({"team_control_number": "2690101"})
    msgs, _, _, _ = check_control_numbers(pages, tex, cfg, counted=2)
    assert not any("6405084" in m.message for m in msgs)


def test_submission_checker_handles_toc_spill_onto_page_4() -> None:
    """Track A Defect #1: ToC spilling onto page 4 must not collapse counted pages to 4."""
    pages = [
        "Problem Chosen\nA\n2026 MCM/ICM Summary Sheet\nTeam Control Number\n2690101\nSummary",
        "Team 2690101 Page 2\nContents\n1 Intro . . . . . . 5\n2 Model . . . . . . 7\n3 Results . . . . . . 12\n",
        "Team 2690101 Page 3\n4 Sensitivity . . . . . . 16\n5 Recommendations . . . . . . 19\n",
        "Team 2690101 Page 4\nReferences 22\nReport on the Use of AI 23\n",
        *[f"Team 2690101 Page {p}\nBody section content on page {p}.\n" for p in range(5, 22)],
        "Team 2690101 Page 22\nReferences\n[1] Author (2025).\n",
        "Team 2690101 Page 23\nReport on the Use of AI\n1. Gemini used for modeling.\n",
    ]
    assert references_start(pages) == 22
    assert ai_report_location(pages) == (23, True)
    assert pages_before_ai_report(pages) == 22


def test_diagram_checker_accepts_sibling_pdf_in_manifest(tmp_path: Path) -> None:
    """Track B Defect #3: figure_manifest.csv referencing workflow.pdf must match png workflow.png."""
    import struct

    c_dir = tmp_path / "figures" / "concept"
    s_dir = tmp_path / "figures" / "concept_src"
    rep = tmp_path / "reports"
    c_dir.mkdir(parents=True)
    s_dir.mkdir(parents=True)
    rep.mkdir(parents=True)

    # Minimal valid 24-byte PNG header (1600x900).
    png_header = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + struct.pack(">II", 1600, 900)
    (c_dir / "workflow.png").write_bytes(png_header)
    (c_dir / "workflow.pdf").write_bytes(b"%PDF-1.4\n")
    (s_dir / "workflow.svg").write_text("<svg></svg>", encoding="utf-8")
    (s_dir / "workflow.json").write_text('{"nodes": []}', encoding="utf-8")
    (rep / "figure_manifest.csv").write_text(
        "figure_id,path,source_script\nfig:workflow,figures/concept/workflow.pdf,scripts/draw_workflow.py\n",
        encoding="utf-8",
    )
    cfg = WorkflowConfig.from_mapping(
        {
            "figure_manifest": "reports/figure_manifest.csv",
            "diagram_sources": [
                {
                    "figure_id": "fig:workflow",
                    "png": "figures/concept/workflow.png",
                    "svg": "figures/concept_src/workflow.svg",
                    "json": "figures/concept_src/workflow.json",
                }
            ],
        }
    )
    res = run_diagram_checks(tmp_path, cfg)
    assert res.status == "pass", [m.message for m in res.messages]


def test_figure_render_qa_scatter_signal_range_and_touching_subplot_titles() -> None:
    """Track B FP #4 (scatter-only y-signal) & Track A FN #6 (touching subplot titles)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # 1) Scatter-only axis with vertical reference line must NOT warn on low y-signal.
    fig1, ax1 = plt.subplots(figsize=(5.0, 3.2), dpi=120)
    ax1.scatter([5, 15, 28, 45, 57], [148, 145, 138, 126, 118])
    ax1.axvline(28.5, linestyle="--")
    ax1.set_ylim(100, 160)
    rep1 = audit_matplotlib_figure(fig1, min_signal_ratio=0.05)
    plt.close(fig1)
    assert not rep1.signal_range_warnings, rep1.signal_range_warnings

    # 2) Adjacent sibling subplot titles that touch/collide horizontally must be caught.
    fig2, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(5.0, 2.8), dpi=120, layout="none")
    ax_l.plot([0, 1], [0, 1])
    ax_r.plot([0, 1], [1, 0])
    ax_l.set_title("(a) Very Long Left Subplot Title Extending Far Right", fontsize=12)
    ax_r.set_title("(b) Very Long Right Subplot Title Extending Far Left", fontsize=12)
    fig2.subplots_adjust(wspace=0.05)
    rep2 = audit_matplotlib_figure(fig2)
    plt.close(fig2)
    assert any("cross-axes title collision" in c for c in rep2.text_collisions), rep2.text_collisions


def test_requirement_checker_supports_memo_kind_and_addcontentsline_letter() -> None:
    """Track B Defect #6: kind='memo' and unnumbered letter via \\addcontentsline must resolve."""
    assert "memo" in KINDS
    assert "letter" in KINDS
    tex = (
        r"\section{Model Results}" "\n"
        r"Body text." "\n"
        r"\clearpage" "\n"
        r"\addcontentsline{toc}{section}{Letter to the MCM Agency}" "\n"
        r"Dear Director, we recommend a phased hybrid roadmap." "\n"
        r"\end{document}"
    )
    secs = tex_sections(tex)
    found = find_section("Letter to the MCM Agency", secs)
    assert found is not None
    assert "phased hybrid roadmap" in found.body


def test_orchestrator_only_lists_valid_nodes_on_unknown(tmp_path: Path) -> None:
    """Track A UX #7: unknown --only node name must include valid node names in error."""
    with pytest.raises(ValueError) as exc_info:
        run_workflow(tmp_path, mode="check", only=["nonexistent_node"])
    assert "Valid nodes:" in str(exc_info.value)
    assert "v2_gate" in str(exc_info.value)


def test_export_ledger_tables_uses_conditional_resizebox() -> None:
    """Track B Defect #5: exported tables guard against US-Letter Overfull \\hbox."""
    spec = importlib.util.spec_from_file_location(
        "export_ledger_tables", REPO_ROOT / "scripts" / "export_ledger_tables.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    tex = mod.build_param_table_tex(
        [
            {
                "symbol": "m_{\\mathrm{pay},i}",
                "meaning": "Payload mass per launch",
                "value": "150",
                "unit": "t",
                "origin": "statement",
                "source": "SRC_PROB_B",
            }
        ]
    )
    assert r"\resizebox{\ifdim\width>\linewidth\linewidth\else\width\fi}{!}" in tex
