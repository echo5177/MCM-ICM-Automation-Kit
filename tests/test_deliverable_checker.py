"""Regression tests for prompt-triggered executive deliverable checks (Issue #10).

Covers:
1. Realistic 2026 MCM B 1-page Letter to MCM Agency (compiled to real PDF when pdflatex exists).
2. Realistic 2026 MCM C 1-2 page Memo to DWTS Producers (compiled to real PDF when pdflatex exists).
3. 2026 ICM E exclusive either/or recipient validation (Sungrove OR Borealis, not both).
4. 2026 ICM F negative control (no deliverable requested -> zero false positives).
5. All five deliberate defect classes:
   - Omitted deliverable (fail at final, warn at draft).
   - Wrong recipient.
   - Page overflow (PDF-measured and LaTeX-estimated) + placement after AI Use Report.
   - Numeric drift (\\claimval / missing required key_result) & sign/direction inversion.
   - Equation-stuffed deliverable (readability WARN only, never hard prompt FAIL).
6. Orchestrator integration (`deliverable_checker` node writes `deliverable_report.md`).
"""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess

import pytest

from mcm_workflow_kit.config import WorkflowConfig
from mcm_workflow_kit.deliverable_checker import (
    run_deliverable_checks,
    write_deliverable_report,
)
from mcm_workflow_kit.orchestrator import run_workflow


FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures" / "executive_deliverables"
HAS_PDFLATEX = shutil.which("pdflatex") is not None and shutil.which("pdftotext") is not None


def _make_config(**overrides) -> WorkflowConfig:
    base = {
        "paper_tex": "paper/main.tex",
        "paper_pdf": "paper/main.pdf",
        "key_results": "reports/key_results.csv",
        "requirements_file": "reports/requirements.csv",
        "release_stage": "final",
        "deliverables": [],
    }
    base.update(overrides)
    return WorkflowConfig.from_mapping(base)


def _wrap_full_paper(
    *,
    team: str,
    body_section: str,
    deliverable_tex: str,
    deliverable_after_ai: bool = False,
) -> str:
    """Wrap a deliverable in a minimal compilable 12pt MCM paper with Summary, Body, Refs, AI Report."""
    before_refs = "" if deliverable_after_ai else f"\\clearpage\n{deliverable_tex}\n"
    after_ai = f"\\clearpage\n{deliverable_tex}\n" if deliverable_after_ai else ""
    return rf"""\documentclass[12pt]{{article}}
\usepackage{{geometry}}
\geometry{{left=1in,right=0.75in,top=1in,bottom=1in}}
\usepackage{{booktabs}}
\usepackage{{fancyhdr}}
\setlength{{\headheight}}{{15pt}}
\usepackage{{amsmath}}
\newcommand{{\Team}}{{{team}}}
\newcommand{{\resval}}[1]{{#1}}
\newcommand{{\claimval}}[2]{{#2}}
\newcommand{{\claimref}}[1]{{}}
\pagestyle{{fancy}}
\lhead{{Team \Team}}
\rhead{{Page \thepage}}
\cfoot{{}}
\begin{{document}}
\thispagestyle{{empty}}
\begin{{center}}\Large\bfseries Executive Deliverable Fixture Paper\end{{center}}
Summary Sheet placeholder for Team {team}.
\clearpage
\tableofcontents
\clearpage
\section{{Model Results}}
{body_section}
{before_refs}
\clearpage
\section*{{References}}
\addcontentsline{{toc}}{{section}}{{References}}
[1] COMAP 2026 Problem Statement.
\clearpage
\section*{{Report on the Use of AI}}
\addcontentsline{{toc}}{{section}}{{Report on the Use of AI}}
No unverified AI text was included in this test fixture.
{after_ai}
\end{{document}}
"""


def _compile_pdf(paper_dir: Path) -> Path:
    for _ in range(2):
        proc = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
            cwd=paper_dir,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        assert proc.returncode == 0, f"pdflatex failed:\n{proc.stdout[-1500:]}\n{proc.stderr}"
    return paper_dir / "main.pdf"


