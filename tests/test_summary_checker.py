from __future__ import annotations

from pathlib import Path

from mcm_workflow_kit import paper_hygiene_checker as hygiene
from mcm_workflow_kit.config import WorkflowConfig
from mcm_workflow_kit.summary_checker import (
    check_summary_format_tex,
    check_summary_traceability,
    extract_substantive_numbers,
    extract_summary_and_body_tex,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
AB_DIR = REPO_ROOT / "reports" / "summary_ab_experiment"


def test_substantive_numbers_exclude_years_team_ids_and_task_indices() -> None:
    text = (
        r"\begin{tabular}{*3{c}} Problem Chosen & 2026 MCM/ICM Summary Sheet & 2601410 \end{tabular}"
        "\nUsing 1896--2024 data across Seasons 1--34, for Task 1, Problem 2, and Model 3 "
        "(see Figure 8 and Table 13), we forecast 42.34 golds (+14.2%) with gain +2.15 (p=0.008).\n"
        "Keywords: Task 4; 2028 forecast"
    )
    nums = extract_substantive_numbers(text, team_id="2601410")
    assert "2026" not in nums
    assert "2601410" not in nums
    assert "1896" not in nums
    assert "2024" not in nums
    assert "1" not in nums
    assert "2" not in nums
    assert "3" not in nums
    assert "8" not in nums
    assert "13" not in nums
    assert nums == ["42.34", "+14.2%", "+2.15", "0.008"]


def test_summary_format_catches_real_2026_counterexamples() -> None:
    # Counter-example 1: Abstract instead of Summary + forward Figure reference + missing Keywords
    bad_tex = (
        r"\begin{center}{\Large Title}\\[8pt]\textbf{Abstract}\end{center}"
        "For Task 1, accuracy reaches 93.6%, as shown in Figure 8 and Table 13."
    )
    msgs, _ = check_summary_format_tex(bad_tex)
    joined = " ".join(m.message for m in msgs)
    assert "Abstract" in joined
    assert "Keywords:" in joined
    assert "Figure 8" in joined

    # Counter-example 2: Missing Summary heading entirely (like 2624030)
    no_heading = r"\begin{center}{\Large Title}\end{center}We model votes. \textbf{Keywords:} a; b"
    msgs2, _ = check_summary_format_tex(no_heading)
    assert any("missing a centered 'Summary'" in m.message for m in msgs2)

    # Counter-example 3: Excessive bolding (>24 spans, like 2611327 with 33 spans)
    over_bold = (
        r"\begin{center}{\Large Title}\\\textbf{Summary}\end{center}"
        + " ".join(rf"\textbf{{term{i}}}" for i in range(28))
        + r"\noindent\textbf{Keywords:} a; b"
    )
    msgs3, count = check_summary_format_tex(over_bold)
    assert count == 28
    assert any("Excessive bolding" in m.message for m in msgs3)

    # Counter-example 4: "(Results: Figure 13)" style forward ref (like 2025 F 2517199)
    res_ref = r"\begin{center}\textbf{Summary}\end{center}Policy impact (Results: Figure 13). \textbf{Keywords:} a"
    msgs4, _ = check_summary_format_tex(res_ref)
    assert any("Figure 13" in m.message for m in msgs4)


def test_rounding_tolerant_traceability_accepts_summary_rounding_but_flags_drift() -> None:
    # Real 2025 C 2501869 pattern: Summary rounds 49.23%, 46.67%, 42.49% -> 49.2%, 46.7%, 42.5%
    summary = "Breakthrough probabilities are 49.2%, 46.7%, and 42.5%."
    body = "Table 3 reports probabilities of 49.23%, 46.67%, and 42.49% respectively."
    res = check_summary_traceability(summary, body, strict_body=True)
    assert res.untraced_in_body == []
    assert res.messages == []

    # True drift (49.2% vs 52.1%) must still fail
    drifted = check_summary_traceability(summary, "Table 3 reports 52.10%, 46.67%, and 42.49%.", strict_body=True)
    assert "49.2%" in drifted.untraced_in_body
    assert drifted.messages and drifted.messages[0].level == "fail"


def test_2025c_ab_drafts_pass_format_and_catch_deleted_body_support() -> None:
    kr_csv = AB_DIR / "key_results_2025c.csv"
    assert kr_csv.is_file()

    full_body = (
        r"\section{Task 1} Our hierarchical Negative Binomial model predicts 42.34 gold medals "
        "for USA with 95\\% PI [116.2, 134.8], 38.62 golds for China, and 18.50 golds for Great Britain.\n"
        r"\section{Task 2} Hurdle-Logit yields 34.6\% breakthrough probability and +14.2\% host boost.\n"
        r"\section{Task 3} Staggered DiD isolates +2.15 medals (p=0.008).\n"
        r"\section{Task 4} Perturbing funding by \pm 15\% shifts medals by at most \pm 1.8 medals."
    )

    for fname in ("draft_alpha_visual_hierarchy.tex", "draft_beta_content_compression.tex"):
        tex = (AB_DIR / fname).read_text(encoding="utf-8")
        summary_tex, _ = extract_summary_and_body_tex(tex)
        fmt_msgs, _ = check_summary_format_tex(summary_tex)
        assert fmt_msgs == [], f"{fname} had format warnings: {fmt_msgs}"

        clean_trace = check_summary_traceability(
            summary_tex,
            full_body,
            key_results_path=kr_csv,
            strict_body=True,
        )
        assert clean_trace.untraced_in_body == []
        assert clean_trace.untraced_in_ledger == []
        assert clean_trace.messages == []

        # Delete data support for 42.34 and +2.15 from the body and verify both are flagged
        ablated_body = full_body.replace("42.34", "REDACTED").replace("+2.15", "REDACTED")
        ablated_trace = check_summary_traceability(
            summary_tex,
            ablated_body,
            key_results_path=kr_csv,
            strict_body=True,
        )
        assert "42.34" in ablated_trace.untraced_in_body
        assert "+2.15" in ablated_trace.untraced_in_body
        assert any("RES_USA_2028_GOLD=42.34" in item for item in ablated_trace.untraced_in_ledger)
        assert any("RES_GREAT_COACH_GAIN=+2.15" in item for item in ablated_trace.untraced_in_ledger)
        assert all(m.level == "fail" for m in ablated_trace.messages)


def test_paper_hygiene_does_not_count_task_indices_as_summary_results(tmp_path: Path, monkeypatch) -> None:
    paper = tmp_path / "paper"
    paper.mkdir()
    (paper / "main.pdf").write_bytes(b"%PDF-1.4")
    (paper / "main.tex").write_text(
        "\\documentclass[12pt]{article}\\begin{document}\n\\section{Introduction}\nBody.\n\\end{document}\n",
        encoding="utf-8",
    )
    summary = (
        "Problem Chosen\nC\n2026 MCM/ICM Summary Sheet\nTeam Control Number\n2612345\n"
        "A Qualitative Study\nSummary\n"
        "For Task 1, Task 2, and Problem 3 across Seasons 1-34, we propose a framework.\n"
        "Keywords: modeling; policy\n"
    )
    page_list = [summary, "Team 2612345 Page 2\nContents\n1 Intro . . . . . . . . 3\n", "Body page"]
    monkeypatch.setattr(hygiene, "page_texts", lambda _pdf: page_list)
    monkeypatch.setattr(hygiene, "check_landscape", lambda _pdf: [])
    cfg = WorkflowConfig.from_mapping({"paper_tex": "paper/main.tex", "paper_pdf": "paper/main.pdf"})
    result = hygiene.run_paper_hygiene_checks(tmp_path, cfg)
    assert any("carries 0 number(s)" in m.message for m in result.messages if m.level == "warn")
