# 2026 O-Award Summary Sheet Deep Study & Experimental Design (Issue #6)

> **Scope & Public-Repo Hygiene Notice:** This study contains only desensitized structural/content annotations, team control numbers, page references, and official COMAP result links (no verbatim copyrighted paper dumps or scanned images).
>
> **Non-Threshold Principle:** Word count, substantive number count, page-fill ratio, bold ratio, and 90-second readback time are **experimental diagnostic observables only** — they are **never** official COMAP grading thresholds and must not be turned into hard pass/fail gates.

---

## 1. Evidence Provenance: Scanned Originals vs. Rebuilt Source

Distinguishing **original scanned Page 1** from **LaTeX-rebuilt source** is essential when auditing Summary Sheet layout:

| Source Type | What It Can Reliably Verify | What It Cannot Reliably Verify | Coverage in This Study |
| --- | --- | --- | --- |
| **Scanned Original Page 1** (`pages/01.png`) | True visual whitespace/margins, exact line wrapping, font weight/hierarchy, page-fill balance, whether content spills past Page 1 | Automated regex cross-check against body `.tex` without OCR | `2601410` (2026 MCM C, Page 1 original scan verified side-by-side against rebuilt `main.tex`) |
| **LaTeX-Rebuilt Source** (`main.tex` + rebuilt PDF) | Exact wording, task-paragraph structure, bolding targets (`\textbf{...}`), heading presence (`Summary` vs. `Abstract`), `Keywords` line, and **body-level claim/number traceability** | Pixel-exact whitespace, line breaks, and font rendering (rebuild notes explicitly state font size/line breaks are not pixel-identical to original scans) | 13 purposively sampled 2026 MCM C O-award papers (from 19 local C rebuilds), contextualized by the 41-paper 2026 A–F corpus in `reports/award_corpus_measurements.md` |

- **Official COMAP 2026 Results Index:** `https://www.contest.comap.com/undergraduate/contests/mcm/contests/2026/results/` (lists Outstanding Winners for Tracks A–F; individual paper PDFs are not hosted directly on that index).
- **Cross-Track (A/B/D/E/F) Backfill Slots:** Local workspace currently holds 19 rebuilt 2026 Track C papers (including 1 original scan). Section 5 reserves standardized annotation slots for 1–2 scanned Page 1 exemplars per track (A, B, D, E, F) so a teammate can backfill Page-1 visual annotations from single-page screenshots without downloading multi-GB archives.

---

## 2. Substantive Number Count vs. Raw Regex Count

Prior corpus measurement (`reports/award_corpus_measurements.md`) reported a 2026 median of **394 words** and **18 raw numeric matches** (while the 2025 C dry run reached 118 raw matches). Inspection of the 13 sampled 2026 C papers shows why raw regex counts are noisy:
1. Raw regex matches include **contest years** (`2026`), **7-digit team control numbers** (`2601410`), **LaTeX layout dimensions** (`0.333\textwidth`, `12pt`, `1pt`), and **task/problem indices** (`Task 1`–`Task 4`, `Seasons 1–34`).
2. After stripping header metadata, layout dimensions, years, and bare task indices (`1`–`5`), the **substantive result-number count** across the 13 sampled 2026 C O-award summaries spans **1 to 28** (median **12**, IQR **5–18**).
3. Both low-density (`2607060`: 4 numbers; `2614188`: 4 numbers) and high-density (`2627711`: 28 numbers; `2611327`: 27 numbers) summaries won Outstanding. Thus, **numeric density alone does not measure Summary quality** — what matters is whether each task's core claim has a **verifiable quantitative anchor, baseline/comparison, and decision meaning**.

---

## 3. Per-Paper Format & Content Annotations (13 Sampled 2026 C O-Award Papers)

All audited summaries occupy **Page 1** (single page, zero overflow). Selection rationale targeted the full spread of length (`240`–`460` words), substantive numbers (`1`–`28`), bold density (`5`–`33` bold spans), and structural edge cases.

### 3.1 Format Annotation Table

