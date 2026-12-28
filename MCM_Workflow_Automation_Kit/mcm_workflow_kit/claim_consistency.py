"""Claim-to-evidence consistency checker and single-source LaTeX result generator.

Ensures that headline numbers in the Summary Sheet, body prose, figure captions,
tables (including multi-page ``longtable``), conclusions, and deliverables (Memo /
Letter) stay synchronized with ``reports/key_results.csv`` after model recomputation,
figure replacement, or page-cutting.

Structured ``reports/key_results.csv`` schema (backward-compatible with legacy
``metric,value`` CSVs):

- ``result_id``: stable ID (e.g., ``RES_USA_2028_GOLD``)
- ``metric``: metric name (required)
- ``value``: canonical value or interval (required, e.g. ``42.3``, ``+2.8``, ``[36.1, 48.5]``)
- ``entity``: subject/country/object (e.g., ``USA``, ``China``)
- ``year``: target year or span (e.g., ``2028``)
- ``scenario``: scenario or interval label (e.g., ``baseline``, ``great_coach``, ``95% PI``)
- ``unit``: physical or statistical unit (e.g., ``medals``, ``pp``, ``%``, ``share``)
- ``precision``: canonical decimal places (integer, optional; inferred from ``value`` if blank)
- ``source_entry``: code entry that generates this value (e.g., ``scripts/run_all.py::predict_medals``)
- ``evidence``: semicolon/comma-separated figure or table labels backing the result
- ``req_id``: problem requirement ID (e.g., ``R1``, ``R2``)

In LaTeX, authors can include the generated ``tables/key_results_macros.tex`` and cite
results via:
- ``\\resval{RES_ID}`` (auto-updated from ``key_results.csv``)
- ``\\claimval{RES_ID}{displayed text}`` (binds a written span to ``RES_ID``; renders ``#2``)
- ``\\claimref{RES_ID}`` (invisible tag binding the enclosing sentence/row to ``RES_ID``)
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN, ROUND_HALF_UP
from pathlib import Path
import re
from typing import Any

from .ai_use_checker import latex_escape
from .config import WorkflowConfig, resolve_project_path
from .pdf_text import page_texts
from .reporting import CheckMessage, status_from_messages, write_markdown_report
from .tex_source import COMMENT_RE, _expand_inputs, _matching_brace


STRUCTURED_COLUMNS = (
    "result_id",
    "metric",
    "value",
    "entity",
    "year",
    "scenario",
    "unit",
    "precision",
    "source_entry",
    "evidence",
    "req_id",
)

# --- LaTeX parsing regexes ---
HEADING_RE = re.compile(
    r"\\(?P<level>(?:sub){0,2})section(?P<star>\*?)\s*\{(?P<title>[^{}]*(?:\{[^{}]*\}[^{}]*)*)\}"
)
LABEL_RE = re.compile(r"\\label\s*\{([^{}]+)\}")
REF_RE = re.compile(r"\\(?:auto|c|C|eq|page)?ref\s*\{([^{}]+)\}")
INCLUDEGRAPHICS_RE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{(?P<path>[^}]+)\}")
DEFRESVAL_RE = re.compile(r"\\defresval\s*\{([^{}]+)\}\s*\{([^{}]*)\}")
RESVAL_RE = re.compile(r"\\resval\s*\{([^{}]+)\}")
CLAIMREF_RE = re.compile(r"\\claimref\s*\{([^{}]+)\}")
CLAIMVAL_START_RE = re.compile(r"\\claimval\s*\{([^{}]+)\}\s*\{")
ENV_BLOCK_RE = re.compile(
    r"\\begin\{(?P<env>figure\*?|table\*?|longtable)\}(?P<body>.*?)\\end\{(?P=env)\}",
    re.S,
)
CAPTION_START_RE = re.compile(r"\\caption(?:\[[^\]]*\])?\s*\{")
DELIVERABLE_TITLE_RE = re.compile(
    r"\b(memo|memorandum|letter|executive\s+brief|policy\s+brief|recommendations?\s+to)\b",
    re.I,
)
CONCLUSION_TITLE_RE = re.compile(r"\b(conclusions?|summary\s+of\s+findings)\b", re.I)

# --- Numeric, sign, and unit parsing ---
INTERVAL_RE = re.compile(
    r"[\[\(]\s*([+-]?\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:,|;|to|--|–|-)\s*([+-]?\d+(?:,\d{3})*(?:\.\d+)?)\s*[\]\)]"
)
RANGE_WORDS_RE = re.compile(
    r"(?<![A-Za-z\d.])([+-]?\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:to|–|--)\s*([+-]?\d+(?:,\d{3})*(?:\.\d+)?)(?![\d.])"
)
SIGNED_NUMBER_RE = re.compile(
    r"(?<![A-Za-z\d.])([+-]?\d+(?:,\d{3})*(?:\.\d+)?)"
    r"(?:\s*(%|percent|pct\.?\s*pts?\.?|percentage\s+points?|pp\b))?",
    re.I,
)
SIUNITX_NUM_RE = re.compile(r"\\num(?:\[[^\]]*\])?\{([^{}]+)\}")
MATH_SIGN_RE = re.compile(r"\$\s*([+-])\s*\$")
MATH_NUM_RE = re.compile(r"\$\s*([+-]?\d+(?:[.,]\d+)?(?:\s*\\%|%)?)\s*\$")

NEGATIVE_CUE_RE = re.compile(
    r"\b(decreas(?:e|es|ed|ing)|reduc(?:e|es|ed|ing|tion)|drop(?:s|ped|ping)?|"
    r"declin(?:e|es|ed|ing)|loss(?:es)?|fell|fall(?:s|ing)?|lower(?:s|ed|ing)?|"
    r"fewer|negative|penalty|shrink(?:s|ing)?|cut(?:s|ting)?)\b",
    re.I,
)
POSITIVE_CUE_RE = re.compile(
    r"\b(increas(?:e|es|ed|ing)|gain(?:s|ed|ing)?|add(?:s|ed|ing)?|boost(?:s|ed|ing)?|"
    r"ris(?:e|es|ing)|rose|higher|more|positive|uplift|lift(?:s|ed|ing)?|improv(?:e|es|ed|ing))\b",
    re.I,
)

PP_UNITS = {"pp", "percentage point", "percentage points", "pct pt", "pct pts", "percentage_points"}
PERCENT_UNITS = {"%", "percent", "pct", "percentage"}
PROPORTION_UNITS = {"share", "proportion", "ratio", "probability", "prob", "rate", "fraction"}


@dataclass(frozen=True)
class KeyResultRecord:
    result_id: str
    metric: str
    raw_value: str
    entity: str = ""
    year: str = ""
    scenario: str = ""
    unit: str = ""
    precision: int | None = None
    source_entry: str = ""
    evidence: tuple[str, ...] = ()
    req_id: str = ""
    is_structured: bool = False


@dataclass(frozen=True)
class ClaimIssue:
    kind: str  # stale_value | sign_flip | unit_pp_confusion | entity_swap | deleted_evidence | missing_source_entry | missing_claim_evidence | stale_artifact | missing_in_pdf
    level: str  # fail | warn
    result_id: str
    location: str
    pdf_pages: tuple[int, ...]
    detail: str


@dataclass(frozen=True)
class TraceRow:
    result_id: str
    req_id: str
    entity: str
    year: str
    scenario: str
    value: str
    unit: str
    source_entry: str
    evidence: tuple[str, ...]
    tex_locations: tuple[str, ...]
    pdf_pages: tuple[int, ...]
    status: str


@dataclass(frozen=True)
class ClaimConsistencyResult:
    messages: list[CheckMessage]
    issues: list[ClaimIssue] = field(default_factory=list)
    trace_rows: list[TraceRow] = field(default_factory=list)
    structured_registry: bool = False

    @property
    def status(self) -> str:
        return status_from_messages(self.messages)


def _parse_int(value: str) -> int | None:
    cleaned = (value or "").strip()
    if not cleaned:
        return None
    try:
        return int(cleaned)
    except ValueError:
        return None


def _parse_decimal(value: str) -> Decimal | None:
    cleaned = (value or "").strip().replace(",", "").replace("\u2212", "-")
    if not cleaned:
        return None
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def _decimal_places(num_str: str) -> int:
    cleaned = num_str.strip().replace(",", "")
    if "." not in cleaned:
        return 0
    return len(cleaned.split(".", 1)[1])


def _parse_interval(raw: str) -> tuple[str, str] | None:
    text = raw.strip().replace("\u2212", "-")
    match = INTERVAL_RE.search(text)
    if match:
        return match.group(1), match.group(2)
    return None


def _unit_family(unit: str) -> str:
    norm = re.sub(r"\s+", " ", (unit or "").strip().lower().replace(r"\%", "%"))
    if not norm:
        return ""
    if norm in PP_UNITS or norm.startswith("pp ") or "percentage point" in norm or "pct pt" in norm:
        return "pp"
    if norm in PERCENT_UNITS or norm == "%":
        return "percent"
    if norm in PROPORTION_UNITS:
        return "proportion"
    return norm


def _normalize_span_text(text: str) -> str:
    out = text.replace("\u2212", "-").replace("\u2013", "-").replace("\u2014", "-")
    out = SIUNITX_NUM_RE.sub(r"\1", out)
    out = MATH_SIGN_RE.sub(r"\1", out)
    out = MATH_NUM_RE.sub(r"\1", out)
    out = out.replace(r"\%", "%")
    out = re.sub(r"\\(?:textbf|textit|emph|mathrm|text)\s*\{([^{}]*)\}", r"\1", out)
    out = out.replace("~", " ").replace("{}", " ")
    return out


def read_key_results(path: str | Path) -> tuple[list[KeyResultRecord], list[str], bool]:
    """Read ``reports/key_results.csv`` supporting both structured and legacy schemas.

    Returns ``(records, errors, is_structured)``.
    """
    csv_path = Path(path)
    if not csv_path.is_file():
        return [], [f"Key results file missing: {csv_path}"], False
    try:
        with csv_path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            columns = [c.strip() for c in (reader.fieldnames or [])]
            raw_rows = [
                {(k or "").strip(): (v or "").strip() for k, v in row.items()}
                for row in reader
            ]
    except (OSError, csv.Error) as exc:
        return [], [f"Key results file unreadable ({csv_path}): {exc}"], False

    if not {"metric", "value"}.issubset(columns):
        return [], ["key_results.csv must contain at least 'metric' and 'value' columns."], False

    is_structured = "result_id" in columns
    records: list[KeyResultRecord] = []
    errors: list[str] = []
    seen_ids: set[str] = set()

    for idx, row in enumerate(raw_rows, start=2):
        metric = row.get("metric", "").strip()
        raw_value = row.get("value", "").strip()
        if not metric and not raw_value:
            continue
        rid = row.get("result_id", "").strip() if is_structured else metric
        if is_structured and not rid:
            errors.append(f"key_results.csv row {idx}: missing result_id.")
            continue
        if is_structured and rid in seen_ids:
            errors.append(f"key_results.csv row {idx}: duplicate result_id '{rid}'.")
        seen_ids.add(rid)
        evidence_raw = row.get("evidence", "")
        evidence = tuple(
            part.strip()
            for part in re.split(r"[;,]", evidence_raw)
            if part.strip()
        )
        records.append(
            KeyResultRecord(
                result_id=rid,
                metric=metric,
                raw_value=raw_value,
                entity=row.get("entity", ""),
                year=row.get("year", ""),
                scenario=row.get("scenario", ""),
                unit=row.get("unit", ""),
                precision=_parse_int(row.get("precision", "")),
                source_entry=row.get("source_entry", ""),
                evidence=evidence,
                req_id=row.get("req_id", ""),
                is_structured=is_structured,
            )
        )
    return records, errors, is_structured


# ---------------------------------------------------------------------------
# Single-source LaTeX generation (macros + booktabs / longtable)
# ---------------------------------------------------------------------------


def format_canonical_value(record: KeyResultRecord) -> str:
    """Format a record's canonical value respecting declared precision."""
    interval = _parse_interval(record.raw_value)
    if interval is not None:
        lo_s, hi_s = interval
        lo = _parse_decimal(lo_s)
        hi = _parse_decimal(hi_s)
        if lo is not None and hi is not None and record.precision is not None:
            q = Decimal(10) ** -record.precision if record.precision > 0 else Decimal("1")
            return f"[{lo.quantize(q, rounding=ROUND_HALF_UP)}, {hi.quantize(q, rounding=ROUND_HALF_UP)}]"
        return f"[{lo_s}, {hi_s}]"

    dec = _parse_decimal(record.raw_value)
    if dec is None or record.precision is None:
        return record.raw_value
    q = Decimal(10) ** -record.precision if record.precision > 0 else Decimal("1")
    rounded = dec.quantize(q, rounding=ROUND_HALF_UP)
    if record.raw_value.strip().startswith("+") and rounded > 0:
        return f"+{rounded}"
    return str(rounded)


