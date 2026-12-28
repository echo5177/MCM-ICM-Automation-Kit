---
name: "mcm-icm-competition-paper"
description: "Use when planning, executing, reviewing, or repairing an MCM/ICM mathematical modeling paper or simulation workflow. This skill governs Codex behavior for contest-style papers: problem interpretation, external data acquisition, model design, figure/table planning, LaTeX/PDF production, visual QA, judge-style review, and release readiness. It is especially relevant when the user asks to run an MCM/ICM project end-to-end, improve a poor paper, create a workflow diagram, or decide whether an automation Kit pass is enough."
metadata:
  short-description: "Build and review contest-grade MCM/ICM papers"
---
# MCM/ICM Competition Paper

Use this skill to make an AI coding agent behave like a disciplined MCM/ICM paper builder, not a fast artifact generator. The goal is a contest-grade paper with traceable computation, credible modeling, high-information figures, strong visual presentation, and judge-facing argument quality.

## Core Doctrine

- A workflow pass is not a final-paper pass.
- Do not lower gates to match weak output. Improve the output or record the block.
- Do not generate the final paper in one jump. Move through checkpoints.
- Treat the opening Summary Sheet and first workflow/model figure as scoring-critical artifacts.
- Prefer real data, calibrated parameters, and explicit limitations over impressive but unsupported simulations.
- Keep deterministic scripts and Kit checks, but use this Skill to control judgment, sequencing, and quality.

## Reference Map (10 Single-Responsibility Files)

Read each reference when entering its contest phase (zero duplicated statistics or conflicting rules):

| Reference | Contest Phase | Owns (Single Source of Truth) |
| --- | --- | --- |
| `references/competition_operations.md` | Hours 0–96 | Live COMAP rules preflight & snapshot, first-hour `turns_on`/`expected`, model ladder, contest-window integrity, 3 lanes + handoff contract, 96h clock, freeze & page-cut triage |
| `references/problem_playbook.md` | Hours 0–6 | Empirical **Track A–F playbooks** (188 O papers + all 41 × 2026 A–F O papers), 5 sub-problem task matrices, 5-category Assumption Checklist + Over-Idealization Test, 5-Tier Innovation Ladder + Deletion Test |
| `references/data_standards.md` | Hours 2–16 | Official dataset forensic audit (problem-defined rules first, multi-sheet Excel, exact key joins, anti-lookahead), source roles, `param_ledger.csv`, preprocessing attrition log, proprietary-data upgrade paths |
| `references/modeling_methods.md` | Hours 6–64 | Modeling discipline, coding pitfalls, model-family traps, **L0–L3 parameter & L1–L3 audit-depth ladders**, 18 alignment & generative audits, statistical reporting completeness, quantitative sensitivity vs. error propagation & 4 robustness tracks |
| `references/model_semantic_audit.md` | Hours 12–72 | Pre-modeling construct disentanglement, 8-item construct/proxy/causal/sign/threshold audit, prose & visual domain semantics |
| `references/figure_standards.md` | Hours 16–80 | 7-role figure composition & anti-bloat discipline, workflow visual hierarchy ($L^*$ contrast, dual-channel, embedded micro-plots, 40%-zoom test), `import_flowchart.py`, US Letter vector/matplotlib defaults, pragmatic AI-graphic boundary, Visual QA |
| `references/chart_types.md` | Hours 20–76 | 20-row claim-to-chart lookup table, per-chart "Drawn Right / Common Trap / Switch When" cards, neutral map hygiene, cross-paper visual consistency |
| `references/award_patterns.md` | Reference Anchor | Sole empirical SSOT for the **188-paper O corpus (2018–2026)**, 2018–2025 vs. 2026 shifts, per-track A–F medians, invariant section skeleton, figure density (P10 0.28 / median 0.58), and real 96h rush glitches |
| `references/paper_standards.md` | Hours 36–88 | Template & continuous physical page numbering (no post-ToC reset), layout/float tuning, answer-first Summary Sheet formula, Recommendations-as-Decisions, zero-drift SSOT discipline, executive letter/memo & Report on Use of AI gold standards |
| `references/judge_rubric.md` | Hours 64–96 | Multi-role loop (Verifier + Construct Validity + Alignment + Harsh Judge), exact 6 `SCORE` keys matching `judge_review_gate.py`, conditional Mechanistic/Derivation Rigor block, L0–L3 caps, and `PAPER_SHA256`/`RELEASE`/`SCORE` schema |

