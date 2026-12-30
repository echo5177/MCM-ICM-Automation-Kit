# Judge-Style Review Rubric (Aligned 1:1 with `judge_review_gate.py`)

Use this rubric **after** deterministic workflow checks pass. Score all **6 exact machine-readable categories** from `0` to `5`, revise every category below `4` before final release, and bind the final review to the exact submission PDF's SHA-256.

---

## 1. Multi-Role Review Loop (Run Before Scoring)

Use four isolated contexts. Start the reader with the original question and attachments before a draft exists. Give the judge the problem and PDF, the verifier the evidence for independent arithmetic, and the challenger the data for a simpler comparison. Do not share grades, the author's story or another role's results. The coordinator reconciles only after the four returns. Follow `MCM_Workflow_Automation_Kit/nodes/paper_reviewer/README.md` and preserve `reports/workflow/independent_review.json`. The following are checks within those roles.

**Judges' Commentaries, The UMAP Journal (2017).** In 38(3), p. 292, ask what dam count and locations the recommendation actually selects and under which assumptions. On p. 350, distinguish cooperation from traffic interaction and name the measurable tipping point. In 38(2), p. 150, test whether faster screening preserves safety and reduces waiting variability. On p. 184, ask how missing data and subjective weights change a city metric. Adapt the questions to the current task. These examples do not establish scoring weights.

1. **Verifier pass (`nodes/paper_reviewer/prompt_verifier.md`):** Re-derive headline numbers, sanity-check table identities ($P=V\cdot I$, mass/energy balances, unit prices), and run the `modeling_methods.md` anti-error checklist. Any unresolved **BLOCKING** defect (wrong number, sign/constraint/feasibility bug, data leakage, Summary–Body–Memo numeric drift, or claimed-but-absent analysis) caps `modeling_quality`, `data_evidence`, and `results_interpretation` **below 4**.
2. **Construct-validity pass (`nodes/paper_reviewer/prompt_construct_validity.md` + `model_semantic_audit.md`):** Verify that every index, weight, proxy, functional form, and threshold actually measures what it claims. Any unresolved **INVALID** construct on which a headline conclusion depends caps `modeling_quality` and `data_evidence` **below 4**.
3. **Alignment review (error-finding vs. marking alignment):** *Error-finding* asks *"is anything wrong?"*; *alignment* asks *"does what the problem setter expects appear clearly where a judge will look?"* On the first draft — and after each major revision — write a **reference-solution hypothesis** per question *before* reading the paper, then grade `hit / partial / missing` + page number against nine questions:
   1. Are prompt-stated values used as the baseline? (`modeling_methods.md` Audit 3)
   2. What planted data or domain structure did the setter include, and did the paper name and model it? (Audit 2)
   3. How would a reference solution forecast/estimate each core quantity, and were strong predictors ($|r| > 0.8$) screened? (Audit 1)
   4. Does any step use future information, including implicitly? (Audit 4)
   5. Do asymmetric penalties, cliffs, or constraints enter the model explicitly? (Audit 5)
   6. Does every contrasted strategy report its reliability/tail distribution, not just averages? (Audit 6)
   7. Does every requirement in `reports/requirements.csv` get a clear one-sentence answer located in the body and on Page 1?
   8. Does any diagnostic scatter/heatmap expose visible clusters, bands, or failure pockets that the model ignored?
   9. Does *Weaknesses / Future Work* mention an obvious, easily modeled relation that belongs inside the core model?

*(Calibration anchor: read COMAP's published **Judges' Commentaries** in The UMAP Journal for similar past problems before writing the alignment hypothesis.)*

**Two review-loop rules:** (a) Page-cutting/polishing rounds may **never** delete the sole evidence behind a Summary claim; (b) when review uncovers a missing analysis (sensitivity, out-of-sample validation, ablation), **generate and fold it into the paper — do not merely flag it**.

---

## 2. Exact Six Scored Categories (0–5 Scale)

These six keys match `MCM_Workflow_Automation_Kit/mcm_workflow_kit/judge_review_gate.py` and `templates/judge_review.template.md` verbatim. Both **Award Skeleton** (`award_patterns.md`) and **Construct Validity** (`model_semantic_audit.md`) are explicitly folded into their owning gate keys below.