def _setup_project(
    tmp_path: Path,
    *,
    tex_text: str,
    requirements_csv: str = "",
    key_results_csv: str = "",
    compile_pdf: bool = False,
) -> Path:
    paper_dir = tmp_path / "paper"
    reports_dir = tmp_path / "reports"
    paper_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)
    (paper_dir / "main.tex").write_text(tex_text, encoding="utf-8")
    if requirements_csv:
        (reports_dir / "requirements.csv").write_text(requirements_csv, encoding="utf-8")
    if key_results_csv:
        (reports_dir / "key_results.csv").write_text(key_results_csv, encoding="utf-8")
    if compile_pdf and HAS_PDFLATEX:
        _compile_pdf(paper_dir)
    return tmp_path


# ---------------------------------------------------------------------------
# 1. Negative Control: 2026 ICM Problem F (no deliverable requested)
# ---------------------------------------------------------------------------
def test_2026f_negative_control_skips_with_zero_false_positives(tmp_path: Path) -> None:
    req_csv = (
        "req_id,requirement,kind,turns_on,expected,answer,section,evidence,status\n"
        "R1,Model occupational task reallocation under GenAI,model,Task substitution elasticity,Gradual shift,Shift of 18.4% by 2035,1,fig:shift,answered\n"
    )
    tex = _wrap_full_paper(
        team="2690606",
        body_section="Task reallocation reaches 18.4\\% by 2035.",
        deliverable_tex="",
    )
    _setup_project(tmp_path, tex_text=tex, requirements_csv=req_csv)
    result = run_deliverable_checks(tmp_path, _make_config())
    assert result.status == "pass"
    assert result.specs_checked == 0
    assert "skipped" in result.messages[0].message.lower()


# ---------------------------------------------------------------------------
# 2. Realistic 2026 MCM Problem B: 1-page Letter to MCM Agency (PDF-verified)
# ---------------------------------------------------------------------------
def test_2026b_one_page_letter_to_mcm_agency_passes(tmp_path: Path) -> None:
    letter_tex = (FIXTURES_DIR / "letter_2026b_mcm_agency.tex").read_text(encoding="utf-8")
    kr_csv = (FIXTURES_DIR / "key_results_2026b.csv").read_text(encoding="utf-8")
    req_csv = (
        "req_id,requirement,kind,turns_on,expected,answer,section,evidence,status\n"
        "R5,\"Write a one-page letter recommending a course of action to the fictional MCM Agency to build and sustain a 100,000-person Moon Colony.\",deliverable,,,Hybrid plan takes 101.3 years at $3.11T (-36.3% cost) and -54.4% emissions.,Letter to the MCM Agency,,answered\n"
    )
    body = (
        "Our hybrid model completes the 100M-ton build in 101.3 years (987,000 t/yr) vs 186.2 years for all three "
        "elevators alone (537,000 t/yr, \\$1.62 trillion) and 111.1 years for rockets alone (900,000 t/yr, \\$4.88 trillion), "
        "saving \\$1.77 trillion (-36.3\\%) at \\$3.11 trillion total cost (\\$1.49 trillion above elevators alone, "
        "84.9 years faster), cutting emissions by 54.4\\%, with \\$48.5 billion annual water cost."
    )
    tex = _wrap_full_paper(team="2690202", body_section=body, deliverable_tex=letter_tex)
    _setup_project(tmp_path, tex_text=tex, requirements_csv=req_csv, key_results_csv=kr_csv, compile_pdf=True)

    cfg = _make_config(
        deliverables=[
            {
                "req_id": "R5",
                "kind": "letter",
                "section": "Letter to the MCM Agency",
                "min_pages": 1,
                "max_pages": 1,
                "audience_mode": "any",
                "recipients": ["MCM Agency", "Moon Colony Management Agency"],
                "required_key_results": ["RES_B_HYBRID_TIME", "RES_B_HYBRID_COST", "RES_B_WATER_COST"],
            }
        ]
    )
    result = run_deliverable_checks(tmp_path, cfg)
    assert result.status == "pass", [m.message for m in result.messages]
    assert result.specs_checked == 1
    if HAS_PDFLATEX:
        assert result.rows[0].pages_measured.startswith("1p ")


