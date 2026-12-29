#!/usr/bin/env python3
"""Measure the writing features of local MCM/ICM award papers before turning any into a rule.

Why this exists: the CUMCM Kit learned that a rule tuned on synthetic fixtures proves only
that it is implemented as intended, not that it is right. Award papers provide a comparison
sample. A warning still needs review against the original page. Several conventions also differ
between the two contests (MCM papers label every assumption with a "Justification", which
CUMCM award papers never do), so nothing is ported without being measured here first.

    python scripts/measure_award_corpus.py --root /path/to/o-papers --out reports/award_corpus_measurements.md
    python scripts/measure_award_corpus.py --root /path/to/o-papers --root-2026 /path/to/2026-o-papers

Only papers with a usable text layer are measured (>= 12 pages, >= 3000 words), from 2018
on. The report lists per-feature distributions (overall, 2018-2025 vs 2026, and per track A-F);
the Kit's thresholds cite it.
"""

from __future__ import annotations

import argparse
import csv
from collections import Counter
import os
import re
import statistics
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "MCM_Workflow_Automation_Kit"))

# The rules are imported from the Kit, never copied: a copied rule drifts, and a calibration
# of a drifted copy is worse than none.
from mcm_workflow_kit.paper_hygiene_checker import (  # noqa: E402
    DASHES,
    HEDGES,
    MACHINE_PHRASES,
    TEAM_FACING as KIT_TEAM_FACING,
    title_of,
)
from mcm_workflow_kit.pdf_text import page_texts, pdf_landscape_pages  # noqa: E402
from mcm_workflow_kit.paper_structure import first_model_entry, toc_entries  # noqa: E402
from mcm_workflow_kit.submission_checker import ai_report_start  # noqa: E402

# Diagnostics, not Kit rules. The CUMCM 2026 post-mortem found five countable features that
# set its paper apart from all 17 award papers: no contrast words, the fewest words that
# interpret a result, the most semicolons, the most self-limiting sentences, and a first
# question that began on page 11. These are the English counterparts, measured here so our
# own papers can be read against the corpus. None is a gate: a count like "but per 10k
# words" is satisfied mechanically the day it becomes a threshold.
CONTRAST = re.compile(
    r"\b(?:but|however|whereas|although|though|yet|nevertheless|nonetheless|instead|in contrast|"
    r"on the other hand|on the contrary|despite|surprisingly|unexpectedly|contrary to|rather than)\b",
    re.I,
)
REASONING = re.compile(
    r"\b(?:because|therefore|thus|hence|consequently|as a result|the reason|explains? why|"
    r"(?:this|which|that) (?:means|suggests|indicates|implies|shows|explains)|"
    r"we (?:find|found|observe|observed|conclude|infer|expect|expected|hypothesi[sz]e|conjecture)|"
    r"(?:indicat|suggest|impl|reveal|show)(?:s|es|ies|ed|ing)? that)\b",
    re.I,
)

WORD_RE = re.compile(r"[A-Za-z][A-Za-z'-]*")
ACRONYM_RE = re.compile(r"(?<![A-Za-z])[A-Z][A-Za-z0-9-]*[A-Z][A-Za-z0-9-]*(?![A-Za-z])")
NOT_METHOD_ACRONYMS = {
    "MCM", "ICM", "COMAP", "USA", "US", "UK", "UN", "EU", "GDP", "TEAM", "PAGE", "OF",
    "SUMMARY", "SHEET", "PROBLEM", "CHOSEN", "CONTROL", "NUMBER", "AI",
}
REPEAT = re.compile(r"\b([A-Za-z]{3,})\s+\1\b", re.I)
CAPTION = re.compile(r"^\s*(Figure|Fig\.|Table)\s*(\d+)\s*[:.]\s*(.*)$")
MS_RUNTIME, SOLVER, SCRIPT_NAME = (regex for _label, regex in MACHINE_PHRASES)
SNAKE = re.compile(r"(?<![A-Za-z0-9])[a-z][a-z0-9]*_[a-z0-9_]+(?![A-Za-z0-9])")


