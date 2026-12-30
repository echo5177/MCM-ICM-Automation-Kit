# Award Patterns — What O-Award Papers Actually Do (Empirical SSOT)

This file is the **single source of truth** for empirical measurements across recent Outstanding (O) papers. Other reference files cite this file rather than duplicating statistics. Re-run `scripts/measure_award_corpus.py` (which writes `reports/award_corpus_measurements.md`) before changing any gate threshold.

---

## 1. Evidence Base

See [the replay audit](../../reports/corpus_replay.md) for extraction limits, historical bundles, 2026 scan checks, track denominators and two H comparisons. Use the original scans for visual judgments. Treat the median as a description of this collection, never a requirement.

1. **Automated corpus measurement (`reports/award_corpus_measurements.md`):** **188 files from the Outstanding collection** with usable text layers across **2018–2026** (147 historical PDFs, including bundles from 2018–2025 plus **41 rebuilt 2026 O papers** spanning all six tracks A–F).
2. **Deep page-by-page qualitative & equation/figure audits:**
   - All **41 rebuilt 2026 O papers** across Track A (6), Track B (6), Track C (19), Track D (3), Track E (3), and Track F (4) — including `.tex` equations, rendered PNG figures, executive letters/memos, and AI Use Reports.
   - Six historical O papers audited page by page (`2500759`, `2501869`, `2503389`, `2300336`, `2300348`, `2305794`) plus 2023 Track A contrast (`2316994`).

---

## 2. Corpus-Wide Measurements (188 O Papers, 2018–2026)

| Feature | Observed Distribution (O Corpus) | Practical Implication |
| --- | --- | --- |
| **Total PDF pages** (2021+ single papers, $n=111$) | min 22 · P25 25 · **median 25** · P75 26 · P90 27 · max 35 (`0` under 22; `54/111` exactly 25) | Fill the counted page limit by developing thin answers, never by inventing unrequested topics |
| **Counted pages** (to References, $n=188$) | min 17 · P25 22 · **median 23** · P75 24 · P90 25 | Leave room for References & required deliverables inside the counted allowance |
| **First model section starts on** (ToC readable, $n=147$) | min 1 · P25 4 · **median 5** · P75 6 · P90 7 · max 9 (only `6/147` after p. 7) | Keep framing, assumptions, and notation crisp (`mcm_format_checker` warns past p. 7) |
| **Numbered figures per counted page** ($n=156$) | min 0.04 · P10 0.28 · P25 0.42 · **median 0.58** · P75 0.71 · P90 0.83 · max 1.18 (`83/156` under 0.60) | Kit warns below **0.30** — add figures for evidence, never filler |
| **Words per body page** (paper median, $n=188$) | min 164 · P25 252 · **median 288** · P75 331 · P90 372 · max 484 | Let equations, figures, and tables carry weight; avoid walls of prose |
| **Title length & style** ($n=131$) | min 3 · P25 6 · **median 9** · P75 12 · P90 14 words; `61` use a colon, `1` uses a dash (epigraph) | Concise metaphor or method + object; no dashed double titles |
| **Summary Sheet** ($n=188$) | **median 461 words** (P25 400, P75 510), **median 14 numbers** (P25 9, P75 21; only `4/188` under 3), **median 3 acronyms**; Keywords line in `157/188` (83.5%) | Hard quantitative answers on Page 1, not method lists |
| **Caption length** ($n=3,011$ captions) | P25 4 · **median 7** · P75 15 · P90 45 words; `16.8%` use 2+ sentences; `12.7%` exceed 40 words | Short descriptive title or crisp 1-line takeaway; full interpretation goes in prose |
| **Defensive hedges** ($n=188$) | `145/188` (77%) use **0 hedges**; `0/188` have $\ge 5$ hedges and $> 3$ per 10k words | State each limitation once in Evaluation, not apologetically throughout prose |
| **Control number in page header** | P25 94% · **median 100%** of body pages | Mandatory COMAP rule (`submission_checker` enforces) |
| **Landscape pages** | **0 / 188** papers | Never rotate pages to landscape (`paper_hygiene_checker` warns) |
| **Team-facing / tool traces** | **0 / 188** papers (only 1 had a `.py` filename, 1 ms runtime, 1 solver string) | Zero tolerance (`paper_hygiene_checker` fails on team/tool traces) |