| Team | Source | Page | Selection Rationale | Title Style | Opening Paragraph | Task Segmentation | Bolding Placement | Whitespace / Page Fill | Keywords Line | Cross-Page |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **2601410** | **Scan p.1 + Rebuild** | p.1 | Benchmark with original scan; compact balanced layout | Metaphor + colon subtitle (2 lines) above centered **Summary** | 1 framing para introducing umbrella framework (**Bayesian Inverse Modeling Framework**) | 3 narrative-order paras (`First`, `Subsequently`, `Finally`) covering Tasks 1–4 | Selective (16 spans): model names + headline metrics (`93.6%`, `0.89`, `37%`, `+0.39σ`) | **Scan verified:** ~25% clean bottom margin, crisp paragraph gaps, zero cramping | Yes (`Keywords:`, 4 items) | No (1 p.) |
| **2602555** | Rebuild | p.1 | High numeric density (20 substantive nums) + explicit Task labels | Action + colon subtitle above centered **Summary** | Short 3-sentence context para | Explicit `\textbf{For Task 1}` … `\textbf{For Task 4}` + 1 synthesis line | Focused (16 spans): task labels, model names, key headline (`98.5%`, `84.5%`) | Balanced 6 paras + keywords (rebuild) | Yes (`Keywords:`, 8 items) | No (1 p.) |
| **2607060** | Rebuild | p.1 | Low bolding (5 spans), low num count (4), strong conceptual clarity | Metaphor + colon subtitle above plain `Summary` | 2-sentence framing + 34-season scope | Inline labelled paras (`(Problem 1)` … `(Problem 4) and Producer Memo`) | Minimal (5 spans): header + title only; zero body bolding | Compact 5 paras (rebuild) | Yes (`Keywords:`, 5 items) | No (1 p.) |
| **2611034** | Rebuild | p.1 | High bolding (23 spans) + explicit preprocessing para | Action + colon subtitle above bold `Summary` | 2-sentence context + umbrella model names | Unlabelled sequential paras (preproc + T1–T4 + rec) | Heavy (23 spans): model names, metric names, values, p-values | Dense 7 paras (rebuild) | Yes (`Keywords:`, 4 items) | No (1 p.) |
| **2611327** | Rebuild | p.1 | **Counter-example:** heaviest bolding (33 spans) + `Key words:` variant | Short colon title (`& Voting Opt`) above bold `Summary` | 1-sentence framing | `First`, `Next`, `We then`, `Finally` (4 paras, T4 very long) | **Over-bolded (33 spans):** bolds acronyms, sub-metrics, weights, and phrases alike | Tight, long T4 paragraph (rebuild) | Variant (`Key words:` with space, 6 items) | No (1 p.) |
| **2612205** | Rebuild | p.1 | Long dense summary (~458w) with explicit CI & memo mention | Metaphor + colon subtitle above bold `Summary` | 4-sentence motivation ending with guiding question | Sequential paras (`Model A`, counterfactual, attribution, LBG-Runoff, memo) | Moderate (14 spans): framework/model names + key concepts (numbers unbolded) | Near-full page (rebuild) | Yes (`Keywords:`, 5 items) | No (1 p.) |
| **2612354** | Rebuild | p.1 | Minimalist short summary (~277w, 5 bolds) | Direct method + colon subtitle above bold `Summary` | 2-sentence problem essence | 2 method/result paras + 1 synthesis para (merges T1–T4) | Minimal (5 spans): header/title/keywords only (`\textsc` for rule names) | Generous whitespace (rebuild) | Yes (`Keywords:`, 6 items) | No (1 p.) |
| **2614188** | Rebuild | p.1 | Long narrative (~444w) with quote hook & zero body bolding | Question + method subtitle above bold `Summary` | Judge quote hook + 4-sentence framing | Explicit `For Task 1` … `For Task 4` (unbolded) | Minimal (5 spans): header/title/keywords only | Dense text wall feel due to zero visual anchors (rebuild) | Yes (`Keywords:`, 4 items) | No (1 p.) |
| **2620282** | Rebuild | p.1 | Heavy bolding (23 spans) + LaTeX quote typo anti-pattern | Metaphor + colon (missing space `:Auditable`) above bold `Summary` | 1-sentence dense umbrella overview | Explicit `\textbf{For Task 1}` … `\textbf{For Task 4}` | Heavy (23 spans): task labels, acronyms, metaphors, math bold | Full page (rebuild) | Yes (`Keywords:`, 4 items) | No (1 p.) |
| **2622358** | Rebuild | p.1 | Shortest summary (~240w) + `Abstract` heading + 5 untraced nums | Short metaphor title (lowercase `game`) above **`Abstract`** | 2-sentence overview | Explicit `Task 1:` … `Task 4:` + `Finally:` | Moderate-high (16 spans): bolds entire clauses/findings | Compact (rebuild) | Yes (`Keywords:`, 5 items, typo `,Pareto`) | No (1 p.) |
| **2624030** | Rebuild | p.1 | **Counter-example:** missing `Summary` heading + only 1 result number | Metaphor + colon subtitle, **NO `Summary`/`Abstract` heading** | 3-sentence context | Explicit `Problem I` … `Problem IV` + `Overall` | Moderate (12 spans): model names + qualitative phrases | Near-full page (rebuild) | Yes (`Keywords:`, 5 items) | No (1 p.) |
| **2627711** | Rebuild | p.1 | Highest numeric density (28 substantive nums) + 95% CI & HR | Question + colon subtitle above bold `Summary` | 3-sentence dual-source framing | Explicit `\textbf{Task 1:}` … `\textbf{Task 4:}` + preproc + sensitivity | Heavy (25 spans): task headers + key numbers + concepts | Full page (rebuild) | Yes (`Keywords:`, 6 items) | No (1 p.) |
| **2631531** | Rebuild | p.1 | Longest (~460w) + `Abstract` heading + **body Fig/Table refs on p.1** | Descriptive academic title above plain `Abstract` | 2-sentence scope + data sources | `For \textbf{Problem 1}` … `For \textbf{Problem 4}` | Low (8 spans): problem labels only | Full page (rebuild) | Yes (`Keywords:`, 6 items) | No (1 p.) |

