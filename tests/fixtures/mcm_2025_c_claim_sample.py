"""Shared 2025 MCM Problem C regression fixture (with Memo/Letter) for Issues #3, #5, and #10.

Builds a complete, self-contained synthetic 2025 C project in a temporary directory with:
- structured ``reports/key_results.csv`` (medal forecasts, 95% PI, Great Coach effect, host boost)
- ``scripts/run_all.py`` with real callable entry points matching ``source_entry``
- ``reports/figure_manifest.csv`` and minimal PNG figures
- ``reports/requirements.csv`` including a deliverable Memo to the National Olympic Committee
- single-source ``tables/key_results_macros.tex`` and ``tables/key_results_table.tex``
  (optionally rendered as a cross-page ``longtable``)
- ``paper/main.tex`` covering Summary, body sections, captions, table, Conclusions, and Memo
- matching per-page PDF text list for deterministic PDF-layer traceability tests
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from mcm_workflow_kit.claim_consistency import (
    build_key_results_macros_tex,
    build_key_results_table_tex,
    read_key_results,
)
from mcm_workflow_kit.config import WorkflowConfig
from mcm_workflow_kit.paper_structure import TocEntry


PNG_1X1 = (
    b"\x89PNG\r\n\x1a\n"
    + b"\x00\x00\x00\rIHDR"
    + (200).to_bytes(4, "big")
    + (120).to_bytes(4, "big")
    + b"\x08\x02\x00\x00\x00"
)

KEY_RESULTS_ROWS: list[dict[str, str]] = [
    {
        "result_id": "RES_USA_2028_GOLD",
        "metric": "usa_2028_gold",
        "value": "42.34",
        "entity": "USA",
        "year": "2028",
        "scenario": "baseline",
        "unit": "medals",
        "precision": "2",
        "source_entry": "scripts/run_all.py::predict_medals_2028",
        "evidence": "fig:medal_forecast;tab:key_results",
        "req_id": "R1",
    },
    {
        "result_id": "RES_USA_2028_TOTAL_PI",
        "metric": "usa_2028_total_pi",
        "value": "[116.2, 134.8]",
        "entity": "USA",
        "year": "2028",
        "scenario": "95% PI",
        "unit": "medals",
        "precision": "1",
        "source_entry": "scripts/run_all.py::predict_medals_2028",
        "evidence": "fig:medal_forecast;tab:key_results",
        "req_id": "R1",
    },
    {
        "result_id": "RES_CHN_2028_GOLD",
        "metric": "chn_2028_gold",
        "value": "38.62",
        "entity": "China",
        "year": "2028",
        "scenario": "baseline",
        "unit": "medals",
        "precision": "2",
        "source_entry": "scripts/run_all.py::predict_medals_2028",
        "evidence": "fig:medal_forecast;tab:key_results",
        "req_id": "R1",
    },
    {
        "result_id": "RES_GBR_2028_GOLD",
        "metric": "gbr_2028_gold",
        "value": "18.50",
        "entity": "Great Britain",
        "year": "2028",
        "scenario": "baseline",
        "unit": "medals",
        "precision": "2",
        "source_entry": "scripts/run_all.py::predict_medals_2028",
        "evidence": "tab:key_results",
        "req_id": "R1",
    },
    {
        "result_id": "RES_COACH_VOLLEY_MEDALS",
        "metric": "coach_effect_volleyball_medals",
        "value": "+2.8",
        "entity": "China",
        "year": "2028",
        "scenario": "great_coach",
        "unit": "medals",
        "precision": "1",
        "source_entry": "scripts/run_all.py::estimate_coach_effect",
        "evidence": "fig:coach_effect;tab:key_results",
        "req_id": "R2",
    },
    {
        "result_id": "RES_COACH_WIN_SHARE_PP",
        "metric": "coach_effect_share_pp",
        "value": "+3.2",
        "entity": "China",
        "year": "2028",
        "scenario": "great_coach",
        "unit": "pp",
        "precision": "1",
        "source_entry": "scripts/run_all.py::estimate_coach_effect",
        "evidence": "fig:coach_effect;tab:key_results",
        "req_id": "R2",
    },
    {
        "result_id": "RES_HOST_BOOST_SHARE",
        "metric": "host_boost_gold_share",
        "value": "0.0452",
        "entity": "USA",
        "year": "2028",
        "scenario": "host_boost",
        "unit": "share",
        "precision": "4",
        "source_entry": "scripts/run_all.py::estimate_host_boost",
        "evidence": "fig:medal_forecast;tab:key_results",
        "req_id": "R3",
    },
    {
        # Intentionally shares the same numeric value (+2.8) as RES_COACH_VOLLEY_MEDALS
        # to verify cross-subquestion same-value cannot substitute for missing R3 evidence.
        "result_id": "RES_BRA_GYM_COACH",
        "metric": "coach_effect_gymnastics_medals",
        "value": "+2.8",
        "entity": "Brazil",
        "year": "2028",
        "scenario": "great_coach",
        "unit": "medals",
        "precision": "1",
        "source_entry": "scripts/run_all.py::estimate_coach_effect",
        "evidence": "fig:coach_effect;tab:key_results",
        "req_id": "R3",
    },
]

RUN_ALL_SOURCE = """#!/usr/bin/env python3
from __future__ import annotations