def build_key_results_macros_tex(records: list[KeyResultRecord]) -> str:
    """Generate ``tables/key_results_macros.tex`` from ``reports/key_results.csv``.

    Defines ``\\resval{RES_ID}``, ``\\claimval{RES_ID}{text}``, and ``\\claimref{RES_ID}``
    so Summary, body, captions, tables, conclusions, and Memo share one numeric source.
    """
    lines = [
        "% Built from reports/key_results.csv by claim_consistency / export_ledger_tables.py.",
        "% Edit reports/key_results.csv (or re-run scripts/run_all.py), not this file.",
        r"\makeatletter",
        r"\providecommand{\defresval}[2]{\@namedef{resval@#1}{#2}}",
        r"\providecommand{\resval}[1]{\@ifundefined{resval@#1}{\textbf{[MISSING:#1]}}{\@nameuse{resval@#1}}}",
        r"\providecommand{\claimval}[2]{#2}",
        r"\providecommand{\claimref}[1]{}",
        r"\makeatother",
        "",
    ]
    for rec in records:
        formatted = latex_escape(format_canonical_value(rec))
        lines.append(rf"\defresval{{{rec.result_id}}}{{{formatted}}}")
    return "\n".join(lines) + "\n"


def build_key_results_table_tex(
    records: list[KeyResultRecord],
    *,
    caption: str = "Key Quantitative Results and Evidence Traceability",
    label: str = "tab:key_results",
    longtable: bool = False,
) -> str:
    """Generate a reusable LaTeX booktabs table (or cross-page ``longtable``) from key results."""
    lines = [
        "% Built from reports/key_results.csv by claim_consistency / export_ledger_tables.py.",
        "% Edit reports/key_results.csv (or re-run scripts/run_all.py), not this file.",
    ]
    if longtable:
        lines.extend([
            r"\begin{longtable}{@{}l l l l r l@{}}",
            rf"\caption{{{latex_escape(caption)}}}\label{{{label}}} \\",
            r"\toprule",
            r"ID & Entity & Year & Scenario & Value & Unit \\",
            r"\midrule",
            r"\endfirsthead",
            rf"\multicolumn{{6}}{{l}}{{\small\itshape Continued from previous page}} \\",
            r"\toprule",
            r"ID & Entity & Year & Scenario & Value & Unit \\",
            r"\midrule",
            r"\endhead",
            r"\midrule",
            r"\multicolumn{6}{r}{\small\itshape Continued on next page} \\",
            r"\endfoot",
            r"\bottomrule",
            r"\endlastfoot",
        ])
    else:
        lines.extend([
            r"\begin{table}[htbp]",
            r"  \centering",
            rf"  \caption{{{latex_escape(caption)}}}",
            rf"  \label{{{label}}}",
            r"  \small",
            r"  \setlength{\tabcolsep}{4pt}",
            r"  \begin{tabular}{@{}l l l l r l@{}}",
            r"    \toprule",
            r"    ID & Entity & Year & Scenario & Value & Unit \\",
            r"    \midrule",
        ])

    indent = "" if longtable else "    "
    for rec in records:
        val_cell = rf"\claimval{{{rec.result_id}}}{{\resval{{{rec.result_id}}}}}"
        row_cells = [
            latex_escape(rec.result_id),
            latex_escape(rec.entity or "-"),
            latex_escape(rec.year or "-"),
            latex_escape(rec.scenario or "-"),
            val_cell,
            latex_escape(rec.unit or "-"),
        ]
        lines.append(indent + " & ".join(row_cells) + r" \\")

    if longtable:
        lines.append(r"\end{longtable}")
    else:
        lines.extend([
            r"    \bottomrule",
            r"  \end{tabular}",
            r"\end{table}",
        ])
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Numeric comparison: exact, rounding-safe, sign-flip, and pp/% confusion
# ---------------------------------------------------------------------------