### 1. `format_presentation` — Format, Visuals, Submission Integrity & Award Skeleton
- **Checks:** Official MCM/ICM Summary Sheet layout (title above centered `Summary`, Keywords line); continuous physical page numbering from Page 1 (no post-ToC reset); `>= 12pt` readable font; per-page control number + page number header; zero anonymity leaks (including PDF metadata); zero colored link boxes; zero landscape pages; zero half-empty pages on `contact_sheet.png`; crisp vector figures (`>= 7–8 pt` rendered, zero label collisions, zero missing glyphs, zero template/placeholder leftovers); zero team/tool/worklog traces; AI Use Report placed strictly after References and cleanly formatted.
- **Award Skeleton coverage:** Carries Restatement, Our Work + full-width workflow diagram (pp. 3–4), Assumptions & Justification, Notation (with units), dedicated Sensitivity Analysis, and Strengths & Weaknesses; first model starts by ~page 7.
- **Hard caps:** Any `submission_checker` failure or `paper_hygiene_checker` team/tool-trace failure caps `format_presentation` **< 4**.
- **Anchors:** `5` = publication-grade contest layout, crisp visual hierarchy, zero drift/glitches; `4` = clean, compliant, minor polish only; `<= 3` = layout defects, dense text walls, missing skeleton sections, or submission violations.

### 2. `problem_fit` — Requirement Coverage, Framing & Deliverables
- **Checks:** Every requirement in `reports/requirements.csv` answered completely in order; Restatement shows genuine grasp of every sub-task; Summary Sheet opens each task with *what it turns on* + quantitative answer + method clause (answer-first, not method-first); every requested deliverable (Letter, Memorandum, Policy Brief, Article) appears as a standalone, audience-tailored section carrying verified numbers; assumptions pass the **Over-Idealization Test** (`problem_playbook.md`) and are explicitly referenced where used; **Reasons for Model Selection** precede each core model.
- **Hard caps:** Omitting a required sub-task or executive letter/memo, or assuming away the core trade-off/nonlinearity of the prompt, caps `problem_fit` **<= 2**.
- **Anchors:** `5` = complete alignment on every sub-task, crisp `turns_on` framing, executive-ready deliverable; `4` = all requirements met cleanly with solid justification; `<= 3` = thin coverage on a task, vague assumptions, or missing rationale.

### 3. `modeling_quality` — Mathematical Clarity, Model Ladder & Construct Validity
- **Checks:** Governing equations, state/decision variables, constraints, and solution algorithms are mathematically unambiguous and consistent with code; **Rung-0 baseline + progressive ladder + downward ablation** recorded in `reports/model_ladder.csv` and presented in the paper (complex components kept only when proven to win); every index, proxy, functional form, and threshold passes the **8-item Construct Validity Audit** (`model_semantic_audit.md`) with verified derivative signs and boundary behavior.
- **Conditional Mechanistic & Derivation Rigor** *(apply strictly for Track A and physical/dynamical Track B & E models)*:
  - Dimensional homogeneity verified across every equation + explicit units column in Notation;
  - Initial and boundary conditions stated clearly enough to guarantee uniqueness;
  - Numerical integrator justified for stiffness (`Radau`/`BDF`) with verified step-size/grid convergence ($< 1\%$ drift on halving);
  - Analytical/asymptotic/degenerate-case and conservation self-checks executed before results;
  - Any explicitly requested analytical derivation delivered cleanly in full.
- **Hard caps:** Unresolved verifier BLOCKING math/sign/constraint bug or unresolved INVALID core construct caps `modeling_quality` **< 4**.
- **Anchors:** `5` = airtight, parsimonious, construct-valid architecture with proven ladder/ablation gains (and full mechanistic rigor where applicable); `4` = sound math and valid constructs with minor refinements possible; `<= 3` = unjustified black-box/MCDA weights, sign/constraint bugs, or unvalidated complexity.

### 4. `data_evidence` — Data Auditing, Parameter Provenance (L0–L3) & Validation
- **Checks:** Official dataset underwent forensic auditing (problem-defined validity rules before statistical outliers, multi-sheet Excel inspection, structural zeros vs. missingness, exact key joins, anti-lookahead alignment, reconstructible preprocessing attrition log); external sources are primary, citable, and honestly role-classified (`source_role_checker`); every parameter logged in `reports/param_ledger.csv` with units, provenance tier (`L0–L3`), range, and citation (no magic numbers or `"source-justified assumption"` hand-waving); validation separates **internal feasibility** from **true out-of-sample / pre-update / external benchmark validation**, checking constructs against real-world anchors.
- **Hard caps:** Documentation/source cards masquerading as `true_dataset`, undocumented magic constants, or circular-only validation caps `data_evidence` **< 4**.
- **Anchors:** `5` = primary/triangulated data, forensic cleaning, predominantly L2–L3 parameters, rigorous non-circular validation (plus proprietary-data upgrade equation if public proxies limit fit); `4` = real sources and solid validation with minor L0/L1 gaps disclosed; `<= 3` = fabricated/unverified inputs, leakage, or no out-of-sample/external validation.