def predict_medals_2028() -> dict[str, object]:
    return {"USA": 42.34, "USA_PI": [116.2, 134.8], "China": 38.62, "Great Britain": 18.50}

def estimate_coach_effect() -> dict[str, float]:
    return {"China_volleyball": 2.8, "China_share_pp": 3.2, "Brazil_gymnastics": 2.8}

def estimate_host_boost() -> float:
    return 0.0452
"""

REQUIREMENTS_ROWS: list[dict[str, str]] = [
    {
        "req_id": "R1",
        "requirement": "Predict 2028 Olympic medal counts with prediction intervals.",
        "kind": "model",
        "turns_on": "Historical momentum plus host advantage determines 2028 medal totals.",
        "expected": "USA leads around 40 golds with China close behind.",
        "answer": "USA is projected to win 42.34 golds (95% PI [116.2, 134.8] total), China 38.62, Great Britain 18.50.",
        "section": "2",
        "evidence": "fig:medal_forecast;tab:key_results",
        "status": "answered",
        "result_ids": "RES_USA_2028_GOLD;RES_USA_2028_TOTAL_PI;RES_CHN_2028_GOLD;RES_GBR_2028_GOLD",
    },
    {
        "req_id": "R2",
        "requirement": "Quantify the Great Coach effect on Olympic medal performance.",
        "kind": "analysis",
        "turns_on": "Difference-in-differences around elite coach transitions isolates causal lift.",
        "expected": "A modest positive lift of 2-3 medals in targeted sports.",
        "answer": "Hiring a Great Coach adds +2.8 medals and +3.2 pp medal share for China volleyball.",
        "section": "3",
        "evidence": "fig:coach_effect;tab:key_results",
        "status": "answered",
        "result_ids": "RES_COACH_VOLLEY_MEDALS;RES_COACH_WIN_SHARE_PP",
    },
    {
        "req_id": "R3",
        "requirement": "Quantify host-country boost and targeted NOC coaching strategy.",
        "kind": "analysis",
        "turns_on": "Host-nation event selection and coach allocation drive marginal medal gains.",
        "expected": "Host share lifts by ~4-5% and targeted NOCs gain ~2-3 medals.",
        "answer": "USA host boost raises gold share by 4.52% (0.0452) and Brazil gymnastics gains +2.8 medals.",
        "section": "4",
        "evidence": "fig:medal_forecast;fig:coach_effect;tab:key_results",
        "status": "answered",
        "result_ids": "RES_HOST_BOOST_SHARE;RES_BRA_GYM_COACH",
    },
    {
        "req_id": "R4",
        "requirement": "Write a one-page Memo to the National Olympic Committee with actionable coaching advice.",
        "kind": "deliverable",
        "turns_on": "",
        "expected": "",
        "answer": "The Memo advises prioritizing Great Coach investment (+2.8 medals, +3.2 pp) and host-aligned events.",
        "section": "Memo to the National Olympic Committee",
        "evidence": "tab:key_results",
        "status": "answered",
        "result_ids": "RES_USA_2028_GOLD;RES_COACH_VOLLEY_MEDALS;RES_COACH_WIN_SHARE_PP",
    },
]


DEFAULT_PAPER_TEX = r"""\documentclass[12pt]{article}
\usepackage{booktabs}
\usepackage{longtable}
\usepackage{graphicx}
\usepackage[hidelinks]{hyperref}
\input{../tables/key_results_macros.tex}