def _scalar_matches_with_rounding(
    canonical: Decimal,
    observed: Decimal,
    obs_decimals: int,
    can_decimals: int,
) -> str:
    """Return 'ok', 'rounding_ok', 'sign_flip', or 'stale_value'."""
    if canonical != 0 and observed != 0 and (canonical < 0) != (observed < 0):
        # Check if magnitude matches within rounding -> clear sign flip.
        mag_status = _scalar_matches_with_rounding(abs(canonical), abs(observed), obs_decimals, can_decimals)
        if mag_status in {"ok", "rounding_ok"}:
            return "sign_flip"
        return "stale_value"

    if observed == canonical:
        return "ok"

    # Allow rounding to fewer or equal decimal places (both half-up and half-even).
    if obs_decimals <= max(can_decimals, 0):
        quant = Decimal(10) ** -obs_decimals if obs_decimals > 0 else Decimal("1")
        r_up = canonical.quantize(quant, rounding=ROUND_HALF_UP)
        r_even = canonical.quantize(quant, rounding=ROUND_HALF_EVEN)
        if observed in (r_up, r_even):
            return "rounding_ok"

    return "stale_value"


def _extract_observed_numbers(span_text: str) -> list[tuple[str, str]]:
    """Extract ``(number_str, unit_token)`` pairs from normalized claim text."""
    norm = _normalize_span_text(span_text)
    out: list[tuple[str, str]] = []
    for match in SIGNED_NUMBER_RE.finditer(norm):
        num = match.group(1).replace(",", "")
        unit_tok = (match.group(2) or "").strip().lower()
        out.append((num, unit_tok))
    return out


def _detect_verbal_sign_conflict(canonical: Decimal, span_text: str, num_str: str) -> bool:
    """Detect e.g. 'decreases by 2.8' when canonical is +2.8, or 'increases by 1.4' when -1.4."""
    if canonical == 0:
        return False
    # If the number itself carries an explicit sign (+ or -), numeric comparison already handles sign.
    if num_str.startswith(("+", "-")):
        return False
    norm = _normalize_span_text(span_text)
    has_neg = bool(NEGATIVE_CUE_RE.search(norm))
    has_pos = bool(POSITIVE_CUE_RE.search(norm))
    if canonical > 0 and has_neg and not has_pos:
        return True
    if canonical < 0 and has_pos and not has_neg:
        return True
    return False


