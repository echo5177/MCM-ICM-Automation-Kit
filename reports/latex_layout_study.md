# LaTeX Layout & Table Component Study: 6 Original 2025 O-Award PDFs (A–F) & Same-Content Benchmarks (Issue #9)

- **Branch**: `feat/latex-layout-components` (from `main` `96216f3`)
- **Date**: `2026-12-28`
- **Scope**: Page-level visual audit of 6 **original** (non-rebuilt) 2025 MCM/ICM Outstanding Winner PDFs (one per Track A–F), controlled 3-prototype same-content 2025 C layout experiment, default vs. optional component selection, and validation on a fresh scaffold plus Issue #5's 2026 A & B ledgers.

---

## 1. Original 2025 O-Award PDF Page-Level Audit (Tracks A–F)

All 6 papers are original scanned/submitted COMAP 2025 Outstanding Winner PDFs archived in `Jackksonns/MCM-ICM-Outstanding-Papers` (referenced by team number, page numbers, and public URL per repository policy):

| Track | Team # | Pages | Source Link | Key Pages Audited | Observed Layout Strengths & Reading Problem Solved | Weaknesses Avoided in Our Kit |
| --- | --- | ---: | --- | --- | --- | --- |
| **A** | `2500836` | 25 | [2025/A/2500836.pdf](https://github.com/Jackksonns/MCM-ICM-Outstanding-Papers/blob/main/2025/A/2500836.pdf) | p. 2 (ToC), p. 5 (`Table 1` Notation), p. 7 (PSO steps + `Table 2`), p. 10 (`Table 4`), p. 17 (`Table 6`) | Crisp `Team # ...` / `Page X of 25` top rule; clean 3-line `booktabs` notation & fitted-parameter tables; indented `Step 1..5` procedure blocks make solver flow scannable without box clutter. | `Table 1` footnote detaches slightly from table block -> solved via `threeparttable`. |
| **B** | `2501687` | 25 | [2025/B/2501687.pdf](https://github.com/Jackksonns/MCM-ICM-Outstanding-Papers/blob/main/2025/B/2501687.pdf) | p. 1 (Summary), p. 6 (`Table 1` Notation), p. 15 (`Fig. 10`), p. 25 (`MEMORANDUM`) | Clean single-column classic spacing; dedicated standalone 1-page `MEMORANDUM` with `To / From / Subject / Date` header on p. 25. | Resetting page count after Summary (`Page X of 24` on a 25-page PDF); embedding raw screenshot of PSO table on p. 15 -> solved via continuous physical numbering & `export_ledger_tables.py`. |
| **C** | `2500759` | 26 (25+1 AI) | [2025/C/2500759.pdf](https://github.com/Jackksonns/MCM-ICM-Outstanding-Papers/blob/main/2025/C/2500759.pdf) | p. 11 (`Table 2` Top-20 CI), p. 19 (`Table 4` DID CI + bold lead-ins), p. 22 (`Table 5` grouped metrics), p. 26 (AI Report) | **Gold standard for grouped & interval tables**: paired 2-column Top-20 table with grouped `Gold`/`Total` headers (p. 11); `\multicolumn` + `\cmidrule` `Training`/`Test` split (p. 22); clean bracketed `[low, high]` CIs & bold `(1) Insight:` lead-ins instead of heavy boxes. | Minor dense caption wraps on multi-line titles -> solved via `microtype` + `width=0.88\textwidth`. |
| **D** | `2504188` | 26 (25+1 AI) | [2025/D/2504188.pdf](https://github.com/Jackksonns/MCM-ICM-Outstanding-Papers/blob/main/2025/D/2504188.pdf) | p. 5 (`Table 1`), p. 8 (`Table 2`), p. 11 (`Algorithm 1`), p. 17 (`Table 3`), p. 25 (`MEMO`) | **Gold standard for compact pseudocode**: 3-rule `booktabs`-style `Algorithm 1` (`Input/Output`, numbered lines `1..14`, bold `for/if/return`) on p. 11; clean framed 1-page `MEMO` on p. 25. | Wide 5-column lat/lon table on p. 17 sits tight against margins -> solved via conditional `\resizebox` & `siunitx`. |
| **E** | `2502355` | 26 | [2025/E/2502355.pdf](https://github.com/Jackksonns/MCM-ICM-Outstanding-Papers/blob/main/2025/E/2502355.pdf) | pp. 16–20 (`Tables 2–5`), p. 21 (`Table 6` multi-row evaluation), p. 26 (`Dear Farmer` letter) | **Gold standard for hierarchical indicator tables**: `\multirow` grouped `Target layer | Standard layer | Indicator | Unit | Index` with `Note:` directly under `\bottomrule` (p. 21); tight 4-column comparison tables (pp. 16–20). | Unwrapped multi-word headers slightly cramp columns -> solved via `\tabcolsep` + `>{\raggedright\arraybackslash}p{...}`. |
| **F** | `2504223` | 25 | [2025/F/2504223.pdf](https://github.com/Jackksonns/MCM-ICM-Outstanding-Papers/blob/main/2025/F/2504223.pdf) | p. 8 (`Table 2` EM Algorithm), p. 12 (`Table 3` 60-country table), pp. 17–18 (CI + forest), p. 20 (`Table 4` Fit Test), p. 25 (`MEMO`) | Clean 3-rule EM algorithm (p. 8); `OR (95% CI)` paired beside forest plots (pp. 17–18); `Fit Test Index | Standard | Result | Evaluation` summary (p. 20); crisp 1-page `MEMO` (p. 25). | Dense wrapped text cells in `Table 3` (p. 12) benefit from `raggedright` + `longtable` headers when spanning pages. |

---

## 2. Same-Content 2025 C 3-Prototype Experiment

We fixed an identical 2025 MCM Problem C (Los Angeles 2028 Olympic Medal Tables) test payload covering all 8 stress elements — long section/caption titles, wide 8-column projection table, 28-row cross-page NOC ledger, 95% prediction intervals, 4-rung model ladder, bootstrap algorithm steps, dual vector subfigures, and a headline takeaway — and compiled three layouts with `pdflatex`:

| Prototype | Design Summary | Pages | `! ` Errors | `Overfull \hbox` (max) | Visual & Blind-Scan Assessment | Verdict |
| --- | --- | ---: | ---: | --- | --- | --- |
| **Proto A** (`baseline`) | Previous `paper_main.template.tex` (plain `booktabs`, no `microtype`/`siunitx`/`longtable`/`subcaption`/`algpseudocode`) | 3 | 0 | **1 (`39.6 pt`)** | Wide table visibly spills past right margin; long subsection title hyphenates awkwardly (`Specifica-tion`); 28-row table cannot split cleanly across pages; plain numbered list blurs algorithm inputs/outputs. | Retired |
| **Proto B** (`o_academic`) | `microtype` + `titlesec` (`NavyAccent`) + `booktabs`/`tabularx`/`multirow`/`threeparttable`/`longtable`/`siunitx` + `subcaption` + ruled `algorithm`/`algpseudocode` + open left-bar `keytakeaway` | 3 | 0 | **0 (`0.0 pt`)** | **Fastest lookup (< 1 s)** for winning model (`4.11`, `−39.9%`) thanks to grouped `\multicolumn`/`\cmidrule`, decimal alignment, and bold kept row; zero margin overflow; clean page-2 `Continued on next page` + repeated header on page 3; zero AI-box clutter. | **Selected Default** |
| **Proto C** (`dense_boxed`) | Heavy rounded dark-blue `tcolorbox` cards + vertical grid lines (`|`) + alternating `\rowcolor` + `\linespread{0.96}` | 2 | 0 | **1 (`58.5 pt`)** | Vertical rules + wide headers overflow by `58.5 pt`; dark rounded frames visually overpower the numbers and look strongly AI-generated; cramped vertical rhythm hurts skimming. | Rejected |

### 2b. Clean-Context Blind Subagent Audit (Shuffled Order `X / Y / Z`)

To eliminate author confirmation bias and verify whether a **clean-context Layout Auditor subagent** can reliably catch visual/table defects after compilation, we scrambled the rendered PNGs into neutral labels (`Sample X` = Proto C, `Sample Y` = Proto B, `Sample Z` = Proto A) and invoked an independent clean-context subagent with zero prior history to inspect all 8 pages and run a 2-query judge lookup test (winning Total RMSE + % gain; France 2028 Total 95% PI):

| Blind Label | Actual Prototype | Blind Rank | Scannability Score | Real Defects Independently Caught by Clean-Context Subagent |
| --- | --- | :---: | :---: | --- |
| **Sample Y** | **Proto B** (Selected Default) | **#1 Best** | **4.5 / 5** | **0 margin overflows**; verified clean `longtable` split across pp. 2–3 with repeated 2-tier grouped headers & `Continued on next page`; praised bolded winning row, ruled pseudocode, non-hyphenated titles, and restrained left-bar `Key Finding`. Even caught 2 micro-polish items (ASCII `-8.2` in `Δ` column; slight subheader offset in `Table 2`). |
| **Sample Z** | **Proto A** (Old Baseline) | **#2 Middle** | **3.0 / 5** | Caught Table 1 right-margin overflow, awkward `Specifica-tion` orphan break, missing `(a)`/`(b)` subfigure labels, 65%-empty isolated float page on p. 2, and non-splitting `tabular`. |
| **Sample X** | **Proto C** (Dense Boxed) | **#3 Worst** | **2.0 / 5** | Caught severe Table 1 overflow, ambiguous ungrouped duplicate `95% PI` columns (risk of misreading Gold vs. Total PI), awkward hyphenation, and heavy AI-template navy `tcolorbox` clutter. |

**Takeaway:** The blind subagent achieved **100% defect recall** on margin overflows, ambiguous headers, missing subfigure labels, and box clutter, and ranked Proto B #1 decisively. Accordingly, the 5-point **Post-Compile Clean-Context Layout Audit Prompt** has been codified in `skill/references/paper_standards.md` (Section 2b).

---

## 3. Selected Default Layout vs. Optional Modular Components

1. **Always-On Defaults in `templates/paper_main.template.tex`**:
   - `microtype` (protrusion/expansion -> eliminates overfull hboxes and ugly breaks)
   - `titlesec` (clean `NavyAccent` `\section` + compact spacing) & `[titles]{tocloft}` + `\tocloftpagestyle{fancy}` (preserves Page 2 `Team \Team` header)
   - `enumitem` (`nosep, leftmargin=1.5em`)
   - `booktabs`, `tabularx`, `multirow`, `longtable`, `threeparttable`, `siunitx` (`detect-all, group-separator={,}, group-minimum-digits=4`), `subcaption`
   - All existing COMAP invariants preserved: `12pt`, US Letter margins, continuous physical page numbering from Page 1, `hidelinks` + empty `/Author` metadata, tuned float fractions, post-References AI Use Report.
2. **Optional Modular Components (use only when they clarify the argument)**:
   - `algorithm` + `algpseudocode` (ruled 3-line pseudocode)
   - `keytakeaway` (`tcolorbox` `blanker` + `borderline west={2.2pt}`, breakable, zero 4-sided card box)
   - `longtable` cross-page ledger with `\endfirsthead` / `\endhead` / `\endfoot` / `\endlastfoot`
   - Dual-panel `subfigure` blocks with independent panel labels (`Fig. 1a`, `Fig. 1b`).
3. **Upgraded `scripts/export_ledger_tables.py`**:
   - Grouped `\multicolumn` + `\cmidrule` headers (`Parameter | Specification | Provenance` and `Specification | Evaluation`) + `threeparttable` notes + math-mode minus signs (`$-12.6\%$`) + bold kept rungs.
   - Automatic cross-page `longtable` switch when row count $\ge 18$ (`--longtable-threshold 18` or `--longtable`), using wrapped `>{\raggedright\arraybackslash}p{...}` columns at `\footnotesize` so wide units/source IDs never overflow.
   - Standard floating tables wrapped in conditional `\resizebox{\ifdim\width>\linewidth\linewidth\else\width\fi}{!}{...}`.

---

## 4. Validation on Fresh Scaffold & Issue #5 Track A / B Ledgers

| Validation Target | Pages | Export Mode | `! ` Errors | Notes |
| --- | ---: | --- | ---: | --- |
| **Fresh `new_problem.py` Scaffold** (`Simulation_2027MCM-ICM_LayoutSmoke`) | 5 | Starter template | **0** | `Overfull \hbox = 0 (0.0 pt)`, `Team 1111111` header intact on Page 2 ToC, empty `/Author` metadata. |
| **Issue #5 Track A Ledgers** (14 params, 9 rungs) | 6 | Standard grouped `threeparttable` | **0** | All 14 parameters & 9 rungs exported with grouped headers, math-mode `%` deltas, and clean compilation. |
| **Issue #5 Track B Ledgers** (19 params, 12 rungs) | 7 | Auto `longtable` (params) + `threeparttable` (ladder) | **0** | 19-row Track B parameter ledger automatically switched to cross-page `longtable` with repeated headers & `Continued on next page`. |
