from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Any, Sequence

import pandas as pd

from .config import WorkflowConfig, resolve_project_path
from .reporting import CheckMessage, status_from_messages, write_markdown_report


DEFAULT_GROUP_CANDIDATES = {
    "season", "week", "year", "month", "region", "country", "state",
    "category", "scenario", "group", "type", "class",
}
MAX_AUTO_GROUP_CARDINALITY = 25


@dataclass(frozen=True)
class DataAuditResult:
    files: list[dict[str, Any]]
    messages: list[CheckMessage] = field(default_factory=list)

    @property
    def status(self) -> str:
        return status_from_messages(self.messages) if self.messages else "pass"

    def to_dict(self) -> dict[str, Any]:
        return {"status": self.status, "files": self.files}


def _json_value(value: Any) -> Any:
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value


def _numeric_summary(series: pd.Series) -> dict[str, Any]:
    clean = pd.to_numeric(series, errors="coerce").dropna()
    if clean.empty:
        return {
            "count": 0,
            "mean": None,
            "std": None,
            "min": None,
            "q1": None,
            "median": None,
            "q3": None,
            "max": None,
            "iqr_outliers": 0,
        }

    q1 = clean.quantile(0.25)
    q3 = clean.quantile(0.75)
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    outlier_count = int(((clean < lower) | (clean > upper)).sum())

    return {
        "count": int(clean.count()),
        "mean": _json_value(clean.mean()),
        "std": _json_value(clean.std()),
        "min": _json_value(clean.min()),
        "q1": _json_value(q1),
        "median": _json_value(clean.median()),
        "q3": _json_value(q3),
        "max": _json_value(clean.max()),
        "iqr_outliers": outlier_count,
    }


def _group_counts(
    df: pd.DataFrame,
    group_columns: Sequence[str] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    lower_to_original = {str(column).lower(): column for column in df.columns}
    if group_columns:
        selected = [
            lower_to_original[c.lower()]
            for c in group_columns
            if c.lower() in lower_to_original
        ]
    else:
        selected = [
            lower_to_original[cand]
            for cand in sorted(DEFAULT_GROUP_CANDIDATES)
            if cand in lower_to_original
        ]
        # Auto-pick up to 2 low-cardinality non-numeric categorical columns if no named candidate matched.
        if not selected and len(df) > 0:
            for col in df.columns:
                if pd.api.types.is_numeric_dtype(df[col]):
                    continue
                nunique = int(df[col].nunique(dropna=True))
                if 2 <= nunique <= MAX_AUTO_GROUP_CARDINALITY:
                    selected.append(col)
                    if len(selected) >= 2:
                        break

    for column in selected:
        counts = (
            df.groupby(column, dropna=False)
            .size()
            .reset_index(name="rows")
            .sort_values(column, kind="mergesort")
        )
        groups[str(column)] = [
            {str(column): _json_value(row[column]), "rows": int(row["rows"])}
            for _, row in counts.iterrows()
        ]

    if {"season", "week"}.issubset(lower_to_original):
        season_col = lower_to_original["season"]
        week_col = lower_to_original["week"]
        counts = (
            df.groupby([season_col, week_col], dropna=False)
            .size()
            .reset_index(name="rows")
            .sort_values([season_col, week_col])
        )
        groups[f"{season_col}/{week_col}"] = [
            {
                str(season_col): _json_value(row[season_col]),
                str(week_col): _json_value(row[week_col]),
                "rows": int(row["rows"]),
            }
            for _, row in counts.iterrows()
        ]

    return groups


CSV_ENCODING_FALLBACKS: tuple[str, ...] = ("utf-8-sig", "cp1252", "latin-1")
SUPPORTED_TABULAR_EXTENSIONS: set[str] = {".csv", ".tsv", ".xlsx", ".xls", ".parquet", ".json"}
NON_TABULAR_EXTENSIONS: set[str] = {".pdf", ".zip", ".gz", ".tar", ".md", ".markdown", ".png", ".jpg", ".jpeg", ".svg", ".tex", ".bib"}


def _read_delimited_with_fallback(path: Path, *, sep: str = ",") -> tuple[pd.DataFrame, str]:
    last_err: UnicodeDecodeError | None = None
    for enc in CSV_ENCODING_FALLBACKS:
        try:
            return pd.read_csv(path, sep=sep, encoding=enc), enc
        except UnicodeDecodeError as exc:
            last_err = exc
    assert last_err is not None
    raise last_err


def _read_tabular(path: Path) -> tuple[pd.DataFrame, str]:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return _read_delimited_with_fallback(path, sep=",")
    if suffix == ".tsv":
        return _read_delimited_with_fallback(path, sep="\t")
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path), "excel"
    if suffix == ".parquet":
        return pd.read_parquet(path), "parquet"
    if suffix == ".json":
        return pd.read_json(path), "utf-8"
    return _read_delimited_with_fallback(path, sep=",")