def evaluate_claim_value(record: KeyResultRecord, displayed_text: str, surrounding_clause: str = "") -> tuple[str, str]:
    """Compare a displayed claim span against ``record``.

    Returns ``(status, reason)`` where status is one of:
    ``ok``, ``rounding_ok``, ``sign_flip``, ``unit_pp_confusion``, ``stale_value``.
    """
    norm_span = _normalize_span_text(displayed_text)
    norm_ctx = _normalize_span_text(surrounding_clause or displayed_text)
    can_unit = _unit_family(record.unit)

    # 1) Interval results (e.g., "[36.1, 48.5]")
    can_interval = _parse_interval(record.raw_value)
    if can_interval is not None:
        lo_c = _parse_decimal(can_interval[0])
        hi_c = _parse_decimal(can_interval[1])
        if lo_c is None or hi_c is None:
            return ("ok", "")
        can_dec = (
            record.precision
            if record.precision is not None
            else max(_decimal_places(can_interval[0]), _decimal_places(can_interval[1]))
        )
        obs_pair = _parse_interval(norm_span)
        if obs_pair is None:
            rm = RANGE_WORDS_RE.search(norm_span)
            if rm:
                obs_pair = (rm.group(1), rm.group(2))
        if obs_pair is None:
            nums = _extract_observed_numbers(norm_span)
            if len(nums) >= 2:
                obs_pair = (nums[0][0], nums[1][0])
        if obs_pair is None:
            return ("stale_value", f"expected interval {record.raw_value}, got '{displayed_text.strip()}'")
        lo_o = _parse_decimal(obs_pair[0])
        hi_o = _parse_decimal(obs_pair[1])
        if lo_o is None or hi_o is None:
            return ("stale_value", f"unparseable interval '{displayed_text.strip()}'")
        s_lo = _scalar_matches_with_rounding(lo_c, lo_o, _decimal_places(obs_pair[0]), can_dec)
        s_hi = _scalar_matches_with_rounding(hi_c, hi_o, _decimal_places(obs_pair[1]), can_dec)
        if "sign_flip" in (s_lo, s_hi):
            return ("sign_flip", f"interval sign flipped: expected {record.raw_value}, got [{obs_pair[0]}, {obs_pair[1]}]")
        if "stale_value" in (s_lo, s_hi):
            return ("stale_value", f"interval mismatch: expected {record.raw_value}, got [{obs_pair[0]}, {obs_pair[1]}]")
        return ("rounding_ok" if "rounding_ok" in (s_lo, s_hi) else "ok", "")

    # 2) Scalar results
    canonical = _parse_decimal(record.raw_value)
    if canonical is None:
        # Non-numeric canonical result: exact substring check.
        if record.raw_value.lower() in norm_span.lower():
            return ("ok", "")
        return ("stale_value", f"expected '{record.raw_value}', got '{displayed_text.strip()}'")

    can_dec = record.precision if record.precision is not None else _decimal_places(record.raw_value)
    obs_nums = _extract_observed_numbers(norm_span)
    if not obs_nums:
        return ("stale_value", f"no numeric value found in claim span '{displayed_text.strip()}' (expected {record.raw_value})")

    num_str, unit_tok = obs_nums[0]
    obs_dec_val = _parse_decimal(num_str)
    if obs_dec_val is None:
        return ("stale_value", f"unparseable value '{num_str}'")
    obs_decimals = _decimal_places(num_str)
    obs_unit = _unit_family(unit_tok)

    # Check if the unit token sits immediately after the claim span in the surrounding clause
    if not obs_unit and surrounding_clause:
        after_re = re.compile(
            re.escape(num_str) + r"\s*(%|percent|pct\.?\s*pts?\.?|percentage\s+points?|pp\b)",
            re.I,
        )
        m_after = after_re.search(norm_ctx)
        if m_after:
            obs_unit = _unit_family(m_after.group(1))

    # Unit & percentage-point confusion checks
    if can_unit == "pp" and obs_unit == "percent":
        return (
            "unit_pp_confusion",
            f"unit mismatch: canonical is '{record.raw_value} pp' (percentage points), "
            f"but paper wrote '{num_str}%' (relative percent).",
        )
    if can_unit == "percent" and obs_unit == "pp":
        return (
            "unit_pp_confusion",
            f"unit mismatch: canonical is '{record.raw_value}%' (percent), "
            f"but paper wrote '{num_str} pp' (percentage points).",
        )
    if can_unit == "proportion":
        if obs_unit == "pp":
            return (
                "unit_pp_confusion",
                f"unit mismatch: canonical is proportion '{record.raw_value}', "
                f"but paper wrote '{num_str} pp'.",
            )
        if obs_unit == "percent":
            # Canonical 0.0452 displayed as 4.52% (or 4.5%) is valid; 0.0452% is a 100x confusion.
            scaled_status = _scalar_matches_with_rounding(
                canonical * Decimal("100"),
                obs_dec_val,
                obs_decimals,
                max(can_dec - 2, 0),
            )
            if scaled_status in {"ok", "rounding_ok"}:
                if _detect_verbal_sign_conflict(canonical, norm_ctx, num_str):
                    return ("sign_flip", f"verbal sign contradicts canonical {record.raw_value} in '{surrounding_clause.strip()[:100]}'")
                return (scaled_status, "")
            if scaled_status == "sign_flip":
                return ("sign_flip", f"sign flipped: expected {canonical * Decimal('100')}%, got {num_str}%")
            unscaled_status = _scalar_matches_with_rounding(canonical, obs_dec_val, obs_decimals, can_dec)
            if unscaled_status in {"ok", "rounding_ok"}:
                return (
                    "unit_pp_confusion",
                    f"100x percent scale error: canonical proportion is {record.raw_value} "
                    f"({canonical * Decimal('100')}%), but paper wrote '{num_str}%'.",
                )
            return ("stale_value", f"expected {canonical * Decimal('100')}% (from {record.raw_value}), got {num_str}%")

    # Standard scalar comparison
    status = _scalar_matches_with_rounding(canonical, obs_dec_val, obs_decimals, can_dec)
    if status == "sign_flip":
        return ("sign_flip", f"sign flipped: expected {record.raw_value}, got {num_str}")
    if status in {"ok", "rounding_ok"}:
        if _detect_verbal_sign_conflict(canonical, norm_ctx, num_str):
            return ("sign_flip", f"verbal direction contradicts canonical {record.raw_value} in '{surrounding_clause.strip()[:100]}'")
        return (status, "")

    # Special case: canonical is negative (e.g. -1.4) and paper writes "reduces by 1.4" (magnitude + negative cue)
    if canonical < 0 and obs_dec_val > 0:
        mag = _scalar_matches_with_rounding(abs(canonical), obs_dec_val, obs_decimals, can_dec)
        if mag in {"ok", "rounding_ok"}:
            if NEGATIVE_CUE_RE.search(norm_ctx) and not POSITIVE_CUE_RE.search(norm_ctx):
                return (mag, "")
            return ("sign_flip", f"sign flipped: expected {record.raw_value}, got positive '{num_str}'")

    return ("stale_value", f"expected {record.raw_value} ({record.unit or 'unitless'}), got '{num_str}'")


# ---------------------------------------------------------------------------
# TeX region & claim extraction
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TexClaimSite:
    result_id: str
    kind: str  # claimval | resval | claimref
    displayed_text: str
    surrounding_clause: str
    location: str
    in_table: bool = False
    is_summary: bool = False
    is_deliverable: bool = False


def _expand_inputs_preserving_claims(tex_path: Path, root: Path) -> str:
    """Expand local ``\\input`` files and strip comments, preserving ``\\claimval``/``\\resval``."""
    return _expand_inputs(tex_path, tex_path.parent, root, ())


def _extract_defresvals(tex: str) -> dict[str, str]:
    return {m.group(1).strip(): m.group(2).strip() for m in DEFRESVAL_RE.finditer(tex)}


def _section_map(tex: str) -> list[tuple[int, int, str, bool]]:
    """Return ``(start, end, label, is_deliverable)`` spans for Summary + sections."""
    end_doc = tex.find(r"\end{document}")
    limit = end_doc if end_doc != -1 else len(tex)
    headings = [m for m in HEADING_RE.finditer(tex) if m.start() < limit]
    spans: list[tuple[int, int, str, bool]] = []

    first_heading = headings[0].start() if headings else limit
    spans.append((0, first_heading, "Summary", False))

    counters = [0, 0, 0]
    for idx, match in enumerate(headings):
        level = len(match.group("level")) // 3
        end = headings[idx + 1].start() if idx + 1 < len(headings) else limit
        title = match.group("title").strip()
        if match.group("star"):
            loc = title
        else:
            counters[level] += 1
            for deeper in range(level + 1, 3):
                counters[deeper] = 0
            num = ".".join(str(c) for c in counters[: level + 1])
            loc = f"Section {num} ({title})"
        is_deliv = bool(DELIVERABLE_TITLE_RE.search(title))
        spans.append((match.start(), end, loc, is_deliv))
    return spans


