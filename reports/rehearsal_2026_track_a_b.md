# Cross-Track End-to-End Stress-Test Rehearsal Report: 2026 MCM Tracks A & B (Issue #5)

- **Pinned Kit Baseline Commit**: `96216f3` (`MCM-ICM-Automation-Kit`)
- **PR Branch**: `test/track-a-b-rehearsals`
- **Rehearsal Date**: `2026-12-27`
- **Isolation Policy**: Both rehearsals were scaffolded from fresh `scripts/new_problem.py` repositories (`Simulation_2026MCM-ICM_ProbA_Rehearsal` and `Simulation_2026MCM-ICM_ProbB_Rehearsal`) outside the public Kit repo, strictly isolated from historical solutions and O-award exemplars. No gate thresholds were lowered. Human-authored `turns_on` and `expected` entries were locked in `reports/requirements.csv` before any modeling began.

---

## 1. Track A Rehearsal Summary — 2026 MCM Problem A (Smartphone Battery Drain)

- **Fictional Control Number**: `2690101` (zero PII)
- **Official Problem URL**: [2026_MCM_Problem_A.pdf](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/2026_MCM_Problem_A.pdf)
- **Total Wall-Clock Duration**: **18 min 49 s** (`13:34:03` – `13:52:52 +08:00`)
- **Final PDF**: 23 pages total (**22 counted pages** + 1 post-References AI Use Report page), US Letter 12pt, continuous physical page numbering, `0` LaTeX `! ` errors.
- **Final `v2_gate` Verdict**: **`NO KNOWN DEFECTS`** (`20 nodes | 0 fail | 5 non-blocking warn`; `judge_review_gate = PASS`, mean `4.67/5.00`, min `4`, `RELEASE: APPROVED`, bound to `PAPER_SHA256 = 2487315cf233c5821cfb24eb10d79d6c1a24612efd5950f1ed3189c757c26adf`).
- **Release Packet**: `release/20261227T055252Z/2690101.pdf` + SHA-256 manifest.

### Phase Timings & Before/After Gate Trajectory
| Phase | Duration | Outcome |
| --- | --- | --- |
| 1. Open Data & Provenance | 4m 42s | Acquired 3 CC-BY-4.0 Zenodo sources (`10.5281/zenodo.6405084` 189 EIS spectra, `10.5281/zenodo.15755725` 48 multi-temp aging cells, `10.5281/zenodo.15224281` AndroWatts Pixel 8 ODPM rails) with verified SHA-256 hashes |
| 2. Continuous-Time ODE Model & Tests | 2m 45s | Coupled electro-thermal & aging ODE (`Rung 0 -> Rung 1 -> Rung 2` + downward ablation); 6/6 `pytest` tests passed (dimensional checks, extreme regimes $-10\,^\circ\mathrm{C}$ / $45\,^\circ\mathrm{C}$ / zero load, step-size convergence, exact Rung-0 analytical match) |
| 3. Figures, Workflow Diagram & Tables | 2m 35s | Structured `workflow.json` (11 nodes, 4 stages) + 8 vector PDF/PNG figures (8/8 `render_qa.json = pass`) + exported `booktabs` tables |
| 4. Paper Authoring & Compile | 4m 10s | 22 counted pages + 1 AI Report page |
| 5. Visual QA & Multi-Role Judge Review | 4m 05s | Inspected `contact_sheet.png` and all 8 figures; fixed Summary/ToC pagination & touching subplot titles; multi-role review `4.67/5.00` |
| 6. Final Release Lock & Packet | 0m 32s | `release_stage: final`, `v2_gate = NO KNOWN DEFECTS`, release packet exported |

- **Gate Progression**: Fresh scaffold (`4 fail, 12 warn`) -> Draft Run 3 (`7 fail, 6 warn`) -> Draft Run 4 (`2 fail, 5 warn`, 21 counted pages) -> Draft Run 5 (`0 fail, 6 warn`, 22 counted pages) -> **Final Run 6 (`0 fail, 5 warn`, `NO KNOWN DEFECTS`)**.

### Core Modeling & Numerical Stability Evidence
- **Model Ladder**: EIS impedance RMSE cut **80.9%** (`0.1152 -> 0.0220`); TTE validation RMSE cut **65.7%** (`3.229 -> 1.106 h`); downward ablation removing electro-thermal coupling degrades RMSE back to `1.357 h`.
- **Scenario TTE Highlights (100% SOC)**: Heavy 3D Gaming **2.69 h** (90% MC PI `[2.23, 3.03]` h); Cold Outdoor ($-10\,^\circ\mathrm{C}$) **3.26 h** ($8.8\%$ stranded SOC); 5G GPS Navigation **4.10 h**; Video Streaming **7.70 h**; Mixed Daily Use **13.83 h**; Standby + low-brightness AOD **52.07 h**.
- **Top vs. Minor Interventions**: Capping 3D game frame rates yields **+40.1%** (`+65 min`), whereas disabling low-brightness AOD yields only **+6.1%** in pure standby.

