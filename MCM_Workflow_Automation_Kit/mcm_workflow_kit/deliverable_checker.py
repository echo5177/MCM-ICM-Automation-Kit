"""Prompt-triggered checker for executive deliverables (Letter, Memo, Policy Brief).

COMAP problems frequently require a standalone 1-page letter or 1-to-2-page memo
addressed to a specific decision-maker (e.g., 2026 MCM B -> MCM Agency, 1 page;
2026 MCM C -> DWTS producers, 1-2 pages; 2026 ICM D -> team owner and general
manager, 1-2 pages; 2026 ICM E -> either Sungrove University or Borealis
University (not both), 1-2 pages), while other problems ask for none (e.g.,
2026 ICM F).

This module separates:
- **Hard prompt requirements** (``fail`` at ``release_stage="final"``, ``warn`` at
  ``release_stage="draft"``):
  1. Missing required deliverable section/file.
  2. Wrong, missing, or mutually-exclusive-violating recipient (``all``, ``any``,
     or ``xor`` audience rules).
  3. Page-limit violation (measured on the compiled PDF when available, or
     inferred from explicit page breaks / word overflow in LaTeX) and placement
     outside COMAP's counted solution (e.g., placed after the Report on Use of AI).
  4. Quantitative drift or sign/direction inversion relative to the shared
     ``reports/key_results.csv`` source of truth (compatible with both legacy
     ``metric,value`` and Issue #3's structured ``result_id,...`` schema and
     ``\\resval`` / ``\\claimval`` / ``\\claimref`` macros).
  5. Unfilled template placeholders (``TODO``, ``[Recipient]``, ``team xxx``).
- **Readability & executive craft advisories** (``warn`` only):
  1. Displayed equations (``\\begin{equation}``, ``\\begin{align}``, ``\\[...\\]``).
  2. Too few substantive quantitative anchors (< 2 numbers).
  3. Missing standard Memo header fields (To/From/Date/Subject) or Letter
     salutation/sign-off.
  4. Missing actionable recommendation cues or trade-off/limitation cues.
  5. Dropping the Team Control Number page header via ``\\thispagestyle{empty}``.

When neither ``workflow_config.json`` (``deliverables``) nor
``reports/requirements.csv`` (rows with ``kind == "deliverable"``) requests a
deliverable, the checker passes cleanly with zero false positives.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Any

from .config import WorkflowConfig, resolve_project_path
from .paper_structure import TocEntry, toc_entries
from .pdf_text import page_texts
from .reporting import CheckMessage, status_from_messages, write_markdown_report
from .requirement_checker import (
    DISPLAY_MATH_RE,
    HEADING_RE,
    Section,
    answer_numbers,
    find_section,
    read_requirements,
    section_body,
    tex_sections,
    with_pages,
)
from .result_checker import _normal_text, _value_variants, value_in_text
from .tex_source import read_tex_expanded


# --- Deliverable detection & parsing regexes ---
DELIVERABLE_TITLE_RE = re.compile(
    r"\b(?:memo|memorandum|letter|executive\s+brief|policy\s+brief|article|recommendations?\s+to)\b",
    re.I,
)
AI_REPORT_HEADING_RE = re.compile(
    r"report\s+on\s+(?:the\s+)?use\s+of\s+ai|ai\s+use\s+report",
    re.I,
)
REFERENCES_HEADING_RE = re.compile(
    r"^\s*(?:\d+\s+)?(?:references|bibliography)\s*$",
    re.I | re.M,
)

# Page-bound parsing from prompt wording in requirements.csv
_WORD_TO_NUM = {
    "one": 1, "a": 1, "single": 1, "1": 1, "一": 1,
    "two": 2, "2": 2, "两": 2, "二": 2,
    "three": 3, "3": 3, "三": 3,
}
PAGE_RANGE_RE = re.compile(
    r"\b(one|two|three|1|2|3)\s*(?:-|\s+to\s+|\s*-\s*to\s*-\s*|\s*–\s*|\s*—\s*)\s*(one|two|three|1|2|3)\s*-?\s*pages?\b",
    re.I,
)
PAGE_SINGLE_RE = re.compile(
    r"\b(one|two|three|single|1|2|3)\s*-?\s*page\b",
    re.I,
)
PAGE_ZH_RANGE_RE = re.compile(r"([一两二三123])\s*[至到\-–—]\s*([一两二三123])\s*页")
PAGE_ZH_SINGLE_RE = re.compile(r"([一两二三123])\s*页")

# Exclusive "either X or Y (not both)" audience parsing
EITHER_OR_RE = re.compile(
    r"\beither\s+(?:the\s+)?([A-Z][A-Za-z0-9&'’.\- ]{2,60}?)\s+or\s+(?:the\s+)?([A-Z][A-Za-z0-9&'’.\- ]{2,60}?)"
    r"(?:\s*\(\s*not\s+both\s*\)|(?=[,.;:\n]|\s+(?:outlining|summarizing|recommending|explaining|with|on|to)\b|$))",
)
TO_RECIPIENT_RE = re.compile(
    r"\b(?:letter|memo|memorandum|brief)\b[^.\n]{0,80}?\b(?:to|for)\s+(?:the\s+)?(?:fictional\s+)?"
    r"([A-Za-z][A-Za-z0-9&'’.\- ]{2,70}?)(?=\s+(?:to|on|that|summarizing|outlining|explaining|recommending|with|about|in)\b|[,.;:\n]|$)",
    re.I,
)

# LaTeX macro & hygiene patterns
CLAIMVAL_RE = re.compile(r"\\claimval\s*\{([^{}]+)\}\s*\{([^{}]*)\}")
RESVAL_RE = re.compile(r"\\resval\s*\{([^{}]+)\}")
CLAIMREF_RE = re.compile(r"\\claimref\s*\{([^{}]+)\}")
LATEX_PAGEBREAK_RE = re.compile(r"\\(?:clearpage|cleardoublepage|newpage|pagebreak)\b")
EMPTY_PAGESTYLE_RE = re.compile(r"\\thispagestyle\s*\{\s*empty\s*\}")
PLACEHOLDER_RE = re.compile(
    r"\b(?:TODO|TBD|team\s+xxx)\b|\[(?:Recipient|Date|Subject|Team|Action|Number|Insert)[^\]]*\]",
    re.I,
)
INTERNAL_PATH_LEAK_RE = re.compile(
    r"(?:reports|scripts|tables|src|figures)/[A-Za-z0-9_\\.\-]+\.(?:csv|py|json|tex|md)\b|"
    r"\b(?:key\\_results|key_results|requirements|param\\_ledger|param_ledger|workflow\\_config|workflow_config)\.(?:csv|json)\b",
    re.I,
)

# Executive structure & readability cues
MEMO_FIELD_PATTERNS = {
    "To": re.compile(r"(?i)(?:^|\n|\s)(?:\\textbf\{)?to\s*:\s*\}?"),
    "From": re.compile(r"(?i)(?:^|\n|\s)(?:\\textbf\{)?from\s*:\s*\}?"),
    "Date": re.compile(r"(?i)(?:^|\n|\s)(?:\\textbf\{)?date\s*:\s*\}?"),
    "Subject": re.compile(r"(?i)(?:^|\n|\s)(?:\\textbf\{)?(?:subject|re|theme)\s*:\s*\}?"),
}
SALUTATION_RE = re.compile(r"(?i)\bdear\s+[a-z]")
SIGNOFF_RE = re.compile(
    r"(?i)\b(?:sincerely|respectfully|regards|yours\s+(?:truly|sincerely|faithfully)|team\s*#?\s*(?:\d{4,}|\\team))\b"
)
ACTION_CUE_RE = re.compile(
    r"(?i)\b(?:recommend(?:s|ed|ation)?|propose(?:s|d)?|adopt|implement(?:ation)?|phase\s*[i1-3]|"
    r"action\s+plan|rollout|deploy|priority|trigger|threshold|schedule|roadmap)\b"
)
TRADEOFF_CUE_RE = re.compile(
    r"(?i)\b(?:trade-?off|risk|limitation|caveat|boundary|failure|contingenc|condition|monitor|"
    r"buffer|margin|sensitivity|uncertainty|downside|cost-?benefit)\b"
)

# Display math inside deliverables: avoid false positives on LaTeX line-break spacing `\\[-2pt]`
DELIVERABLE_DISPLAY_MATH_RE = re.compile(
    r"\\begin\{(?:equation|align|gather|multline)\*?\}|(?<!\\)\\\[|\$\$"
)

# Directional language for sign-inversion checks
INCREASE_WORDS_RE = re.compile(
    r"(?i)\b(?:increas(?:e[sd]?|ing)|ris(?:e[sn]?|ing)|grow(?:s|th|ing)?|higher|gain(?:s|ed)?|"
    r"boost(?:s|ed|ing)?|improv(?:e[sd]?|ing|ement)|add(?:s|ed|ing)?|elevat(?:e[sd]?|ing)|up\s+by|plus)\b"
)
DECREASE_WORDS_RE = re.compile(
    r"(?i)\b(?:decreas(?:e[sd]?|ing)|reduc(?:e[sd]?|ing|tion)|drop(?:s|ped|ping)?|lower(?:s|ed|ing)?|"
    r"cut(?:s|ting)?|declin(?:e[sd]?|ing)|fell|fall(?:s|ing)?|shrink(?:s|ing)?|"
    r"savings|saves?\s+(?:up\s+to\s+)?[\$€£]?\d|down\s+by|minus|fewer|less)\b"
)

# Substantive numbers (exclude years 1990-2099, 7-digit team IDs, bare LaTeX lengths)
LATEX_DIM_RE = re.compile(r"\b\d+(?:\.\d+)?\s*(?:pt|em|ex|in|cm|mm|bp|sp|\\textwidth|\\linewidth)\b", re.I)
SIGNED_NUM_RE = re.compile(r"(?<![A-Za-z\d.])([+-]?\d+(?:,\d{3})*(?:\.\d+)?)(%|\s*percent|\s*pp)?(?![A-Za-z\d])", re.I)
PLAIN_NUM_RE = re.compile(r"(?<![A-Za-z\d.])\d+(?:,\d{3})*(?:\.\d+)?")
YEAR_RE = re.compile(r"^(?:19\d{2}|20\d{2})$")


@dataclass(frozen=True)
class DeliverableSpec:
    """Declarative specification for one required executive deliverable."""

    req_id: str
    kind: str  # "letter", "memo", "brief", "article"
    section: str = ""
    min_pages: int = 1
    max_pages: int = 2
    audience_mode: str = "any"  # "all", "any", "xor"
    recipients: tuple[str, ...] = ()
    exclude_recipients: tuple[str, ...] = ()
    required_key_results: tuple[str, ...] = ()
    requirement_text: str = ""
    answer_text: str = ""
    source: str = "config"  # "config" or "requirements.csv"


@dataclass(frozen=True)
class KeyResultRecord:
    """One row from reports/key_results.csv (legacy or structured Issue #3 schema)."""

    result_id: str
    metric: str
    value: str
    numeric_value: float | None
    signed: bool
    unit: str = ""
    entity: str = ""
    req_id: str = ""


@dataclass(frozen=True)
class DeliverableAuditRow:
    req_id: str
    kind: str
    section_found: str
    pages_measured: str
    page_limit: str
    recipient_status: str
    numeric_status: str
    readability_notes: str


@dataclass(frozen=True)
class DeliverableCheckResult:
    messages: list[CheckMessage]
    rows: list[DeliverableAuditRow] = field(default_factory=list)
    specs_checked: int = 0

    @property
    def status(self) -> str:
        return status_from_messages(self.messages)


def _stage(config: WorkflowConfig, message: str) -> CheckMessage:
    return CheckMessage("fail" if config.is_final else "warn", message)


def _strip_latex_commands(tex: str) -> str:
    """Produce readable plain text from a LaTeX block for word/sentence/recipient analysis."""
    text = re.sub(r"\\(?:begin|end)\{[^}]+\}(?:\[[^\]]*\])?", " ", tex)
    text = re.sub(r"\\(?:textbf|textit|emph|underline|textsc|textsf|texttt)\{([^{}]*)\}", r"\1", text)
    text = re.sub(r"\\textcolor\{[^{}]*\}\{([^{}]*)\}", r"\1", text)
    text = re.sub(r"\\claimval\{[^{}]*\}\{([^{}]*)\}", r"\1", text)
    text = re.sub(r"\\(?:claimref|label|ref|autoref|cref|cite)\{[^{}]*\}", " ", text)
    text = re.sub(r"\\[A-Za-z]+\*?(?:\[[^\]]*\])?", " ", text)
    text = text.replace("{", " ").replace("}", " ").replace(r"\%", "%").replace(r"\&", "&")
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def _parse_kind(text: str) -> str:
    low = text.lower()
    if "memorandum" in low or re.search(r"\bmemo\b", low):
        return "memo"
    if "letter" in low or "信" in low:
        return "letter"
    if "article" in low or "newsletter" in low:
        return "article"
    if "brief" in low:
        return "brief"
    return "deliverable"


def _parse_page_bounds(text: str) -> tuple[int, int]:
    m = PAGE_RANGE_RE.search(text)
    if m:
        lo = _WORD_TO_NUM.get(m.group(1).lower(), 1)
        hi = _WORD_TO_NUM.get(m.group(2).lower(), 2)
        return (min(lo, hi), max(lo, hi))
    m_zh = PAGE_ZH_RANGE_RE.search(text)
    if m_zh:
        lo = _WORD_TO_NUM.get(m_zh.group(1), 1)
        hi = _WORD_TO_NUM.get(m_zh.group(2), 2)
        return (min(lo, hi), max(lo, hi))
    m_single = PAGE_SINGLE_RE.search(text)
    if m_single:
        n = _WORD_TO_NUM.get(m_single.group(1).lower(), 1)
        return (n, n)
    m_zh_s = PAGE_ZH_SINGLE_RE.search(text)
    if m_zh_s:
        n = _WORD_TO_NUM.get(m_zh_s.group(1), 1)
        return (n, n)
    return (1, 2)


def _parse_audience(text: str) -> tuple[str, tuple[str, ...]]:
    m_xor = EITHER_OR_RE.search(text)
    if m_xor:
        a = m_xor.group(1).strip(" ,.;:()")
        b = m_xor.group(2).strip(" ,.;:()")
        return ("xor", (a, b))
    m_to = TO_RECIPIENT_RE.search(text)
    if m_to:
        raw = m_to.group(1).strip(" ,.;:()")
        # Split "owner and general manager" into both required roles if short
        if " and " in raw.lower() and len(raw) < 60:
            parts = [p.strip() for p in re.split(r"\s+and\s+", raw, flags=re.I) if p.strip()]
            # Clean leading possessive like "your team's "
            cleaned = [re.sub(r"^(?:your\s+)?(?:team['’]s\s+)?(?:the\s+)?", "", p, flags=re.I).strip() for p in parts]
            cleaned = [c for c in cleaned if len(c) >= 3]
            if len(cleaned) >= 2:
                return ("all", tuple(cleaned))
        cleaned_single = re.sub(r"^(?:the\s+|fictional\s+|your\s+)+", "", raw, flags=re.I).strip()
        if len(cleaned_single) >= 3:
            return ("any", (cleaned_single,))
    return ("any", ())


def load_deliverable_specs(project_root: Path, config: WorkflowConfig) -> list[DeliverableSpec]:
    """Build deliverable specs from config.deliverables and/or reports/requirements.csv."""
    specs: list[DeliverableSpec] = []
    seen_req_ids: set[str] = set()

    for idx, item in enumerate(config.deliverables, start=1):
        if not isinstance(item, dict):
            continue
        req_id = str(item.get("req_id", f"D{idx}")).strip() or f"D{idx}"
        kind = str(item.get("kind", "letter")).strip().lower()
        section = str(item.get("section", "")).strip()
        min_pages = int(item.get("min_pages", 1))
        max_pages = int(item.get("max_pages", max(min_pages, 2)))
        audience_mode = str(item.get("audience_mode", "any")).strip().lower()
        if audience_mode not in {"all", "any", "xor"}:
            audience_mode = "any"
        recipients = tuple(str(r).strip() for r in item.get("recipients", []) if str(r).strip())
        exclude_recipients = tuple(
            str(r).strip() for r in item.get("exclude_recipients", []) if str(r).strip()
        )
        required_kr = tuple(
            str(r).strip() for r in item.get("required_key_results", []) if str(r).strip()
        )
        specs.append(
            DeliverableSpec(
                req_id=req_id,
                kind=kind,
                section=section,
                min_pages=min_pages,
                max_pages=max_pages,
                audience_mode=audience_mode,
                recipients=recipients,
                exclude_recipients=exclude_recipients,
                required_key_results=required_kr,
                requirement_text=str(item.get("requirement", "")).strip(),
                answer_text=str(item.get("answer", "")).strip(),
                source="config",
            )
        )
        seen_req_ids.add(req_id)

    req_table = resolve_project_path(project_root, config.requirements_file)
    if req_table.is_file():
        rows, missing_cols = read_requirements(req_table)
        if not missing_cols:
            for row in rows:
                if row.kind != "deliverable":
                    continue
                if row.req_id in seen_req_ids:
                    # Enrich config spec's answer_text/section if blank
                    continue
                min_p, max_p = _parse_page_bounds(row.requirement)
                aud_mode, recipients = _parse_audience(row.requirement)
                specs.append(
                    DeliverableSpec(
                        req_id=row.req_id or f"D{len(specs) + 1}",
                        kind=_parse_kind(row.requirement + " " + row.section),
                        section=row.section,
                        min_pages=min_p,
                        max_pages=max_p,
                        audience_mode=aud_mode,
                        recipients=recipients,
                        requirement_text=row.requirement,
                        answer_text=row.answer,
                        source="requirements.csv",
                    )
                )
    return specs


def load_key_results(path: Path) -> list[KeyResultRecord]:
    """Read reports/key_results.csv (supports both legacy and Issue #3 structured schema)."""
    if not path.is_file():
        return []
    records: list[KeyResultRecord] = []
    try:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            cols = {c.strip() for c in (reader.fieldnames or [])}
            if not {"metric", "value"}.issubset(cols):
                return []
            for row in reader:
                metric = (row.get("metric") or "").strip()
                value = (row.get("value") or "").strip()
                if not metric or not value:
                    continue
                result_id = (row.get("result_id") or "").strip()
                unit = (row.get("unit") or "").strip()
                entity = (row.get("entity") or "").strip()
                req_id = (row.get("req_id") or "").strip()
                cleaned_val = value.replace(",", "").replace("%", "").strip()
                signed = cleaned_val.startswith(("+", "-"))
                try:
                    num = float(cleaned_val)
                except ValueError:
                    num = None
                records.append(
                    KeyResultRecord(
                        result_id=result_id,
                        metric=metric,
                        value=value,
                        numeric_value=num,
                        signed=signed,
                        unit=unit,
                        entity=entity,
                        req_id=req_id,
                    )
                )
    except OSError:
        return []
    return records


def _extract_all_sections_including_backmatter(tex: str) -> list[Section]:
    """Extract all \\section/\\subsection headings up to \\end{document} (including after \\appendix)."""
    end_doc = tex.find(r"\end{document}")
    limit = end_doc if end_doc != -1 else len(tex)
    headings = [m for m in HEADING_RE.finditer(tex) if m.start() < limit]
    counters = [0, 0, 0]
    sections: list[Section] = []
    for index, match in enumerate(headings):
        level = len(match.group("level")) // 3
        body_end = headings[index + 1].start() if index + 1 < len(headings) else limit
        if match.group("star"):
            number = ""
        else:
            counters[level] += 1
            for deeper in range(level + 1, 3):
                counters[deeper] = 0
            number = ".".join(str(c) for c in counters[: level + 1])
        sections.append(Section(number, match.group("title").strip(), level, tex[match.end():body_end]))
    return sections


def _find_deliverable_section(spec: DeliverableSpec, sections: list[Section]) -> Section | None:
    if spec.section:
        found = find_section(spec.section, sections)
        if found is not None:
            return found
    # Fallback: match by deliverable kind in heading title
    if spec.kind in {"letter", "memo", "brief", "article"}:
        kind_re = re.compile(
            r"\b(?:memo|memorandum)\b" if spec.kind == "memo" else rf"\b{re.escape(spec.kind)}\b",
            re.I,
        )
        for sec in sections:
            if kind_re.search(sec.title):
                return sec
    for sec in sections:
        if DELIVERABLE_TITLE_RE.search(sec.title):
            return sec
    return None


def _is_after_ai_report(target: Section, sections: list[Section]) -> bool:
    ai_idx = next((i for i, s in enumerate(sections) if AI_REPORT_HEADING_RE.search(s.title)), None)
    if ai_idx is None:
        return False
    return sections.index(target) > ai_idx


def _measure_pdf_deliverable_pages(
    target: Section,
    sections: list[Section],
    pages: list[str],
    entries: list[TocEntry],
) -> tuple[int | None, int | None, int | None]:
    """Return (start_page, end_page, ai_report_page) using 1-based physical PDF page numbers."""
    if not pages:
        return (None, None, None)

    ai_page: int | None = None
    for idx, page in enumerate(pages, start=1):
        if idx > 2 and AI_REPORT_HEADING_RE.search(page):
            ai_page = idx
            break

    # Determine start page: prefer ToC entry, else scan PDF pages after ToC
    start_page: int | None = target.page
    clean_title = re.sub(r"\\[A-Za-z]+\*?|\{|\}", "", target.title).strip()
    title_norm = re.sub(r"\s+", " ", clean_title).lower()

    if start_page is None and entries:
        for entry in entries:
            if title_norm and title_norm in entry.title.lower():
                start_page = entry.page
                break

    if start_page is None and title_norm:
        for idx in range(2, len(pages) + 1):
            # Skip ToC page if it looks like a ToC
            page_flat = re.sub(r"\s+", " ", pages[idx - 1]).lower()
            if idx == 2 and "contents" in page_flat[:200]:
                continue
            if title_norm in page_flat:
                start_page = idx
                break

    if start_page is None:
        return (None, None, ai_page)

    # Determine end page: page before the next top-level section (or References / AI Report)
    target_idx = sections.index(target)
    next_sec = next(
        (s for s in sections[target_idx + 1:] if s.level <= target.level),
        None,
    )
    end_page: int | None = None

    if next_sec is not None:
        if next_sec.page is not None and next_sec.page > start_page:
            end_page = next_sec.page - 1
        else:
            next_title = re.sub(r"\\[A-Za-z]+\*?|\{|\}", "", next_sec.title).strip().lower()
            for idx in range(start_page + 1, len(pages) + 1):
                page_flat = re.sub(r"\s+", " ", pages[idx - 1]).lower()
                if next_title and next_title in page_flat:
                    end_page = idx - 1
                    break

    if end_page is None:
        # Look for References or AI Report after start_page
        for idx in range(start_page + 1, len(pages) + 1):
            if REFERENCES_HEADING_RE.search(pages[idx - 1]) or AI_REPORT_HEADING_RE.search(pages[idx - 1]):
                end_page = idx - 1
                break

    if end_page is None:
        end_page = len(pages)

    end_page = max(start_page, end_page)
    return (start_page, end_page, ai_page)


def _estimate_tex_pages(body_tex: str, plain_text: str) -> tuple[int, int]:
    """Return (explicit_page_segments, word_count) from LaTeX source when PDF is absent."""
    # Ignore leading/trailing pagebreak immediately at edges
    trimmed = body_tex.strip()
    trimmed = re.sub(r"^(?:\\(?:clearpage|cleardoublepage|newpage|pagebreak)\s*)+", "", trimmed)
    trimmed = re.sub(r"(?:\\(?:clearpage|cleardoublepage|newpage|pagebreak)\s*)+$", "", trimmed)
    internal_breaks = len(LATEX_PAGEBREAK_RE.findall(trimmed))
    words = len(re.findall(r"[A-Za-z0-9]+", plain_text))
    return (internal_breaks + 1, words)


def _recipient_matches(recipient: str, text: str) -> bool:
    """Case-insensitive flexible match for recipient names (handles punctuation & acronyms)."""
    needle = re.sub(r"\s+", " ", recipient).strip().lower()
    haystack = re.sub(r"\s+", " ", text).lower()
    if not needle:
        return False
    if needle in haystack:
        return True
    # Also match significant tokens if recipient has multiple words (e.g. "producers of DWTS")
    stop = {"of", "the", "for", "and", "to", "a", "an", "in", "on"}
    tokens = [t for t in re.findall(r"[a-z0-9]+", needle) if t not in stop and len(t) >= 2]
    if len(tokens) >= 2 and all(re.search(rf"\b{re.escape(t)}\b", haystack) for t in tokens):
        return True
    return False


def _header_zone(title: str, plain_text: str) -> str:
    """First ~1,000 chars of deliverable (title + To/From/Date/Subject + salutation + opening)."""
    return f"{title}\n{plain_text[:1000]}"


def _substantive_numbers(plain_text: str, raw_tex: str) -> list[str]:
    """Numbers carrying analytical content (drops years, 7-digit team IDs, LaTeX dimensions)."""
    cleaned = LATEX_DIM_RE.sub(" ", raw_tex)
    cleaned = _strip_latex_commands(cleaned)
    out: list[str] = []
    for num in PLAIN_NUM_RE.findall(cleaned):
        flat = num.replace(",", "")
        if YEAR_RE.match(flat):
            continue
        if flat.isdigit() and len(flat) == 7:
            continue  # 7-digit COMAP team control number
        if flat.isdigit() and len(flat) == 1:
            continue  # bare list indices 1, 2, 3
        out.append(flat)
    return out


def _check_key_results_consistency(
    spec: DeliverableSpec,
    body_tex: str,
    plain_text: str,
    key_results: list[KeyResultRecord],
    config: WorkflowConfig,
) -> list[CheckMessage]:
    """Check \\claimval bindings, required_key_results presence, and sign/direction inversions."""
    messages: list[CheckMessage] = []
    if not key_results:
        return messages

    by_id = {kr.result_id: kr for kr in key_results if kr.result_id}
    norm_body = _normal_text(body_tex)

    # 1. Explicit \claimval{RES_ID}{displayed} bindings (shared with Issue #3)
    for res_id, shown in CLAIMVAL_RE.findall(body_tex):
        rec = by_id.get(res_id.strip())
        if rec is None:
            messages.append(
                _stage(
                    config,
                    f"{spec.req_id}: deliverable cites unknown \\claimval{{{res_id}}} not in {config.key_results}.",
                )
            )
            continue
        norm_shown = _normal_text(shown)
        variants = _value_variants(rec.value.replace("%", "").strip())
        if not any(value_in_text(v, norm_shown) for v in variants):
            messages.append(
                _stage(
                    config,
                    f"{spec.req_id}: deliverable numeric drift for {res_id} ({rec.metric}): "
                    f"shows '{shown.strip()}' vs canonical '{rec.value}' in {config.key_results}.",
                )
            )

    # 2. Required key results must appear in the deliverable
    required_ids = set(spec.required_key_results)
    for rec in key_results:
        if rec.req_id and rec.req_id == spec.req_id and rec.result_id:
            required_ids.add(rec.result_id)

    for res_id in sorted(required_ids):
        rec = by_id.get(res_id) or next((r for r in key_results if r.metric == res_id), None)
        if rec is None:
            continue
        # If referenced via \resval{RES_ID}, it is bound to the SSOT
        if re.search(rf"\\resval\s*\{{\s*{re.escape(rec.result_id)}\s*\}}", body_tex) if rec.result_id else False:
            continue
        raw_val = rec.value.replace("%", "").strip()
        variants = _value_variants(raw_val)
        if rec.numeric_value is not None:
            variants |= _value_variants(str(abs(rec.numeric_value)))
        if not any(value_in_text(v, norm_body) for v in variants):
            messages.append(
                _stage(
                    config,
                    f"{spec.req_id}: deliverable omits required key result '{res_id}' "
                    f"({rec.metric} = {rec.value} {rec.unit}).".replace(" ).", ")."),
                )
            )

    # 3. Sign & direction inversion detection for signed key results
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n{2,}", plain_text) if s.strip()]
    for rec in key_results:
        if not rec.signed or rec.numeric_value is None or rec.numeric_value == 0:
            continue
        mag = abs(rec.numeric_value)
        # Skip trivial small integers that collide with list numbers/years
        if mag < 1.5 and mag.is_integer():
            continue
        canonical_is_negative = rec.numeric_value < 0
        mag_variants = sorted(_value_variants(f"{mag:g}"), key=len, reverse=True)
        # Also include exact unsigned string from CSV (e.g., "84.5" from "-84.5")
        raw_unsigned = rec.value.lstrip("+-").strip()
        if raw_unsigned:
            mag_variants.insert(0, raw_unsigned)

        # Metric context keywords (at least one token from metric or entity to avoid accidental collisions)
        ctx_tokens = [
            t for t in re.findall(r"[a-z]{3,}", f"{rec.metric} {rec.entity}".lower())
            if t not in {"pct", "percent", "rate", "change", "delta", "value", "total", "score", "index", "ratio"}
        ]

        for sentence in sentences:
            norm_sent = _normal_text(sentence)
            matched_mag = next((v for v in mag_variants if value_in_text(v, norm_sent)), None)
            if not matched_mag:
                continue
            # Require at least one metric/entity context token when available, or explicit opposite sign
            has_context = (not ctx_tokens) or any(tok in norm_sent for tok in ctx_tokens)
            if not has_context:
                continue

            # Check explicit opposite sign right before the matched magnitude (e.g. "+84.5" when canonical is "-84.5")
            opposite_sign = "+" if canonical_is_negative else "-"
            explicit_flip = re.search(
                rf"(?<![\d.]){re.escape(opposite_sign)}\s*{re.escape(matched_mag.rstrip('%'))}(?![\d])",
                norm_sent,
            )
            # Check semantic direction contradiction (e.g. "increases ... by 84.5%" when canonical is -84.5)
            has_inc = bool(INCREASE_WORDS_RE.search(sentence))
            has_dec = bool(DECREASE_WORDS_RE.search(sentence))
            semantic_flip = (canonical_is_negative and has_inc and not has_dec) or (
                (not canonical_is_negative) and has_dec and not has_inc
            )
            if explicit_flip or semantic_flip:
                label = rec.result_id or rec.metric
                messages.append(
                    _stage(
                        config,
                        f"{spec.req_id}: possible sign/direction inversion for {label} "
                        f"(canonical {rec.value} {rec.unit}): deliverable states '{sentence[:120]}'.",
                    )
                )
                break

    return messages


def _check_body_evidence_alignment(
    spec: DeliverableSpec,
    deliverable_section: Section,
    all_sections: list[Section],
    deliverable_plain: str,
    key_results: list[KeyResultRecord],
) -> list[CheckMessage]:
    """Warn if deliverable cites specific decimal percentages/metrics absent from both body and key_results."""
    messages: list[CheckMessage] = []
    # Collect main body text (all non-deliverable, non-AI-report sections)
    body_chunks = [
        sec.body
        for sec in all_sections
        if sec is not deliverable_section
        and not DELIVERABLE_TITLE_RE.search(sec.title)
        and not AI_REPORT_HEADING_RE.search(sec.title)
    ]
    if not body_chunks:
        return messages
    norm_main_body = _normal_text("\n".join(body_chunks))
    kr_text = _normal_text(" ".join(f"{r.value} {r.metric}" for r in key_results))

    # Focus on high-precision decimal values (e.g. 35.48%, 0.8101, 14.8%) that should trace to body/SSOT
    decimal_hits = sorted(set(re.findall(r"(?<![A-Za-z\d.])\d+\.\d{2,}(?![\d])", deliverable_plain)))
    untraced = [
        num for num in decimal_hits
        if not value_in_text(num, norm_main_body) and not value_in_text(num, kr_text)
    ]
    if untraced:
        preview = ", ".join(untraced[:5])
        messages.append(
            CheckMessage(
                "warn",
                f"{spec.req_id}: deliverable cites precision number(s) not found in main body or "
                f"key_results.csv ({preview}). Verify every deliverable figure traces to body evidence.",
            )
        )
    return messages


def run_deliverable_checks(project_root: str | Path, config: WorkflowConfig) -> DeliverableCheckResult:
    root = Path(project_root).resolve()
    specs = load_deliverable_specs(root, config)
    if not specs:
        return DeliverableCheckResult(
            messages=[
                CheckMessage(
                    "pass",
                    "No special executive deliverable requested by problem requirements; deliverable checks skipped.",
                )
            ],
            rows=[],
            specs_checked=0,
        )

    tex_path = resolve_project_path(root, config.paper_tex)
    pdf_path = resolve_project_path(root, config.paper_pdf)
    key_results_path = resolve_project_path(root, config.key_results)

    tex = read_tex_expanded(tex_path, root) if tex_path.is_file() else ""
    entries = toc_entries(pdf_path) if pdf_path.is_file() else []
    pages = page_texts(pdf_path) if pdf_path.is_file() else []
    all_sections = with_pages(_extract_all_sections_including_backmatter(tex), entries) if tex else []
    key_results = load_key_results(key_results_path)

    messages: list[CheckMessage] = []
    audit_rows: list[DeliverableAuditRow] = []

    for spec in specs:
        target = _find_deliverable_section(spec, all_sections) if all_sections else None
        page_limit_str = (
            f"{spec.min_pages}p" if spec.min_pages == spec.max_pages else f"{spec.min_pages}-{spec.max_pages}p"
        )

        # --- 1. Hard check: deliverable existence ---
        if target is None:
            messages.append(
                _stage(
                    config,
                    f"{spec.req_id}: required {spec.kind} deliverable ('{spec.section or spec.requirement_text[:60]}') "
                    f"is missing from {config.paper_tex}.",
                )
            )
            audit_rows.append(
                DeliverableAuditRow(
                    req_id=spec.req_id,
                    kind=spec.kind,
                    section_found="MISSING",
                    pages_measured="-",
                    page_limit=page_limit_str,
                    recipient_status="FAIL (missing)",
                    numeric_status="FAIL (missing)",
                    readability_notes="Deliverable not found",
                )
            )
            continue

        body_tex = section_body(target, all_sections)
        plain_text = _strip_latex_commands(body_tex)
        if len(re.findall(r"[A-Za-z0-9]+", plain_text)) < 25:
            messages.append(
                _stage(
                    config,
                    f"{spec.req_id}: deliverable section '{target.title}' is nearly empty (< 25 words).",
                )
            )

        # Placeholder check (hard at final)
        ph_match = PLACEHOLDER_RE.search(body_tex)
        if ph_match:
            messages.append(
                _stage(
                    config,
                    f"{spec.req_id}: deliverable '{target.title}' contains placeholder text '{ph_match.group(0)}'.",
                )
            )

        # Internal repo/pipeline file-path leakage check (hard at final)
        leak_match = INTERNAL_PATH_LEAK_RE.search(body_tex)
        if leak_match:
            messages.append(
                _stage(
                    config,
                    f"{spec.req_id}: deliverable '{target.title}' exposes internal repository/file path "
                    f"'{leak_match.group(0)}' to an external executive audience; remove internal file traces.",
                )
            )

        # --- 2. Hard check: counted-page placement (must precede AI Use Report) ---
        if _is_after_ai_report(target, all_sections):
            messages.append(
                _stage(
                    config,
                    f"{spec.req_id}: deliverable '{target.title}' is placed AFTER the Report on Use of AI. "
                    f"COMAP counts letters/memos toward the 25-page solution limit; move it before References/AI Report.",
                )
            )

        # --- 3. Hard check: page span against prompt limit ---
        pages_measured_str = "est."
        start_p, end_p, ai_p = _measure_pdf_deliverable_pages(target, all_sections, pages, entries)
        if start_p is not None and end_p is not None:
            actual_pages = end_p - start_p + 1
            pages_measured_str = f"{actual_pages}p (p.{start_p}" + (f"-{end_p})" if end_p != start_p else ")")
            if ai_p is not None and start_p >= ai_p:
                messages.append(
                    _stage(
                        config,
                        f"{spec.req_id}: in {config.paper_pdf}, deliverable starts on p.{start_p} (at/after AI Report p.{ai_p}); "
                        f"it must be inside the counted solution pages.",
                    )
                )
            if actual_pages > spec.max_pages:
                messages.append(
                    _stage(
                        config,
                        f"{spec.req_id}: deliverable '{target.title}' spans {actual_pages} pages (p.{start_p}-{end_p}), "
                        f"exceeding the prompt limit of {page_limit_str}.",
                    )
                )
            elif actual_pages < spec.min_pages:
                messages.append(
                    _stage(
                        config,
                        f"{spec.req_id}: deliverable '{target.title}' spans {actual_pages} page(s), "
                        f"below the required minimum of {spec.min_pages} page(s).",
                    )
                )
        else:
            est_pages, words = _estimate_tex_pages(body_tex, plain_text)
            pages_measured_str = f"~{est_pages}p ({words}w, tex)"
            if est_pages > spec.max_pages:
                messages.append(
                    _stage(
                        config,
                        f"{spec.req_id}: deliverable '{target.title}' has {est_pages} explicit page segments in LaTeX, "
                        f"exceeding the prompt limit of {page_limit_str}.",
                    )
                )
            elif words > spec.max_pages * 600:
                messages.append(
                    _stage(
                        config,
                        f"{spec.req_id}: deliverable '{target.title}' has {words} words (~>{spec.max_pages} pages at 12pt), "
                        f"likely exceeding the prompt limit of {page_limit_str}.",
                    )
                )

        # --- 4. Hard check: recipient / audience verification ---
        header_text = _header_zone(target.title, plain_text)
        recipient_status = "ok"
        if spec.recipients:
            matched = [r for r in spec.recipients if _recipient_matches(r, header_text)]
            missing = [r for r in spec.recipients if r not in matched]
            if spec.audience_mode == "xor":
                if len(matched) == 0:
                    recipient_status = "FAIL (missing choice)"
                    messages.append(
                        _stage(
                            config,
                            f"{spec.req_id}: deliverable '{target.title}' addresses neither of the exclusive "
                            f"prompt choices ({' OR '.join(spec.recipients)}) in its header/salutation.",
                        )
                    )
                elif len(matched) > 1:
                    recipient_status = f"FAIL (both: {', '.join(matched)})"
                    messages.append(
                        _stage(
                            config,
                            f"{spec.req_id}: deliverable '{target.title}' addresses multiple exclusive choices "
                            f"({', '.join(matched)}) in its header/salutation; prompt requires choosing ONE (not both).",
                        )
                    )
                else:
                    recipient_status = f"ok ({matched[0]})"
            elif spec.audience_mode == "all":
                if missing:
                    recipient_status = f"FAIL (missing: {', '.join(missing)})"
                    messages.append(
                        _stage(
                            config,
                            f"{spec.req_id}: deliverable '{target.title}' does not address required recipient(s): "
                            f"{', '.join(missing)}.",
                        )
                    )
                else:
                    recipient_status = f"ok ({', '.join(matched)})"
            else:  # "any"
                if not matched:
                    recipient_status = "FAIL (wrong/missing)"
                    messages.append(
                        _stage(
                            config,
                            f"{spec.req_id}: deliverable '{target.title}' does not address expected recipient "
                            f"({' / '.join(spec.recipients)}) in its header/salutation.",
                        )
                    )
                else:
                    recipient_status = f"ok ({matched[0]})"

        for forbidden in spec.exclude_recipients:
            if _recipient_matches(forbidden, header_text):
                recipient_status = f"FAIL (forbidden: {forbidden})"
                messages.append(
                    _stage(
                        config,
                        f"{spec.req_id}: deliverable '{target.title}' addresses forbidden/wrong recipient '{forbidden}'.",
                    )
                )

        # --- 5. Hard check: key_results.csv numeric consistency & sign inversion ---
        kr_msgs = _check_key_results_consistency(spec, body_tex, plain_text, key_results, config)
        messages.extend(kr_msgs)
        numeric_status = "FAIL" if any(m.level == "fail" for m in kr_msgs) else (
            "WARN" if kr_msgs else "ok"
        )

        # Also check answer_text numbers from requirements.csv if provided
        if spec.answer_text:
            ans_nums = answer_numbers(spec.answer_text)
            norm_deliv = _normal_text(body_tex)
            if ans_nums and not any(value_in_text(n, norm_deliv) for n in ans_nums):
                messages.append(
                    CheckMessage(
                        "warn",
                        f"{spec.req_id}: none of the requirement answer numbers ({', '.join(ans_nums[:4])}) "
                        f"appear in deliverable '{target.title}'.",
                    )
                )

        # Body-evidence alignment advisory
        body_align_msgs = _check_body_evidence_alignment(spec, target, all_sections, plain_text, key_results)
        messages.extend(body_align_msgs)

        # --- 6. Readability & executive craft advisories (WARN only) ---
        readability_notes: list[str] = []

        display_eq_count = len(DELIVERABLE_DISPLAY_MATH_RE.findall(body_tex))
        if display_eq_count > 0:
            readability_notes.append(f"{display_eq_count} display eq(s)")
            messages.append(
                CheckMessage(
                    "warn",
                    f"{spec.req_id}: [readability] deliverable '{target.title}' contains {display_eq_count} "
                    f"displayed equation(s). Translate math into executive bottom-line decisions and tables.",
                )
            )

        sub_nums = _substantive_numbers(plain_text, body_tex)
        if len(sub_nums) < 2:
            readability_notes.append(f"only {len(sub_nums)} number(s)")
            messages.append(
                CheckMessage(
                    "warn",
                    f"{spec.req_id}: [readability] deliverable '{target.title}' carries fewer than 2 substantive "
                    f"numbers ({len(sub_nums)} found); anchor recommendations with concrete metrics.",
                )
            )

        if spec.kind == "memo":
            missing_fields = [f for f, pat in MEMO_FIELD_PATTERNS.items() if not pat.search(body_tex)]
            if missing_fields:
                readability_notes.append(f"missing memo fields: {', '.join(missing_fields)}")
                messages.append(
                    CheckMessage(
                        "warn",
                        f"{spec.req_id}: [readability] memo '{target.title}' is missing standard header field(s): "
                        f"{', '.join(missing_fields)}.",
                    )
                )
        elif spec.kind == "letter":
            if not SALUTATION_RE.search(plain_text[:900]):
                readability_notes.append("no salutation")
                messages.append(
                    CheckMessage(
                        "warn",
                        f"{spec.req_id}: [readability] letter '{target.title}' lacks a formal salutation ('Dear ...').",
                    )
                )
            if not SIGNOFF_RE.search(body_tex[-700:]):
                readability_notes.append("no sign-off")
                messages.append(
                    CheckMessage(
                        "warn",
                        f"{spec.req_id}: [readability] letter '{target.title}' lacks a formal sign-off / Team signature.",
                    )
                )

        if not ACTION_CUE_RE.search(plain_text):
            readability_notes.append("no action cues")
            messages.append(
                CheckMessage(
                    "warn",
                    f"{spec.req_id}: [readability] deliverable '{target.title}' has no explicit actionable "
                    f"recommendation or rollout trigger phrasing.",
                )
            )

        if not TRADEOFF_CUE_RE.search(plain_text):
            readability_notes.append("no risk/trade-off cues")
            messages.append(
                CheckMessage(
                    "warn",
                    f"{spec.req_id}: [readability] deliverable '{target.title}' does not state risks, "
                    f"trade-offs, or operating conditions/boundaries.",
                )
            )

        if EMPTY_PAGESTYLE_RE.search(body_tex):
            readability_notes.append("drops page header")
            messages.append(
                CheckMessage(
                    "warn",
                    f"{spec.req_id}: [readability] deliverable '{target.title}' uses \\thispagestyle{{empty}}, "
                    f"which suppresses the Team Control Number header required by COMAP.",
                )
            )

        audit_rows.append(
            DeliverableAuditRow(
                req_id=spec.req_id,
                kind=spec.kind,
                section_found=f"{target.number} {target.title}".strip(),
                pages_measured=pages_measured_str,
                page_limit=page_limit_str,
                recipient_status=recipient_status,
                numeric_status=numeric_status,
                readability_notes="; ".join(readability_notes) if readability_notes else "clean",
            )
        )

    if not any(m.level in {"fail", "warn"} for m in messages):
        messages.append(
            CheckMessage(
                "pass",
                f"All {len(specs)} required executive deliverable(s) passed prompt, page-limit, recipient, and numeric checks.",
            )
        )
    return DeliverableCheckResult(messages=messages, rows=audit_rows, specs_checked=len(specs))


def render_deliverable_markdown(result: DeliverableCheckResult) -> list[str]:
    lines = [
        f"- Status: {result.status}",
        f"- Deliverables checked: {result.specs_checked}",
        "",
    ]
    if result.rows:
        lines += [
            "| Req | Kind | Section | Pages | Limit | Recipient | Numeric SSOT | Readability |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for row in result.rows:
            lines.append(
                f"| {row.req_id} | {row.kind} | {row.section_found} | {row.pages_measured} | "
                f"{row.page_limit} | {row.recipient_status} | {row.numeric_status} | {row.readability_notes} |"
            )
        lines.append("")
    lines += ["## Messages", ""]
    lines.extend(f"- {m.level.upper()}: {m.message}" for m in result.messages)
    return lines


def write_deliverable_report(project_root: str | Path, config: WorkflowConfig) -> DeliverableCheckResult:
    result = run_deliverable_checks(project_root, config)
    reports_dir = resolve_project_path(project_root, config.workflow_reports_dir)
    write_markdown_report(
        reports_dir / "deliverable_report.md",
        "Executive Deliverable Report",
        render_deliverable_markdown(result),
    )
    return result