def _location_for_offset(
    offset: int,
    sections: list[tuple[int, int, str, bool]],
    env_spans: list[tuple[int, int, str, str]],
) -> tuple[str, bool, bool, bool]:
    """Return ``(location_label, in_table, is_summary, is_deliverable)``."""
    sec_label = "Summary"
    is_deliv = False
    for start, end, label, deliv in sections:
        if start <= offset < end:
            sec_label = label
            is_deliv = deliv
            break
    is_summary = sec_label == "Summary"
    in_table = False
    for start, end, env_kind, env_label in env_spans:
        if start <= offset < end:
            if env_kind == "caption":
                return (f"Caption({env_label}) in {sec_label}", False, is_summary, is_deliv)
            if env_kind in {"table", "table*", "longtable"}:
                in_table = True
                return (f"Table({env_label}) in {sec_label}", True, is_summary, is_deliv)
            if env_kind in {"figure", "figure*"}:
                return (f"Figure({env_label}) in {sec_label}", False, is_summary, is_deliv)
    return (sec_label, in_table, is_summary, is_deliv)


def _extract_env_spans(tex: str) -> list[tuple[int, int, str, str]]:
    """Collect figure/table/longtable and caption spans with their labels."""
    spans: list[tuple[int, int, str, str]] = []
    for m in ENV_BLOCK_RE.finditer(tex):
        env = m.group("env")
        body = m.group("body")
        lbl_match = LABEL_RE.search(body)
        lbl = lbl_match.group(1).strip() if lbl_match else env
        # Check for caption inside this block first (so caption takes precedence over outer env)
        for cap_m in CAPTION_START_RE.finditer(tex, m.start(), m.end()):
            opening = cap_m.end() - 1
            closing = _matching_brace(tex, opening)
            if closing is not None:
                spans.append((cap_m.start(), closing + 1, "caption", lbl))
        spans.append((m.start(), m.end(), env, lbl))
    return spans


def _extract_enclosing_clause(tex: str, start: int, end: int, in_table: bool) -> str:
    """Extract the local sentence/clause (or table row) around ``tex[start:end]``."""
    if in_table:
        # Table rows are delimited by \\ or \midrule / \toprule / \endfirsthead / \endhead
        row_start = max(
            tex.rfind(r"\\", 0, start),
            tex.rfind(r"\midrule", 0, start),
            tex.rfind(r"\toprule", 0, start),
            tex.rfind(r"\endfirsthead", 0, start),
            tex.rfind(r"\endhead", 0, start),
            tex.rfind(r"\begin{tabular", 0, start),
            tex.rfind(r"\begin{longtable", 0, start),
        )
        row_start = row_start + 2 if row_start != -1 else max(0, start - 200)
        row_end = tex.find(r"\\", end)
        if row_end == -1 or row_end - end > 300:
            row_end = min(len(tex), end + 200)
        return tex[row_start:row_end]

    window_start = max(0, start - 220)
    window_end = min(len(tex), end + 220)
    left = tex[window_start:start]
    right = tex[end:window_end]

    # Cut at sentence or clause boundaries
    left_cuts = [m.end() for m in re.finditer(r"(?:[.!?]\s+|\n\s*\n|;\s+|\b(?:while|whereas)\b)", left, re.I)]
    clause_left = left[left_cuts[-1]:] if left_cuts else left
    right_cut = re.search(r"(?:[.!?](?:\s|$)|\n\s*\n|;\s+|\b(?:while|whereas)\b)", right, re.I)
    clause_right = right[:right_cut.start()] if right_cut else right
    return clause_left + tex[start:end] + clause_right


def extract_tex_claims(tex: str, defresvals: dict[str, str]) -> list[TexClaimSite]:
    """Extract all explicit ``\\claimval``, ``\\resval``, and ``\\claimref`` sites from TeX."""
    # Remove \defresval definitions so they don't look like usages
    cleaned = DEFRESVAL_RE.sub("", tex)
    sections = _section_map(cleaned)
    env_spans = _extract_env_spans(cleaned)

    sites: list[TexClaimSite] = []
    covered_ranges: list[tuple[int, int]] = []

    # 1) \claimval{RES_ID}{displayed text}
    cursor = 0
    while True:
        m = CLAIMVAL_START_RE.search(cleaned, cursor)
        if m is None:
            break
        rid = m.group(1).strip()
        opening = m.end() - 1
        closing = _matching_brace(cleaned, opening)
        if closing is None:
            break
        inner = cleaned[opening + 1:closing]
        # Expand any nested \resval{...} inside \claimval
        expanded_inner = RESVAL_RE.sub(
            lambda rm: defresvals.get(rm.group(1).strip(), rm.group(0)),
            inner,
        )
        loc, in_table, is_summary, is_deliv = _location_for_offset(m.start(), sections, env_spans)
        clause = _extract_enclosing_clause(cleaned, m.start(), closing + 1, in_table)
        clause_expanded = RESVAL_RE.sub(
            lambda rm: defresvals.get(rm.group(1).strip(), rm.group(0)),
            clause,
        )
        sites.append(
            TexClaimSite(
                result_id=rid,
                kind="claimval",
                displayed_text=expanded_inner,
                surrounding_clause=clause_expanded,
                location=loc,
                in_table=in_table,
                is_summary=is_summary,
                is_deliverable=is_deliv,
            )
        )
        covered_ranges.append((m.start(), closing + 1))
        cursor = closing + 1

    def _inside_claimval(pos: int) -> bool:
        return any(s <= pos < e for s, e in covered_ranges)

    # 2) Standalone \resval{RES_ID} (outside \claimval)
    for m in RESVAL_RE.finditer(cleaned):
        if _inside_claimval(m.start()):
            continue
        rid = m.group(1).strip()
        val = defresvals.get(rid, "")
        loc, in_table, is_summary, is_deliv = _location_for_offset(m.start(), sections, env_spans)
        clause = _extract_enclosing_clause(cleaned, m.start(), m.end(), in_table)
        clause_expanded = RESVAL_RE.sub(
            lambda rm: defresvals.get(rm.group(1).strip(), rm.group(0)),
            clause,
        )
        sites.append(
            TexClaimSite(
                result_id=rid,
                kind="resval",
                displayed_text=val,
                surrounding_clause=clause_expanded,
                location=loc,
                in_table=in_table,
                is_summary=is_summary,
                is_deliverable=is_deliv,
            )
        )

    # 3) \claimref{RES_ID}
    for m in CLAIMREF_RE.finditer(cleaned):
        rid = m.group(1).strip()
        loc, in_table, is_summary, is_deliv = _location_for_offset(m.start(), sections, env_spans)
        clause = _extract_enclosing_clause(cleaned, m.start(), m.end(), in_table)
        sites.append(
            TexClaimSite(
                result_id=rid,
                kind="claimref",
                displayed_text=clause,
                surrounding_clause=clause,
                location=loc,
                in_table=in_table,
                is_summary=is_summary,
                is_deliverable=is_deliv,
            )
        )

    return sites


