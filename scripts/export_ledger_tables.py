#!/usr/bin/env python3
"""Export `reports/param_ledger.csv`, `reports/model_ladder.csv`, and `reports/key_results.csv` to LaTeX.

    python scripts/export_ledger_tables.py --project-root .

Eliminates hand-copying parameter values, units, baseline comparisons, and headline numbers
between the Kit's ledgers and the paper. Edit the CSV ledgers (or let `scripts/run_all.py`
write them), then include the generated `.tex` snippets in `paper/main.tex` with
`\\input{../tables/...}`.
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
from mcm_workflow_kit.claim_consistency import (  # noqa: E402
    build_key_results_macros_tex,
    build_key_results_table_tex,
    read_key_results,
)
from mcm_workflow_kit.model_ladder_checker import Rung, read_ladder  # noqa: E402
from mcm_workflow_kit.param_ledger import read_ledger  # noqa: E402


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


def build_param_table_tex(
    rows: list[dict[str, str]],
    *,
    caption: str = "Model Parameters, Units, and Provenance",
    label: str = "tab:param_ledger",
) -> str:
    lines = [
        "% Built from reports/param_ledger.csv by scripts/export_ledger_tables.py. Edit the CSV, not this file.",
        r"\begin{table}[htbp]",
        r"  \centering",
        r"  \small",
        r"  \setlength{\tabcolsep}{4pt}",
        r"  \begin{tabular}{@{}l p{4.0cm} r l l l@{}}",
        r"    \toprule",
        r"    Symbol & Meaning & Value & Unit & Origin & Source \\",
        r"    \midrule",
    ]
    for row in rows:
        lines.append(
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
    lines.extend([
        r"    \bottomrule",
        r"  \end{tabular}",
        rf"  \caption{{{latex_escape(caption)}}}",
        rf"  \label{{{label}}}",
        r"\end{table}",
    ])
    return "\n".join(lines) + "\n"


def build_ladder_table_tex(
    rungs: list[Rung],
    *,
    caption: str = "Model Ladder: Baseline and Incremental Component Comparison",
    label: str = "tab:model_ladder",
) -> str:
    lines = [
        "% Built from reports/model_ladder.csv by scripts/export_ledger_tables.py. Edit the CSV, not this file.",
        r"\begin{table}[htbp]",
        r"  \centering",
        r"  \small",
        r"  \setlength{\tabcolsep}{4pt}",
        r"  \begin{tabular}{@{}l r p{4.4cm} l r r c@{}}",
        r"    \toprule",
        r"    Req. & Rung & Model & Metric & Value & vs. Base & Kept \\",
        r"    \midrule",
    ]
    by_req: dict[str, list[Rung]] = {}
    for rung in rungs:
        by_req.setdefault(rung.req_id, []).append(rung)
    for req_id, group in by_req.items():
        ordered = sorted(group, key=lambda r: r.rung)
        base = next((r for r in ordered if r.rung == 0), None)
        for rung in ordered:
            gain = "--"
            if base and base.value not in (None, 0) and rung.value is not None and rung.rung > 0:
                pct = 100.0 * (rung.value - base.value) / abs(base.value)
                gain = f"{pct:+.1f}\\%"
            kept_mark = r"\textbf{Yes}" if rung.kept else "No"
            model_cell = rf"\textbf{{{latex_escape(rung.model)}}}" if rung.kept else latex_escape(rung.model)
            lines.append(
                "    "
                + " & ".join([
                    latex_escape(req_id),
                    str(rung.rung),
                    model_cell,
                    latex_escape(rung.metric),
                    latex_escape(rung.raw_value),
                    gain,
                    kept_mark,
                ])
                + r" \\"
            )
    lines.extend([
        r"    \bottomrule",
        r"  \end{tabular}",
        rf"  \caption{{{latex_escape(caption)}}}",
        rf"  \label{{{label}}}",
        r"\end{table}",
    ])
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--param-csv", default="reports/param_ledger.csv")
    parser.add_argument("--ladder-csv", default="reports/model_ladder.csv")
    parser.add_argument("--key-results-csv", default="reports/key_results.csv")
    parser.add_argument("--longtable", action="store_true", help="Emit key_results_table.tex as a cross-page longtable.")
    parser.add_argument("--tables-dir", default="tables")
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
            out.write_text(build_param_table_tex(rows), encoding="utf-8")
            print(f"wrote {out} ({len(rows)} parameter row(s))")
            written += 1

    ladder_path = root / args.ladder_csv
    if ladder_path.is_file():
        rungs, missing, bad = read_ladder(ladder_path)
        if not missing and not bad and rungs:
            out = tables_dir / "model_ladder_table.tex"
            out.write_text(build_ladder_table_tex(rungs), encoding="utf-8")
            print(f"wrote {out} ({len(rungs)} rung row(s))")
            written += 1

    key_results_path = root / args.key_results_csv
    if key_results_path.is_file():
        records, errs, _structured = read_key_results(key_results_path)
        if not errs and records:
            macros_out = tables_dir / "key_results_macros.tex"
            macros_out.write_text(build_key_results_macros_tex(records), encoding="utf-8")
            print(f"wrote {macros_out} ({len(records)} result macro(s))")
            table_out = tables_dir / "key_results_table.tex"
            table_out.write_text(
                build_key_results_table_tex(records, longtable=args.longtable),
                encoding="utf-8",
            )
            print(f"wrote {table_out} ({len(records)} result row(s))")
            written += 2

    if written == 0:
        print("No non-template ledger rows found; nothing written.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