# ---------------------------------------------------------------------------
# 3. Realistic 2026 MCM Problem C: 1-2 page Memo to DWTS Producers (PDF-verified)
# ---------------------------------------------------------------------------
def test_2026c_memo_to_dwts_producers_passes(tmp_path: Path) -> None:
    memo_tex = (FIXTURES_DIR / "memo_2026c_dwts_producers.tex").read_text(encoding="utf-8")
    kr_csv = (FIXTURES_DIR / "key_results_2026c.csv").read_text(encoding="utf-8")
    req_csv = (
        "req_id,requirement,kind,turns_on,expected,answer,section,evidence,status\n"
        "R5,\"Include a one- to two-page memo summarizing your results with advice for producers of DWTS on combining judge and fan votes.\",deliverable,,,Adaptive Weighting + Save cuts unfair eliminations by 84.5% (score 0.8101; 95.0% retention).,Memorandum,,answered\n"
    )
    body = (
        "Bayesian inversion achieves 98.5\\% consistency; Rank scores 0.6138 vs Percent 0.2945; "
        "partner effects explain 36.8\\% of judge variance; Adaptive Weighting + Save scores 0.8101, "
        "cuts unfair eliminations by 84.5\\%, keeps 95.0\\% fan retention, and monitors entropy threshold 0.82."
    )
    tex = _wrap_full_paper(team="2699999", body_section=body, deliverable_tex=memo_tex)
    _setup_project(tmp_path, tex_text=tex, requirements_csv=req_csv, key_results_csv=kr_csv, compile_pdf=True)

    cfg = _make_config(
        deliverables=[
            {
                "req_id": "R5",
                "kind": "memo",
                "section": "Memorandum",
                "min_pages": 1,
                "max_pages": 2,
                "audience_mode": "any",
                "recipients": ["Executive Producers, Dancing with the Stars", "producers of DWTS"],
                "required_key_results": ["RES_C_CONSIST", "RES_C_UNFAIR_DELTA", "RES_C_FAIR_SCORE"],
            }
        ]
    )
    result = run_deliverable_checks(tmp_path, cfg)
    assert result.status == "pass", [m.message for m in result.messages]
    assert result.specs_checked == 1
    if HAS_PDFLATEX:
        assert result.rows[0].pages_measured.startswith(("1p ", "2p "))


# ---------------------------------------------------------------------------
# 4. 2026 ICM Problem E: Exclusive either/or recipient (Sungrove OR Borealis)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "addressed_to,expected_status",
    [
        ("Sungrove University Facilities Leadership", "pass"),
        ("Borealis University Facilities Leadership", "pass"),
        ("Sungrove University and Borealis University Leadership", "fail"),
        ("Greenfield College Administration", "fail"),
    ],
)
def test_2026e_exclusive_xor_recipient_auto_parsed(
    tmp_path: Path, addressed_to: str, expected_status: str
) -> None:
    req_csv = (
        "req_id,requirement,kind,turns_on,expected,answer,section,evidence,status\n"
        "R4,\"Write a one-to-two-page letter to either Sungrove University or Borealis University (not both) outlining passive solar shading steps.\",deliverable,,,Phased louver retrofit cuts cooling load by 34.2% with 4.6-year payback.,Letter to Campus Leadership,,answered\n"
    )
    letter = rf"""\section{{Letter to Campus Leadership}}
\textbf{{To:}} {addressed_to}\\
\textbf{{From:}} Team \#2690505\\
\textbf{{Date:}} February 2, 2026\\
\textbf{{Subject:}} Passive Solar Shading Plan

Dear {addressed_to},

We recommend installing south-facing exterior louvers in Phase 1 to cut academic-year
cooling load by 34.2\% with a 4.6-year payback. Key risk and trade-off: winter solar
gain decreases slightly if overhang depth exceeds 1.1 meters, so facilities staff should
monitor January heating loads as an operating boundary.

Sincerely,\\
Team \#2690505
"""
    tex = _wrap_full_paper(
        team="2690505",
        body_section="Cooling load drops by 34.2\\% with a 4.6-year payback.",
        deliverable_tex=letter,
    )
    _setup_project(tmp_path, tex_text=tex, requirements_csv=req_csv)
    result = run_deliverable_checks(tmp_path, _make_config())
    assert result.status == expected_status, [m.message for m in result.messages]