\begin{document}
\begin{center}
  {\Large\bfseries Forecasting 2028 Olympic Medals and Great Coach Effects}\\
  \textbf{Summary}
\end{center}
For Los Angeles 2028, USA is projected to win \claimval{RES_USA_2028_GOLD}{42.3} gold medals
with a 95\% prediction interval of \claimval{RES_USA_2028_TOTAL_PI}{[116.2, 134.8]} total medals,
while China is projected at \claimval{RES_CHN_2028_GOLD}{38.6} golds and Great Britain at
\claimval{RES_GBR_2028_GOLD}{18.5} golds.
A Great Coach adds \claimval{RES_COACH_VOLLEY_MEDALS}{+2.8} medals
(\claimval{RES_COACH_WIN_SHARE_PP}{+3.2 pp}) for China volleyball.
The USA host effect raises gold share by \claimval{RES_HOST_BOOST_SHARE}{4.5\%}, and Brazil
gymnastics gains \claimval{RES_BRA_GYM_COACH}{+2.8} medals.

\tableofcontents

\section{Introduction}
We model 2028 Olympic medal totals, prediction intervals, and the causal impact of elite coaches.

\section{2028 Olympic Medal Forecast}
Our panel model projects USA to win \claimval{RES_USA_2028_GOLD}{\resval{RES_USA_2028_GOLD}} gold medals
with 95\% PI \claimval{RES_USA_2028_TOTAL_PI}{\resval{RES_USA_2028_TOTAL_PI}} total medals,
China to win \claimval{RES_CHN_2028_GOLD}{\resval{RES_CHN_2028_GOLD}} golds, and Great Britain to win
\claimval{RES_GBR_2028_GOLD}{\resval{RES_GBR_2028_GOLD}} golds (see Figure~\ref{fig:medal_forecast}
and Table~\ref{tab:key_results}).

\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.85\textwidth]{figures/generated/fig_medal_forecast.png}
  \caption{2028 Olympic gold medal forecast: USA \claimval{RES_USA_2028_GOLD}{42.34} golds (95\% PI \claimval{RES_USA_2028_TOTAL_PI}{[116.2, 134.8]}) and China \claimval{RES_CHN_2028_GOLD}{38.62} golds.}
  \label{fig:medal_forecast}
\end{figure}

\input{../tables/key_results_table.tex}

\section{Great Coach Effect}
In our difference-in-differences analysis (Figure~\ref{fig:coach_effect}), hiring a Great Coach for
China volleyball increases medal output by \claimval{RES_COACH_VOLLEY_MEDALS}{\resval{RES_COACH_VOLLEY_MEDALS}}
medals and raises medal share by \claimval{RES_COACH_WIN_SHARE_PP}{\resval{RES_COACH_WIN_SHARE_PP} pp}.

\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.85\textwidth]{figures/generated/fig_coach_effect.png}
  \caption{Estimated Great Coach effect: China volleyball gains \claimval{RES_COACH_VOLLEY_MEDALS}{+2.8} medals (\claimval{RES_COACH_WIN_SHARE_PP}{+3.2 pp}).}
  \label{fig:coach_effect}
\end{figure}

\section{Host Boost and Targeted NOC Strategy}
The USA host advantage adds \claimval{RES_HOST_BOOST_SHARE}{4.52\%} to gold share, while targeted
coaching in Brazil gymnastics adds \claimval{RES_BRA_GYM_COACH}{\resval{RES_BRA_GYM_COACH}} medals.