def classify(rel: str) -> tuple[int | None, str]:
    # "1995-2024/2019年/2020134.pdf" has one year component and a team number.
    years = re.findall(r"(?:^|/)(20\d\d)(?!\d|[-–]\d{4})", rel)
    letter = re.search(r"(?:^|/)(?:20\d\d)?([A-F])(?:/|\.pdf$)|_([A-F])_O", rel)
    problem = (letter[1] or letter[2]) if letter else "?"
    return (int(years[-1]) if years else None), problem


def percentile(values: list[float], q: float) -> float:
    if not values:
        return float("nan")
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round(q * (len(ordered) - 1))))
    return ordered[index]


def captions(pages: list[str]) -> list[str]:
    out = []
    for page in pages:
        lines = page.splitlines()
        for index, line in enumerate(lines):
            match = CAPTION.match(line)
            if not match or len(match.group(3)) < 3:
                continue
            text = match.group(3)
            for follow in lines[index + 1:index + 4]:
                if not follow.strip() or CAPTION.match(follow):
                    break
                if len(follow.strip()) < 40 or text.rstrip().endswith((".", ":")):
                    break
                text += " " + follow.strip()
            out.append(text.strip())
    return out


def section_between(text: str, start: str, stop: str) -> str:
    m = re.search(start, text, re.I)
    if not m:
        return ""
    rest = text[m.end():]
    n = re.search(stop, rest, re.I)
    return rest[: n.start()] if n else rest[:3000]


def bullets(block: str) -> int:
    return len(re.findall(r"(?m)^\s*(?:•|◦|▪|●|-\s|\(\d+\)|\d+\.\s|\d+\))", block))