### Reproducible Entry Point (Track A)
```bash
# Inside Simulation_2026MCM-ICM_ProbA_Rehearsal/
python -m pytest tests -q
python scripts/run_all.py
python scripts/export_ledger_tables.py --project-root .
python scripts/build_ai_report.py --project-root .
python MCM_Workflow_Automation_Kit/run_workflow.py --project-root . --mode check
```

---

## 2. Track B Rehearsal Summary — 2026 MCM Problem B (Moon Colony Space Elevator vs. Rockets)

- **Fictional Control Number**: `2690202` (zero PII)
- **Official Problem URL**: [2026_MCM_Problem_B.pdf](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/problems/2026_MCM_Problem_B.pdf)
- **Total Wall-Clock Duration**: **19 min 26 s** (`13:34:08` – `13:53:34 +08:00`)
- **Final PDF**: 23 pages total (**22 counted pages** + 1 post-References AI Use Report page; strictly 1-page Summary Sheet, 1-page ToC, and **strictly 1-page Letter to MCM Agency**), 0.77 MB, `0` LaTeX `! ` errors.
- **Final `v2_gate` Verdict**: **`NO KNOWN DEFECTS`** (`20 nodes | 0 fail | 5 non-blocking warn`; `judge_review_gate = PASS`, mean `4.83/5.00`, min `4`, `RELEASE: APPROVED`, bound to `PAPER_SHA256 = ad70778916ec3bdf5146b644427923279746c9eb2a5ed53151e796d039fae016`).
- **Release Packet**: `release/20261227T055334Z/2690202.pdf` + SHA-256 manifest.

### Phase Timings & Before/After Gate Trajectory
| Phase | Duration | Outcome |
| --- | --- | --- |
| 1. Intake & Rules Preflight | 2m 22s | Verified exact $10^8$ t mass, $3 \times 179{,}000 = 537{,}000$ t/yr Galactic Harbour cap, 100–150 t rocket payload, 10 named launch sites |
| 2. 10-Site External CSV & Ledgers | 1m 45s | Built `launch_sites_2050.csv` with real latitudes, delta-v penalties, pad cadence limits, SHA-256 manifest, `param_ledger.csv`, `ai_use_log.csv` |
| 3. Logistics, MC, Water & Emissions Model | 1m 45s | Rung 0–2 LP/Pareto + $N=2{,}000$ MC reliability + ECLSS/ISRU water + stratospheric emissions; 5/5 `pytest` tests passed (mass-balance residual $< 10^{-3}$ t) |
| 4. Figures, Workflow Diagram & Tables | 3m 30s | Structured `workflow.json` + 6 vector PDF/PNG figures (6/6 `render_qa.json = pass`, 0 collisions) + exported `booktabs` tables |
| 5. Paper + 1-Page Letter & Compile | 7m 00s | 22 counted pages (including self-contained 1-page MCM Agency letter) + 1 AI Report page |
| 6. Visual QA, Judge Review & Release | 3m 04s | Fixed 2-line letter signature spill & 1-line ToC spill via Visual QA; multi-role review `4.83/5.00`; final release packet exported |

- **Gate Progression**: Fresh scaffold (`4 fail, 12 warn`) -> Draft Run 1 (`5 fail, 8 warn`) -> Draft Run 2 (`4 fail`) -> Draft Run 3 (`0 fail, 7 warn`) -> Draft Run 4 (`0 fail, 6 warn`) -> **Final Run 5 (`0 fail, 5 warn`, `NO KNOWN DEFECTS`)**.

