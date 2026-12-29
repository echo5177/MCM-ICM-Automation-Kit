# Competition Operations — Official Rules Preflight & Running the 96 Hours

The rest of this Skill governs *what a good paper contains*. This file is the **single source of truth** for **official COMAP rules preflight** and **how the work gets done under a 96-hour deadline** — where most teams actually lose the award because a correct model reaches the writer too late or breaks a submission rule.

---

## 1. Official COMAP Rules Snapshot — VERIFY BEFORE RELYING ON THIS

> **This block is a snapshot, not authority.** COMAP updates rules between cycles (page counting, AI disclosure, formatting, file limits). At **Step 0** of every contest, verify the live instructions at `https://www.contest.comap.com/undergraduate/contests/mcm/instructions.php` and record what you found — contest year, contest window, page limit and what it counts, minimum font size, per-page header requirements, anonymity rules, AI disclosure rules and placement, file naming and size cap — in **`reports/rules_snapshot.md`** with source URL and access date.
>
> Whenever live official instructions disagree with this snapshot, **the official instructions win** and this file must be updated.

**Last checked 2026-09-28 against COMAP's posted 2027 instructions:**

- **25-page counted limit** for the entire submission: Summary Sheet, Table of Contents, solution body, reference list, notes, appendices, **code**, and any problem-specific deliverable (letter, memorandum, or article).
- **Report on Use of AI:** Teams that used any AI tool add a section titled **Report on Use of AI** *after* the end of the report (after References). It has no page limit and **does not count** toward the 25-page limit. Cite AI tools used both in the report and (when required by the active COMAP AI policy) in References.
- **Typography:** English, readable font of **at least 12-point** type (`submission_checker` fails a document class below `12pt` and warns on smaller `\fontsize`). Never shrink fonts or spacing to fit 25 pages.
- **Per-page headers & continuous numbering:** **Every page carries the team control number and physical page number at the top.** Keep physical page numbering continuous from Page 1 (Summary Sheet = Page 1); resetting `\setcounter{page}{1}` after the ToC hides 2 pages and caused multiple 2026 O papers to accidentally overrun to 26 pages.
- **Anonymity:** Zero names of students, advisors, or institutions anywhere — including PDF metadata (`Author`, `Title`, `Creator`) and imported PowerPoint/SVG diagrams. The control number is the sole identifier.
- **Single PDF deliverable:** Named `<control number>.pdf`, under **25 MB** (COMAP's *Procedures and Tips* recommends 20 MB; the Kit checks 20 MB). Do not attach separate programs, datasets, or spreadsheets; judges do not open them.
- `submission_checker` enforces the mechanical items above automatically.

---

## 2. The First Hour Belongs to a Person

Before proposing any model, a human reads the problem and fills two columns of `reports/requirements.csv` for every requirement (including letters/memos):

- **`turns_on`**: one plain sentence on what the requirement turns on — the trade-off, binding constraint, ratio, or penalty that decides the answer (e.g., *"how much to over-buy when a unit short costs five times a unit over"*, not *"stochastic optimization with asymmetric penalties"*).
- **`expected`**: what the answer should look like, with a rough magnitude or direction.

**The agent does not write these two columns and does not propose a modeling route until they exist.** Three empirical reasons (from the CUMCM 2026 post-mortem):

1. An AI-proposed framework adopted in the first 90 minutes went unchallenged through eight drafts and never once stated what its key question turned on.
2. Default AI frameworks are generic ("forecast + storage + rolling control") — thousands of competing teams receive the same template, and COMAP grades papers comparatively against every other paper on the same problem.
3. `expected` turns computation into insight: when the model disagrees with expectation, you either catch a bug or earn an O-level narrative sentence (*"we expected X; the model gives Y because..."*).

Later, each row's `turns_on` opens that task's section in the body and its paragraph on the Summary Sheet.

**Explaining back:** Before any model enters the paper, a team member explains it without notes in a few sentences: inputs, outputs, why this and not something simpler. COMAP judges call adopting an unexplainable component *"the classic red herring of the contest."*

**Fresh-reader check:** During the contest window, outside readers are forbidden, so the fresh reader (who reads the Summary and first 3 pages early and flags confusion) must be a teammate who did not draft those pages.

---

## 3. The Model Ladder

For every modeling requirement, the pipeline writes `reports/model_ladder.csv`: **rung 0** is the naive baseline (grouped mean, linear fit, uniform simplex, rule-of-thumb), and each higher rung adds one component, evaluated on the **same metric** (out of sample wherever applicable). **A component stays only if it wins**, and the comparison is reported in the paper because judges never see the code (`model_ladder` fails if a kept rung loses to a simpler one without an explicit documented reason).

Build in strict order:

1. **Rung 0 for every requirement first** before polishing any single task. A paper with a valid number for every requirement is an Honorable Mention floor; a paper with Task 1 perfected and Task 4 blank is not.
2. **Add one component at a time**, re-run, log the rung. Rejected rungs stay in the table and earn a concise justification sentence.
3. **Ablate downward too — remove the main component.** In the CUMCM 2026 post-mortem, removing the elaborate controller improved total cost by 5.2%, and a direct quantile rule matched showcased papers — yet 20 sensitivity sweeps never tested *"with vs. without the controller."* Record ablation order when components interact.

---

## 4. Contest-Window Integrity Rules (Team and Agent)

From problem release until submission, COMAP rules govern every action taken on the team's behalf, including agent searches:

- **No human outside the team:** Not advisors, classmates, forums, or paid services.
- **No contest discussion pages or other teams' solutions:** COMAP actively monitors the web (*"Unsuccessful Participant - Web"* / *"Disqualified - Web"*). Do not search the problem title/number; never open CSDN, Zhihu, Bilibili, Xiaohongshu, Weibo, Reddit, Quora, Math.SE, WeChat articles, contest-service sites, or GitHub repos created after problem release. `source_checker` fails any URL on blocked discussion hosts (and scans both manifests and `.tex`/`.bib` files).
- **Primary sources only:** Agencies, dataset repositories, peer-reviewed journals, textbooks, official engineering/software documentation. Record every source in `reports/data_source_manifest.csv` as it is used.
- **Log every AI tool as it is used** in `reports/ai_use_log.csv` (including LLMs, translators, code copilots, and any illustrative image generator). Generate the draft Report on Use of AI from the log via `scripts/build_ai_report.py`.
- **Keep the repo private** until official contest results are announced.

---

## 5. Three Lanes & The Handoff Contract

Work divides into three lanes with independent done-conditions (even for a solo entrant or human + agent):

```text
Modeling lane   problem interpretation -> candidate routes -> formulation -> assumptions -> validation plan
Coding lane     data audit -> implementation -> model ladder -> experiments -> figures/tables -> results ledger
Writing lane    outline -> figure storyboard -> body draft -> Summary Sheet -> executive letter/memo
```

Start the **Writing lane** before the **Modeling lane** finishes. Waiting for final numbers before drafting causes thin 14-page papers; draft structure, notation, assumptions, and figure frames early against **visibly marked placeholders** (`[TBD: ...]`) and bind final numbers automatically via `scripts/export_ledger_tables.py` and `result_checker`.

### Handoff Contract (Mandatory Whenever Numbers Cross Lanes)

For two teammates use `MCM_Workflow_Automation_Kit/docs/team_handoff.md` in the scaffold. Rotate lead and challenger by claim. Independently recompute one result from the other's branch before integration. Preserve the reviewed PDF separately and test its hash and an offline rebuild in a clean directory. A role simulation does not sign for a person.

| Field | Why |
| --- | --- |
| **Quantity** | Exact name in words and symbol |
| **Units** | Single most common source of silent 10×–3600× errors |
| **Provenance** | Script, dataset/version, and parameter set that generated it |
| **Status** | `draft` / `validated` / `final` — prevents provisional numbers leaking into Summary |
| **Uncertainty** | 95% CI, IQR, VaR, or explicit *"point estimate only"* |
| **Interpretation** | One sentence on what it means for the decision |
| **Known risks** | What assumption or pending check could still move it |

---

## 6. Contest Clock (Fractional Milestones)

Compute exact clock timestamps from the real window in `reports/rules_snapshot.md`:

| Progress | Milestone |
| --- | --- |
| **~10%** | Problem chosen; human fills `turns_on`/`expected` in `requirements.csv`; every sub-problem mapped to input / output / decision variable / objective / constraint |
| **~20%** | Official data audited (or parameter table started); assumptions drafted; figure storyboard sketched; 2–3 genuinely distinct candidate routes outlined |
| **~35%** | **Rung 0 naive baseline running end-to-end for EVERY requirement**, producing real numbers in `model_ladder.csv` |
| **~50%** | Core models implemented, benchmarked against Rung 0, first real figures rendered |
| **~65%** | Complete body draft compiling on the official template, placeholders explicitly tagged |
| **~80%** | Validation, sensitivity/regime discovery, uncertainty, and ablations complete; results frozen |
| **~90%** | Summary Sheet and executive deliverable (letter/memo) written directly from final numbers |
| **~95%** | **Freeze** — no new modeling; only defect fixes, cross-section consistency, Visual QA, proofreading |
| **100%** | Rules re-check, AI Use Report (`build_ai_report.py`), switch `release_stage: final`, final judge review bound to `PAPER_SHA256`, full green v2 gate, `create_release_packet.py` |

Hitting **Rung 0 by ~35%** converts *"we have a plan"* into *"we have working numbers"* and prevents unfinished submissions.

---

## 7. Freeze Discipline, Page-Cut Triage & Draft-vs-Final

### Past Freeze (~95%)
Allow **only**: (1) defects that make a numerical/logical claim wrong, (2) missing required deliverables, (3) layout, captions, consistency, and proofreading, (4) AI Use Report and submission mechanics. Everything else moves to *Future Work* — unvalidated last-hour model changes invalidate numbers across the entire paper. *(Exception: if a diagnostic uncovers a strong unmodeled predictor $|r| > 0.8$ or a factual bug before final freeze, fix it — see `modeling_methods.md` Audit 1.)*

### Page-Cut Triage (When Over 25 Counted Pages)
Never shrink fonts below `12pt` or delete the sole evidence backing a Summary claim. Cut strictly in this order, re-checking Summary against Body after each cut:
1. Repeated explanations and restated assumptions;
2. Thin subsections merged cleanly into neighbors;
3. Oversized figures resized or combined into multi-panel grids (staying legible at 100% zoom);
4. Secondary narrative details — **never** cut a required deliverable, sensitivity consequence, or number cited on Page 1.

### `draft` vs. `final` Stage
Keep `"release_stage": "draft"` in `workflow_config.json` while iterating so rebuilds only warn on stale `PAPER_SHA256` bindings. Flip to `"final"` **once** on the frozen submission PDF, complete the multi-role judge review bound to that exact `PAPER_SHA256`, achieve `NO KNOWN DEFECTS` in `v2_gate`, and build the release packet.

---

## 8. Pre-Contest Preparation Checklist

Build all of these *before* problems drop:
- Compiling LaTeX skeleton (`templates/paper_main.template.tex`) with Summary Sheet header, continuous physical page numbering, per-page control-number header, tuned float parameters, and clean `booktabs` notation/parameter table macros;
- Shared `src/figure_style.py` (`templates/figure_style.template.py`) fixing palette, typography, PDF+PNG export, and US Letter widths;
- Ledger templates (`requirements.csv`, `model_ladder.csv`, `param_ledger.csv`, `ai_use_log.csv`, `data_source_manifest.csv`) plus `scripts/export_ledger_tables.py` (for `param_ledger.csv` and `model_ladder.csv`);
- Kit checks running green on the empty scaffold (`scripts/new_problem.py`).

Related: `award_patterns.md` (empirical O-paper benchmarks & skeleton), `problem_playbook.md` (Hours 0–6 A–F routing), `paper_standards.md` (layout & drafting), `judge_rubric.md` (release review).