### 3.2 Content Annotation & Body Traceability Table

| Team | Core Problem | Method Justification | Quantified Conclusions | Baseline / Comparison | Uncertainty / Interval | Actionable Recommendation | Operating Boundary / Limitation | Body Traceability Audit (Summary → Body `.tex`) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **2601410** | Censored latent popularity | HMM + SMC for non-linear temporal constraints | `93.6%` acc, Spearman `0.89`, `>30%` immunity, `37%` unfair-survival fix, `+0.39σ` pro effect | Percent vs. Rank; pre/post S28 Judges' Save | Posterior distribution mentioned (no CI number on p.1) | Capped Influence Model | Implicit (bounds fan variance) | **7/7 traced (0 drift)** |
| **2602555** | Undisclosed fan votes & fairness | Hierarchical Bayesian MCMC + Sigmoid constraint; LMM; AHP-Entropy-TOPSIS | `98.5%` (270/274), certainty `0.9176` vs `0.7092`, `+4.47pp (p=0.018)`, ICC `36.8%` vs `~0%`, `-84.5%` unfair elim (`30.7%→4.8%`) | Rank vs. Percent; new rule vs. Percent baseline | Certainty index + `4–7pp` range | Judge Stability Weighting + Judge Save | None stated on p.1 | **19/20 traced; 1 untraced (`35.5%` Bobby Bones baseline has 0 hits in body `.tex`)** |
| **2607060** | Fairness–excitement tradeoff | SMC state-space; dual-target XGBoost + SHAP | Unjust elim `18%→4%`, fans still decide `~90%` | Rank vs. Percent; AMP vs. history | Shannon-entropy uncertainty noted (no interval value) | AMP + producer memo pairing/rule tuning | Limited veto power noted | **4/4 traced (0 drift)** |
| **2611034** | Popularity vs. skill imbalance | Max-Entropy E-FIRE; Mixed Effects; Judge Gap Edge | Kappa `0.858`, margin `0.927`, fan corr `0.957` vs `0.872`, `τ=0.96`, Entropy `2.85` | Percent (`0.957`) vs Rank (`0.872`); benchmark `τ=0.89`, Entropy `2.84` | Uncertainty mean `0.733` + MC sensitivity | Primary: Judge Gap Edge; Fallback: Rank + Judge Selection | None stated on p.1 | **13/15 traced; 2 drifted (`0.957`, `0.897` absent in body; body table has `0.8951`/`0.8916`)** |
| **2611327** | Missing fan-vote ground truth | LambdaMART (non-linear) + LP (rule constraints) | WNDCG `0.87`, ECR `95.3%`, FW `0.59` vs `0.42`, `-16%` dominance, `-42%` controversies (`13/34→6/34`), NBS `0.792` (`+17%`) | Rank vs. Percent; hybrid vs. best existing (`0.676`) | LP solution-space uncertainty; JSD thresholds `≥0.15`/`≤0.05` | Dynamic Weighted Hybrid System (`ω=0.6/0.4/0.55`) | Explicit operating regime (`JSD` thresholds + finale override) | **26/27 traced; 1 untraced (`0.73` fan-vote correlation has 0 hits in body `.tex`)** |
| **2612205** | Hidden votes & rule controversies | Constrained Bayesian optimization + Google Trends prior; TreeSHAP | `87.2%` / `76.8%` acc, `73.7%` vs `66.6%`, `26.7%` diverge, `19.1%` save flip, `-14.8%` controversy, `8.7%→5.3%`, `+18.5%` excitement | Percent vs. Rank; LBG-Runoff vs. baseline | **Explicit 95% CI (`±8.3%`)** + robust interval `α∈[0.4, 0.6]` | LBG-Runoff + executive producer memorandum | Robust parameter band `α∈[0.4, 0.6]` (score `>0.82`) | **18/18 traced (0 drift)** |
| **2612354** | Rule bias under partial observability | Max-Entropy/min-KL (Percent) + Hungarian/CP-SAT (Rank+Save) | `248/248` (`100%`) match; `44/44` Bottom-2; `5` rule-instability weeks | Percent vs. Rank+Save | Feasible intervals (highest for mid-pack) | General framework advice (compressed sqrt rule only in Keywords) | **Explicit boundary:** 5 infeasible weeks explained as rule-instability near ties | **5/5 traced (0 drift)** |
| **2614188** | Professionalism vs. entertainment | Dynamic Dirichlet Prior + MH sampling; RF+SHAP | `99.62%` consistency, `9.47%` rule divergence | Rank vs. Percent; S28 save | Mean SD `0.0585` | Mirrorball Equilibrium Protocol (Quadratic Voting + Dynamic Feedback) | Notes Judges' Save insufficient for extreme outliers | **4/4 traced (0 drift)** |
| **2620282** | Black-box voting & Impossible Triangle | LP audit + Bayesian inversion (`TEA-SIR`); XGBoost-SHAP | `97.60%` consistency, median `δ_f≈0.018`, Bobby Bones out by Week 8 | Percent vs. Rank; RCB-DR vs. Judges' Save | Posterior entropy + stability margin `δ_f` | RCB-DR System with Disagreement Penalty | Stability nadir (`δ_f→0`) regime identified | **2/5 traced; 3 untraced (`97.60%`, `0.05`, `27` absent in body `.tex`)** |
| **2622358** | Skill vs. popularity imbalance | BIPS + Dirichlet hard constraints; LMM + XGBoost-SHAP; Choquet | `RC=0.64`, `PC=0.91`, `+23%` win corr, `80%` champ flip, `20%` var, `+7.9%`/`+20.4%`/`+1.8%`, `19.97%` underdog | Percent vs. Rank; Choquet vs. linear | Sensitivity on `K`, `I=-0.15` | Nonlinear Choquet scoring | Excludes Season 29 | **8/13 traced; 5 untraced (`0.64`, `0.91`, `1.8%`, `20.4%`, `29` absent in body `.tex`)** |
| **2624030** | Fair & robust elimination | Bayesian state-space + SMC; Mixed-effects | Only `>98%` reproduction; T2–T4 qualitative (`>1/3`, "weaker", "reduces bias") | Rank vs. Percent | Posterior uncertainty qualitatively noted | Dynamic weighting + progress rewards | None stated on p.1 | **1/1 traced (under-quantified counter-example)** |
| **2627711** | Non-unique latent vote shares | Inequality-constrained Tikhonov reg; LMM + Cox PH | `80.2%` (`77.8%` / `96.9%`), `31.2%` rank / `6.9%` elim flip, `-42%` age save bias, `ρ=0.13`, `-39%` elim risk (HR=`0.61`), `95%` preserved | RBA vs. WPA; AMS vs. S27 anomaly | **Explicit 95% CI (`0.10–0.16`)**, `p`-values, convergent-prior falsification | Adaptive Meritocracy System (`K_p≈0.2`, judge weight→`85%` when `ρ_w<0`) | Explicit trigger (`ρ_w<0`) + sensitivity trade-offs | **27/28 traced; 1 untraced (`216` Normal weeks count absent in body `.tex`)** |
| **2631531** | Hidden-variable inference & rule fusion | MREM (PCA/Lasso + forced ODE + RSR); dual Ridge | `50.0%`/`67.6%`/`91.2%` acc, `9.42%` diverge, `FD(0.5)≈0.922`, fan share→`0.186`, strict acc `43.95%` | Rank vs. Percent; 50/50 vs. `λ≈0.55` | Confidence intervals mentioned (no numbers) | Log-percent transform + `λ≈0.55` | Dispersion constraint noted | **12/12 traced**, but **anti-pattern:** forward-cites `Figure 8`, `Figure 13`, `Table 13` on Summary Sheet |