def audit_csv_file(
    path: str | Path,
    display_path: str | None = None,
    group_columns: Sequence[str] | None = None,
) -> dict[str, Any]:
    file_path = Path(path)
    df, encoding = _read_tabular(file_path)
    numeric_columns = [
        column for column in df.columns if pd.api.types.is_numeric_dtype(df[column])
    ]

    return {
        "path": display_path or str(file_path),
        "encoding": encoding,
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "column_names": [str(c) for c in df.columns],
        "dtypes": {str(column): str(dtype) for column, dtype in df.dtypes.items()},
        "missing_values": int(df.isna().sum().sum()),
        "missing_by_column": {
            str(column): int(count) for column, count in df.isna().sum().items()
        },
        "duplicate_rows": int(df.duplicated().sum()),
        "numeric_summary": {
            str(column): _numeric_summary(df[column]) for column in numeric_columns
        },
        "group_counts": _group_counts(df, group_columns=group_columns),
    }


def build_data_audit(
    project_root: str | Path,
    raw_data_files: list[str],
    group_columns: Sequence[str] | None = None,
) -> DataAuditResult:
    files: list[dict[str, Any]] = []
    messages: list[CheckMessage] = []
    for relative_path in raw_data_files:
        path = resolve_project_path(project_root, relative_path)
        if not path.is_file():
            messages.append(CheckMessage("fail", f"Raw data file missing: {relative_path}"))
            continue
        if path.suffix.lower() in NON_TABULAR_EXTENSIONS:
            messages.append(
                CheckMessage(
                    "warn",
                    f"Skipped non-tabular file in raw_data_files ({relative_path}); "
                    f"track non-tabular documents/archives in data_source_manifest.csv instead.",
                )
            )
            continue
        try:
            audit = audit_csv_file(path, display_path=relative_path, group_columns=group_columns)
        except Exception as exc:  # noqa: BLE001
            messages.append(
                CheckMessage("fail", f"Could not read data file {relative_path}: {type(exc).__name__}: {exc}")
            )
            continue
        files.append(audit)
        if audit["rows"] == 0:
            messages.append(CheckMessage("warn", f"Data file has 0 rows: {relative_path}"))
    if not messages:
        if files:
            messages.append(CheckMessage("pass", f"Audited {len(files)} raw data file(s)."))
        else:
            messages.append(CheckMessage("pass", "No raw data files configured for audit."))
    return DataAuditResult(files=files, messages=messages)


def write_data_audit_outputs(
    project_root: str | Path,
    config: WorkflowConfig,
) -> DataAuditResult:
    result = build_data_audit(
        project_root,
        config.raw_data_files,
        group_columns=config.audit_group_columns or None,
    )
    reports_dir = resolve_project_path(project_root, config.workflow_reports_dir)
    reports_dir.mkdir(parents=True, exist_ok=True)

    json_path = reports_dir / "data_audit.json"
    json_path.write_text(
        json.dumps(result.to_dict(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    write_markdown_report(
        reports_dir / "data_audit_report.md",
        "Workflow Data Audit Report",
        render_data_audit_markdown(result),
    )
    return result


def render_data_audit_markdown(result: DataAuditResult) -> list[str]:
    lines = [
        f"- Status: {result.status}",
        "This report is generated by the reusable workflow kit.",
        "",
    ]
    if result.messages:
        lines.extend(["## Messages", ""])
        lines.extend(f"- {m.level.upper()}: {m.message}" for m in result.messages)
        lines.append("")
    for file_audit in result.files:
        enc = file_audit.get("encoding", "")
        enc_line = [f"- Encoding: {enc}"] if enc else []
        lines.extend(
            [
                f"## {file_audit['path']}",
                "",
                *enc_line,
                f"- Rows: {file_audit['rows']}",
                f"- Columns: {file_audit['columns']}",
                f"- Missing values: {file_audit['missing_values']}",
                f"- Duplicate rows: {file_audit['duplicate_rows']}",
                "",
                "### Missing Values By Column",
                "",
                "```text",
            ]
        )
        missing = file_audit["missing_by_column"]
        if missing:
            lines.extend(f"{column}: {count}" for column, count in missing.items())
        else:
            lines.append("No columns found.")
        lines.extend(["```", ""])

        group_counts = file_audit["group_counts"]
        if group_counts:
            lines.extend(["### Group Counts", ""])
            for group_name, rows in group_counts.items():
                lines.extend([f"#### {group_name}", "", "```text"])
                for row in rows[:50]:
                    rendered = ", ".join(f"{key}={value}" for key, value in row.items())
                    lines.append(rendered)
                if len(rows) > 50:
                    lines.append(f"... {len(rows) - 50} additional rows omitted")
                lines.extend(["```", ""])
    return lines