\section{Conclusions}
USA leads 2028 with \claimval{RES_USA_2028_GOLD}{42.3} gold medals (Table~\ref{tab:key_results});
China volleyball gains \claimval{RES_COACH_VOLLEY_MEDALS}{+2.8} medals under a Great Coach
(Figure~\ref{fig:coach_effect}).

\section{Memo to the National Olympic Committee}
To: National Olympic Committee Leadership.
Prioritize Great Coach recruitment: our China volleyball case shows a gain of
\claimval{RES_COACH_VOLLEY_MEDALS}{+2.8} medals and \claimval{RES_COACH_WIN_SHARE_PP}{+3.2 pp}
in medal share, while USA leads the 2028 baseline at \claimval{RES_USA_2028_GOLD}{42} gold medals.

\section*{References}
[1] COMAP 2025 MCM Problem C Dataset.
\end{document}
"""


def build_2025c_pdf_pages(*, longtable: bool = False) -> list[str]:
    """Return realistic per-page PDF text corresponding to ``DEFAULT_PAPER_TEX``."""
    table_p4 = (
        "Team 2700303 Page 4\n"
        "Table 1: Key Quantitative Results and Evidence Traceability\n"
        "RES_USA_2028_GOLD USA 2028 baseline 42.34 medals\n"
        "RES_USA_2028_TOTAL_PI USA 2028 95% PI [116.2, 134.8] medals\n"
        "RES_CHN_2028_GOLD China 2028 baseline 38.62 medals\n"
        "RES_GBR_2028_GOLD Great Britain 2028 baseline 18.50 medals\n"
    )
    table_p5 = (
        "Team 2700303 Page 5\n"
        + ("Continued from previous page\n" if longtable else "")
        + "RES_COACH_VOLLEY_MEDALS China 2028 great_coach +2.8 medals\n"
        "RES_COACH_WIN_SHARE_PP China 2028 great_coach +3.2 pp\n"
        "RES_HOST_BOOST_SHARE USA 2028 host_boost 0.0452 share\n"
        "RES_BRA_GYM_COACH Brazil 2028 great_coach +2.8 medals\n"
    )
    return [
        # Page 1: Summary Sheet
        (
            "2025 MCM/ICM Summary Sheet\nSummary\n"
            "USA is projected to win 42.3 gold medals with 95% PI [116.2, 134.8], "
            "China 38.6 golds, Great Britain 18.5 golds. China volleyball gains +2.8 medals "
            "(+3.2 pp). USA host boost adds 4.5% gold share and Brazil gymnastics gains +2.8 medals.\n"
        ),
        # Page 2: Contents
        (
            "Contents\n"
            "1 Introduction . . . . . . . . . . 3\n"
            "2 2028 Olympic Medal Forecast . . . 3\n"
            "3 Great Coach Effect . . . . . . . 6\n"
            "4 Host Boost and Targeted NOC Strategy . 7\n"
            "5 Conclusions . . . . . . . . . . . 8\n"
            "6 Memo to the National Olympic Committee . 9\n"
        ),
        # Page 3: Intro + Forecast
        (
            "Team 2700303 Page 3\n1 Introduction\n2 2028 Olympic Medal Forecast\n"
            "USA wins 42.34 gold medals (95% PI [116.2, 134.8]), China 38.62, Great Britain 18.50.\n"
        ),
        table_p4,
        table_p5,
        # Page 6: Great Coach
        (
            "Team 2700303 Page 6\n3 Great Coach Effect\n"
            "China volleyball gains +2.8 medals and +3.2 pp medal share.\n"
        ),
        # Page 7: Host Boost
        (
            "Team 2700303 Page 7\n4 Host Boost and Targeted NOC Strategy\n"
            "USA host advantage adds 4.52% gold share; Brazil gymnastics gains +2.8 medals.\n"
        ),
        # Page 8: Conclusions
        (
            "Team 2700303 Page 8\n5 Conclusions\n"
            "USA leads 2028 with 42.3 gold medals; China volleyball gains +2.8 medals.\n"
        ),
        # Page 9: Memo
        (
            "Team 2700303 Page 9\n6 Memo to the National Olympic Committee\n"
            "To: National Olympic Committee Leadership. China volleyball gains +2.8 medals and +3.2 pp; "
            "USA leads 2028 at 42 gold medals.\n"
        ),
    ]


TOC_2025C = [
    TocEntry("1", "Introduction", 3),
    TocEntry("2", "2028 Olympic Medal Forecast", 3),
    TocEntry("3", "Great Coach Effect", 6),
    TocEntry("4", "Host Boost and Targeted NOC Strategy", 7),
    TocEntry("5", "Conclusions", 8),
    TocEntry("6", "Memo to the National Olympic Committee", 9),
]


def build_2025c_claim_project(
    root: Path,
    *,
    longtable: bool = False,
    paper_tex: str = DEFAULT_PAPER_TEX,
    key_results_rows: list[dict[str, str]] | None = None,
    requirements_rows: list[dict[str, str]] | None = None,
) -> WorkflowConfig:
    """Materialize the shared 2025 C project fixture under ``root`` and return its WorkflowConfig."""
    for rel in ("scripts", "reports/workflow", "figures/generated", "tables", "paper"):
        (root / rel).mkdir(parents=True, exist_ok=True)

    (root / "scripts" / "run_all.py").write_text(RUN_ALL_SOURCE, encoding="utf-8")

    rows = key_results_rows if key_results_rows is not None else KEY_RESULTS_ROWS
    kr_fields = [
        "result_id", "metric", "value", "entity", "year",
        "scenario", "unit", "precision", "source_entry", "evidence", "req_id",
    ]
    with (root / "reports" / "key_results.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=kr_fields)
        writer.writeheader()
        writer.writerows(rows)

    records, errs, _ = read_key_results(root / "reports" / "key_results.csv")
    assert not errs, f"Fixture key_results invalid: {errs}"
    (root / "tables" / "key_results_macros.tex").write_text(
        build_key_results_macros_tex(records), encoding="utf-8"
    )
    (root / "tables" / "key_results_table.tex").write_text(
        build_key_results_table_tex(records, longtable=longtable), encoding="utf-8"
    )

    for fname in ("fig_medal_forecast.png", "fig_coach_effect.png"):
        (root / "figures" / "generated" / fname).write_bytes(PNG_1X1)

    with (root / "reports" / "figure_manifest.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["figure_id", "path", "source_script", "paper_location"])
        writer.writeheader()
        writer.writerows([
            {
                "figure_id": "fig:medal_forecast",
                "path": "figures/generated/fig_medal_forecast.png",
                "source_script": "scripts/run_all.py",
                "paper_location": "Section 2",
            },
            {
                "figure_id": "fig:coach_effect",
                "path": "figures/generated/fig_coach_effect.png",
                "source_script": "scripts/run_all.py",
                "paper_location": "Section 3",
            },
        ])

    req_rows = requirements_rows if requirements_rows is not None else REQUIREMENTS_ROWS
    req_fields = [
        "req_id", "requirement", "kind", "turns_on", "expected",
        "answer", "section", "evidence", "status", "result_ids",
    ]
    with (root / "reports" / "requirements.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=req_fields)
        writer.writeheader()
        writer.writerows(req_rows)

    (root / "paper" / "main.tex").write_text(paper_tex, encoding="utf-8")
    (root / "paper" / "main.pdf").write_bytes(b"%PDF-1.4\n%%EOF\n")

    return WorkflowConfig.from_mapping({
        "paper_tex": "paper/main.tex",
        "paper_pdf": "paper/main.pdf",
        "key_results": "reports/key_results.csv",
        "figure_manifest": "reports/figure_manifest.csv",
        "requirements_file": "reports/requirements.csv",
        "tables_dir": "tables",
        "workflow_reports_dir": "reports/workflow",
        "release_stage": "final",
    })
