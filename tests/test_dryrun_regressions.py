"""Regression tests derived from the clean-context 2025 MCM Problem C end-to-end dry run."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from mcm_workflow_kit.config import WorkflowConfig, load_config
from mcm_workflow_kit.data_auditor import build_data_audit
from mcm_workflow_kit.mcm_format_checker import check_prose_structure
from mcm_workflow_kit.paper_hygiene_checker import (
    _tex_body_before_backmatter,
    check_machine_phrases,
    check_markdown_leaks,
)
from mcm_workflow_kit.paper_qa import scan_latex_log
from mcm_workflow_kit.result_checker import check_key_results_in_text
from mcm_workflow_kit.source_role_checker import evaluate_rows
from mcm_workflow_kit.submission_checker import (
    ai_report_location,
    pages_before_ai_report,
    references_start,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
KIT_DIR = REPO_ROOT / "MCM_Workflow_Automation_Kit"


def test_data_auditor_reads_cp1252_csv_and_records_encoding(tmp_path: Path) -> None:
    raw = tmp_path / "data" / "raw"
    raw.mkdir(parents=True)
    # Byte 0x95 (Windows-1252 bullet) as shipped in official COMAP summerOly_programs.csv.
    (raw / "programs.csv").write_bytes(
        b"Sport,Discipline,2024\r\nAquatics,Swimming,37\r\nDemo,Note \x95 bullet,0\r\n"
    )
    res = build_data_audit(tmp_path, ["data/raw/programs.csv"])
    assert res.status == "pass"
    assert res.files[0]["rows"] == 2
    assert res.files[0]["encoding"] == "cp1252"


def test_paper_qa_fails_on_all_tex_bang_errors() -> None:
    log = (
        "This is pdfTeX\n"
        "! Extra alignment tab has been changed to \\cr.\n"
        "l.42 a & b & c \\\\\n"
        "! You can't use `macro parameter character #' in horizontal mode.\n"
        "! Missing $ inserted.\n"
    )
    msgs = scan_latex_log(log)
    fails = [m.message for m in msgs if m.level == "fail"]
    assert len(fails) == 3
    assert any("Extra alignment tab" in m for m in fails)
    assert any("macro parameter character" in m for m in fails)
    assert any("Missing $ inserted" in m for m in fails)


def test_submission_checker_skips_sparse_toc_overflow_tail() -> None:
    # Page 2 is Contents; Page 3 has only 2 overflow ToC entries (fewer than 3 dot leaders).
    pages = [
        "Problem Chosen\nC\n2025 MCM/ICM Summary Sheet\nTeam Control Number\n2700999\nSummary\nText",
        "Team 2700999 Page 2\nContents\n1 Introduction . . . . . . . . 3\n10 Conclusion . . . . . . . . 24\n",
        "Team 2700999 Page 3\nReferences . . . . . . . . 25\nReport on the Use of AI\n26\n",
        *[f"Team 2700999 Page {p}\nBody text discussing Olympic medals in detail.\n" for p in range(4, 25)],
        "Team 2700999 Page 25\nReferences\n[1] COMAP 2025.\n",
        "Team 2700999 Page 26\nReport on the Use of AI\n1. Antigravity used for modeling.\n",
    ]
    assert references_start(pages) == 25
    assert ai_report_location(pages) == (26, True)
    assert pages_before_ai_report(pages) == 25

    # Even a dotless 2-line overflow tail on page 3 should not trigger early AI report detection.
    pages_no_dots = list(pages)
    pages_no_dots[2] = "Team 2700999 Page 3\nReferences 25\nReport on the Use of AI\n26\n"
    assert references_start(pages_no_dots) == 25
    assert ai_report_location(pages_no_dots) == (26, True)
    assert pages_before_ai_report(pages_no_dots) == 25


def test_mcm_format_checker_preserves_escaped_percent_in_float_gap() -> None:
    # A 350-char single-line paragraph containing \% early on the line must NOT be truncated as a comment.
    para = (
        r"Anscombe-Ridge cuts RMSE by $-12.6\%$ and attains $95\%$ prediction interval coverage "
        + "across all five chronological holdout Olympic cycles from 2008 through 2024 with stable calibration. " * 2
    )
    tex = (
        r"\section{Results}" "\n"
        r"\begin{figure}[htbp]\centering A\end{figure}" "\n"
        + para + "\n"
        r"\begin{table}[htbp]\centering B\end{table}" "\n"
    )
    cfg = WorkflowConfig.from_mapping({"stacked_float_gap_chars": 200})
    msgs = check_prose_structure(tex, cfg)
    assert not any("stack figures/tables" in m.message for m in msgs)

    # Real unescaped % comments should still be ignored so comment-padded stacked floats ARE flagged.
    tex_commented = (
        r"\section{Results}" "\n"
        r"\begin{figure}[htbp]\centering A\end{figure}" "\n"
        + ("% comment padding line " * 15) + "\n"
        r"\begin{table}[htbp]\centering B\end{table}" "\n"
    )
    msgs2 = check_prose_structure(tex_commented, cfg)
    assert any("stack figures/tables" in m.message for m in msgs2)


def test_paper_hygiene_excludes_ai_report_and_catches_markdown_leaks() -> None:
    tex = (
        r"\section{Methods}" "\n"
        r"We estimate a fixed-effects model over `(NOC, Sport)` cells with **strong fit**, "
        r"using ``proper LaTeX quotes'' and `single quote' plus \verb|`code_literal`|." "\n"
        r"\section*{Report on the Use of AI}" "\n"
        r"Code was assisted in src/model\_r1.py and scripts/run\_all.py." "\n"
    )
    body = _tex_body_before_backmatter(tex)
    assert check_machine_phrases(body) == []

    leaks = check_markdown_leaks(body)
    assert len(leaks) == 1
    assert "`(NOC, Sport)`" in leaks[0].message
    assert "**strong fit**" in leaks[0].message
    assert "proper LaTeX quotes" not in leaks[0].message
    assert "single quote" not in leaks[0].message
    assert "code_literal" not in leaks[0].message


def test_source_role_checker_exempts_official_contest_datasets_from_open_license_warn() -> None:
    cfg = WorkflowConfig.from_mapping({})
    rows = [
        {
            "source_id": "SRC_MEDALS",
            "source_type": "official_problem",
            "role": "official_problem",
            "local_path": "data/raw/summerOly_medal_counts.csv",
            "license_or_terms": "COMAP educational contest dataset",
            "why_needed": "Primary medal counts",
            "paper_usage": "R1 baseline",
            "dataset_name": "Medals",
        },
        {
            "source_id": "SRC_EXT",
            "source_type": "external",
            "role": "true_dataset",
            "local_path": "data/raw/external/ext.csv",
            "license_or_terms": "Proprietary vendor dump",
            "why_needed": "External validation",
            "paper_usage": "Validation",
            "dataset_name": "External",
        },
    ]
    msgs, _summary = evaluate_rows(rows, cfg)
    assert not any("SRC_MEDALS" in m.message for m in msgs)
    assert any("SRC_EXT" in m.message and m.level == "warn" for m in msgs)


def test_result_checker_normalizes_latex_math_minus_and_unicode_minus(tmp_path: Path) -> None:
    kr = tmp_path / "key_results.csv"
    kr.write_text(
        "metric,value\n"
        "post_host_drop,-6.11\n"
        "rmse_gain_pct,-0.126\n"
        "unicode_shift,-18.6\n",
        encoding="utf-8",
    )
    paper = (
        r"Post-host nations drop by $-$6.11 medals ($-12.6\%$ vs. baseline), "
        "and France declines by \u221218.6 medals in 2028."
    )
    checks = check_key_results_in_text(kr, paper)
    assert all(c["status"] == "found" for c in checks), checks


def test_export_ledger_tables_uses_compact_us_letter_widths(tmp_path: Path) -> None:
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports" / "param_ledger.csv").write_text(
        "symbol,meaning,value,unit,origin,source,used_in,sensitivity,note\n"
        "c_Tot,Total dispersion,2.055,-,calibrated,SRC_MEDALS,Sec. 4,+/-20%,L1\n",
        encoding="utf-8",
    )
    (tmp_path / "reports" / "model_ladder.csv").write_text(
        "req_id,rung,model,metric,value,higher_is_better,kept,note\n"
        "R1,0,Naive baseline,OOF RMSE,3.46,no,no,\n"
        "R1,1,Anscombe-Ridge,OOF RMSE,3.03,no,yes,\n",
        encoding="utf-8",
    )
    spec = importlib.util.spec_from_file_location("export_ledger_tables", REPO_ROOT / "scripts" / "export_ledger_tables.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.main(["--project-root", str(tmp_path)]) == 0
    p_tex = (tmp_path / "tables" / "param_ledger_table.tex").read_text(encoding="utf-8")
    l_tex = (tmp_path / "tables" / "model_ladder_table.tex").read_text(encoding="utf-8")
    assert r"\setlength{\tabcolsep}{4pt}" in p_tex and "p{4.0cm}" in p_tex
    assert r"\setlength{\tabcolsep}{4pt}" in l_tex and "p{4.4cm}" in l_tex


def test_default_release_artifacts_have_no_unscaffolded_lockfile(tmp_path: Path, monkeypatch) -> None:
    spec = importlib.util.spec_from_file_location("new_problem", REPO_ROOT / "scripts" / "new_problem.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(
        "sys.argv",
        ["new_problem.py", "--name", "ProbC", "--problem-letter", "C", "--year", "2027", "--dir", str(tmp_path)],
    )
    assert mod.main() == 0
    repo = tmp_path / "Simulation_2027MCM-ICM_ProbC"
    cfg = load_config(repo / "MCM_Workflow_Automation_Kit" / "workflow_config.json")
    assert "requirements-lock.txt" not in cfg.release_artifacts
    assert "environment.yml" in cfg.release_artifacts
    assert (repo / "environment.yml").is_file()