## Required Execution Sequence

When asked to run an MCM/ICM project end-to-end, follow this order unless the user explicitly asks for a narrower task.

0. **Official rules preflight.** Confirm the *current* contest rules from the official COMAP instructions rather than from memory or any snapshot: contest year and window, page limit and what it counts, minimum font size (`>= 12pt`), continuous physical page numbering, per-page control-number + page-number headers, anonymity, AI disclosure and placement, file naming (`<control>.pdf`), and size cap. Record them in `reports/rules_snapshot.md` with source URL and access date. Official rules always win over `references/competition_operations.md`.
1. **Problem intake & human first hour.** Inspect the repository, problem statement, available data, prior notes, and workflow config. **Then build `reports/requirements.csv` with the person**: one row per requirement in the statement's own words, including any letter or memo. The columns `turns_on` and `expected` belong to the person and come before any modeling route: one plain sentence on what the requirement turns on, and what they expect the answer to look like. **Do not write these two columns yourself and do not propose a route until they exist**; ask for them (`references/competition_operations.md`).
2. **Track routing & pre-execution plan.** Consult `references/problem_playbook.md` for the problem's COMAP track (A–F) and sub-problem task types. Offer 2–3 genuinely distinct candidate routes (the simplest among them) and let the Rung-0 baseline numbers choose (step 5), not the plan.
3. **Data needs & forensic audit.** Write `reports/external_data_needs.md` before searching external data. If official datasets ship, run the forensic audit in `references/data_standards.md` (problem-defined rules first, all Excel sheets, structural zeros vs. missingness, exact key joins, anti-lookahead) before writing Equation (1).
4. **Source & parameter provenance.** Acquire or log accepted sources with roles strictly separated (`official_problem`, `true_dataset`, `parameter_source`, `documentation_source`, `validation_source`, `scenario_assumption`). Never let documentation pages or source cards masquerade as `true_dataset`. Log every parameter with unit, L0–L3 provenance, range, and citation in `reports/param_ledger.csv`.
5. **Model ladder & focused tests.** Implement model code and focused tests before drafting prose. Build **Rung 0** (naive baseline) for *every* requirement first and record it in `reports/model_ladder.csv`; add components one rung at a time, keep a component only if it wins, and also ablate the main component downward. Run the relevant anti-error and generative audits in `references/modeling_methods.md`.
6. **Figures, ledger tables & visual assets.** Generate vector PDF + 300-DPI PNG figures using shared `src/figure_style.py`, following `references/figure_standards.md` and `references/chart_types.md`. Export reproducible LaTeX tables from ledgers (`scripts/export_ledger_tables.py`) to prevent Summary–Body–Table–Memo numeric drift. When a teammate hands over a flowchart they drew (ask early), import it via `import_flowchart.py` and place it as an ordinary portrait figure — never on a landscape page.
7. **Compile & Visual QA.** Compile the PDF with continuous physical page numbering (never reset `\setcounter{page}{1}` after ToC), run `visual_qa_packet` to render `contact_sheet.png` + individual pages + critical figures, and visually inspect the contact sheet and every critical figure at full zoom.
8. **Deterministic workflow checks.** Keep `"release_stage": "draft"` in `workflow_config.json` while iterating: `judge_review_gate` binds to the PDF's SHA-256 and every rebuild voids it, so draft mode warns without blocking while keeping every deterministic check active (`run_workflow.py --only ...` for targeted iteration).
9. **Multi-role judge-style review.** Apply `references/judge_rubric.md` through three passes before scoring all 6 exact keys (`format_presentation`, `problem_fit`, `modeling_quality`, `data_evidence`, `results_interpretation`, `originality_insight`) in `reports/workflow/judge_review.md`:
   - **Verifier pass** (`nodes/paper_reviewer/prompt_verifier.md`): re-derive headline numbers, check table identities, apply `references/modeling_methods.md`;
   - **Clean-context claim audit pass** (`nodes/paper_reviewer/prompt_claim_audit.md`): spawn a fresh, clean-context subagent (with zero prior chat history) after model recomputation, after page cuts, and before final freeze to audit untagged prose, captions, tables, Conclusions, and Memo against `reports/key_results.csv`;
   - **Construct-validity pass** (`nodes/paper_reviewer/prompt_construct_validity.md`): apply `references/model_semantic_audit.md` to every index, weight, proxy, sign, and threshold;
   - **Alignment review** (`references/judge_rubric.md`): write a reference-solution hypothesis per task *before* reading the paper, then grade hit/partial/missing against the draft.