def measure(pdf: Path) -> dict | None:
    pages = page_texts(pdf)
    words = WORD_RE.findall("\n".join(pages))
    if len(pages) < 12 or len(words) < 3000:
        return None
    refs_at = next((i for i, p in enumerate(pages) if re.search(r"(?m)^\s*(?:\d+\s*)?References\s*$", p) and i > 3), len(pages))
    body = pages[1:refs_at]
    per_page = [len(WORD_RE.findall(p)) for p in body]
    flat = " ".join(pages[:refs_at])
    n_words = len(WORD_RE.findall(flat)) or 1
    first = pages[0]
    summary = first
    kw = re.search(r"Key\s*words?\s*[:：]", summary, re.I)
    summary_body = summary[: kw.start()] if kw else summary
    acronyms = {a for a in ACRONYM_RE.findall(summary_body) if a.upper() not in NOT_METHOD_ACRONYMS and not a.isdigit()}
    # The 2026 ProbA draft claimed an LHS-Monte Carlo sensitivity analysis in the summary that
    # the body never showed. Every method acronym the summary names should reappear in the body.
    body_text = " ".join(pages[1:refs_at])
    missing_in_body = sorted(a for a in acronyms if not re.search(rf"(?<![A-Za-z]){re.escape(a)}(?![A-Za-z])", body_text))
    control = re.findall(r"\b(\d{7})\b", first[:2000])
    control_no = control[0] if control else ""
    header_hits = sum(1 for p in pages[1:refs_at] if control_no and control_no in "\n".join(p.splitlines()[:4]))
    strengths = section_between(flat, r"Strengths?\b", r"Weakness|Limitation|Improvement|Future|Conclusion|References")
    weakness = section_between(flat, r"Weakness(?:es)?\b|Limitations?\b", r"Improvement|Extension|Future|Conclusion|Letter|Memo|References|Promotion")
    caps = captions(pages[:refs_at])
    fig_caps = [c for c in caps if c]
    landscape = len(pdf_landscape_pages(pdf))
    title = title_of(first)
    first_model = first_model_entry(toc_entries(pdf))
    numbered = {"fig": set(), "tab": set()}
    for page in pages[:refs_at]:
        for line in page.splitlines():
            cap = CAPTION.match(line)
            if cap:
                numbered["fig" if cap.group(1).lower().startswith("fig") else "tab"].add(int(cap.group(2)))
    return {
        "first_model_page": first_model.page if first_model else None,
        "figures": len(numbered["fig"]),
        "tables": len(numbered["tab"]),
        "contrast_rate": 1e4 * len(CONTRAST.findall(flat)) / n_words,
        "reasoning_rate": 1e4 * len(REASONING.findall(flat)) / n_words,
        "semicolon_rate": 1e4 * flat.count(";") / n_words,
        "pages": len(pages),
        "counted": refs_at,
        "words": n_words,
        "median_words_page": statistics.median(per_page) if per_page else 0,
        "p75_words_page": percentile(per_page, 0.75),
        "summary_words": len(WORD_RE.findall(summary_body)),
        "summary_acronyms": len(acronyms),
        "summary_acronyms_missing": missing_in_body,
        "summary_numbers": len(re.findall(r"\d+(?:\.\d+)?%?", summary_body)),
        "keywords": bool(kw),
        "title": title,
        "title_words": len(WORD_RE.findall(title)),
        "title_colon": ":" in title,
        "title_dash": bool(DASHES.search(title)),
        "hedges": len(HEDGES.findall(flat)),
        "hedge_rate": 1e4 * len(HEDGES.findall(flat)) / n_words,
        "team_facing": [m.group(0) for _label, regex in KIT_TEAM_FACING for m in regex.finditer(flat)],
        "ms": len(MS_RUNTIME.findall(flat)),
        "scripts": SCRIPT_NAME.findall(flat)[:5],
        "snake": len(SNAKE.findall(flat)),
        "solver": len(SOLVER.findall(flat)),
        "repeats": len(REPEAT.findall(flat)),
        "captions": [len(WORD_RE.findall(c)) for c in fig_caps],
        "caption_multi": sum(1 for c in fig_caps if len(re.findall(r"[a-z)]\.\s+[A-Z]", c)) >= 1),
        "strength_items": bullets(strengths),
        "weakness_items": bullets(weakness),
        "control_header_share": header_hits / max(1, len(pages[1:refs_at])),
        "landscape_pages": landscape,
        "ai_report": ai_report_start(pages) is not None,
        "justification": len(re.findall(r"\bJustification\b", flat)),
    }


def rebuilt_candidates(base: Path, skipped: list[tuple[str, str]]):
    """Yield (path, control, track), preferring a finished, organized copy."""
    scans = {}
    for folder in sorted(base.iterdir()):
        track = re.search(r"美赛([A-F])题", folder.name)
        if track and folder.is_dir():
            for pdf in folder.glob("*.pdf"):
                scans[pdf.stem] = track[1]

    # Match by structure, independent of the translation or name of the collection.
    folders = [base] + sorted(d for d in base.iterdir() if d.is_dir())
    for folder in folders:
        for track in sorted(folder.iterdir()):
            if not track.is_dir() or not re.fullmatch(r"[A-F]题", track.name):
                continue
            for team in sorted(track.iterdir()):
                if not team.is_dir() or not re.fullmatch(r"\d{7}", team.name):
                    continue
                files = sorted(team.glob("*.pdf"), key=lambda f: ("可编辑" not in f.name, f.name))
                if not files:
                    skipped.append((team.name, "no finished PDF"))
                for pdf in files:
                    if re.search(r"源码|进行中|重建中|样页", pdf.name):
                        skipped.append((pdf.relative_to(base).as_posix(), "working file"))
                        continue
                    number = re.search(r"(?<!\d)\d{7}(?!\d)", pdf.name)
                    if number and number[0] != team.name:
                        skipped.append((pdf.name, "file/team mismatch"))
                        continue
                    yield pdf, team.name, track.name[0]

    legacy = base / "新生成后的文件夹"
    for pdf in sorted(legacy.rglob("*.pdf")):
        rel = pdf.relative_to(legacy).as_posix()
        if rel.count("/") > 1 or re.search(r"源码|进行中|重建中|样页", rel):
            skipped.append((rel, "working file"))
            continue
        team = re.search(r"(?<!\d)\d{7}(?!\d)", pdf.name)
        if not team or team[0] not in scans:
            skipped.append((rel, "unknown team/track"))
            continue
        yield pdf, team[0], scans[team[0]]