# ---------------------------------------------------------------------------
# Entity / context matching & PDF page tracing
# ---------------------------------------------------------------------------


def _entity_in_text(entity: str, text: str) -> bool:
    cleaned = re.sub(r"\s+", " ", entity.strip())
    if not cleaned:
        return False
    flat = re.sub(r"\s+", " ", text)
    return bool(re.search(rf"(?<![A-Za-z0-9]){re.escape(cleaned)}(?![A-Za-z0-9])", flat, re.I))


def _strip_claim_wrappers_for_prose(clause: str) -> str:
    """Replace ``\\claimval{ID}{text}`` with ``text`` and remove ``\\resval{ID}`` / ``\\claimref{ID}`` IDs.

    Prevents an entity substring inside a result ID (e.g., ``USA`` in ``RES_USA_2028_GOLD``)
    from masking an entity swap in the surrounding prose.
    """
    pieces: list[str] = []
    cursor = 0
    while True:
        m = CLAIMVAL_START_RE.search(clause, cursor)
        if m is None:
            pieces.append(clause[cursor:])
            break
        opening = m.end() - 1
        closing = _matching_brace(clause, opening)
        if closing is None:
            pieces.append(clause[cursor:])
            break
        pieces.append(clause[cursor:m.start()])
        pieces.append(clause[opening + 1:closing])
        cursor = closing + 1
    out = "".join(pieces)
    out = RESVAL_RE.sub("", out)
    out = CLAIMREF_RE.sub("", out)
    return out


def _check_entity_context(
    record: KeyResultRecord,
    clause: str,
    all_entities: set[str],
) -> str | None:
    """Return conflicting entity name if ``clause`` attributes ``record`` to another entity."""
    if not record.entity:
        return None
    norm = _normalize_span_text(_strip_claim_wrappers_for_prose(clause))
    if _entity_in_text(record.entity, norm):
        return None
    other_hits = sorted(
        ent for ent in all_entities
        if ent.lower() != record.entity.lower() and _entity_in_text(ent, norm)
    )
    if other_hits:
        return other_hits[0]
    return None


def _pdf_pages_for_record(record: KeyResultRecord, pages: list[str]) -> tuple[int, ...]:
    """Find 1-based PDF page numbers where ``record``'s value (or rounded variant) appears."""
    if not pages:
        return ()
    candidates: set[str] = set()
    interval = _parse_interval(record.raw_value)
    if interval is not None:
        lo_d = _parse_decimal(interval[0])
        hi_d = _parse_decimal(interval[1])
        if lo_d is not None and hi_d is not None:
            for d in range(0, max(_decimal_places(interval[0]), _decimal_places(interval[1])) + 1):
                q = Decimal(10) ** -d if d > 0 else Decimal("1")
                lo_r = str(lo_d.quantize(q, rounding=ROUND_HALF_UP))
                hi_r = str(hi_d.quantize(q, rounding=ROUND_HALF_UP))
                candidates.add(f"{lo_r}, {hi_r}")
                candidates.add(f"{lo_r}-{hi_r}")
                candidates.add(f"{lo_r} to {hi_r}")
                candidates.add(lo_r)
    else:
        dec = _parse_decimal(record.raw_value)
        if dec is not None:
            can_dec = record.precision if record.precision is not None else _decimal_places(record.raw_value)
            for d in range(0, max(can_dec, 0) + 1):
                q = Decimal(10) ** -d if d > 0 else Decimal("1")
                for mode in (ROUND_HALF_UP, ROUND_HALF_EVEN):
                    r = dec.quantize(q, rounding=mode)
                    candidates.add(str(r))
                    if r < 0:
                        candidates.add(str(abs(r)))
            if _unit_family(record.unit) == "proportion" and abs(dec) <= 1:
                pct = dec * Decimal("100")
                for d in (0, 1, 2):
                    q = Decimal(10) ** -d if d > 0 else Decimal("1")
                    candidates.add(f"{pct.quantize(q, rounding=ROUND_HALF_UP)}%")
        elif record.raw_value.strip():
            candidates.add(record.raw_value.strip())

    matched_pages: list[int] = []
    for idx, page in enumerate(pages, start=1):
        flat = page.replace("\u2212", "-").replace("\u2013", "-").replace(",", "").lower()
        hit = False
        for cand in candidates:
            c = cand.lower()
            if not c:
                continue
            if any(ch.isdigit() for ch in c):
                prefix = r"(?<![\d.])" if c[0].isdigit() or c[0] in "+-" else ""
                suffix = r"(?![\d]|\.\d)" if c[-1].isdigit() else ""
                if re.search(prefix + re.escape(c) + suffix, flat):
                    hit = True
                    break
            elif c in flat:
                hit = True
                break
        if hit:
            # If entity is known and appears on this page, or if no entity is specified, accept.
            # When entity is known and absent from this page, still record if the value is unique,
            # but prefer entity-grounded pages when any exist.
            matched_pages.append(idx)

    if record.entity and matched_pages:
        entity_pages = [
            p for p in matched_pages
            if _entity_in_text(record.entity, pages[p - 1])
        ]
        if entity_pages:
            return tuple(entity_pages)
    return tuple(matched_pages)


def _check_source_entry(project_root: Path, source_entry: str) -> str | None:
    """Verify ``source_entry`` (``path/to/file.py`` or ``path/to/file.py::func``) exists."""
    cleaned = source_entry.strip()
    if not cleaned:
        return "source_entry is empty"
    symbol = ""
    if "::" in cleaned:
        file_part, symbol = cleaned.split("::", 1)
    elif ":" in cleaned and not Path(cleaned).is_absolute():
        file_part, _line = cleaned.split(":", 1)
    else:
        file_part = cleaned
    target = (project_root / file_part.strip()).resolve()
    if not target.is_file():
        return f"source file not found: {file_part.strip()}"
    if symbol.strip():
        text = target.read_text(encoding="utf-8", errors="replace")
        sym = symbol.strip()
        if not re.search(rf"\b(?:def|class)\s+{re.escape(sym)}\b|\b{re.escape(sym)}\b", text):
            return f"symbol '{sym}' not found in {file_part.strip()}"
    return None


def _stage_level(config: WorkflowConfig) -> str:
    return "fail" if config.is_final else "warn"