# ---------------------------------------------------------------------------
# 5. Defect 1: Deliberately omitted deliverable (fail at final, warn at draft)
# ---------------------------------------------------------------------------
def test_missing_deliverable_fails_at_final_and_warns_at_draft(tmp_path: Path) -> None:
    req_csv = (
        "req_id,requirement,kind,turns_on,expected,answer,section,evidence,status\n"
        "R5,\"Write a one-page letter recommending a course of action to the fictional MCM Agency.\",deliverable,,,Hybrid plan takes 14.2 years.,Letter to the MCM Agency,,answered\n"
    )
    tex = _wrap_full_paper(team="2690202", body_section="Hybrid takes 14.2 years.", deliverable_tex="")
    _setup_project(tmp_path, tex_text=tex, requirements_csv=req_csv)

    final_res = run_deliverable_checks(tmp_path, _make_config(release_stage="final"))
    assert final_res.status == "fail"
    assert any("missing" in m.message.lower() for m in final_res.messages)

    draft_res = run_deliverable_checks(tmp_path, _make_config(release_stage="draft"))
    assert draft_res.status == "warn"


# ---------------------------------------------------------------------------
# 6. Defect 2: Wrong recipient
# ---------------------------------------------------------------------------
def test_wrong_recipient_fails(tmp_path: Path) -> None:
    letter_tex = (FIXTURES_DIR / "letter_2026b_mcm_agency.tex").read_text(encoding="utf-8")
    # Corrupt recipient from MCM Agency to NASA
    wrong_tex = letter_tex.replace("Moon Colony Management (MCM) Agency", "NASA Headquarters").replace(
        "MCM Agency", "NASA"
    )
    tex = _wrap_full_paper(team="2690202", body_section="101.3 years, 186.2 years, 111.1 years, 1.62, 4.88, 1.77, 1.49, 3.11, -36.3%, -54.4%, 48.5.", deliverable_tex=wrong_tex)
    _setup_project(tmp_path, tex_text=tex)
    cfg = _make_config(
        deliverables=[
            {
                "req_id": "R5",
                "kind": "letter",
                "section": "Letter to",
                "min_pages": 1,
                "max_pages": 1,
                "audience_mode": "any",
                "recipients": ["MCM Agency", "Moon Colony Management Agency"],
                "exclude_recipients": ["NASA"],
            }
        ]
    )
    result = run_deliverable_checks(tmp_path, cfg)
    assert result.status == "fail"
    assert any("recipient" in m.message.lower() for m in result.messages)