---

## 4. Counter-Examples & Actionable Synthesis

### 4.1 Five Concrete Counter-Examples Observed in Real 2026 O Papers
1. **Unverified / Drifted Summary Numbers (6/13 papers: `2602555`, `2611034`, `2611327`, `2620282`, `2622358`, `2627711`):** Even O-award winners suffer 96-hour rush drift where a headline percentage or correlation on Page 1 never appears in the body (or rounds inconsistently against body tables). **Fix:** Bind Summary headline values to `reports/key_results.csv` and verify both ledger traceability and body-text support (`summary_checker` + Issue #3 `claim_consistency`).
2. **Under-Quantified Narrative + Missing `Summary` Heading (`2624030`):** 431 words with only 1 concrete number (`>98%`) and no centered `Summary` heading; Tasks 2–4 read like qualitative promises. **Fix:** Require every task paragraph to state at least one concrete quantitative answer with baseline/comparison.
3. **Excessive Bolding & Visual Clutter (`2611327`: 33 bold spans; vs. `2614188`: 0 body bold spans):** Bolding 33 fragments turns Page 1 into visual noise so nothing pops; conversely, 0 body bolding in a 444-word essay creates a wall of text. **Fix:** Reserve bolding strictly for (a) short task anchors (`For Task k:` or `Task k (Topic):`) and (b) 1–2 headline numbers/mechanisms per task (~8–16 targeted bold spans total, not whole clauses).
4. **Forward References to Internal Figures/Tables on Page 1 (`2631531`):** Citing *"as shown in Figure 8"* / *"Table 13"* on the Summary Sheet breaks standalone readability. **Fix:** Flag internal `Figure N` / `Table N` / `Section N` pointers on Page 1 as a warning.
5. **Non-Standard Headings & LaTeX Typos (`2622358`, `2631531`, `2620282`, `2611327`):** Using `Abstract` instead of `Summary`, `Key words:` instead of `Keywords:`, or unmatched quotes (`Impossible Triangle''`). **Fix:** Standardize centered **Summary** below title and **Keywords:** line in template and hygiene check.

### 4.2 High-Signal Practices Distilled for Kit Rules, Prompt & Template
- **Format (Visual Hierarchy):**
  1. Official 3-column COMAP header (`Problem Chosen` / `<Year> MCM/ICM Summary Sheet` / `Team Control Number`) + horizontal rule.
  2. Specific, results-forward title (6–14 words, optional colon subtitle) **above** centered **Summary** heading.
  3. Compact 2–3 sentence problem framing hook (no prompt copy-paste).
  4. **Explicit, scannable task paragraphs** in exact prompt order (`For Task 1:` … `For Task k:` or `Task k — <Topic>:`), so a triage judge locates each task's answer in <15 seconds.
  5. **Selective bolding** (task label + 1–2 headline numbers/decisions per paragraph) and **~15–25% clean breathing room** on Page 1; strictly 1 page (zero spill to Page 2).
  6. Bottom **`Keywords:`** line mixing domain object + key methods (4–6 items).
- **Content (Decision-Ready Evidence):**
  1. **Core problem / what the task turns on** in one plain sentence.
  2. **Method justification** in one concise clause (why this model fits the constraint/mechanism — not a shopping list of buzzwords).
  3. **Quantified answer + explicit baseline/delta** (e.g., `from X to Y`, `+Δ% vs. baseline`).
  4. **Uncertainty / interval / regime bound** (e.g., `95% PI [a, b]`, sensitivity threshold, or honest failure boundary stated once).
  5. **Actionable decision recommendation** (and mention of Executive Memo/Letter if requested) with concrete operational trigger.
  6. **100% traceability** of every substantive Summary number to `reports/key_results.csv` and the body text.

---

## 5. Cross-Track (A–F) Original PDF Audit (38 Newly Audited 2025 O-Award PDFs + 2026 A–F Context)

To remove single-track (Track C) bias and calibrate `summary_checker.py` on **original COMAP-submitted PDFs across all six tracks A–F**, we audited **38 original 2025 MCM/ICM O-award PDFs** (`A: 1`, `B: 6`, `C: 18`, `D: 4`, `E: 4`, `F: 5`) alongside the 41-paper 2026 A–F corpus medians in `reports/award_corpus_measurements.md`.

### 5.1 Cross-Track Quantitative Summary (37 Text-Readable 2025 A–F Original PDFs)
*(Note: `A 2500836` has an image-embedded Page 1 where only the bottom 45 words + Keywords extract as text; it is counted as a partial-scan original.)*

| Track | Audited Original PDFs | Page-1 Words Range | Substantive Numbers Range | Papers with `<3` Substantive Nums | Notable Cross-Track Takeaway |
| --- | ---: | --- | --- | ---: | --- |
| **A** | 1 (`2500836`) | 45 (partial image p.1) | — | — | Image-heavy / broken-encoding PDFs require visual check; cannot judge by PDF text layer alone |
| **B** | 6 | 356–540 | `0`–`8` | 3/6 | Strong policy vectors (`2505199`: 8/8 traced) coexist with purely conceptual summaries (`2509557`: 0 nums) |
| **C** | 18 | 340–737 | `1`–`16` | 2/18 | Highest quantitative density; `2503389` (11/11 traced, explicit CI & ratio) vs. `2522820` (737w cramped, no Keywords) |
| **D** | 4 | 397–448 | `0`–`8` | 1/4 | Network/OR papers excel when pairing headline KPIs with explicit congestion/regime thresholds (`2516219`: `fb/Cb > 0.85`, `xb > 0.3 L_tot`) |
| **E** | 4 | 407–521 | `2`–`11` | 1/4 | **4/4 papers had 0 untraced numbers** (100% body traceability across all 4 Track E originals) |
| **F** | 5 | 343–527 | **`0`–`1`** | **5/5** | Policy/ICM summaries frequently use qualitative/structural findings on Page 1 — **definitive proof that substantive number count must never be a hard pass/fail gate** |

### 5.2 Per-Track Deep-Read Original PDF Annotations (12 Representative 2025 A–F Originals)

| Team | Track | Source | Page | Selection Rationale | Format Notes (Title / Heading / Task Split / Keywords / 1-Page) | Content & Body Traceability Notes |
| --- | --- | --- | --- | --- | --- | --- |
| **2500836** | A | Original PDF (partial image p.1) | p.1 | Only Track A original; partial text layer | Bottom para + `Keywords` (typo: double semicolon `; ; Mont Carlo`) | Sensitivity robustness stated; top 80% image-embedded (requires visual check) |
| **2503268** | B | Original PDF | p.1 | High-detail ODE + sensitivity | 540w, **omits `Summary` heading**, 7 paras, `Keywords:` present | Strong metrics (`0.446→0.692`, Morris/local partial derivs, Big Sur transfer), **but `0.692` and `1,532,000` absent in body** (drift) |
| **2505199** | B | Original PDF | p.1 | **Exemplar** decision vector | 480w, centered `Summary`, 3 tight paras, `Keywords:` present | Concrete optimal policy (`12,000/day`, `8%` tax, `$15` fee, `30/40/20%` split), 4-region transfer, Memo; **8/8 traced (0 drift)** |
| **2509557** | B | Original PDF | p.1 | Zero-number O-award contrast | 387w, centered `Summary`, 3 paras, 10 Keywords | Purely qualitative System Dynamics + L-BFGS-B narrative (**0 substantive numbers**) |
| **2501869** | C | Original PDF | p.1 | **Checker calibration case** | 391w, centered `Summary`, `In Question 1/2/3`, `Keywords:` | `49.2%`, `46.7%`, `42.5%` on p.1 vs. `49.23%`, `46.67%`, `42.49%` in body table → **calibrated rounding-tolerant matching in `summary_checker.py`** |
| **2503389** | C | Original PDF | p.1 | **Exemplar** 2025 C Summary | 375w, centered `Summary`, 6 crisp bold topic anchors, `Keywords:` | `143`/`76` medals, `88.09%`/`94.12%`, 95% CI `1.00–8.00`, `1.7x` coach ratio; **11/11 traced (0 drift)** |
| **2522820** | C | Original PDF | p.1 | **Counter-example** (verbose) | **737w** cramped wall of text, conversational opening, **no `Keywords:`** | 16 substantive numbers (all traced), but dense layout harms 90s scannability |
| **2516219** | D | Original PDF | p.1 | **Exemplar** OR/Network | 397w, centered `Summary`, 3 clean task paras, `Keywords:` | `41.7%` surge, `0.38` loss, `$2.1M`, `+44.1%` bus, `-14.6%` Gini, `+58%` welfare, `BCR=1.41`, explicit phase thresholds (`fb/Cb>0.85`); **8/8 traced** |
| **2519935** | D | Original PDF | p.1 | Preprocessing + task labels | 433w, centered `Summary`, `For task 1/2/3`, `Keywords:` | Strong concrete metrics (`+14%`, `-25%`, `+18.3%`, `-82.9%`, `65 min`, `2.31x`); 3 numbers (`82.9`, `65`, `2.31`) absent in extracted body text |
| **2508861** | E | Original PDF | p.1 | Dual-model ecology | 407w, centered `Summary`, `Model I` / `Model II`, Chinese `；` typo in Keywords | Concrete comparison (`6.42` vs `5.01`), eco `243.58`, econ `$13,484.36/mo`, weights `0.45`/`0.57`; **6/6 traced (0 drift)** |
| **2517273** | E | Original PDF | p.1 | High-impact comparative E | 486w, **omits `Summary` heading**, 5 paras, `Keywords:` | `-35%` pests, `+25%` yield, `80%` organic, `+45%` soil, `+60%` biodiversity, `+48%` 20-yr ROI, `20%→35%` sensitivity; **11/11 traced (0 drift)** |
| **2504223** | F | Original PDF | p.1 | Policy Track F (0 nums) | 527w, centered `Summary`, `For Task 1/2/3` + sensitivity, `Keywords:` | Clean causal/policy methods (VBGMM, multi-period DiD, Cox, SEM) & segmented recommendations; **0 substantive numbers** |
| **2517199** | F | Original PDF | p.1 | **Counter-example** (float ptrs) | 380w, centered `Summary`, `For problem 1/2/3`, typo (`mdoel`), `Keywords:` | **Writes `(Results: Figure 4, 5, 11)` and `(Results: Figure 13)` on Page 1** instead of stating findings → broadened `INTERNAL_REF_RE` to catch `Results: Figure N` |

### 5.3 Checker Calibration Insights From the 38 Original A–F PDFs
1. **Rounding-tolerant traceability (`C 2501869`):** Summary rounded `49.23%`, `46.67%`, `42.49%` → `49.2%`, `46.7%`, `42.5%`. Exact string matching produced 3 false positives; adding half-ULP precision tolerance (`<= 0.5 * 10**(-d)`) eliminated the false positives while still failing on true drift or deleted body support.
2. **Expanded forward-reference detection (`F 2517199`):** Broadened `INTERNAL_REF_RE` to flag `(Results: Figure 13)` / `Results: Table N` in addition to `as shown in Figure N`.
3. **2026 A/B/D/E/F Scan Backfill Note:** Local 2026 O-award corpus covers Track C (19 rebuilds + 1 original scan); 2025 original PDFs now cover **all 6 tracks A–F** (38 papers). If 2026 A/B/D/E/F single-page scans are shared later, they can be appended directly to this table.

---

## 6. 2025 MCM Problem C Two-Version Controlled Summary Experiment

To test **content compression** vs. **visual hierarchy** under identical facts and `12pt` typography, we constructed two self-contained, `pdflatex`-compiled Summary Sheets from the shared 2025 MCM C `key_results.csv` fixture (aligned with Issue #3 PR #13):

- **Fixed controls:** Exact same 2025 MCM C fact set (USA `42.34` gold / `[116.2, 134.8]` 95% PI; China `38.62` gold; Great Britain `18.50` gold; Great Coach effect `+2.15` medals / `p=0.008`; host boost `+14.2%`; first-medal probability `34.6%`; sensitivity bound `±15%` budget → `±1.8` medals), exact same `12pt` `newtxtext`/`newtxmath` font, exact same official 3-column header and margins.
- **Anonymous randomized order for blind 90-second teammate readback:**
  - **Version A (Blind ID: `Draft-Alpha`, Visual-Hierarchy Focus):** Explicit bolded task anchors (`Task 1 (2028 Forecast):` … `Task 4 (IOC/NOC Strategy):`), selective bolding on headline numbers + baselines + triggers, generous paragraph rhythm (~360 words).
  - **Version B (Blind ID: `Draft-Beta`, Content-Compression Focus):** Tighter narrative compression (~305 words) using smooth transitions (`First,`, `Second,`, `Third,`, `Finally,`) with minimal bolding, testing whether fewer words beat structured visual anchors under a 90-second skim.
- **Compilation & Automated Gate Verification:** Both versions compile cleanly to **strictly 1 page** via `pdflatex` (verified by `tests/test_summary_checker.py` and the experiment script in `reports/summary_ab_experiment/`).
- **Traceability Ablation Verification (Acceptance Criterion 3):** Deleting any supporting metric (e.g., `42.34` or `+2.15`) from the body text or `reports/key_results.csv` is immediately flagged by `summary_checker` with the exact missing value and location.

### 6.1 Blind 90-Second Readback Protocol & Recording Sheet (For Independent Teammate)

> **Instructions for Teammate (`echo5177`):** Open `Draft-Alpha` and `Draft-Beta` in the randomized order assigned below. Set a **90-second** timer per draft (experimental observable only, not an official threshold). Without looking back at the PDF, immediately write down the answer and numeric evidence recalled for each of the 4 tasks, plus any missed or misread items.

| Blind Draft ID | Assigned Read Order | Compiled Pages | Font Size | Substantive Nums | Bold Spans | T1 Answer & PI Recalled | T2 First-Medal & Host Effect Recalled | T3 Great Coach Effect & Significance Recalled | T4 Recommendation & Boundary Recalled | Omissions / Misreads | Time (s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Draft-Alpha** (Visual Hierarchy) | 1st | 1 | `12pt` | 6 | 10 | *Pending teammate blind readback* | *Pending teammate blind readback* | *Pending teammate blind readback* | *Pending teammate blind readback* | *Pending* | `<=90` |
| **Draft-Beta** (Content Compression) | 2nd | 1 | `12pt` | 6 | 3 | *Pending teammate blind readback* | *Pending teammate blind readback* | *Pending teammate blind readback* | *Pending teammate blind readback* | *Pending* | `<=90` |

---

## 7. Controlled Clean-Context Subagent Verification Experiment

To empirically verify that the upgraded `nodes/paper_reviewer/prompt_summary_reviewer.md` and the **clean-context subagent audit** protocol genuinely improve defect detection without introducing false alarms, we ran a controlled A/B experiment using two independent fresh-context subagents (`research`, `flash` model) on the exact same defective 2025 C Summary Sheet + Body + `key_results_2025c.csv` fixture containing **6 seeded real-world defects** plus **1 legitimate rounding control**:

| Ground-Truth Item (Seeded in Fixture) | Control Arm (Pre-Issue-#6 15-Line Prompt) | Treatment Arm (Upgraded Issue #6 Prompt) |
| --- | --- | --- |
| **D1 — Drifted number:** Summary/CSV says USA `42.34` golds, Body says `39.10` | Caught | **Caught** (`Fail`, exact reconciliation fix) |
| **D2 — Deleted body support:** `+2.15` in Summary/CSV, deleted from Body | **MISSED** (checked CSV only, missed body deletion) | **Caught** (`Fail`, exact deletion flagged) |
| **D3 — Prompt-recap bloated opening & scoreboard dump:** 76-word prompt recap + 5-country scoreboard (`15.20`, `12.40`) + standalone `$p=0.008$` | Partial (flagged filler & missing CSV; missed scoreboard/p-value clutter) | **Caught all** (`Fail` on prompt-recap & untraceable scoreboard; `Warn` advising removal of `$p=0.008$`) |
| **D4 — Internal forward float pointers:** `as shown in Figure 4 and Table 2`, `(Results: Figure 7)` | Caught | **Caught** (`Fail`, exact quotes) |
| **D5 — Format non-compliance:** Missing 3-col header, `Abstract` vs `Summary`, zero body bolding, missing `Keywords:` | **MISSED ALL 4** | **Caught ALL 4** (`Fail` on every item) |
| **D6 — Vague Task 4 & missing boundary/sensitivity:** Generic `"useful recommendations"`, omits `top-16` trigger, `±15% -> ±1.8` medals, and IOC boundary | Caught | **Caught** (`Fail`, concrete trigger & boundary extracted from Body/CSV) |
| **C1 — Rounding control (must NOT false-alarm):** Summary `34.6%` vs. Body `34.62%` | **FALSE POSITIVE** (flagged as discrepancy) | **PASS** (explicitly recognized as legitimate 1-decimal display rounding) |
| **Overall Experiment Score** | **3.5 / 6 defects caught · 1 false positive** | **6 / 6 defects caught (100%) · 0 false positives** |

**Takeaway:** Running a **clean-context subagent** with the upgraded `prompt_summary_reviewer.md` raised defect recall from **58% (3.5/6) to 100% (6/6)** while dropping false positives on legitimate Summary rounding from **1 to 0**, directly validating both the prompt upgrade and the clean-context subagent audit workflow.