def papers_2026(base: Path) -> list[tuple[Path, str, str]]:
    """Inventory only. Measurement retries alternate copies if extraction fails."""
    if not base.is_dir():
        return []
    found = {}
    for pdf, team, track in rebuilt_candidates(base, []):
        found.setdefault(team, (pdf, team, track))
    return sorted(found.values(), key=lambda item: (item[2], item[1]))


def collect(root: Path, *, rebuilt: bool, min_year: int):
    rows, skipped = [], []
    seen = set()
    if rebuilt:
        candidates = rebuilt_candidates(root, skipped)
    else:
        candidates = ((pdf, "", "") for pdf in sorted(root.rglob("*.pdf")))
    for pdf, team, track in candidates:
        rel = pdf.relative_to(root).as_posix()
        if rebuilt:
            year = 2026
        else:
            if re.search(r"UMAP|翻译|解析|Problem_C|solutions|/(?:19|20)\d\d(?:MCM|ICM|mcm)", rel):
                skipped.append((rel, "excluded collection or commentary"))
                continue
            year, track = classify(root.name + "/" + rel)
            if year is None or year == 2026:
                skipped.append((rel, "unknown year or separate 2026 collection"))
                continue
            match = re.search(r"(?<!\d)\d{5,7}(?!\d)", pdf.stem)
            team = match[0] if match else ""
        if year < min_year:
            skipped.append((rel, "below minimum year"))
            continue
        if team and (year, team) in seen:
            skipped.append((rel, "duplicate team"))
            continue
        rec = measure(pdf)
        if rec is None:
            skipped.append((rel, "unreadable, <12 pages or <3000 English word matches"))
            continue
        if team:
            seen.add((year, team))
        label = f"2026_{track}_O/{team} (rebuilt)" if rebuilt else rel
        rows.append(dict(rec, rel=label, file=rel, year=year, problem=track))
    return rows, skipped