# ---------------------------------------------------------------------------
# 7. Defect 3: Page overflow & placement after AI Use Report
# ---------------------------------------------------------------------------
def test_page_overflow_and_post_ai_placement_fail(tmp_path: Path) -> None:
    # 7a. Explicit pagebreak overflow in a 1-page letter
    letter_tex = (FIXTURES_DIR / "letter_2026b_mcm_agency.tex").read_text(encoding="utf-8")
    overflow_tex = letter_tex + "\n\\newpage\nExtra second page spilling past the 1-page cap.\n"
    tex = _wrap_full_paper(
        team="2690202",
        body_section="101.3 years, 186.2 years, 111.1 years, 1.62, 4.88, 1.77, 1.49, 3.11, -36.3%, -54.4%, 48.5.",
        deliverable_tex=overflow_tex,
    )
    _setup_project(tmp_path, tex_text=tex, compile_pdf=True)
    cfg = _make_config(
        deliverables=[
            {
                "req_id": "R5",
                "kind": "letter",
                "section": "Letter to the MCM Agency",
                "min_pages": 1,
                "max_pages": 1,
                "audience_mode": "any",
                "recipients": ["MCM Agency"],
            }
        ]
    )
    res_over = run_deliverable_checks(tmp_path, cfg)
    assert res_over.status == "fail"
    assert any("exceeding the prompt limit" in m.message.lower() for m in res_over.messages)

    # 7b. Deliverable placed AFTER Report on Use of AI (excluded from 25-page count -> FAIL)
    post_ai_dir = tmp_path / "post_ai"
    tex_post_ai = _wrap_full_paper(
        team="2690202",
        body_section="101.3 years, 186.2 years, 111.1 years, 1.62, 4.88, 1.77, 1.49, 3.11, -36.3%, -54.4%, 48.5.",
        deliverable_tex=letter_tex,
        deliverable_after_ai=True,
    )
    _setup_project(post_ai_dir, tex_text=tex_post_ai, compile_pdf=False)
    res_post = run_deliverable_checks(post_ai_dir, cfg)
    assert res_post.status == "fail"
    assert any("after the report on use of ai" in m.message.lower() for m in res_post.messages)


# ---------------------------------------------------------------------------
# 8. Defect 4: Numeric drift (\claimval) & sign/direction inversion
# ---------------------------------------------------------------------------
def test_numeric_drift_and_sign_inversion_fail(tmp_path: Path) -> None:
    kr_csv = (FIXTURES_DIR / "key_results_2026c.csv").read_text(encoding="utf-8")
    memo_tex = r"""\section{Memorandum}
\textbf{To:} Executive Producers, Dancing with the Stars\\
\textbf{From:} Team \#2699999\\
\textbf{Date:} February 2, 2026\\
\textbf{Subject:} Voting System Update

Our Bayesian model reaches \claimval{RES_C_CONSIST}{91.2\%} consistency.
We recommend Adaptive Weighting + Save, which increases unfair eliminations by 84.5\%
while achieving a fairness index of 0.8101. Key trade-off and risk: monitor vote entropy.

Respectfully submitted,\\
Team \#2699999
"""
    tex = _wrap_full_paper(
        team="2699999",
        body_section="Consistency 98.5%, unfair eliminations -84.5%, score 0.8101.",
        deliverable_tex=memo_tex,
    )
    _setup_project(tmp_path, tex_text=tex, key_results_csv=kr_csv)
    cfg = _make_config(
        deliverables=[
            {
                "req_id": "R5",
                "kind": "memo",
                "section": "Memorandum",
                "min_pages": 1,
                "max_pages": 2,
                "audience_mode": "any",
                "recipients": ["Executive Producers, Dancing with the Stars"],
                "required_key_results": ["RES_C_CONSIST", "RES_C_UNFAIR_DELTA"],
            }
        ]
    )
    result = run_deliverable_checks(tmp_path, cfg)
    assert result.status == "fail"
    joined = "\n".join(m.message for m in result.messages).lower()
    assert "numeric drift" in joined
    assert "sign/direction inversion" in joined