def run_claim_consistency_checks(
    project_root: str | Path,
    config: WorkflowConfig,
) -> ClaimConsistencyResult:
    """Run full claim-to-evidence consistency checks on the project."""
    root = Path(project_root).resolve()
    key_results_path = resolve_project_path(root, config.key_results)
    paper_tex_path = resolve_project_path(root, config.paper_tex)
    paper_pdf_path = resolve_project_path(root, config.paper_pdf)
    manifest_path = resolve_project_path(root, config.figure_manifest)
    macros_path = resolve_project_path(root, config.tables_dir) / "key_results_macros.tex"

    messages: list[CheckMessage] = []
    issues: list[ClaimIssue] = []

    if not key_results_path.is_file():
        messages.append(
            CheckMessage(
                _stage_level(config),
                f"Key results file missing: {config.key_results}. Cannot verify claim consistency.",
            )
        )
        return ClaimConsistencyResult(messages=messages)

    records, parse_errors, is_structured = read_key_results(key_results_path)
    for err in parse_errors:
        messages.append(CheckMessage("fail", err))
    if not records:
        if not parse_errors:
            messages.append(CheckMessage("warn", f"{config.key_results} has no result rows."))
        return ClaimConsistencyResult(messages=messages, structured_registry=is_structured)

    tex_raw = _expand_inputs_preserving_claims(paper_tex_path, root) if paper_tex_path.is_file() else ""
    defresvals = _extract_defresvals(tex_raw)
    tex_labels = set(LABEL_RE.findall(tex_raw))
    pages = page_texts(paper_pdf_path) if paper_pdf_path.is_file() else []

    # Map figure labels -> includegraphics paths, and load figure_manifest basenames
    manifest_basenames: set[str] = set()
    manifest_stems: set[str] = set()
    if manifest_path.is_file():
        try:
            with manifest_path.open(newline="", encoding="utf-8-sig") as fh:
                for row in csv.DictReader(fh):
                    p = (row.get("path") or "").replace("\\", "/").strip()
                    if p:
                        pp = Path(p)
                        manifest_basenames.add(pp.name)
                        manifest_stems.add(pp.stem)
        except (OSError, csv.Error):
            pass

    figure_label_graphics: dict[str, list[str]] = {}
    for m in ENV_BLOCK_RE.finditer(tex_raw):
        if m.group("env").startswith("figure"):
            body = m.group("body")
            lbl_m = LABEL_RE.search(body)
            if lbl_m:
                figure_label_graphics[lbl_m.group(1).strip()] = [
                    gm.group("path").strip() for gm in INCLUDEGRAPHICS_RE.finditer(body)
                ]

    # Artifact freshness checks (recompute / page-cut auto-recheck)
    freshness_lvl = _stage_level(config)
    if macros_path.is_file():
        if key_results_path.stat().st_mtime_ns > macros_path.stat().st_mtime_ns:
            issue = ClaimIssue(
                kind="stale_artifact",
                level=freshness_lvl,
                result_id="*",
                location=str(config.tables_dir) + "/key_results_macros.tex",
                pdf_pages=(),
                detail="reports/key_results.csv is newer than tables/key_results_macros.tex; re-export macros before compiling.",
            )
            issues.append(issue)
            messages.append(CheckMessage(freshness_lvl, issue.detail))

    if paper_pdf_path.is_file() and paper_tex_path.is_file():
        pdf_mtime = paper_pdf_path.stat().st_mtime_ns
        if key_results_path.stat().st_mtime_ns > pdf_mtime:
            issue = ClaimIssue(
                kind="stale_artifact",
                level=freshness_lvl,
                result_id="*",
                location=config.paper_pdf,
                pdf_pages=(),
                detail="reports/key_results.csv is newer than paper/main.pdf; recompile PDF so claim consistency checks the latest build.",
            )
            issues.append(issue)
            messages.append(CheckMessage(freshness_lvl, issue.detail))

    # Extract explicit claim sites in TeX
    sites = extract_tex_claims(tex_raw, defresvals)
    by_id = {rec.result_id: rec for rec in records}
    all_entities = {rec.entity.strip() for rec in records if rec.entity.strip()}
    sites_by_id: dict[str, list[TexClaimSite]] = {}
    for site in sites:
        sites_by_id.setdefault(site.result_id, []).append(site)

    # Track per-record PDF pages
    pdf_pages_by_id: dict[str, tuple[int, ...]] = {
        rec.result_id: _pdf_pages_for_record(rec, pages) for rec in records
    }

    # Check undefined result_ids referenced in TeX
    for site in sites:
        if site.result_id not in by_id:
            issue = ClaimIssue(
                kind="stale_value",
                level="fail",
                result_id=site.result_id,
                location=site.location,
                pdf_pages=(),
                detail=f"{site.location}: claim references unknown result_id '{site.result_id}' not in {config.key_results}.",
            )
            issues.append(issue)
            messages.append(CheckMessage("fail", issue.detail))

    # Check every explicit claim site against its canonical record
    record_status: dict[str, str] = {rec.result_id: "ok" for rec in records}
    for site in sites:
        rec = by_id.get(site.result_id)
        if rec is None:
            continue
        p_pages = pdf_pages_by_id.get(rec.result_id, ())

        # Value / sign / pp-unit check
        if site.kind in {"claimval", "resval"}:
            val_status, reason = evaluate_claim_value(rec, site.displayed_text, site.surrounding_clause)
            if val_status in {"stale_value", "sign_flip", "unit_pp_confusion"}:
                record_status[rec.result_id] = val_status
                issue = ClaimIssue(
                    kind=val_status,
                    level="fail",
                    result_id=rec.result_id,
                    location=site.location,
                    pdf_pages=p_pages,
                    detail=f"[{val_status}] {rec.result_id} at {site.location}: {reason}",
                )
                issues.append(issue)
                messages.append(CheckMessage("fail", issue.detail))
            elif val_status == "rounding_ok" and record_status[rec.result_id] == "ok":
                record_status[rec.result_id] = "rounding_ok"

        # Entity swap check
        swapped = _check_entity_context(rec, site.surrounding_clause, all_entities)
        if swapped is not None:
            record_status[rec.result_id] = "entity_swap"
            issue = ClaimIssue(
                kind="entity_swap",
                level="fail",
                result_id=rec.result_id,
                location=site.location,
                pdf_pages=p_pages,
                detail=(
                    f"[entity_swap] {rec.result_id} (entity='{rec.entity}') at {site.location} "
                    f"is attributed to '{swapped}' in: '{site.surrounding_clause.strip()[:120]}'"
                ),
            )
            issues.append(issue)
            messages.append(CheckMessage("fail", issue.detail))

    # Check deleted evidence (missing labels or missing graphics behind declared evidence)
    if is_structured:
        for rec in records:
            p_pages = pdf_pages_by_id.get(rec.result_id, ())
            rec_sites = sites_by_id.get(rec.result_id, [])
            locs = ", ".join(sorted({s.location for s in rec_sites})) or "registry"

            # Source entry traceability check
            if rec.source_entry:
                src_err = _check_source_entry(root, rec.source_entry)
                if src_err:
                    record_status[rec.result_id] = "missing_source_entry"
                    lvl = _stage_level(config)
                    issue = ClaimIssue(
                        kind="missing_source_entry",
                        level=lvl,
                        result_id=rec.result_id,
                        location=locs,
                        pdf_pages=p_pages,
                        detail=f"[missing_source_entry] {rec.result_id}: {src_err}",
                    )
                    issues.append(issue)
                    messages.append(CheckMessage(lvl, issue.detail))

            # Evidence label existence & figure file check
            for ev_label in rec.evidence:
                if tex_raw and ev_label not in tex_labels:
                    record_status[rec.result_id] = "deleted_evidence"
                    issue = ClaimIssue(
                        kind="deleted_evidence",
                        level="fail",
                        result_id=rec.result_id,
                        location=locs,
                        pdf_pages=p_pages,
                        detail=(
                            f"[deleted_evidence] {rec.result_id} cites evidence label '{ev_label}' "
                            f"(referenced in {locs}), but \\label{{{ev_label}}} is missing from the paper."
                        ),
                    )
                    issues.append(issue)
                    messages.append(CheckMessage("fail", issue.detail))
                elif ev_label in figure_label_graphics and manifest_basenames:
                    for gpath in figure_label_graphics[ev_label]:
                        gp = Path(gpath.replace("\\", "/"))
                        if gp.name not in manifest_basenames and (gp.suffix or gp.stem not in manifest_stems):
                            record_status[rec.result_id] = "deleted_evidence"
                            issue = ClaimIssue(
                                kind="deleted_evidence",
                                level="fail",
                                result_id=rec.result_id,
                                location=locs,
                                pdf_pages=p_pages,
                                detail=(
                                    f"[deleted_evidence] {rec.result_id} evidence '{ev_label}' uses graphic "
                                    f"'{gpath}' which is missing from {config.figure_manifest}."
                                ),
                            )
                            issues.append(issue)
                            messages.append(CheckMessage("fail", issue.detail))

    # Check dangling \ref{fig:...} / \ref{tab:...} in TeX (deleted figure/table leaving orphaned conclusion)
    if tex_raw:
        sections = _section_map(tex_raw)
        env_spans = _extract_env_spans(tex_raw)
        for ref_m in REF_RE.finditer(tex_raw):
            target_label = ref_m.group(1).strip()
            if target_label.startswith(("fig:", "tab:")) and target_label not in tex_labels:
                loc, _in_t, _is_s, _is_d = _location_for_offset(ref_m.start(), sections, env_spans)
                issue = ClaimIssue(
                    kind="deleted_evidence",
                    level="fail",
                    result_id=target_label,
                    location=loc,
                    pdf_pages=(),
                    detail=(
                        f"[deleted_evidence] Dangling reference \\ref{{{target_label}}} at {loc}: "
                        f"the figure or table was removed while the conclusion still cites it."
                    ),
                )
                issues.append(issue)
                messages.append(CheckMessage("fail", issue.detail))

    # Cross-subquestion same-value check: if structured records bind to req_ids and explicit
    # claim tags are used in the paper, ensure every req_id's own result_ids are actually cited
    # (a same-valued result from another req_id cannot substitute for a missing result_id).
    if is_structured and sites:
        for rec in records:
            if rec.req_id and rec.result_id not in sites_by_id:
                record_status[rec.result_id] = "missing_claim_evidence"
                lvl = _stage_level(config)
                issue = ClaimIssue(
                    kind="missing_claim_evidence",
                    level=lvl,
                    result_id=rec.result_id,
                    location=f"Requirement {rec.req_id}",
                    pdf_pages=pdf_pages_by_id.get(rec.result_id, ()),
                    detail=(
                        f"[missing_claim_evidence] {rec.result_id} (req_id={rec.req_id}, "
                        f"entity={rec.entity or '-'}, value={rec.raw_value}) is not cited by ID "
                        f"in the paper; a same-valued number from another subquestion cannot substitute."
                    ),
                )
                issues.append(issue)
                messages.append(CheckMessage(lvl, issue.detail))

    # Build traceability matrix
    trace_rows: list[TraceRow] = []
    for rec in records:
        rec_sites = sites_by_id.get(rec.result_id, [])
        tex_locs = tuple(dict.fromkeys(s.location for s in rec_sites))
        trace_rows.append(
            TraceRow(
                result_id=rec.result_id,
                req_id=rec.req_id,
                entity=rec.entity,
                year=rec.year,
                scenario=rec.scenario,
                value=rec.raw_value,
                unit=rec.unit,
                source_entry=rec.source_entry,
                evidence=rec.evidence,
                tex_locations=tex_locs,
                pdf_pages=pdf_pages_by_id.get(rec.result_id, ()),
                status=record_status.get(rec.result_id, "ok"),
            )
        )

    if not messages:
        mode_note = "structured registry" if is_structured else "legacy metric/value mode"
        messages.append(
            CheckMessage(
                "pass",
                f"All {len(records)} key result claim(s) verified consistent ({mode_note}).",
            )
        )

    return ClaimConsistencyResult(
        messages=messages,
        issues=issues,
        trace_rows=trace_rows,
        structured_registry=is_structured,
    )