10. **Iterate with trajectory tracking.** Revise until deterministic checks pass and all 6 judge scores meet the minimum (`>= 4`). Whenever review surfaces a missing analysis (sensitivity, out-of-sample validation, ablation), **generate and fold it into the paper — never merely flag it**. Track round-by-round scores via `review_trajectory`.
11. **Final release lock.** Generate/verify the post-References **Report on Use of AI** (`scripts/build_ai_report.py`), switch `"release_stage": "final"`, run the judge review once on the frozen submission PDF (recording its exact `PAPER_SHA256`), verify `v2_gate` returns `NO KNOWN DEFECTS`, and run `create_release_packet.py` (which exports `<control>.pdf` and SHA-256 manifest).

## Non-Negotiable Stop Conditions

Pause, report the issue, and do not claim final success when any of these occur:

- The paper is only a scaffold, lecture note, or technical memo rather than a contest paper.
- The Summary Sheet does not use a credible MCM/ICM-style format or lacks hard quantitative results.
- The primary workflow/model figure is sparse, generic, or only boxes and arrows.
- External sources are only source cards but are presented as if they were datasets.
- Model parameters are mostly hard-coded assumptions without a parameter table, provenance, or calibration/validation path.
- Page target, warning rules, or quality gates were weakened to make the current output pass (never lower thresholds without measuring against the O-award corpus via `scripts/measure_award_corpus.py`).
- The PDF contact sheet and critical figures have not been visually inspected after rendering.
- The paper has not passed multi-role judge review bound to the current `PAPER_SHA256`.

## Ledgers The Gate Reads

Four small tables carry what a judge cannot see in code and what a human must decide. Keep them updated continuously — never reconstruct them from memory at the end:

| File | Who writes it | What the gate does with it |
| --- | --- | --- |
| `reports/requirements.csv` | human writes `turns_on` and `expected` first; answers and `result_ids` fill in as models finish | every requirement answered, located, bound to its own `result_ids`, on the Summary Sheet; detects orphan sections (`requirement_checker`) |
| `reports/key_results.csv` | modeling pipeline (`result_id`, `entity`, `year`, `scenario`, `unit`, `precision`, `source_entry`, `evidence`, `req_id`) | single-source LaTeX macros/tables (`export_ledger_tables.py`) and cross-section claim consistency across Summary, figures, tables, conclusions, and Memo (`claim_consistency_checker`) |
| `reports/model_ladder.csv` | modeling pipeline | naive Rung-0 baseline per requirement; kept model must beat simpler rungs (`model_ladder`) |
| `reports/param_ledger.csv` | whoever puts a number into code | unit, L0–L3 origin, and valid source for every constant (`param_ledger`) |
| `reports/ai_use_log.csv` | whoever uses an AI tool, this agent included | printed Report on Use of AI names every logged tool (`ai_use_checker`) |

Log yourself as the first entry in `reports/ai_use_log.csv` (product, model, purpose) and append an entry whenever your role changes (code, experiments, drafting, review, translation).

During the contest window, `references/competition_operations.md` ("Contest-window rules") binds every search: never open contest-discussion pages or another team's solution; use primary sources only.

## Quality Gates & Final Reporting

Deterministic checks prove artifact existence, traceability, hashes, compile success, and mechanical consistency — they do **not** prove contest quality. Before finalizing, always report:

- deterministic checks run and results (including `v2_gate` status);
- visual QA performed (contact sheet + rendered PDF pages and critical figures inspected);
- multi-role judge-style review outcome, verifier re-derivations, and score trajectory (`reports/workflow/review_trajectory_report.md`);
- remaining risks, especially data limitations, proxy boundaries, and model assumptions.

## Commit & Changelog Discipline

For substantial work, batch commits by phase:

1. planning, rules preflight, and source/data records;
2. model code, model ladder, and focused tests;
3. generated figures, exported ledger tables, and paper draft;
4. QA fixes, judge review binding, and final release packet.

When maintaining the Kit itself, record non-trivial changes at the top of `CHANGELOG.md` (explaining *why*, noting rework honestly, keeping entries concise, and verifying gate-threshold changes against `reports/award_corpus_measurements.md`). Do not commit a final-paper artifact merely because it compiles — commit it only after Visual QA and judge-style review, or clearly label it as a draft.