### Core Constraint Back-Substitution, Trade-Offs & One-Page Letter Evidence
- **R1 (Perfect Conditions, $10^8$ t)**: Pure Elevator = **186.22 yr** (\$35.00T); Pure Rocket All-10 (3,710 launches/yr) = **197.26 yr** (\$113.95T, 731,833 launches, $68{,}845.83\text{ Mt CO}_2\text{e}_{\mathrm{strat}}$); Base Hybrid All-10 = **95.79 yr** (\$73.34T).
- **R2 (Imperfect Operations, $N=2{,}000$ MC)**: Pure Elevator P50 = **217.62 yr** (+31.4 yr); Base Hybrid P50 = **107.94 yr** (P90 = **108.38 yr**, \$76.14T, 7,529 failed launches -> +12.6 yr buffer).
- **R3 (1-Year Water for 100,000 Colonists @ 25 kg/d)**: Open-loop Earth-shipped = **913,125 t/yr** (170% of elevator capacity, \$319.59B/yr, infeasible); 98% BPA ECLSS = **18,263 t/yr** (3.40% of elevator cap, \$6.39B/yr); +80% lunar polar ISRU = **3,653 t/yr** (\$1.28B/yr).
- **R4 & R5 (Green Hybrid + 1-Page Letter)**: At $\lambda_E = \$250/\text{t CO}_2\text{e}$ and $T = 110.00\text{ yr}$, Green Hybrid delivers $10^8$ t for **\$64.13T** (59.1% elevator share, $14{,}850.64\text{ Mt CO}_2\text{e}_{\mathrm{strat}}$, **−55.6% emissions** & **−\$9.21T** vs. Base Hybrid). The 1-page letter to MCM Agency recommends this phased Green Hybrid baseline while highlighting 70% lunar regolith ISRU (shrinking Earth mass to 30M t -> zero-emission Pure Elevator in **55.87 yr**, \$10.50T) plus 98% ECLSS + polar ice ISRU.

### Reproducible Entry Point (Track B)
```bash
# Inside Simulation_2026MCM-ICM_ProbB_Rehearsal/
python -m pytest tests -q
python scripts/run_all.py
python scripts/export_ledger_tables.py --project-root .
python scripts/build_ai_report.py --project-root .
python MCM_Workflow_Automation_Kit/run_workflow.py --project-root . --mode check
```

---

## 3. Teammate Cross-Check Verification Cards (Acceptance Criterion #3)

To complete independent teammate verification, swap reviewers and check one headline number plus the final release PDF for each track:

| Track | Headline Number to Verify | Exact Independent Derivation Path | Final PDF & SHA-256 |
| --- | --- | --- | --- |
| **2026 A** | Heavy 3D Gaming Rung-2 TTE = **2.69 h** (90% PI `[2.23, 3.03]` h) | $E_{\text{nom}} = 4.575\text{ Ah} \times 3.85\text{ V} = 17.614\text{ Wh}$; hardware rails $P_{\text{rails}} = 4.595\text{ W} / \eta_{\text{pmic}}(0.73) = 6.294\text{ W}$ -> Rung-0 $17.614/6.294 = 2.80\text{ h}$; Rung-2 ODE with $R_{\text{int}}(T)$ voltage sag and $V_{\text{cut}} = 3.20\text{ V}$ integrates to `2.69 h` (`data/processed/scenario_tte_summary.csv`, `reports/key_results.csv`). | `2690101.pdf` (`2487315c...`) |
| **2026 B** | Green Hybrid ($T=110\text{ yr}$) Cost = **\$64.13T**, Emissions = **$14{,}850.64\text{ Mt CO}_2\text{e}_{\mathrm{strat}}$** | Elevator baseload $3 \times 179{,}000 \times 110 = 59{,}070{,}000\text{ t}$ (\$20.6745T); residual $40{,}930{,}000\text{ t}$ ($372{,}090.9\text{ t/yr}$) dispatched via merit-order LP across CSG (400/yr), SDSC (400/yr), TX (600/yr), FL (720/yr), NZ (240/yr), CA (225.56/yr), dropping kerolox sites (AK, KAZ, TSLC, VA); mass residual $< 10^{-3}\text{ t}$ (`tests/test_moon_logistics.py`, `reports/key_results.csv`). | `2690202.pdf` (`ad707789...`) |

---

## 4. Kit Defects, False Positives, False Negatives & Regression Matrix

Every defect discovered during the A and B rehearsals has been fixed in the Kit **without lowering any quality threshold** and paired with an automated regression test in `tests/test_track_ab_regressions.py`:

| Priority | Track | Category | Node / File | Symptom & Root Cause | Fix Implemented | Regression Test |
| --- | --- | --- | --- | --- | --- | --- |
| **P0** | A + B | Kit Bug (Crash) | `ai_use_checker.py`, `param_ledger.py`, `model_ladder_checker.py`, `requirement_checker.py` | Unquoted comma in CSV rows (e.g. LaTeX `m_{\mathrm{pay},i}`) caused `csv.DictReader` `row[None]` list overflow -> unhandled `AttributeError: 'list' object has no attribute 'strip'`. | Guarded all 4 ledger readers against `None` keys / `list` values and emit actionable `fail` citing exact line numbers. | `test_ai_use_checker_reports_csv_overflow_cleanly`, `test_param_ledger_reports_csv_overflow_cleanly`, `test_model_ladder_reports_csv_overflow_in_bad_rows` |
| **P0** | A + B | Kit Bug (Crash) | `data_auditor.py` | Listing `.pdf` or `.zip` files in `raw_data_files` crashed `pandas.read_csv()` with `ParserError`. | Explicitly detect non-tabular extensions (`.pdf`, `.zip`, etc.) and emit a `warn` directing users to `data_source_manifest.csv`. | `test_data_auditor_warns_and_skips_non_tabular_files` |
| **P0** | A | Kit Bug (Logic) | `submission_checker.py`, `mcm_format_checker.py` | ToC spilling `"Report on the Use of AI"` onto Page 4 caused `counted = 4` while `check_figure_density` printed `23 counted pages`. | Extended `_looks_like_toc_continuation` for multi-page ToC tails, anchored `references_start` to last back-matter match, and unified `counted_pages` in `check_figure_density`. | `test_submission_checker_handles_toc_spill_onto_page_4` |
| **P1** | A | False Positive | `source_role_checker.py` | Rule B failed explicitly classified `role=parameter_source` peer-reviewed PDFs when `paper_usage` contained `"capacity"`. | Exempted `artifact == "document"` with explicit `role == "parameter_source"` while keeping Markdown cards (`artifact == "card"`) and misclassified `true_dataset` blocked. | `test_source_role_checker_allows_explicit_parameter_source_pdf` |
| **P1** | A | False Negative | `figure_render_qa.py` | Adjacent sibling subplot titles `(a)` and `(b)` visually touched without triggering `text_collisions`. | Added cross-axes `title`-vs-`title` horizontal gap check (`< 2.0 px` in shared vertical band). | `test_figure_render_qa_scatter_signal_range_and_touching_subplot_titles` |
| **P1** | B | False Positive | `figure_render_qa.py` | Scatter-only axes (`PathCollection` + `axvline`) warned `y-signal covers only 1.6%` because `_check_signal_range` only read `Line2D`. | Included visible `PathCollection` y-offsets in `_check_signal_range`. | `test_figure_render_qa_scatter_signal_range_and_touching_subplot_titles` |
| **P1** | B | UX / Schema | `diagram_checker.py` | `figure_manifest.csv` listing vector `workflow.pdf` failed against `diagram_sources` expecting `workflow.png`. | Accepted matching sibling `.pdf` (when present on disk) alongside `.png`. | `test_diagram_checker_accepts_sibling_pdf_in_manifest` |
| **P1** | B | UX / Schema | `requirement_checker.py` | `kind=memo` warned and unnumbered 1-page executive letters via `\addcontentsline{toc}{section}{...}` were not recognized as sections. | Added `"memo"` and `"letter"` to `KINDS` and parsed `\addcontentsline{toc}{section}{...}` in `tex_sections()`. | `test_requirement_checker_supports_memo_kind_and_addcontentsline_letter` |
| **P2** | A | False Positive | `submission_checker.py` | Zenodo DOI `10.5281/zenodo.6405084` triggered stray 7-digit team control number warning. | Stripped URLs and DOI tokens before scanning for stray 7-digit control numbers in headers, text, and `.tex`. | `test_submission_checker_ignores_zenodo_doi_7digit_numbers` |
| **P2** | B | UX / Layout | `scripts/export_ledger_tables.py` | Wide exported `param_ledger_table.tex` / `model_ladder_table.tex` caused US-Letter `Overfull \hbox`. | Wrapped exported `tabular` in `\resizebox{\ifdim\width>\linewidth\linewidth\else\width\fi}{!}{...}` (scales down only when wider than `\linewidth`). | `test_export_ledger_tables_uses_conditional_resizebox` |
| **P2** | A | UX Friction | `orchestrator.py` | Unknown `--only` node raised bare `ValueError` without listing valid node names. | Included sorted list of valid node names in the error message. | `test_orchestrator_only_lists_valid_nodes_on_unknown` |

---

## 5. Track C Regression & Track E Extension Scope

- **Track C Regression**: All existing 2025 MCM Problem C dry-run regression tests (`tests/test_dryrun_regressions.py`) and full Kit test suite pass (`python -m pytest tests -q` -> **246 passed**).
- **Track E Future Extension**: Track E (sustainability / physical-ecological coupling) can reuse the exact same isolated rehearsal protocol and `rehearsal_log.md` template in a follow-up issue.