def render_claim_consistency_markdown(result: ClaimConsistencyResult) -> list[str]:
    lines = [
        f"- Status: {result.status}",
        f"- Structured registry: {'yes' if result.structured_registry else 'no (legacy metric,value)'}",
        f"- Registered results: {len(result.trace_rows)}",
        f"- Issues found: {len(result.issues)}",
        "",
        "## Messages",
        "",
    ]
    lines.extend(f"- {m.level.upper()}: {m.message}" for m in result.messages)

    if result.issues:
        lines.extend([
            "",
            "## Detected Claim Issues",
            "",
            "| Kind | Level | Result ID | Location | PDF Pages | Detail |",
            "| --- | --- | --- | --- | --- | --- |",
        ])
        for issue in result.issues:
            pages_s = ", ".join(f"p.{p}" for p in issue.pdf_pages) or "-"
            detail = issue.detail.replace("|", "/")
            lines.append(
                f"| {issue.kind} | {issue.level.upper()} | {issue.result_id} | "
                f"{issue.location} | {pages_s} | {detail} |"
            )

    if result.trace_rows:
        lines.extend([
            "",
            "## Claim Traceability Matrix",
            "",
            "| Result ID | Req | Entity | Year | Scenario | Value | Unit | Source Entry | Evidence | TeX Locations | PDF Pages | Status |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ])
        for row in result.trace_rows:
            ev = "; ".join(row.evidence) or "-"
            locs = "; ".join(row.tex_locations) or "-"
            pages_s = ", ".join(f"p.{p}" for p in row.pdf_pages) or "-"
            lines.append(
                f"| {row.result_id} | {row.req_id or '-'} | {row.entity or '-'} | "
                f"{row.year or '-'} | {row.scenario or '-'} | {row.value} | {row.unit or '-'} | "
                f"{row.source_entry or '-'} | {ev} | {locs} | {pages_s} | {row.status} |"
            )
    return lines


def write_claim_consistency_report(
    project_root: str | Path,
    config: WorkflowConfig,
) -> ClaimConsistencyResult:
    result = run_claim_consistency_checks(project_root, config)
    reports_dir = resolve_project_path(project_root, config.workflow_reports_dir)
    write_markdown_report(
        reports_dir / "claim_consistency_report.md",
        "Claim Consistency Report",
        render_claim_consistency_markdown(result),
    )
    return result