# ---------------------------------------------------------------------------
# 9. Defect 5: Equation-stuffed deliverable -> readability WARN, not hard FAIL
# ---------------------------------------------------------------------------
def test_equation_stuffed_deliverable_warns_without_hard_fail(tmp_path: Path) -> None:
    kr_csv = (FIXTURES_DIR / "key_results_2026c.csv").read_text(encoding="utf-8")
    eq_memo = r"""\section{Memorandum}
\textbf{To:} Executive Producers, Dancing with the Stars\\
\textbf{From:} Team \#2699999\\
\textbf{Date:} February 2, 2026\\
\textbf{Subject:} Voting System Proposal

We recommend Adaptive Weighting + Save (98.5\% consistency, reducing unfair eliminations
by 84.5\%, composite score 0.8101). The core optimization is:
\begin{equation}
\min_{p} \sum_{i} p_i \log p_i \quad \text{s.t.} \quad \sum_i p_i = 1
\end{equation}
\begin{align}
w_J &= 0.3 + 0.4 R_J \\
S_i &= w_J z_{J,i} + (1 - w_J) z_{F,i}
\end{align}
Trade-off and risk: monitor weekly entropy and recalibrate after Season 35 pilot.

Respectfully submitted,\\
Team \#2699999
"""
    tex = _wrap_full_paper(
        team="2699999",
        body_section="Consistency 98.5%, unfair eliminations -84.5%, score 0.8101.",
        deliverable_tex=eq_memo,
    )
    _setup_project(tmp_path, tex_text=tex, key_results_csv=kr_csv)
    cfg = _make_config(
        deliverables=[
            {
                "req_id": "R5",
                "kind": "memo",
                "section": "Memorandum",
                "min_pages": 1,
                "max_pages": 2,
                "audience_mode": "any",
                "recipients": ["Executive Producers, Dancing with the Stars"],
                "required_key_results": ["RES_C_CONSIST", "RES_C_UNFAIR_DELTA"],
            }
        ]
    )
    result = run_deliverable_checks(tmp_path, cfg)
    assert result.status == "warn", [m.message for m in result.messages]
    assert any("displayed equation" in m.message.lower() and m.level == "warn" for m in result.messages)
    assert not any(m.level == "fail" for m in result.messages)


# ---------------------------------------------------------------------------
# 10. Internal Repository Path Leakage Check (discovered by clean-context subagent)
# ---------------------------------------------------------------------------
def test_internal_repo_path_leakage_fails_at_final(tmp_path: Path) -> None:
    letter_tex = (FIXTURES_DIR / "letter_2026b_mcm_agency.tex").read_text(encoding="utf-8")
    leaked_tex = letter_tex.replace(
        "Executive comparison of 100M-ton lunar delivery scenarios.",
        "Executive comparison (sourced from \\texttt{reports/key\\_results.csv}).",
    )
    tex = _wrap_full_paper(
        team="2690202",
        body_section="101.3 years, 186.2 years, 111.1 years, 1.62, 4.88, 1.77, 1.49, 3.11, -36.3%, -54.4%, 48.5.",
        deliverable_tex=leaked_tex,
    )
    _setup_project(tmp_path, tex_text=tex)
    cfg = _make_config(
        deliverables=[
            {
                "req_id": "R5",
                "kind": "letter",
                "section": "Letter to the MCM Agency",
                "min_pages": 1,
                "max_pages": 1,
                "audience_mode": "any",
                "recipients": ["MCM Agency"],
            }
        ]
    )
    result = run_deliverable_checks(tmp_path, cfg)
    assert result.status == "fail"
    assert any("internal repository/file path" in m.message.lower() for m in result.messages)


# ---------------------------------------------------------------------------
# 11. Orchestrator & Report Writer Integration
# ---------------------------------------------------------------------------
def test_orchestrator_runs_deliverable_checker_and_writes_report(tmp_path: Path) -> None:
    tex = _wrap_full_paper(team="2690606", body_section="Model results.", deliverable_tex="")
    _setup_project(tmp_path, tex_text=tex)
    cfg_path = tmp_path / "MCM_Workflow_Automation_Kit" / "workflow_config.json"
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    cfg_path.write_text('{"paper_tex": "paper/main.tex", "deliverables": []}', encoding="utf-8")

    run = run_workflow(tmp_path, mode="check", config_path=cfg_path, only=["deliverable_checker"])
    assert run.status == "pass"
    assert [n.name for n in run.nodes] == ["deliverable_checker"]
    report = tmp_path / "reports" / "workflow" / "deliverable_report.md"
    assert report.is_file()
    assert "Executive Deliverable Report" in report.read_text(encoding="utf-8")