### 2018–2025 vs. 2026 Cohort Shift

Comparing 147 pre-2026 O papers against all **41 rebuilt 2026 O papers** (medians):

| Feature | 2018–2025 ($n=147$) | 2026 ($n=41$) | What Changed |
| --- | ---: | ---: | --- |
| Summary words | 475 | **394** | Tighter, punchier executive phrasing on Page 1 |
| Numbers in summary | 14 | **18** | Denser quantitative evidence directly on the Summary Sheet |
| Acronyms in summary | 3 | **6** | More named composite frameworks & standard metrics |
| Words per body page | 298 | **265** | Slightly denser visual/equation layout |
| First model section page | 4 ($n=109$) | **6** ($n=38$) | Richer Problem Restatement, "Our Work" visual roadmap, and forensic data/physics prep |
| Numbered figures / counted page | 0.61 ($n=116$) | **0.53** ($n=40$) | Quality and multi-panel density over raw figure count |
| Tables per paper | 4 | **5** | More structured parameter, counterfactual, and ablation tables |
| AI report section present | 0 / 147 (0%) | **40 / 41 (97.6%)** | Transparent, bounded AI disclosure is now near-universal among O winners |

Beyond layout metrics, deep reading of 2023 vs. 2026 papers reveals a sharp **rigor jump**: uncalibrated textbook ODEs, subjective AHP weights, and qualitative "from the figure it is robust" claims that still won O in 2023 have disappeared from the 2026 O cohort. In 2026, O winners pair explicit mechanistic/inverse/OR engines with real open datasets (or triangulated engineering specs), quantitative uncertainty/regime-shift sensitivity, and disciplined limitations.

### Per-Track Medians (Tracks A–F, $n=182$ Track-Labeled Papers)

| Track | n (2026) | Counted pp | First model p. | Figs/pp | Tables | Words/pp | Summary words | Summary nums |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **A** | 31 (6) | 23.0 | 4.0 | **0.69** | 4.0 | 279 | 474 | 13.0 |
| **B** | 24 (6) | 23.0 | 5.0 | 0.52 | 3.5 | 290 | 492 | **19.5** |
| **C** | 50 (19) | 24.0 | 5.0 | **0.64** | **5.0** | 279 | 442 | 16.0 |
| **D** | 28 (3) | 22.0 | 4.0 | 0.57 | 4.0 | 296 | 465 | 11.0 |
| **E** | 24 (3) | 23.0 | 5.0 | 0.47 | 4.0 | 285 | 461 | **17.5** |
| **F** | 25 (4) | 24.0 | 5.0 | 0.49 | 3.0 | **322** | 461 | 10.0 |

---

## 3. The Invariant Section Skeleton

Wording varies across O papers; the **functional order** is remarkably stable:

1. **Summary Sheet** (standalone Page 1, counted) + **Table of Contents** (Page 2, counted; continuous physical page numbering — never reset after ToC).
2. **Introduction**
   - *Problem Background* (brief context — never copy-paste the prompt).
   - **Restatement of the Problem** — restates every sub-task in the team's own words.
   - *Literature Overview* (optional; brief, directly motivates model choices).
   - **Our Work** — bulleted summary of tasks/methods/answers paired with a **full-width workflow architecture diagram** on pp. 3–4 (present in virtually every 2026 O paper).
3. **Assumptions and Justifications** — every assumption carries an explicit rationale and links forward to where it is used.
4. **Notation** — a dedicated symbol table with units (grouped by module when large).
5. **Data Auditing & Preprocessing** (whenever a dataset ships, or a Parameter & Evidence Table when no dataset ships).
6. **One self-contained model section per sub-problem**, opening with *what the task turns on* and **Reasons for Model Selection** (why this architecture over simpler and heavier alternatives).
7. **Sensitivity Analysis & Robustness** — a dedicated section discovering named regime shifts, knee points, or error boundaries, ending in a consequence or limitation.
8. **Model Evaluation / Strengths, Weaknesses & Extensions** — specific engineering/structural boundaries and concrete mitigations (never generic apologies).
9. **Executive Letter / Memorandum / Policy Brief** whenever requested by the prompt (a graded deliverable, never filler).
10. **References**, followed by the **Report on Use of AI** (outside the counted page limit under current COMAP rules; always confirm via `reports/rules_snapshot.md`).

