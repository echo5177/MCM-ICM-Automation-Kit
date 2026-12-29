"""Regression tests for Issue #9: O-award LaTeX layout template and table exporter upgrades."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import re

REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_TEX = REPO_ROOT / "templates" / "paper_main.template.tex"
EXPORTER_SCRIPT = REPO_ROOT / "scripts" / "export_ledger_tables.py"


def _load_exporter():
    spec = importlib.util.spec_from_file_location("export_ledger_tables", EXPORTER_SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_paper_template_includes_o_award_layout_defaults_and_optional_components() -> None:
    tex = TEMPLATE_TEX.read_text(encoding="utf-8")
    # Core COMAP invariants preserved
    assert r"\documentclass[12pt]{article}" in tex
    assert r"hidelinks" in tex
    assert r"pdfauthor={}" in tex
    assert r"\tocloftpagestyle{fancy}" in tex
    # Upgraded default typography & table packages
    for pkg in (
        r"\usepackage{microtype}",
        r"\usepackage{indentfirst}",
        r"\usepackage{booktabs}",
        r"\usepackage{tabularx}",
        r"\usepackage{multirow}",
        r"\usepackage{longtable}",
        r"\usepackage{threeparttable}",
        r"\usepackage{siunitx}",
        r"\usepackage{subcaption}",
        r"\usepackage{titlesec}",
        r"\usepackage{algorithm}",
        r"\usepackage{algpseudocode}",
    ):
        assert pkg in tex, f"Missing expected package in template: {pkg}"
    # Anti-box open left-bar takeaway environment
    assert r"\newtcolorbox{keytakeaway}" in tex
    assert "blanker" in tex
    assert "borderline west" in tex


def test_paper_template_has_no_raw_unescaped_input_in_uncommented_placeholder() -> None:
    """Guard against live \\input{../tables/...} accidentally left in template placeholder prose."""
    tex = TEMPLATE_TEX.read_text(encoding="utf-8")
    uncommented = "\n".join(ln for ln in tex.splitlines() if not ln.lstrip().startswith("%"))
    assert r"\input{../tables/" not in uncommented


def test_export_ledger_tables_grouped_headers_notes_and_math_minus() -> None:
    mod = _load_exporter()
    param_tex = mod.build_param_table_tex(
        [
            {
                "symbol": r"E_{\mathrm{nom}}",
                "meaning": "Nominal battery energy",
                "value": "17.61",
                "unit": "Wh",
                "origin": "dataset",
                "source": "SRC_ANDROWATTS",
            }
        ]
    )
    assert r"\begin{threeparttable}" in param_tex
    assert r"\multicolumn{2}{@{}c}{Parameter}" in param_tex
    assert r"\cmidrule(r){1-2}\cmidrule(lr){3-4}\cmidrule(l){5-6}" in param_tex
    assert r"\resizebox{\ifdim\width>\linewidth\linewidth\else\width\fi}{!}" in param_tex

    from mcm_workflow_kit.model_ladder_checker import Rung

    rungs = [
        Rung("R1", 0, "Persistence", "RMSE", 6.84, "6.84", False, False, "base"),
        Rung("R1", 1, "Anscombe-Ridge", "RMSE", 4.11, "4.11", False, True, "kept"),
    ]
    ladder_tex = mod.build_ladder_table_tex(rungs)
    assert r"\begin{threeparttable}" in ladder_tex
    assert r"\multicolumn{3}{@{}c}{Specification}" in ladder_tex
    assert r"$-39.9\%$" in ladder_tex
    assert r"\textbf{Anscombe-Ridge}" in ladder_tex


def test_export_ledger_tables_auto_longtable_threshold_and_flag() -> None:
    mod = _load_exporter()
    rows = [
        {
            "symbol": f"p_{i}",
            "meaning": f"Parameter number {i}",
            "value": str(i),
            "unit": "m/s",
            "origin": "statement",
            "source": "SRC_TEST",
        }
        for i in range(20)
    ]
    # 20 rows >= default threshold 18 -> auto longtable with repeated headers
    long_tex = mod.build_param_table_tex(rows)
    assert r"\begin{longtable}" in long_tex
    assert r"\endfirsthead" in long_tex
    assert r"\endhead" in long_tex
    assert "Continued on next page" in long_tex
    assert r"\endlastfoot" in long_tex
    assert r">{\raggedright\arraybackslash}p{" in long_tex

    # Explicit threshold 0 disables auto-longtable unless longtable=True
    short_tex = mod.build_param_table_tex(rows, longtable_threshold=0)
    assert r"\begin{table}[htbp]" in short_tex
    assert r"\begin{longtable}" not in short_tex

    forced_tex = mod.build_param_table_tex(rows[:3], longtable=True)
    assert r"\begin{longtable}" in forced_tex


def test_latex_layout_study_report_exists_and_cites_six_tracks() -> None:
    report = (REPO_ROOT / "reports" / "latex_layout_study.md").read_text(encoding="utf-8")
    for team in ("2500836", "2501687", "2500759", "2504188", "2502355", "2504223"):
        assert team in report
    assert "Proto B" in report
    assert "longtable" in report
