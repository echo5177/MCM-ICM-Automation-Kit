"""Submission integrity: what COMAP checks before a judge reads a word.

The 2026 Problem A entry this Kit grew out of was submitted with one control number on the
Summary Sheet and a different one in every page header. Its retrospective ranks that first
among the reasons for the result, ahead of every modelling issue: a judge who sees two team
numbers stops trusting the document. Nothing in the Kit checked it; the release checklist
only asked a human to tick "Summary and main report control numbers match".

COMAP's instructions (en: contest.comap.com, checked 2026-09-28 against the posted 2027
rules) that can be checked mechanically:

- "Each page of the solution must contain the team control number and the page number at
  the top of the page."
- "The solution must not contain any identifying information other than the team Control
  Number." (no student, advisor or institution names)
- "Papers must be typed in English, with a readable font of at least 12-point type."
- The Report on Use of AI goes "following the end of your report" and does not count toward
  the 25 pages.
- The PDF is named after the control number ("0000000.pdf") and "must be less than 25MB"
  (the "Procedures and Tips" article says 20MB; `max_pdf_mb` defaults to the smaller).

Calibrated on 112 O papers (2020+, `scripts/measure_award_corpus.py`): the Summary Sheet's
number appears on a median 100% of body pages (P10 94%); exactly one paper's summary number
differs from its headers (a one-digit typo); none shows a school name or an e-mail on page 1.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
import re

from .config import WorkflowConfig, resolve_project_path
from .pdf_text import page_texts, pdf_metadata
from .reporting import CheckMessage, status_from_messages, write_markdown_report
from .tex_source import read_tex_expanded


CONTROL_RE = re.compile(r"(?<!\d)(\d{7})(?!\d)")
# The official template ships 1111111; COMAP's file-name example is 0000000.pdf.
OFFICIAL_PLACEHOLDERS = {"1111111", "0000000"}
CONTROL_LABEL_RE = re.compile(r"Control\s*Number[^\d]{0,40}(\d{7})", re.I | re.S)
AI_REPORT_RE = re.compile(r"Report\s+on\s+(?:the\s+)?Use\s+of\s+AI", re.I)
# The line that opens the AI report. COMAP's title is "Report on Use of AI (Tools)"; the 26
# O papers of 2026 also use "A AI Use Report", "A Use of AI" (an appendix letter) and "Report
# of Use on AI". Only a line that is the heading and nothing else counts, so an F-problem
# sentence about the use of AI is not taken for the report.
AI_REPORT_HEADING_RE = re.compile(
    r"^\s*(?:(?:Appendix\s+)?[A-Z]\s*[.:]?\s+|\d+(?:\.\d+)*\.?\s+|Appendix\s*[:.]?\s+)?"
    r"(?:Report\s+(?:on|of)\s+(?:the\s+)?Use\s+(?:of|on)\s+(?:the\s+)?AI(?:\s+Tools?)?"
    r"|(?:The\s+)?Use\s+of\s+AI(?:\s+Tools?)?"
    r"|AI\s+(?:Tools?\s+)?(?:Use|Usage)(?:\s+Report)?"
    r"|Report\s+on\s+AI(?:\s+(?:Tools?|Use|Usage))?)\s*:?\s*$",
    re.I,
)
PAGE_HEADER_LINE_RE = re.compile(r"^\s*(?:Team\b|Page\s+\d|Control\s*Number|\d{7}\s*$|\d{1,2}\s*$)", re.I)
REFERENCES_RE = re.compile(r"(?m)^\s*(?:\d+\s*\.?\s*)?(?:References|Bibliography|Reference List)\s*$", re.I)
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[A-Za-z][\w.]*")
SCHOOL_RE = re.compile(r"\b(?:University|College|Institute of Technology|Polytechnic)\b")
DOCCLASS_RE = re.compile(r"\\documentclass\s*(?:\[([^\]]*)\])?\s*\{([^}]+)\}")
FONTSIZE_RE = re.compile(r"\\fontsize\s*\{\s*(\d+(?:\.\d+)?)\s*(?:pt)?\s*\}")
ASCII_TERM_RE = re.compile(r"^[A-Za-z0-9 ._'-]+$")
SUMMARY_HEAD_RE = re.compile(r"^\s*(?:Summary|Abstract)\s*$", re.I)


def _term_in_text(term: str, text: str) -> bool:
    """Match Latin/ASCII anonymity terms on word boundaries so 'Li' does not hit 'linear'."""
    cleaned = term.strip()
    if not cleaned:
        return False
    if ASCII_TERM_RE.match(cleaned):
        return bool(re.search(rf"(?<![A-Za-z0-9]){re.escape(cleaned)}(?![A-Za-z0-9])", text, re.I))
    return cleaned.lower() in text.lower()


def _page1_header_region(page: str) -> str:
    """Header / title / author area on page 1 above the Summary body (avoids problem-topic prose)."""
    lines = [ln for ln in page.splitlines() if ln.strip()]
    for idx, ln in enumerate(lines):
        if SUMMARY_HEAD_RE.match(ln):
            return "\n".join(lines[:idx])
    return "\n".join(lines[:10])


@dataclass(frozen=True)
class SubmissionResult:
    messages: list[CheckMessage]
    summary_number: str = ""
    header_number: str = ""
    counted_pages: int | None = None
    ai_report_start: int | None = None
    pages_missing_number: list[int] = field(default_factory=list)

    @property
    def status(self) -> str:
        return status_from_messages(self.messages)


def summary_control_number(first_page: str) -> str:
    labelled = CONTROL_LABEL_RE.search(first_page[:3000])
    if labelled:
        return labelled.group(1)
    found = CONTROL_RE.findall(first_page[:3000])
    return found[0] if found else ""


DOI_URL_RE = re.compile(
    r"https?://\S+|10\.\d{4,9}/\S+|zenodo(?:\\_|[\s._-])+\d+|\\(?:url|href)\{[^{}]*\}",
    re.I,
)


def header_control_number(pages: list[str]) -> str:
    """The number the page headers carry: the most common 7-digit number in the top lines."""
    top = Counter()
    for page in pages:
        head = DOI_URL_RE.sub(" ", "\n".join(line for line in page.splitlines()[:5]))
        top.update(set(CONTROL_RE.findall(head)))
    return top.most_common(1)[0][0] if top else ""


TOC_HEAD_RE = re.compile(r"(?m)^\s*(?:Table of )?Contents\s*$")
DOT_LEADER_RE = re.compile(r"(?:\.\s){5,}")
TOC_ENTRY_NUM_RE = re.compile(r"[A-Za-z]\s+\d{1,2}\s*$")


def is_toc_page(page: str) -> bool:
    """A table-of-contents page: a Contents heading or a column of dot leaders.

    The ToC lists "References" and "Report on Use of AI" on lines of their own. ProbA's ToC
    runs onto page 3, and taking that line as the References heading cut the body off after
    page 2.
    """
    return bool(TOC_HEAD_RE.search(page)) or len(DOT_LEADER_RE.findall(page)) >= 3


def _looks_like_toc_continuation(page: str) -> bool:
    """Detect a ToC overflow tail (e.g., entries spilling onto pages 3-4)."""
    if DOT_LEADER_RE.search(page):
        return True
    non_header = [
        ln.strip()
        for ln in page.splitlines()
        if ln.strip() and not PAGE_HEADER_LINE_RE.match(ln)
    ]
    if not non_header or len(non_header) > 30:
        return False
    numbered_count = sum(1 for ln in non_header if TOC_ENTRY_NUM_RE.search(ln))
    has_prose_sentence = any(len(ln) >= 60 and ln.endswith((".", "!", "?")) for ln in non_header)
    if len(non_header) <= 10:
        return numbered_count > 0 and not has_prose_sentence
    return numbered_count >= max(2, len(non_header) // 2) and not has_prose_sentence


def _toc_page_indices(pages: list[str]) -> set[int]:
    """0-based indices of all ToC pages, including sparse tail overflow pages."""
    toc: set[int] = set()
    for index, page in enumerate(pages):
        if index == 0:
            continue
        if is_toc_page(page):
            toc.add(index)
        elif (index - 1) in toc and _looks_like_toc_continuation(page):
            toc.add(index)
    return toc


def ai_report_location(pages: list[str]) -> tuple[int, bool] | None:
    """(1-based page, whether the report starts at the top of that page), or None.

    The report follows the references, so the first heading on or after the References page
    is taken; failing that, the last one anywhere. One 2026 O paper starts its AI report in the
    middle of the References page, and that page still counts toward the 25.
    """
    toc_pages = _toc_page_indices(pages)
    refs = references_start(pages)
    hits: list[tuple[int, bool]] = []
    for index, page in enumerate(pages):
        if index == 0 or index in toc_pages:
            continue
        lines = [line for line in page.splitlines() if line.strip()]
        for position, line in enumerate(lines):
            if AI_REPORT_HEADING_RE.match(line):
                at_top = all(PAGE_HEADER_LINE_RE.match(before) for before in lines[:position])
                hits.append((index + 1, at_top))
                break
    if not hits:
        return None
    after_refs = [hit for hit in hits if refs and hit[0] >= refs]
    return after_refs[0] if after_refs else hits[-1]


def ai_report_start(pages: list[str]) -> int | None:
    """1-based page where the Report on Use of AI begins (never the summary or the ToC)."""
    location = ai_report_location(pages)
    return location[0] if location else None


def pages_before_ai_report(pages: list[str]) -> int:
    """Pages that count toward the limit: everything before the AI report, including the page
    it starts on when it starts below other content."""
    location = ai_report_location(pages)
    if not location:
        return len(pages)
    page, at_top = location
    return page - 1 if at_top else page


def references_start(pages: list[str]) -> int | None:
    toc_pages = _toc_page_indices(pages)
    last_hit: int | None = None
    for index, page in enumerate(pages):
        if index == 0 or index in toc_pages:
            continue
        if REFERENCES_RE.search(page):
            last_hit = index + 1
    return last_hit


def check_control_numbers(pages: list[str], tex: str, config: WorkflowConfig,
                          counted: int) -> tuple[list[CheckMessage], str, str, list[int]]:
    messages: list[CheckMessage] = []
    summary = summary_control_number(pages[0]) if pages else ""
    body = pages[1:counted]
    header = header_control_number(body)
    if not summary:
        messages.append(CheckMessage(
            "fail", "No 7-digit team control number on the Summary Sheet (page 1)."))
        return messages, summary, header, []
    # The template's own placeholders are always checked: ProbA's config had emptied the list,
    # which silenced the warning instead of fixing the number.
    placeholders = set(config.team_control_number_placeholders) | OFFICIAL_PLACEHOLDERS
    if summary in placeholders:
        messages.append(CheckMessage(
            "fail" if config.is_final else "warn",
            f"The control number is still the template placeholder {summary}. Put the team's "
            f"real control number in \\Team (and team_control_number in the config).",
        ))
    if config.team_control_number and summary != config.team_control_number:
        messages.append(CheckMessage(
            "fail",
            f"Summary Sheet shows control number {summary}, the config says "
            f"{config.team_control_number}.",
        ))
    if header and header != summary:
        messages.append(CheckMessage(
            "fail",
            f"The Summary Sheet says {summary} but the page headers say {header}. Two team "
            f"numbers in one PDF read as a spliced or borrowed document; the 2026 ProbA "
            f"entry was submitted this way.",
        ))
    # Also check the AI report pages' headers: a mismatched control number there is still a splice defect.
    ai_pages = pages[counted:]
    ai_header = header_control_number(ai_pages) if ai_pages else ""
    if ai_header and ai_header != summary:
        messages.append(CheckMessage(
            "fail",
            f"The Summary Sheet says {summary} but the AI report header says {ai_header}. "
            f"Keep one team control number across every page of the PDF.",
        ))
    missing = [index + 2 for index, page in enumerate(body) if summary not in page]
    if header and header != summary:
        missing = []          # already reported as the mismatch; the pages carry the other number
    if body and missing:
        share = 1 - len(missing) / len(body)
        if share < 0.5:
            messages.append(CheckMessage(
                "fail",
                f"The control number is missing from {len(missing)} of {len(body)} counted pages. "
                f"COMAP: every page must carry the team control number and the page number at the "
                f"top (O papers: median 100% of pages).",
            ))
        elif missing:
            messages.append(CheckMessage(
                "warn",
                f"The control number is missing on page(s) {', '.join(map(str, missing[:10]))}"
                + (" ..." if len(missing) > 10 else "") + "; check their headers.",
            ))
    # Strip URLs and DOI tokens (e.g., 10.5281/zenodo.6405084 or Zenodo 6405084) before scanning for stray 7-digit team numbers.
    tex_clean = DOI_URL_RE.sub(" ", tex)
    pages_clean = [DOI_URL_RE.sub(" ", page) for page in pages]
    numbers_in_tex = sorted(set(CONTROL_RE.findall(tex_clean)))
    stray = [n for n in numbers_in_tex if n != summary and n not in placeholders]
    if stray and any(n in page for n in stray for page in pages_clean):
        messages.append(CheckMessage(
            "warn",
            f"Other 7-digit numbers also appear in the paper ({', '.join(stray[:4])}). If any is a "
            f"team number hard-coded somewhere (the AI report, a footer), use \\Team instead.",
        ))
    return messages, summary, header, missing


def check_page_roles(pages: list[str], config: WorkflowConfig) -> tuple[list[CheckMessage], int, int | None]:
    messages: list[CheckMessage] = []
    ai_start = ai_report_start(pages)
    refs = references_start(pages)
    counted = pages_before_ai_report(pages)
    if ai_start and refs and ai_start < refs:
        messages.append(CheckMessage(
            "fail",
            f"The Report on Use of AI starts on page {ai_start}, before the References (page "
            f"{refs}). COMAP: add it following the end of your report.",
        ))
    if ai_start:
        measured_ai = len(pages) - counted
        if measured_ai != config.ai_report_pages:
            messages.append(CheckMessage(
                "warn",
                f"The AI report runs {measured_ai} page(s) (pages {ai_start}-{len(pages)}) but "
                f"ai_report_pages is {config.ai_report_pages}; the page checks subtract the "
                f"configured value. Set it to {measured_ai}.",
            ))
    if counted > config.contest_page_limit:
        messages.append(CheckMessage(
            "fail",
            f"{counted} pages before the AI report, above the {config.contest_page_limit}-page "
            f"limit (it covers the Summary Sheet, contents, references, appendices and code). "
            f"Three of the 26 O papers of 2026 ran 26 pages by numbering their pages from after "
            f"the Summary Sheet; the rule counts the Summary Sheet, so do not rely on that.",
        ))
    return messages, counted, ai_start


def check_anonymity(pages: list[str], meta: dict[str, str], config: WorkflowConfig) -> list[CheckMessage]:
    messages: list[CheckMessage] = []
    text = "\n".join(pages)
    for term in (t.strip() for t in config.anonymity_terms):
        if term and _term_in_text(term, text):
            messages.append(CheckMessage(
                "fail", f"Identifying term '{term}' appears in the paper. Only the control number "
                        f"may identify the team."))
    for key in ("Author", "Title", "Subject", "Keywords"):
        value = meta.get(key, "")
        if value and any(t.strip() and _term_in_text(t, value) for t in config.anonymity_terms):
            messages.append(CheckMessage("fail", f"PDF property {key}='{value}' identifies the team."))
    if meta.get("Author"):
        messages.append(CheckMessage(
            "warn", f"PDF Author is set ('{meta['Author']}'). Clear it (\\hypersetup{{pdfauthor={{}}}}); "
                    f"Word and some LaTeX setups write the account name there."))
    # Built-in patterns only where a legitimate paper never has them: e-mail anywhere on page 1
    # or in page headers, and school names in page headers or the page-1 header/title block above
    # Summary (not Summary prose, which may legitimately discuss universities/colleges when the
    # problem itself is about higher education).
    exposed = []
    for index, page in enumerate(pages):
        lines = [ln for ln in page.splitlines() if ln.strip()]
        header_region = _page1_header_region(page) if index == 0 else "\n".join(lines[:2])
        email_region = page if index == 0 else header_region
        email_match = EMAIL_RE.search(email_region)
        if email_match:
            exposed.append(f"page {index + 1}: e-mail '{email_match.group(0)}'")
        school_match = SCHOOL_RE.search(header_region)
        if school_match:
            exposed.append(f"page {index + 1}: school name '{school_match.group(0)}'")
    if exposed:
        messages.append(CheckMessage(
            "fail", "Identifying details on the Summary Sheet or in a page header: "
                    + "; ".join(exposed[:4]) + ". (0 of 113 O papers show any.)"))
    return messages


def check_font_size(tex: str, pdf: Path | None = None) -> list[CheckMessage]:
    messages: list[CheckMessage] = []
    match = DOCCLASS_RE.search(tex)
    if match:
        options = match.group(1) or ""
        doc_class = match.group(2).strip().lower()
        sizes = [int(s) for s in re.findall(r"(\d+)\s*pt", options)]
        if sizes and min(sizes) < 12:
            messages.append(CheckMessage(
                "fail", f"\\documentclass uses {min(sizes)}pt. COMAP requires a font of at least "
                        f"12-point type."))
        elif not sizes and doc_class in {"article", "report", "book", "proc", "mcmthesis"}:
            messages.append(CheckMessage(
                "fail", f"\\documentclass{{{doc_class}}} omits a point-size option and defaults to "
                        f"10pt. COMAP requires at least 12-point type (\\documentclass[12pt]{{{doc_class}}})."))
    preamble = tex.split("\\begin{document}")[0]
    small = [float(s) for s in FONTSIZE_RE.findall(preamble) if float(s) < 12]
    if small:
        messages.append(CheckMessage(
            "warn", f"The preamble sets \\fontsize{{{small[0]:g}}}; body text must stay at 12pt or larger."))
    if not tex and pdf is not None and pdf.is_file():
        # Word-built PDF: inspect actual body-page font sizes via pypdf when available.
        try:
            from .flowchart_import import pdf_font_sizes
            sizes = pdf_font_sizes(pdf, page=3) or pdf_font_sizes(pdf, page=2)
            if len(sizes) >= 10:
                median_pt = sorted(sizes)[len(sizes) // 2]
                if median_pt < 11.2:
                    messages.append(CheckMessage(
                        "warn", f"Measured PDF body median font size is ~{median_pt:.1f}pt; "
                                f"COMAP requires at least 12-point type."))
        except Exception:  # noqa: BLE001 - best-effort check for non-TeX PDFs
            pass
    return messages


def check_file(pdf: Path, summary: str, config: WorkflowConfig, root: Path) -> list[CheckMessage]:
    messages: list[CheckMessage] = []
    size_mb = pdf.stat().st_size / (1024 * 1024)
    if size_mb >= config.max_pdf_mb:
        messages.append(CheckMessage(
            "fail", f"The PDF is {size_mb:.1f} MB; COMAP requires less than {config.max_pdf_mb:g} MB."))
    if config.submission_pdf:
        upload = resolve_project_path(root, config.submission_pdf)
        if not upload.is_file():
            messages.append(CheckMessage(
                "fail" if config.is_final else "warn", f"submission_pdf {config.submission_pdf} does not exist."))
        elif summary and upload.name != f"{summary}.pdf":
            messages.append(CheckMessage(
                "fail", f"The upload is named {upload.name}; COMAP asks for the control number as the "
                        f"file name ({summary}.pdf)."))
        elif upload.read_bytes() != pdf.read_bytes():
            messages.append(CheckMessage(
                "fail", f"{config.submission_pdf} is not the current {config.paper_pdf}; rebuild the upload."))
    elif config.is_final:
        placeholder = not summary or summary in OFFICIAL_PLACEHOLDERS \
            or summary in config.team_control_number_placeholders
        name = "<control number>.pdf" if placeholder else f"{summary}.pdf"
        messages.append(CheckMessage(
            "warn", f"Set submission_pdf to the file you will upload; COMAP wants it named {name}."))
    return messages


def run_submission_checks(project_root: str | Path, config: WorkflowConfig) -> SubmissionResult:
    root = Path(project_root).resolve()
    pdf = resolve_project_path(root, config.paper_pdf)
    tex_path = resolve_project_path(root, config.paper_tex)
    tex = read_tex_expanded(tex_path, root) if tex_path.is_file() else ""
    messages = check_font_size(tex, pdf if pdf.is_file() else None)
    if not pdf.is_file():
        messages.append(CheckMessage("warn", f"PDF not compiled yet: {config.paper_pdf}"))
        return SubmissionResult(messages=messages)
    pages = page_texts(pdf)
    if not pages:
        messages.append(CheckMessage(
            "fail", "The PDF has no extractable text layer; COMAP judges read it and this gate cannot."))
        return SubmissionResult(messages=messages)
    role_messages, counted, ai_start = check_page_roles(pages, config)
    number_messages, summary, header, missing = check_control_numbers(pages, tex, config, counted)
    messages += number_messages + role_messages
    messages += check_anonymity(pages, pdf_metadata(pdf), config)
    messages += check_file(pdf, summary, config, root)
    if not messages:
        messages.append(CheckMessage(
            "pass", f"Submission integrity checks passed (control number {summary} on every page, "
                    f"{counted} counted pages)."))
    return SubmissionResult(messages=messages, summary_number=summary, header_number=header,
                            counted_pages=counted, ai_report_start=ai_start,
                            pages_missing_number=missing)


def render_submission_markdown(result: SubmissionResult) -> list[str]:
    lines = [
        f"- Status: {result.status}",
        f"- Summary Sheet control number: {result.summary_number or '(none)'}",
        f"- Page-header control number: {result.header_number or '(none)'}",
        f"- Pages before the AI report: {result.counted_pages if result.counted_pages is not None else 'unknown'}",
        f"- AI report starts on page: {result.ai_report_start or '(not found)'}",
        "",
        "## Messages",
        "",
    ]
    lines.extend(f"- {m.level.upper()}: {m.message}" for m in result.messages)
    lines.extend([
        "",
        "## Before uploading (COMAP)",
        "",
        "- One PDF, named `<control number>.pdf`, under 20 MB (instructions: 25; tips: 20); no code or data files attached.",
        "- Control number and page number at the top of every page; no names, advisor or school.",
        "- Report on Use of AI after the references; it does not count toward the 25 pages.",
    ])
    return lines


def write_submission_report(project_root: str | Path, config: WorkflowConfig) -> SubmissionResult:
    result = run_submission_checks(project_root, config)
    reports_dir = resolve_project_path(project_root, config.workflow_reports_dir)
    write_markdown_report(
        reports_dir / "submission_report.md",
        "Submission Integrity Report",
        render_submission_markdown(result),
    )
    return result
