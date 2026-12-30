# MCM-ICM Automation Kit

[![CI](https://github.com/echo5177/MCM-ICM-Automation-Kit/actions/workflows/ci.yml/badge.svg)](https://github.com/echo5177/MCM-ICM-Automation-Kit/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

A reusable, one-click-migratable template for producing **contest-grade MCM/ICM (美赛) papers** with a deterministic **20-node quality gate** and an **empirically calibrated methodology Skill** built from **188 PDF files from the O-award collection (2018–2026)**, including a full-text audit of all **41 rebuilt 2026 O papers across Tracks A–F**.

It is a **template and quality system**, not a one-button paper generator. It raises the floor and encodes contest-tested engineering discipline; it does not replace modeling judgment or a human's final eye.

## The Three Layers

| Layer | What it is | What it guarantees |
| --- | --- | --- |
| **Kit** (`MCM_Workflow_Automation_Kit/`) | Deterministic v2 gate (**20 nodes**, pure-Python `pypdf` fallback, all-page Visual QA contact sheet, SHA-256 release packer) | **The floor:** no *known* defect (thin paper, lowered thresholds, sparse diagram, fake dataset, numeric drift, anonymity leak, missing judge sign-off) can pass silently. |
| **Skill** (`skill/`) | `mcm-icm-competition-paper` Skill: 10 single-responsibility references covering Tracks A–F playbooks, chart selection, L0–L3 audits, construct validity, layout, and judge rubric | **The brain:** empirical O-award conventions and structured judgment an AI coding agent follows from Hour 0 to Hour 96. |
| **Visual QA + Human Eye** | Full-page `contact_sheet.png` review + teammate verification | **The ceiling:** aesthetics, prose clarity, and genuine mathematical insight. |

A green gate means **`NO KNOWN DEFECTS`**, not a guaranteed award.

## Repo Layout

```text
MCM-ICM-Automation-Kit/
├── LICENSE                             # MIT License
├── pyproject.toml                      # pip / uv installable package + console entry points
├── environment.yml                     # 'mcm' conda environment (full modeling stack)
├── .github/workflows/ci.yml            # Ubuntu + Windows, Python 3.10 & 3.12 CI
├── MCM_Workflow_Automation_Kit/        # Canonical Kit (deterministic 20-node v2 gate)
│   ├── run_workflow.py                 #   CLI: --mode, --only, --stage, --json, --quiet
│   ├── import_flowchart.py             #   Import teammate PPTX/PDF/SVG flowchart as cropped vector PDF
│   ├── workflow_config.json            #   Canonical starter config (synced with templates/)
│   ├── mcm_workflow_kit/               #   20 nodes, orchestrator, pypdf fallback, console CLI
│   └── docs/Workflow_Node_Map.md       #   Complete 20-node reference map
├── templates/
│   ├── MCM-ICM_Summary.tex             # Official COMAP Summary Sheet header
│   ├── paper_main.template.tex         # Starter LaTeX paper (continuous page numbering, tuned floats)
│   ├── workflow_config.template.json   # Exact mirror of generic workflow_config.json
│   ├── run_all.template.py             # Starter modeling pipeline
│   ├── figure_style.template.py        # Shared US-Letter vector/colorblind-safe matplotlib style
│   ├── data_source_manifest.template.csv
│   ├── external_data_needs.template.md
│   └── judge_review.template.md        # Machine-readable 6-category judge review stub
├── scripts/
│   ├── new_problem.py                  # Scaffold a new problem repo (with dynamic contest year)
│   ├── sync_kit.py                     # Sync Kit updates into an existing problem repo safely
│   ├── build_ai_report.py              # Build Report on Use of AI from reports/ai_use_log.csv
│   ├── export_ledger_tables.py         # Auto-export booktabs LaTeX tables from ledgers
│   ├── measure_award_corpus.py         # Audit original and rebuilt samples separately
│   ├── rehearse_handoff.py             # Two local branches, conflict and offline recovery
│   ├── install_skill.py                # Sync skill/ into ~/.agents, ~/.claude, ~/.codex
│   └── install_git_hooks.py            # Install post-commit hook to auto-sync skill/
├── skill/                              # mcm-icm-competition-paper Skill (SKILL.md + 10 references)
├── reports/award_corpus_measurements.md # Historical snapshot (188 corpus PDFs, 2018–2026)
└── tests/                              # 200+ self-contained pytest regression tests
```

## Installation & Quick Start

### 1. Install dependencies (pip / uv or Conda)

```bash
# Option A: lightweight pip / uv install (Kit gate + CLI commands: mcm-gate, mcm-release-packet, mcm-import-flowchart)
pip install -e ".[dev]"
# Add full scientific modeling stack (numpy, scipy, matplotlib, seaborn, scikit-learn, statsmodels, cvxpy, ...)
pip install -e ".[modeling,dev]"

# Option B: Conda environment
conda env create -f environment.yml
conda activate mcm
```

### 2. Sync the Skill into your coding agent (optional)

```bash
python scripts/install_skill.py           # syncs to ~/.agents/skills, ~/.claude/skills, ~/.codex/skills
python scripts/install_skill.py --check   # check drift without modifying files
python scripts/install_git_hooks.py       # auto-sync whenever skill/ changes on commit
```

### 3. Scaffold a new problem & run the gate

```bash
python scripts/new_problem.py --name ProbB --problem-letter B
cd ../Simulation_2027MCM-ICM_ProbB
python MCM_Workflow_Automation_Kit/run_workflow.py --project-root . --mode check
```

The fresh scaffold's gate is **red on purpose** — there is no paper, no results, and no judge review yet.

### 4. Iterate quickly & export drift-free tables

```bash
# Run only specific nodes while polishing
python MCM_Workflow_Automation_Kit/run_workflow.py --project-root . --only submission_checker paper_hygiene_checker

# Preview final-stage strictness without editing workflow_config.json
python MCM_Workflow_Automation_Kit/run_workflow.py --project-root . --stage final

# Export booktabs LaTeX tables directly from ledgers (param_ledger, model_ladder, requirements)
python scripts/export_ledger_tables.py --project-root .

# Build Report on Use of AI from reports/ai_use_log.csv
python scripts/build_ai_report.py --project-root .

# Package final submission (<control>.pdf + SHA-256 manifest; blocks unless release_stage=final & v2_gate green)
python MCM_Workflow_Automation_Kit/scripts/create_release_packet.py --project-root .
```

### 5. Sync Kit updates into an existing problem repo

```bash
python scripts/sync_kit.py --target ../Simulation_2027MCM-ICM_ProbB --dry-run
python scripts/sync_kit.py --target ../Simulation_2027MCM-ICM_ProbB
```

## Sample CLI Output

```text
MCM Gate [PASS]  mode=check  project=/path/to/Simulation_2027MCM-ICM_ProbB
------------------------------------------------------------------------------
  [PASS] source_checker             0.04s  All accepted sources verified with SHA-256 hashes.
  [PASS] source_role_checker        0.01s  All sources classified with valid roles.
  [PASS] data_auditor               0.12s  Audited 2 raw dataset(s); 0 schema errors.
  [PASS] param_ledger               0.02s  All 18 parameters have units, origin, and sources.
  ...
  [PASS] submission_checker         0.19s  Control #2701234 verified on all 25 counted pages; AI report pp. 26-27.
  [PASS] visual_qa_packet           0.84s  Rendered 27 pages + visual_qa/contact_sheet.png.
  [PASS] judge_review_gate          0.01s  Judge review approved with 6 categories >= 4.
  [PASS] v2_gate                    0.01s  NO KNOWN DEFECTS (release_stage=final).
  [PASS] review_trajectory          0.01s  3 review rounds recorded; average score non-regressing (3.50 -> 4.67).
------------------------------------------------------------------------------
Summary: 20 node(s) | 0 fail | 0 warn | reports -> reports/workflow/
```

## The v2 Gate (20 Nodes)

`run_workflow.py` executes 20 deterministic nodes in order (see `MCM_Workflow_Automation_Kit/docs/Workflow_Node_Map.md` for full inputs/outputs):

1. **`source_checker`** — manifest schema, local files, SHA-256 hashes; **FAILS** on contest-discussion URLs (CSDN, Zhihu, Reddit, Quora, Math.SE, etc.) in manifests or paper `.tex`/`.bib`.
2. **`source_role_checker`** — prevents markdown prose cards from masquerading as `true_dataset`.
3. **`data_auditor`** — profiles `.csv/.tsv/.xlsx/.json/.parquet` datasets (shape, missingness, duplicates, configured/auto low-cardinality groups).
4. **`param_ledger`** — verifies every model constant in `reports/param_ledger.csv` has value, unit, origin, and an existing source/citation (FAIL at `final`).
5. **`result_checker`** — boundary-safe numeric traceability (`\%`, `\num{}`), extensionless `\includegraphics` resolution, table files, and placeholder bans across `\input`-expanded `.tex`.
6. **`experiment_audit`** — token-aware audit of random seeds (`random_state=None` rejected), parameter sweeps, and template text in figures.
7. **`model_ladder`** — requires a Rung-0 naive baseline per modeling requirement; **FAILS** if the kept rung loses to a simpler one without justification.
8. **`diagram_checker`** & 9. **`diagram_quality_checker`** — verifies structured concept diagram sources (or teammate-imported vector PDFs via `import_flowchart.py`) and rejects sparse boxes-and-arrows diagrams.
10. **`paper_qa`** — LaTeX/PDF compile & page-length checks preferring measured `pages_before_ai_report`.
11. **`mcm_format_checker`** — COMAP Summary Sheet layout, `hyperref` border suppression (`hidelinks`/`colorlinks=true`/`pdfborder={0 0 0}`), float/caption checks, first model page ($\le 7$), unknown config key detection, and **gate-lowering detection**.
12. **`requirement_checker`** — verifies every row of `reports/requirements.csv` has `turns_on`, answer, valid section, and existing evidence labels.
13. **`paper_hygiene_checker`** — calibrated on **188 corpus PDFs** (`reports/award_corpus_measurements.md`): team notes/tool traces & empty headings FAIL; Summary–Body claim gaps, program-log phrases, defensive hedges, overlong/dashed titles, thin Summary numbers, dense pages, and landscape pages warn.
14. **`submission_checker`** — control number consistency across Summary & every header (including AI report pages), ASCII word-boundary anonymity checks, $\ge 12\text{pt}$ font, AI report placement after References & measured page count, `<control>.pdf` $\le 20\text{ MB}$.
15. **`ai_use_checker`** — verifies every tool in `reports/ai_use_log.csv` is named in the printed Report on Use of AI.
16. **`visual_qa_packet`** — renders PDF pages and stitches an all-page `contact_sheet.png` + critical figures.
17. **`judge_review_gate`** — enforces `PAPER_SHA256` match, `RELEASE: APPROVED`, and all 6 rubric categories $\ge 4$ at `release_stage: final`.
18. **`v1_gate`** — node-status rollup + known-warning classification.
19. **`v2_gate`** — overall release verdict (`NO KNOWN DEFECTS` vs. `DEFECTS FOUND` in `final`; blocker list in `draft`).
20. **`review_trajectory`** — tracks judge scores across revision rounds and warns on score regression.

## Methodology Skill (`skill/` — 10 Single-Responsibility References)

Empirically calibrated on **188 corpus PDFs (2018–2026)** including full-text audits of all **41 rebuilt 2026 O papers (Tracks A–F)** and post-mortem lessons from our sister CUMCM Kit:

- **`competition_operations.md`** — Live COMAP rules preflight, first-hour human `turns_on`/`expected`, model ladder, 3 lanes, handoff contract, 96-hour clock, freeze & page-cut triage.
- **`problem_playbook.md`** — Empirical **Track A–F playbooks** (winning mathematical architectures, data triangulation, regime-discovering validation, deliverables, rush traps), 5 sub-problem task matrices, 5-category Assumption Checklist + Over-Idealization Test, 5-Tier Innovation Ladder + Deletion Test.
- **`data_standards.md`** — Forensic official dataset audit (problem-defined validity rules first, multi-sheet Excel, exact key joins, anti-lookahead), source roles, `param_ledger.csv`, preprocessing attrition log, proprietary-data upgrade paths.
- **`modeling_methods.md`** — Coding pitfalls, model-family traps, **L0–L3 parameter & L1–L3 audit-depth ladders**, 18 alignment & generative audits, statistical reporting completeness, quantitative sensitivity vs. error propagation & 4 robustness tracks.
- **`model_semantic_audit.md`** — Construct disentanglement and 8-item construct/proxy/causal/sign/threshold audit.
- **`figure_standards.md`** & **`chart_types.md`** — 7-role composition, conceptual diagram visual hierarchy ($L^*$ contrast, dual-channel, embedded micro-plots, 40%-zoom test), teammate flowchart import, US Letter vector defaults (`figure_style.template.py`), pragmatic AI-graphic disclosure boundary, and 20-row claim-to-chart lookup atlas.
- **`award_patterns.md`** — Sole empirical SSOT synced to the 188-file corpus (2018–2025 vs. 2026 shifts + per-track A–F medians).
- **`paper_standards.md`** — Continuous physical page numbering (no post-ToC reset), tuned floats, answer-first Summary Sheet formula, Recommendations-as-Decisions, zero-drift SSOT discipline, executive letters/memos, and Report on Use of AI standards.
- **`judge_rubric.md`** — Multi-role review loop (Verifier + Construct Validity + Alignment) aligned 1:1 with the 6 exact `SCORE` keys of `judge_review_gate.py` plus conditional Mechanistic/Derivation Rigor checks.

## Calibration and handoff

See [corpus replay](reports/corpus_replay.md) for denominators, exceptions and local commands. Copy the [handoff sheet](MCM_Workflow_Automation_Kit/docs/team_handoff.md) in a private workspace. Run `python scripts/rehearse_handoff.py` with Git and pdfLaTeX to exercise a conflict and restore in disposable clones.

## Tests

```bash
pytest tests/ -q
```

All tests are self-contained (synthetic fixtures, zero external project data) and run continuously on Ubuntu and Windows across Python 3.10 and 3.12.
