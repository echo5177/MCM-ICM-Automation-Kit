"""Summary Sheet format, substantive-number, and body/ledger traceability checks.

Distilled from the Issue #6 empirical study of 2026 MCM/ICM O-award Summary Sheets
(``reports/summary_sheet_study.md``).

Design rules:
- Word count, substantive number count, page-fill ratio, and bold count are
  diagnostic observables only — never hard official COMAP grading thresholds.
- Substantive number extraction excludes contest/historical years, 7-digit team
  control numbers, LaTeX layout dimensions, and labeled structural indices
  (Task 1, Problem 2, Season 27, Figure 8, etc.).
- Traceability checks support both minimal ``key_results.csv`` (``metric,value``)
  and Issue #3's structured 11-column schema (``result_id,metric,value,entity,
  year,scenario,unit,precision,source_entry,evidence,req_id``).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Any

import pandas as pd

from .reporting import CheckMessage
from .result_checker import _normal_text, _value_variants, value_in_text


SUMMARY_SPLIT_RE = re.compile(
    r"\\(?:clearpage|newpage|tableofcontents)\b|\\section\*?\s*\{",
    re.S,
)
LATEX_LAYOUT_CMD_RE = re.compile(
    r"\\(?:vspace|hspace|parbox|geometry|setlength|fontsize|rule|renewcommand|setcounter)"
    r"\*?(?:\[[^\]]*\])?(?:\{[^{}]*\})*",
    re.S,
)
HEADER_TABULAR_RE = re.compile(r"\\begin\{tabular\}.*?\\end\{tabular\}", re.S)
HEADER_MINIPAGE_RE = re.compile(
    r"\\begin\{minipage\}(?:\[[^\]]*\])?\{[^}]*\}.*?"
    r"(?:Problem Chosen|Summary Sheet|Team Control Number).*?\\end\{minipage\}",
    re.S | re.I,
)
LABELED_INDEX_RE = re.compile(
    r"\b(?:Tasks?|Problems?|Questions?|Parts?|Requirements?|Models?|Phases?|Steps?|"
    r"Seasons?|Weeks?|Rounds?|Figures?|Figs?\.|Tables?|Sections?|Pages?|Tier|Top|"
    r"R|T|Q|S)\s*[-–—]?\s*\d+(?:\s*(?:--|-|–|—|to)\s*\d+)?\b",
    re.I,
)
YEAR_RANGE_RE = re.compile(r"\b(?:18|19|20)\d{2}(?:\s*(?:--|-|–|—)\s*(?:18|19|20)\d{2})?\b")
TEAM_ID_RE = re.compile(r"\b\d{7}\b")
UNIT_DIM_RE = re.compile(r"\b\d+(?:\.\d+)?\s*(?:pt|ex|em|in|cm|mm|bp)\b", re.I)

# Captures signed/unsigned decimals, percentages, intervals, or integers.
RAW_NUM_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9.])(?:[+-]|\\pm\s*|±)?\d+(?:,\d{3})*(?:\.\d+)?(?:%|(?![A-Za-z0-9]|\.\d))"
)
INTERVAL_RE = re.compile(
    r"\[\s*([+-]?\d+(?:,\d{3})*(?:\.\d+)?%?)\s*,\s*([+-]?\d+(?:,\d{3})*(?:\.\d+)?%?)\s*\]"
)
TEXTBF_RE = re.compile(r"\\textbf\{([^}]*)\}")
SUMMARY_HEADING_RE = re.compile(r"(?:\\textbf\{|\{\\large|\\section\*?\{|\n|\s)Summary\b", re.I)
ABSTRACT_HEADING_RE = re.compile(r"(?:\\textbf\{|\{\\large|\\begin\{center\}[^}]*\b)Abstract\b")
KEYWORDS_RE = re.compile(r"Key\s*words?\s*[:：]", re.I)
INTERNAL_REF_RE = re.compile(
    r"(?:\b(?:as\s+shown\s+in|see|in)\s+|Results\s*:\s*)(?:Figures?|Figs?\.|Tables?|Sections?)\s+\d+\b",
    re.I,
)

# Diagnostic bound (warn only, never fail; 2026 O counter-example 2611327 had 33 bold spans).
EXCESSIVE_BOLD_WARN = 24


@dataclass(frozen=True)
class SummaryAuditResult:
    messages: list[CheckMessage] = field(default_factory=list)
    substantive_numbers: list[str] = field(default_factory=list)
    untraced_in_body: list[str] = field(default_factory=list)
    untraced_in_ledger: list[str] = field(default_factory=list)
    bold_spans: int = 0


def extract_summary_and_body_tex(tex_text: str) -> tuple[str, str]:
    """Split LaTeX source into (summary_tex, body_tex)."""
    doc_match = re.search(r"\\begin\{document\}", tex_text)
    after_doc = tex_text[doc_match.end():] if doc_match else tex_text
    end_doc = after_doc.find(r"\end{document}")
    if end_doc != -1:
        after_doc = after_doc[:end_doc]
    split = SUMMARY_SPLIT_RE.search(after_doc)
    if not split:
        return after_doc, ""
    return after_doc[: split.start()], after_doc[split.start():]


def _strip_summary_boilerplate(text: str, team_id: str | None = None) -> str:
    cleaned = HEADER_TABULAR_RE.sub(" ", text)
    cleaned = HEADER_MINIPAGE_RE.sub(" ", cleaned)
    cleaned = LATEX_LAYOUT_CMD_RE.sub(" ", cleaned)
    cleaned = UNIT_DIM_RE.sub(" ", cleaned)
    keywords = KEYWORDS_RE.search(cleaned)
    if keywords:
        cleaned = cleaned[: keywords.start()]
    cleaned = cleaned.replace(r"\%", "%").replace(r"\pm", "±")
    cleaned = YEAR_RANGE_RE.sub(" ", cleaned)
    cleaned = TEAM_ID_RE.sub(" ", cleaned)
    if team_id:
        cleaned = re.sub(rf"\b{re.escape(team_id)}\b", " ", cleaned)
    cleaned = LABELED_INDEX_RE.sub(" ", cleaned)
    return cleaned


def extract_substantive_numbers(text: str, *, team_id: str | None = None) -> list[str]:
    """Extract substantive quantitative result tokens from a Summary Sheet.

    Excludes years, 7-digit team control numbers, LaTeX dimensions, and
    labeled structural indices (Task 1, Problem 2, Season 27, Figure 8, etc.),
    plus bare single-digit integers (0-9) without decimals/percent/sign.
    """
    cleaned = _strip_summary_boilerplate(text, team_id=team_id)
    tokens: list[str] = []
    for raw in RAW_NUM_TOKEN_RE.findall(cleaned):
        tok = re.sub(r"\s+", "", raw)
        bare = tok.lstrip("+-±").rstrip("%").replace(",", "")
        # Exclude bare small structural integers like "1", "2", "3", "4" unless signed/decimal/%.
        if bare.isdigit() and len(bare) == 1 and tok == bare:
            continue
        # Exclude common confidence-level boilerplate "95%" / "99%" only? Keep them as
        # substantive uncertainty indicators, or filter separately during traceability.
        tokens.append(tok)
    return tokens


def _numeric_variants_for_match(token: str) -> set[str]:
    cleaned = token.strip().replace("±", "").replace(",", "")
    variants: set[str] = {cleaned}
    if cleaned.startswith("+"):
        variants.add(cleaned[1:])
    if cleaned.endswith("%"):
        num_part = cleaned[:-1]
        variants.add(num_part)
        variants.add(num_part + "%")
        if num_part.startswith("+"):
            variants.add(num_part[1:] + "%")
            variants.add(num_part[1:])
        try:
            val = float(num_part)
            for digits in (2, 1, 0):
                variants.add(f"{val:.{digits}f}%")
                variants.add(f"{abs(val):.{digits}f}%")
            variants.update(_value_variants(str(val / 100.0)))
        except ValueError:
            pass
    else:
        variants.update(_value_variants(cleaned))
        if cleaned.startswith("+"):
            variants.update(_value_variants(cleaned[1:]))
    return {v for v in variants if v}


def _ledger_value_tokens(raw_value: str) -> list[str]:
    """Expand scalar or interval ledger values (e.g. '[116.2, 134.8]') into matchable tokens."""
    stripped = str(raw_value).strip()
    if not stripped:
        return []
    m = INTERVAL_RE.fullmatch(stripped)
    if m:
        return [stripped, m.group(1), m.group(2)]
    return [stripped]


def _parse_numeric_token(token: str) -> tuple[float, int, bool] | None:
    """Return (value, decimal_places, is_percent) for a numeric token, or None."""
    s = token.strip().replace("±", "").replace(",", "")
    is_pct = s.endswith("%")
    if is_pct:
        s = s[:-1]
    if not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", s):
        return None
    decimals = len(s.split(".", 1)[1]) if "." in s else 0
    return float(s), decimals, is_pct


def _extract_target_numbers(normalized_target: str) -> list[tuple[float, bool]]:
    """Extract (float_value, is_percent) pairs from normalized body text for rounding-tolerant matching."""
    out: list[tuple[float, bool]] = []
    for m in re.finditer(r"(?<![a-z0-9.])([+-]?\d+(?:\.\d+)?)(%|(?![a-z0-9]|\.\d))", normalized_target):
        try:
            out.append((float(m.group(1)), bool(m.group(2))))
        except ValueError:
            continue
    return out


def _token_in_normalized(
    token: str,
    normalized_target: str,
    target_numbers: list[tuple[float, bool]] | None = None,
) -> bool:
    for variant in sorted(_numeric_variants_for_match(token), key=len, reverse=True):
        if value_in_text(variant, normalized_target):
            return True
    parsed = _parse_numeric_token(token)
    if parsed is None or not target_numbers:
        return False
    val, decimals, is_pct = parsed
    # Allow legitimate Summary rounding of higher-precision body values (e.g. 49.23% -> 49.2%).
    # Only apply rounding tolerance when the Summary token carries a decimal point or percent sign
    # so bare integers do not accidentally match unrelated nearby numbers.
    if decimals == 0 and not is_pct:
        return False
    tol = 0.5 * (10.0 ** (-decimals)) + 1e-9
    for t_val, t_pct in target_numbers:
        if t_pct == is_pct and abs(t_val - val) <= tol:
            return True
        if is_pct and not t_pct and abs(t_val * 100.0 - val) <= tol:
            return True
        if not is_pct and t_pct and abs(t_val / 100.0 - val) <= tol:
            return True
    return False


def check_summary_format_tex(summary_tex: str) -> tuple[list[CheckMessage], int]:
    """Check Summary Sheet format conventions learned from 2026 O-award study."""
    messages: list[CheckMessage] = []
    if not summary_tex.strip():
        return messages, 0

    has_summary_heading = bool(SUMMARY_HEADING_RE.search(summary_tex))
    has_abstract_heading = bool(ABSTRACT_HEADING_RE.search(summary_tex))
    if not has_summary_heading:
        if has_abstract_heading:
            messages.append(
                CheckMessage(
                    "warn",
                    "Summary Sheet uses 'Abstract' instead of the official centered 'Summary' "
                    "heading below the title.",
                )
            )
        else:
            messages.append(
                CheckMessage(
                    "warn",
                    "Summary Sheet is missing a centered 'Summary' heading below the title.",
                )
            )

    if not KEYWORDS_RE.search(summary_tex):
        messages.append(
            CheckMessage(
                "warn",
                "Summary Sheet is missing a 'Keywords:' line at the bottom (present in 83.5% of O papers).",
            )
        )

    internal_refs = INTERNAL_REF_RE.findall(summary_tex)
    if internal_refs:
        messages.append(
            CheckMessage(
                "warn",
                "Summary Sheet contains forward reference(s) to internal figures/tables/sections: "
                + ", ".join(dict.fromkeys(internal_refs[:4]))
                + ". The Summary Sheet should stand alone without 'as shown in Figure N'.",
            )
        )

    # Count bold spans excluding the 3-column official header and Summary/Keywords labels.
    body_for_bold = HEADER_TABULAR_RE.sub(" ", summary_tex)
    body_for_bold = HEADER_MINIPAGE_RE.sub(" ", body_for_bold)
    bold_spans = [
        b.strip()
        for b in TEXTBF_RE.findall(body_for_bold)
        if b.strip().lower() not in {"summary", "keywords:", "keywords", "key words:", "key words"}
    ]
    if len(bold_spans) > EXCESSIVE_BOLD_WARN:
        messages.append(
            CheckMessage(
                "warn",
                f"Summary Sheet has {len(bold_spans)} \\textbf spans (diagnostic note, not an official "
                f"threshold). Excessive bolding flattens visual hierarchy; reserve bold for task anchors "
                f"and 1–2 headline numbers per task.",
            )
        )
    return messages, len(bold_spans)


def check_summary_traceability(
    summary_text: str,
    body_text: str,
    *,
    key_results_path: str | Path | None = None,
    team_id: str | None = None,
    strict_body: bool = False,
) -> SummaryAuditResult:
    """Verify Summary Sheet substantive numbers trace back to body text and key_results.csv.

    Parameters
    ----------
    summary_text:
        Page-1 Summary text (LaTeX or extracted PDF text).
    body_text:
        Body text after the Summary Sheet (used to catch deleted/drifted data support).
    key_results_path:
        Optional path to ``reports/key_results.csv`` (minimal or Issue #3 11-column schema).
    strict_body:
        If True, untraced Summary numbers emit ``fail`` instead of ``warn``.
    """
    messages: list[CheckMessage] = []
    substantive = extract_substantive_numbers(summary_text, team_id=team_id)

    # Filter out generic confidence-level / p-value / top-k conventions only if desired;
    # keep decimals, percents, and signed values for strict traceability.
    trace_candidates = [
        tok
        for tok in dict.fromkeys(substantive)
        if tok.lstrip("+-±") not in {"95%", "99%", "90%", "100%"}
    ]

    untraced_body: list[str] = []
    norm_body = _normal_text(body_text) if body_text.strip() else ""
    body_numbers = _extract_target_numbers(norm_body) if norm_body else []
    if norm_body:
        for tok in trace_candidates:
            if not _token_in_normalized(tok, norm_body, body_numbers):
                untraced_body.append(tok)
        if untraced_body:
            level = "fail" if strict_body else "warn"
            messages.append(
                CheckMessage(
                    level,
                    "Summary Sheet number(s) not traceable in body text (possible drift or deleted "
                    "data support): " + ", ".join(untraced_body[:8]),
                )
            )

    untraced_ledger: list[str] = []
    if key_results_path is not None:
        kr_path = Path(key_results_path)
        if kr_path.is_file():
            try:
                df = pd.read_csv(kr_path, encoding="utf-8-sig")
            except (pd.errors.EmptyDataError, pd.errors.ParserError, OSError):
                df = pd.DataFrame()
            if {"metric", "value"}.issubset(df.columns) and not df.empty:
                norm_summary = _normal_text(summary_text)
                summary_numbers = _extract_target_numbers(norm_summary)
                ledger_tokens: list[str] = []
                for _, row in df.iterrows():
                    raw_val = str(row["value"]).strip()
                    metric_name = str(row.get("result_id") or row["metric"]).strip()
                    expanded = _ledger_value_tokens(raw_val)
                    ledger_tokens.extend(expanded)
                    in_summary = any(
                        _token_in_normalized(v, norm_summary, summary_numbers) for v in expanded
                    )
                    if in_summary and norm_body:
                        in_body = any(
                            _token_in_normalized(v, norm_body, body_numbers) for v in expanded
                        )
                        if not in_body:
                            untraced_ledger.append(f"{metric_name}={raw_val}")
                if untraced_ledger:
                    level = "fail" if strict_body else "warn"
                    messages.append(
                        CheckMessage(
                            level,
                            "Key result(s) cited in Summary Sheet lack body-text support: "
                            + ", ".join(untraced_ledger[:8]),
                        )
                    )

    return SummaryAuditResult(
        messages=messages,
        substantive_numbers=substantive,
        untraced_in_body=untraced_body,
        untraced_in_ledger=untraced_ledger,
    )