### 5. `results_interpretation` — Quantitative Clarity, Statistical Rigor, Sensitivity & Honesty
- **Checks:** Headline quantitative answers (with units and deltas vs. baseline) are prominent and **100% consistent** across Summary Sheet, Body, Tables, Figures, Conclusion, and Executive Deliverable; statistical reporting is complete (exact test + $H_0$, Pearson vs. Spearman, labeled SD/SEM/CI/PI, $\ge 2$ complementary error metrics + % over baseline); uncertainty quantification is treated as a primary result; sensitivity & robustness go beyond bland $\pm 10\%$ bars to uncover named regime shifts, knee points, or error boundaries across $\ge 2$ robustness tracks, with **every sensitivity subsection ending in a concrete consequence or operating boundary**; failure regions ($>10\%$ error pockets) and modest/unfavorable empirical findings are diagnosed honestly rather than hidden.
- **Hard caps:** Zero honest disclosure of any unfavorable/modest result, failure pocket, or limiting boundary caps `results_interpretation` **< 5** (signals cherry-picking); Summary–Body–Figure–Memo numeric drift or sensitivity stopping at *"the model is robust"* caps **< 4**.
- **Anchors:** `5` = crystal-clear, drift-free quantitative storytelling, complete stats/UQ, regime-discovering sensitivity with consequences, candid failure-region diagnosis; `4` = solid results, sensitivity, and interpretation with minor polish needed; `<= 3` = inconsistent numbers, unlabeled uncertainty, or generic sensitivity filler.

### 6. `originality_insight` — Distinguishing Idea, Actionable Decisions & Audit Depth
- **Checks:** Clear, memorable core idea or named mechanism grounded directly in equations (passes the **Deletion Test** in `problem_playbook.md`); demonstrates real innovation on Tiers 1–5 (controlled comparison, adaptive parameterization, analytical/solver exploit, role-separated coupling, or beyond-prompt physical/economic insight); recommendations are **concrete decisions** (action, owner, trigger threshold, timeline, quantified payoff, cost, failure boundary, monitoring KPI — not topic headings) and include counter-intuitive or myth-busting insights where supported by the math; Limitations are structured as specific operating boundaries & mitigations rather than generic apologies.
- **Hard caps:** Audits remaining purely at L0–L1 (no structural decomposition L2 or falsifiable mechanistic signature L3) cap `originality_insight` **<= 4** (`5` requires genuine L2/L3 analytical depth or Tier 4–5 insight).
- **Anchors:** `5` = unmistakable O-grade intellectual signature (L3 falsifiable insight / structural law + crisp decision-ready playbook); `4` = thoughtful, well-differentiated modeling and concrete recommendations; `<= 3` = generic template pipeline, rhetorical novelty, or vague topic-heading advice.

---

## 3. Machine-Readable Output Contract (`reports/workflow/judge_review.md`)

`judge_review_gate.py` parses the header of `reports/workflow/judge_review.md` verbatim. Write the exact SHA-256 of the reviewed PDF (`sha256sum` / `Get-FileHash -Algorithm SHA256`), `RELEASE`, and all six `SCORE` lines at the top of the file:

```markdown
# Judge-Style Review

PAPER_SHA256: <64-char lowercase hex sha256 of current paper PDF>
EVIDENCE_SHA256: <64-char lowercase hex sha256 of the reviewed independent_review.json>
RELEASE: APPROVED

SCORE format_presentation: 4
SCORE problem_fit: 5
SCORE modeling_quality: 4
SCORE data_evidence: 4
SCORE results_interpretation: 4
SCORE originality_insight: 4

## Verifier Pass Summary
- Blocking findings: 0 (list re-derived headline numbers & sanity identities checked)

## Construct Validity Summary
- Invalid core constructs: 0 (list key indices/proxies audited)

## Alignment Review Summary
- Reference-solution hits / partials / misses per requirement

## Category Justifications & Revision Notes
- format_presentation: ...
- problem_fit: ...
- modeling_quality: ...
- data_evidence: ...
- results_interpretation: ...
- originality_insight: ...
```

---

## 4. Final Release Criteria (`release_stage: final`)

Set `RELEASE: APPROVED` only when **all** conditions hold simultaneously:
- All deterministic workflow nodes pass (zero `fail` in `v1_gate` / `v2_gate`);
- Every row of `reports/requirements.csv` is answered, located in the body, and stated with numbers on the Summary Sheet;
- Full contact-sheet and critical-figure Visual QA passed;
- Verifier pass has zero unresolved BLOCKING findings and Construct Validity pass has zero unresolved INVALID core constructs;
- All 6 `SCORE` categories meet or exceed the configured minimum (`>= 4` by default), with review trajectory non-regressing (`review_trajectory_report.md`);
- Missing analyses surfaced in earlier rounds were **generated and folded into the paper**, not left as notes;
- Every serious finding retains its ID, physical page, evidence, remedy and passing recheck on this version. An independent teammate has ruled on every dispute or dismissal with reasons.
- `EVIDENCE_SHA256` matches the completed four-pass evidence and `PAPER_SHA256` matches the exact final submission PDF, remaining assumptions and risks are candidly disclosed.
