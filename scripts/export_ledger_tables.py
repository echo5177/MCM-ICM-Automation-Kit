#!/usr/bin/env python3
"""Export `reports/param_ledger.csv` and `reports/model_ladder.csv` to LaTeX booktabs tables.

    python scripts/export_ledger_tables.py --project-root .
    python scripts/export_ledger_tables.py --project-root . --longtable-threshold 18

Eliminates hand-copying parameter values, units, and baseline comparisons between the Kit's
ledgers and the paper. Supports:
  * US-Letter safe conditional \\resizebox (scales down only if wider than \\linewidth)
  * Automatic cross-page `longtable` with repeated headers when rows >= threshold
  * Grouped `\\multicolumn` + `\\cmidrule(lr)` headers and `threeparttable` notes
  * Proper math-mode minus signs (`$-12.6\\%$`) and bolded kept rungs
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[1]
for candidate in (REPO / "MCM_Workflow_Automation_Kit", Path.cwd() / "MCM_Workflow_Automation_Kit"):
    if candidate.is_dir() and str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from mcm_workflow_kit.ai_use_checker import latex_escape  # noqa: E402
from mcm_workflow_kit.model_ladder_checker import Rung, read_ladder  # noqa: E402
from mcm_workflow_kit.param_ledger import read_ledger  # noqa: E402

DEFAULT_LONGTABLE_THRESHOLD = 18


def _format_symbol(symbol: str) -> str:
    cleaned = symbol.strip()
    if not cleaned:
        return ""
    if cleaned.startswith("$") and cleaned.endswith("$"):
        return cleaned
    if any(ch in cleaned for ch in ("_", "^", "\\")):
        return f"${cleaned}$"
    return latex_escape(cleaned)


def _format_source(origin: str, source: str) -> str:
    if origin.lower() == "literature" and source:
        return rf"\cite{{{source}}}"
    if not source:
        return latex_escape(origin)
    return latex_escape(source)


def _format_pct_delta(pct: float) -> str:
    sign = "+" if pct >= 0 else "-"
    return rf"${sign}{abs(pct):.1f}\%$"


def _param_row_tex(row: dict[str, str]) -> str:
    return (
        "    "
        + " & ".join([
            _format_symbol(row["symbol"]),
            latex_escape(row["meaning"]),
            latex_escape(row["value"]),
            latex_escape(row["unit"]),
            latex_escape(row["origin"]),
            _format_source(row["origin"], row["source"]),
        ])
        + r" \\"
    )


def build_param_table_tex(
    rows: list[dict[str, str]],
    *,
    caption: str = "Model Parameters, Units, and Provenance",
    label: str = "tab:param_ledger",
    longtable: bool = False,
    longtable_threshold: int = DEFAULT_LONGTABLE_THRESHOLD,
) -> str:
    use_long = longtable or (longtable_threshold > 0 and len(rows) >= longtable_threshold)
    cap_esc = latex_escape(caption)
    if use_long:
        lines = [
            "% Built from reports/param_ledger.csv by scripts/export_ledger_tables.py (longtable mode). Edit the CSV, not this file.",
            r"{\footnotesize\setlength{\tabcolsep}{3.5pt}",
            r"\begin{longtable}{@{}l >{\raggedright\arraybackslash}p{3.8cm} r >{\raggedright\arraybackslash}p{2.0cm} l >{\raggedright\arraybackslash}p{2.6cm}@{}}",
            rf"  \caption{{{cap_esc}}}\label{{{label}}}\\",
            r"  \toprule",
            r"  \multicolumn{2}{@{}c}{Parameter} & \multicolumn{2}{c}{Specification} & \multicolumn{2}{c@{}}{Provenance} \\",
            r"  \cmidrule(r){1-2}\cmidrule(lr){3-4}\cmidrule(l){5-6}",
            r"  Symbol & Meaning & Value & Unit & Origin & Source \\",
            r"  \midrule",
            r"  \endfirsthead",
            rf"  \multicolumn{{6}}{{@{{}}l}}{{\footnotesize\itshape Table~\thetable\ (continued): {cap_esc}.}} \\",
            r"  \toprule",
            r"  Symbol & Meaning & Value & Unit & Origin & Source \\",
            r"  \midrule",
            r"  \endhead",
            r"  \midrule",
            r"  \multicolumn{6}{r@{}}{\footnotesize\itshape Continued on next page} \\",
            r"  \endfoot",
            r"  \bottomrule",
            r"  \multicolumn{6}{@{}l}{\footnotesize\itshape Note: Provenance follows L0--L3 ledger roles (statement, dataset, literature, calibrated, assumed).} \\",
            r"  \endlastfoot",
        ]
        lines.extend(_param_row_tex(row) for row in rows)
        lines.extend([
            r"\end{longtable}}",
        ])
        return "\n".join(lines) + "\n"

    lines = [
        "% Built from reports/param_ledger.csv by scripts/export_ledger_tables.py. Edit the CSV, not this file.",
        r"\begin{table}[htbp]",
        r"  \centering",
        r"  \small",
        r"  \setlength{\tabcolsep}{4pt}",
        r"  \begin{threeparttable}",
        r"  \resizebox{\ifdim\width>\linewidth\linewidth\else\width\fi}{!}{%",
        r"  \begin{tabular}{@{}l p{4.0cm} r l l l@{}}",
        r"    \toprule",
        r"    \multicolumn{2}{@{}c}{Parameter} & \multicolumn{2}{c}{Specification} & \multicolumn{2}{c@{}}{Provenance} \\",
        r"    \cmidrule(r){1-2}\cmidrule(lr){3-4}\cmidrule(l){5-6}",
        r"    Symbol & Meaning & Value & Unit & Origin & Source \\",
        r"    \midrule",
    ]
    lines.extend(_param_row_tex(row) for row in rows)
    lines.extend([
        r"    \bottomrule",
        r"  \end{tabular}%",
        r"  }",
        r"  \begin{tablenotes}\footnotesize",
        r"    \item \textit{Note:} Provenance follows L0--L3 ledger roles (statement, dataset, literature, calibrated, assumed).",
        r"  \end{tablenotes}",
        r"  \end{threeparttable}",
        rf"  \caption{{{cap_esc}}}",
        rf"  \label{{{label}}}",
        r"\end{table}",
    ])
    return "\n".join(lines) + "\n"


def _ladder_rows_tex(rungs: list[Rung]) -> list[str]:
    out: list[str] = []
    by_req: dict[str, list[Rung]] = {}
    for rung in rungs:
        by_req.setdefault(rung.req_id, []).append(rung)
    req_ids = list(by_req.keys())
    for idx, req_id in enumerate(req_ids):
        ordered = sorted(by_req[req_id], key=lambda r: r.rung)
        base = next((r for r in ordered if r.rung == 0), None)
        for rung in ordered:
            gain = "--"
            if base and base.value not in (None, 0) and rung.value is not None and rung.rung > 0:
                pct = 100.0 * (rung.value - base.value) / abs(base.value)
                gain = _format_pct_delta(pct)
            kept_mark = r"\textbf{Yes}" if rung.kept else "No"
            model_cell = rf"\textbf{{{latex_escape(rung.model)}}}" if rung.kept else latex_escape(rung.model)
            val_cell = rf"\textbf{{{latex_escape(rung.raw_value)}}}" if rung.kept else latex_escape(rung.raw_value)
            gain_cell = rf"\textbf{{{gain}}}" if (rung.kept and gain != "--") else gain
            out.append(
                "    "
                + " & ".join([
                    latex_escape(req_id),
                    str(rung.rung),
                    model_cell,
                    latex_escape(rung.metric),
                    val_cell,
                    gain_cell,
                    kept_mark,
                ])
                + r" \\"
            )
        if idx + 1 < len(req_ids):
            out.append(r"    \addlinespace[3pt]")
    return out


def build_ladder_table_tex(
    rungs: list[Rung],
    *,
    caption: str = "Model Ladder: Baseline and Incremental Component Comparison",
    label: str = "tab:model_ladder",
    longtable: bool = False,
    longtable_threshold: int = DEFAULT_LONGTABLE_THRESHOLD,
) -> str:
    use_long = longtable or (longtable_threshold > 0 and len(rungs) >= longtable_threshold)
    cap_esc = latex_escape(caption)
    body_rows = _ladder_rows_tex(rungs)

    if use_long:
        lines = [
            "% Built from reports/model_ladder.csv by scripts/export_ledger_tables.py (longtable mode). Edit the CSV, not this file.",
            r"{\footnotesize\setlength{\tabcolsep}{3.5pt}",
            r"\begin{longtable}{@{}l r >{\raggedright\arraybackslash}p{4.0cm} >{\raggedright\arraybackslash}p{2.2cm} r r c@{}}",
            rf"  \caption{{{cap_esc}}}\label{{{label}}}\\",
            r"  \toprule",
            r"  \multicolumn{3}{@{}c}{Specification} & \multicolumn{3}{c}{Evaluation} & \\",
            r"  \cmidrule(r){1-3}\cmidrule(lr){4-6}",
            r"  Req. & Rung & Model & Metric & Value & vs.\ Base & Kept \\",
            r"  \midrule",
            r"  \endfirsthead",
            rf"  \multicolumn{{7}}{{@{{}}l}}{{\footnotesize\itshape Table~\thetable\ (continued): {cap_esc}.}} \\",
            r"  \toprule",
            r"  Req. & Rung & Model & Metric & Value & vs.\ Base & Kept \\",
            r"  \midrule",
            r"  \endhead",
            r"  \midrule",
            r"  \multicolumn{7}{r@{}}{\footnotesize\itshape Continued on next page} \\",
            r"  \endfoot",
            r"  \bottomrule",
            r"  \multicolumn{7}{@{}l}{\footnotesize\itshape Note: Rung 0 is the naive baseline; bold rows denote the model retained for the paper.} \\",
            r"  \endlastfoot",
        ]
        lines.extend(body_rows)
        lines.append(r"\end{longtable}}")
        return "\n".join(lines) + "\n"

    lines = [
        "% Built from reports/model_ladder.csv by scripts/export_ledger_tables.py. Edit the CSV, not this file.",
        r"\begin{table}[htbp]",
        r"  \centering",
        r"  \small",
        r"  \setlength{\tabcolsep}{4pt}",
        r"  \begin{threeparttable}",
        r"  \resizebox{\ifdim\width>\linewidth\linewidth\else\width\fi}{!}{%",
        r"  \begin{tabular}{@{}l r p{4.4cm} l r r c@{}}",
        r"    \toprule",
        r"    \multicolumn{3}{@{}c}{Specification} & \multicolumn{3}{c}{Evaluation} & \\",
        r"    \cmidrule(r){1-3}\cmidrule(lr){4-6}",
        r"    Req. & Rung & Model & Metric & Value & vs.\ Base & Kept \\",
        r"    \midrule",
    ]
    lines.extend(body_rows)
    lines.extend([
        r"    \bottomrule",
        r"  \end{tabular}%",
        r"  }",
        r"  \begin{tablenotes}\footnotesize",
        r"    \item \textit{Note:} Rung 0 is the naive baseline; bold rows denote the model retained for the paper.",
        r"  \end{tablenotes}",
        r"  \end{threeparttable}",
        rf"  \caption{{{cap_esc}}}",
        rf"  \label{{{label}}}",
        r"\end{table}",
    ])
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--param-csv", default="reports/param_ledger.csv")
    parser.add_argument("--ladder-csv", default="reports/model_ladder.csv")
    parser.add_argument("--tables-dir", default="tables")
    parser.add_argument("--longtable", action="store_true", help="Force multi-page longtable output.")
    parser.add_argument(
        "--longtable-threshold",
        type=int,
        default=DEFAULT_LONGTABLE_THRESHOLD,
        help=f"Auto-switch to longtable when row count >= threshold (default {DEFAULT_LONGTABLE_THRESHOLD}; 0 disables).",
    )
    args = parser.parse_args(argv)

    root = Path(args.project_root).resolve()
    tables_dir = root / args.tables_dir
    tables_dir.mkdir(parents=True, exist_ok=True)
    written = 0

    param_path = root / args.param_csv
    if param_path.is_file():
        rows, missing = read_ledger(param_path)
        if not missing and rows:
            out = tables_dir / "param_ledger_table.tex"
            out.write_text(
                build_param_table_tex(
                    rows,
                    longtable=args.longtable,
                    longtable_threshold=args.longtable_threshold,
                ),
                encoding="utf-8",
            )
            print(f"wrote {out} ({len(rows)} parameter row(s))")
            written += 1

    ladder_path = root / args.ladder_csv
    if ladder_path.is_file():
        rungs, missing, bad = read_ladder(ladder_path)
        if not missing and not bad and rungs:
            out = tables_dir / "model_ladder_table.tex"
            out.write_text(
                build_ladder_table_tex(
                    rungs,
                    longtable=args.longtable,
                    longtable_threshold=args.longtable_threshold,
                ),
                encoding="utf-8",
            )
            print(f"wrote {out} ({len(rungs)} rung row(s))")
            written += 1

    if written == 0:
        print("No ledger rows found to export.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