---

## 4. Figure Density Reconciled

- **Embedded images vs. numbered figures:** Individual subfigures/logos inflate raw image counts (`0.60–1.27` images/page in the 6 hand-counted papers), whereas LaTeX `\begin{figure}` environments count multi-panel figures once.
- **On 156 O papers by numbered figures:** P10 is **0.28**, P25 is **0.42**, and median is **0.58** per counted page — **83 of 156 O papers fall below 0.60**. The Kit therefore warns below **0.30**, never to demand filler, only to ask whether key results are stated solely in words.
- **Analytical minimalism can still win O:** In 2026 Track D, team `2631725` won Outstanding with **only 3 figures** because its closed-form Kuhn–Tucker pricing theorem, exact regime-switch tables, and honest empirical rigor carried the full argument. Let evidence density, not figure count, drive visual planning (see `figure_standards.md` and `chart_types.md`).

---

## 5. Summary Sheet & Sensitivity Patterns

### Summary Sheet Anatomy
- Official three-column header (`Problem Chosen` / `<Year> MCM/ICM Summary Sheet` / `Team Control Number`), paper title, then centered **Summary**.
- Task-mapped narrative (`For Task 1 ... For Task 2 ... Finally ...`), each paragraph stating **what the task turns on**, the **method in a clause**, and **bolded quantitative results with units** (median 18 numbers in 2026 O papers).
- Optional umbrella framework name (common, never a substitute for answers).
- One concise limitation stated once; **Keywords** line at the bottom (including the domain object, not only method names).

### Sensitivity Analysis Pattern
O papers do **not** stop at "we perturbed $\pm 10\%$ and the model is robust." Every strong sensitivity subsection:
1. names the parameter(s) and **why that perturbation range is physically/operationally meaningful**;
2. displays a figure (Tornado, Sobol, dual-regime panel, 2D phase heatmap, or MC envelope) exposing interactions or tipping points;
3. interprets *why* sensitivity is large or small mechanistically;
4. ends in a **concrete operational consequence or model boundary** (what a decision-maker must buffer or monitor).

---

## 6. Real 96-Hour Rush Glitches Caught Even in 2026 O Papers

Full-text inspection of the 41 rebuilt 2026 O papers revealed recurring last-hour defects that judges forgave only because the core modeling was exceptional. The Kit's deterministic gates exist specifically to beat even this bar:

- **Summary–Body–Conclusion–Memo number drift:** Stale draft percentages surviving in Conclusions or Memos (`2604153`, `2603456`), Summary claims missing from the body (`2618526`), or figure curves contradicting body prose (`2615887`, `2631666`). *Defense:* `result_checker`, single JSON/CSV results ledger, and `scripts/export_ledger_tables.py`.
- **Unit & order-of-magnitude slips:** Electricity priced at `$3/kWh` (`2603456`), missing `3600` s/h factor (`2612473`), or decimal-shift cost typos (`2605749`). *Defense:* `param_ledger.csv` + Verifier pass sanity table.
- **Data-pipeline join & placeholder bugs:** Substring-join mismatch (`"Seth Curry"` inheriting Stephen Curry's score) and `"Team Totals"` plotted as a player (`2615887`); leftover `"team xxx"` (`2625185`), duplicate captions (`2600475`, `2610917`), unedited diagram template labels (`2603456`), and copy-pasted COMAP sample AI-report prompts (`2604045`). *Defense:* `data_auditor`, `paper_hygiene_checker`, `submission_checker`, and full contact-sheet Visual QA.

Related: `problem_playbook.md` (track-specific A–F playbooks), `paper_standards.md` (layout & drafting rules), `figure_standards.md` (visual hierarchy & composition).