def dist(values: list[float]) -> str:
    if not values:
        return "n/a"
    return (f"min {min(values):.2f} · P25 {percentile(values, .25):.2f} · median {statistics.median(values):.2f}"
            f" · P75 {percentile(values, .75):.2f} · P90 {percentile(values, .9):.2f} · max {max(values):.2f}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=os.getenv("MCM_CORPUS_ROOT"),
                        help="Root directory of historical O papers (or set MCM_CORPUS_ROOT).")
    parser.add_argument("--out", default=str(REPO / "reports" / "award_corpus_measurements.md"))
    parser.add_argument("--min-year", type=int, default=2018)
    parser.add_argument("--compare", nargs="*", default=[], help="Extra PDFs (our own papers) measured the same way")
    parser.add_argument("--root-2026", default=os.getenv("MCM_CORPUS_2026_ROOT"),
                        help="Folder of rebuilt 2026 O papers (or set MCM_CORPUS_2026_ROOT). Supply the collection or its editable subfolder.")
    parser.add_argument("--audit", type=Path, help="Local CSV inventory including skipped paths and reasons.")
    args = parser.parse_args()
    rows, skipped = [], []
    empty = False
    for folder, rebuilt in ((args.root, False), (args.root_2026, True)):
        if not folder:
            continue
        root = Path(folder)
        if not root.is_dir():
            parser.error(f"Missing corpus folder: {root}")
        batch, rejected = collect(root, rebuilt=rebuilt, min_year=args.min_year)
        source = "rebuild" if rebuilt else "historical"
        skipped.extend((rel, source, reason) for rel, reason in rejected)
        if not batch:
            print(f"No usable papers under {root}. Previous report preserved.", file=sys.stderr)
            for rel, reason in rejected[:10]:
                print(f"{rel}: {reason}", file=sys.stderr)
            empty = True
        rows.extend(batch)
    if not rows and not empty:
        parser.error("Pass --root and/or --root-2026 or set the corpus environment variables.")
    if args.audit:
        if args.audit.resolve() == Path(args.out).resolve():
            parser.error("--audit and --out must be different paths")
        args.audit.parent.mkdir(parents=True, exist_ok=True)
        with args.audit.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["paper", "source", "state", "reason", "year", "track", "pages", "summary_words", "summary_numbers"])
            for r in rows:
                writer.writerow([r["file"], "rebuild" if r["year"] == 2026 else "historical", "used", "",
                                 r["year"], r["problem"], r["pages"], r["summary_words"], r["summary_numbers"]])
            for rel, source, reason in skipped:
                writer.writerow([rel, source, "skipped", reason, "", "", "", "", ""])
    if empty:
        return 1
    reasons = Counter(reason for _, _, reason in skipped)
    for reason, n in sorted(reasons.items()):
        print(f"Skipped {n}: {reason}", file=sys.stderr)

    def col(key):
        return [float(r[key]) for r in rows]

    all_caps = [c for r in rows for c in r["captions"]]
    ratio = [r["strength_items"] / r["weakness_items"] for r in rows if r["strength_items"] and r["weakness_items"]]
    # Keep the historical 40-page proxy for likely bundles for comparability.
    capped = [r for r in rows if r["year"] >= 2021 and r["pages"] <= 40]
    total_pages = [float(r["pages"]) for r in capped]
    first_model = [float(r["first_model_page"]) for r in rows if r["first_model_page"]]
    fig_density = [r["figures"] / r["counted"] for r in rows if r["figures"] and r["pages"] <= 40]
    lines = [
        "# MCM/ICM award corpus measurements",
        "",
        f"- PDF files measured: **{len(rows)}** (text layer usable, {args.min_year}+), "
        f"years {sorted({r['year'] for r in rows})}",
        f"- Generated by `scripts/measure_award_corpus.py`; rules in the Kit cite these numbers.",
        "",
        f"- {len(rows)} files passed the page and text filters. Skips: {dict(sorted(reasons.items()))}.",
        "- Counted here = pages before the first References page after p. 4. This differs from contest page accounting. Summary statistics match text before Keywords, including headers, labels and years. Caption detection can miss figures. Files over 40 pages may be bundles and are excluded only from single-paper length and figure-density summaries.",
        "",
        "| Feature | Distribution across papers |",
        "| --- | --- |",
        f"| Counted pages (to References) | {dist(col('counted'))} |",
        f"| Total PDF pages, 2021+ single papers (n={len(capped)}) | {dist(total_pages)}; "
        f"under 22: {sum(1 for p in total_pages if p < 22)}, exactly 25: {sum(1 for p in total_pages if p == 25)} |",
        f"| Page the first model section starts on (ToC readable in {len(first_model)}) | {dist(first_model)}; "
        f"P95 {percentile(first_model, .95):.0f}; after page 7: {sum(1 for p in first_model if p > 7)} |",
        f"| Numbered figures per counted page (captions found in {len(fig_density)}) | {dist(fig_density)}; "
        f"P10 {percentile(fig_density, .10):.2f}; under 0.60: {sum(1 for d in fig_density if d < 0.60)} |",
        f"| Contrast words per 10k (but, however, whereas, ...) | {dist(col('contrast_rate'))} |",
        f"| Reasoning words per 10k (because, therefore, this suggests, ...) | {dist(col('reasoning_rate'))} |",
        f"| Semicolons per 10k words | {dist(col('semicolon_rate'))} |",
        f"| Words per body page, median | {dist(col('median_words_page'))} |",
        f"| Words per body page, P75 | {dist(col('p75_words_page'))} |",
        f"| Summary words (before Keywords) | {dist(col('summary_words'))} |",
        f"| Distinct acronyms in summary | {dist(col('summary_acronyms'))} |",
        f"| Numbers in summary | {dist(col('summary_numbers'))} |",
        f"| Keywords line on page 1 | {sum(r['keywords'] for r in rows)}/{len(rows)} |",
        f"| Title words (title found in {sum(1 for r in rows if r['title'])}) | {dist([float(r['title_words']) for r in rows if r['title']])} |",
        f"| Title with colon / with dash | {sum(r['title_colon'] for r in rows if r['title'])} / {sum(r['title_dash'] for r in rows if r['title'])} |",
        f"| Hedges per 10k words | {dist(col('hedge_rate'))} |",
        f"| Papers with 0 hedges | {sum(1 for r in rows if r['hedges'] == 0)}/{len(rows)} |",
        f"| Caption words (all captions, n={len(all_caps)}) | {dist([float(c) for c in all_caps])} |",
        f"| Captions with 2+ sentences | {sum(r['caption_multi'] for r in rows)} of {len(all_caps)} |",
        f"| Captions over 40 / 60 words | {sum(1 for c in all_caps if c > 40)} / {sum(1 for c in all_caps if c > 60)} of {len(all_caps)}; P95 {percentile([float(c) for c in all_caps], .95):.0f} |",
        f"| Summaries with fewer than 3 numbers | {sum(1 for r in rows if r['summary_numbers'] < 3)}/{len(rows)} |",
        f"| Summary acronyms never used in the body | {sum(1 for r in rows if r['summary_acronyms_missing'])}/{len(rows)} papers: {[(r['rel'], r['summary_acronyms_missing']) for r in rows if r['summary_acronyms_missing']][:8]} |",
        f"| Papers with 5+ hedges and > 3 per 10k words | {sum(1 for r in rows if r['hedges'] >= 5 and r['hedge_rate'] > 3)}/{len(rows)} |",
        f"| Titles over 16 words (extraction-checked below) | {[r['title'] for r in rows if r['title_words'] > 16][:5]} |",
        f"| Title with a dash | {[r['title'] for r in rows if r['title_dash']]} |",
        f"| Strengths/weaknesses item ratio (n={len(ratio)}) | {dist(ratio)} |",
        f"| Papers with strength list >= 2x weakness list | {sum(1 for x in ratio if x >= 2)}/{len(ratio)} |",
        f"| Team-facing / tool traces | {sum(1 for r in rows if r['team_facing'])} papers: {[ (r['rel'], r['team_facing'][:3]) for r in rows if r['team_facing']][:5]} |",
        f"| Millisecond runtimes | {sum(1 for r in rows if r['ms'])} papers |",
        f"| Script file names (.py/.m/.R) | {sum(1 for r in rows if r['scripts'])} papers: {[r['scripts'] for r in rows if r['scripts']][:4]} |",
        f"| snake_case tokens per paper | {dist(col('snake'))} |",
        f"| Solver-parameter strings | {sum(1 for r in rows if r['solver'])} papers |",
        f"| Repeated words ('the the') per paper | {dist(col('repeats'))} |",
        f"| Landscape pages | {sum(1 for r in rows if r['landscape_pages'])} papers |",
        f"| Control number in page header (share of body pages) | {dist(col('control_header_share'))} |",
        f"| 'Justification' mentions per paper | {dist(col('justification'))} |",
        f"| AI report section | {sum(r['ai_report'] for r in rows)}/{len(rows)} |",
        "",
        "## 2026 against earlier years",
        "",
        "Medians. Historical text PDFs and 2026 editable reconstructions are distinct sources. "
        "Check original scans for typography, page breaks and transcription errors.",
        "",
        "| Feature | Historical | 2026 rebuilt |",
        "| --- | ---: | ---: |",
    ]
    old, new = [r for r in rows if r["year"] < 2026], [r for r in rows if r["year"] == 2026]

    def med(group: list[dict], key, fn=None) -> str:
        values = [fn(r) if fn else r[key] for r in group]
        values = [float(v) for v in values if v is not None]
        return f"{statistics.median(values):.2f} (n={len(values)})" if values else "n/a"

    for label, key, fn in (
        ("Summary words", "summary_words", None),
        ("Numbers in summary", "summary_numbers", None),
        ("Acronyms in summary", "summary_acronyms", None),
        ("Words per body page", "median_words_page", None),
        ("First model section page", "first_model_page", None),
        ("Numbered figures per counted page", None,
         lambda r: r["figures"] / r["counted"] if r["figures"] and r["pages"] <= 40 else None),
        ("Tables per paper", "tables", None),
        ("Contrast words per 10k", "contrast_rate", None),
        ("Reasoning words per 10k", "reasoning_rate", None),
        ("Semicolons per 10k", "semicolon_rate", None),
        ("AI report section (share)", None, lambda r: 1.0 if r["ai_report"] else 0.0),
    ):
        lines.append(f"| {label} | {med(old, key, fn)} | {med(new, key, fn)} |")
    lines += [
        "",
        "## Per track (A–F medians)",
        "",
        "| Track | n (2026) | Counted pp | First model p. | Figs/pp | Tables | Words/pp | Summary words | Summary nums |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for letter in ("A", "B", "C", "D", "E", "F"):
        grp = [r for r in rows if r["problem"] == letter]
        if not grp:
            continue
        n26 = sum(1 for r in grp if r["year"] == 2026)

        def m_short(key, fn=None) -> str:
            return med(grp, key, fn)
        lines.append(
            f"| {letter} | {len(grp)} ({n26}) | {m_short('counted')} | {m_short('first_model_page')} | "
            f"{m_short(None, lambda r: r['figures'] / r['counted'] if r['figures'] and r['pages'] <= 40 else None)} | "
            f"{m_short('tables')} | {m_short('median_words_page')} | {m_short('summary_words')} | "
            f"{m_short('summary_numbers')} |"
        )
    lines += [
        "",
        "## Per paper",
        "",
        "| Paper | Year | Prob | Counted pp | Words/pp (med) | Summary words | Acronyms | Hedges/10k | Title |",
        "| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for r in sorted(rows, key=lambda x: (x["year"], x["problem"], x["rel"])):
        lines.append(
            f"| {r['rel']} | {r['year']} | {r['problem']} | {r['counted']} | {r['median_words_page']:.0f} | "
            f"{r['summary_words']} | {r['summary_acronyms']} | {r['hedge_rate']:.2f} | {r['title'][:60]} |"
        )
    if args.compare:
        lines.extend(["", "## Comparison PDFs, excluded from the calibration sample", "",
                      "| Paper | Counted pp | Words/pp (med) | Words/pp (P75) | Summary words | Numbers | Hedges/10k | Title |",
                      "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |"])
        compared = []
        for extra in args.compare:
            rec = measure(Path(extra))
            if rec is None:
                lines.append(f"| {Path(extra).name} | (no usable text layer) |")
                continue
            name = Path(extra).parent.parent.name if Path(extra).name == "main.pdf" else Path(extra).stem
            compared.append((name, rec))
            lines.append(
                f"| {name} | {rec['counted']} | {rec['median_words_page']:.0f} | "
                f"{rec['p75_words_page']:.0f} | {rec['summary_words']} | {rec['summary_numbers']} | "
                f"{rec['hedge_rate']:.2f} | {rec['title'][:60]} |")
        lines.extend(["", "| Paper | Total pp | First model page | Figures/pp | Contrast/10k | Reasoning/10k | Semicolons/10k |",
                      "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for name, rec in compared:
            lines.append(
                f"| {name} | {rec['pages']} | {rec['first_model_page'] or 'n/a'} | "
                f"{rec['figures'] / max(1, rec['counted']):.2f} | {rec['contrast_rate']:.1f} | "
                f"{rec['reasoning_rate']:.1f} | {rec['semicolon_rate']:.1f} |")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:48]))
    if args.compare:
        print("\n".join(lines[-(2 * len(args.compare) + 8):]))
    print(f"\nwritten {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
