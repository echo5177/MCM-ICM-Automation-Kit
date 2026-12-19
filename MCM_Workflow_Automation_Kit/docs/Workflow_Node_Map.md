# Workflow Node Map (v2 — 20 Deterministic Nodes)

```text
run_workflow.py (or `mcm-gate`)
  -> [optional: project_pipeline when --mode full]
   1. source_checker
   2. source_role_checker
   3. data_auditor
   4. param_ledger
   5. result_checker
   6. experiment_audit
   7. model_ladder
   8. diagram_checker
   9. diagram_quality_checker
  10. paper_qa
  11. mcm_format_checker
  12. requirement_checker
  13. paper_hygiene_checker
  14. submission_checker
  15. ai_use_checker
  16. visual_qa_packet
  17. judge_review_gate
  18. v1_gate
  19. v2_gate
  20. review_trajectory
  -> reports/workflow/workflow_run_summary.md
  -> MCM_Workflow_Automation_Kit/runs/<timestamp>/state.json

create_release_packet.py (or `mcm-release-packet`)
  -> verifies release_stage=final & v2_gate=NO KNOWN DEFECTS (unless --allow-draft)
  -> release/<timestamp>/<control>.pdf
  -> release/<timestamp>/release_manifest.csv (with sha256)
  -> release/<timestamp>/final_checklist.md
```

## CLI Quick Reference

```bash
python MCM_Workflow_Automation_Kit/run_workflow.py --project-root . --mode check
python MCM_Workflow_Automation_Kit/run_workflow.py --project-root . --only submission_checker ai_use_checker
python MCM_Workflow_Automation_Kit/run_workflow.py --project-root . --stage final --json
python MCM_Workflow_Automation_Kit/scripts/create_release_packet.py --project-root .
```

## Complete 20-Node Table (Exact Execution Order)

| # | Node | Primary Inputs | Reports Written (`reports/workflow/`) | Gate Role |
| ---: | --- | --- | --- | --- |
| 1 | `source_checker` | `external_data_needs.md`, `data_source_manifest.csv`, raw files, expanded `.tex` & `.bib` | `source_vetting_report.md` | Verifies provenance metadata, local file existence & SHA-256 hashes; **FAILS** on contest-discussion URLs (CSDN, Zhihu, Reddit, Quora, Math.SE, etc.) in manifests or paper citations |
| 2 | `source_role_checker` | `data_source_manifest.csv` | `source_role_report.md` | Enforces strict source roles (`official_problem`, `true_dataset`, `parameter_source`, `documentation_source`, `validation_source`, `scenario_assumption`); **FAILS** when a `.md` prose card poses as `true_dataset` |
| 3 | `data_auditor` | Configured raw files (`.csv`, `.tsv`, `.xlsx`, `.xls`, `.json`, `.parquet`) | `data_audit.json`, `data_audit_report.md` | Profiles shape, missingness, duplicates, numeric summaries, and configured/auto low-cardinality groups |
| 4 | `param_ledger` | `reports/param_ledger.csv`, source manifest, paper references | `param_ledger_report.md` | Ensures every model constant has value, unit, origin, and valid source/citation (FAIL at `final` if missing/unresolved; warn on unperturbed assumptions) |
| 5 | `result_checker` | Expanded `.tex`, `key_results.csv`, `figure_manifest.csv`, figures, `tables/` | `result_consistency_report.md` | Boundary-safe numeric traceability (`\%`, `\num{}` aware), extensionless `\includegraphics` resolution, table checks, placeholder detection |
| 6 | `experiment_audit` | `src/` and `scripts/` Python files, figure manifest | `experiment_audit_report.md` | Token-aware audit of random seeds (`random_state=None` rejected), parameter sweeps (`linspace`/`arange`/`logspace`), and leftover template text in figures |
| 7 | `model_ladder` | `reports/model_ladder.csv`, `reports/requirements.csv`, expanded `.tex` | `model_ladder_report.md` | Checks Rung-0 naive baseline per modeling requirement, duplicate rungs, metric direction consistency, and ensures kept rung is not beaten by a simpler rung without justification |
| 8 | `diagram_checker` | `diagram_sources` (JSON/SVG/PNG or `origin: "user"` PDF + `.import.json` receipt) | `diagram_qa_report.md` | Checks concept diagram files, dimensions, and SHA-256 receipt freshness for teammate-imported flowcharts |
| 9 | `diagram_quality_checker` | Structured diagram JSON or user-import receipt | `diagram_quality_report.md` | Prevents sparse boxes-and-arrows workflow diagrams ($\ge 8$ nodes, $\ge 3$ stages, $\ge 60\%$ content) and checks text legibility on user flowcharts |
| 10 | `paper_qa` | Expanded `.tex`, compiled PDF, LaTeX `.log` | `paper_qa_report.md` | Verifies compilation, measured counted page length (preferring measured `pages_before_ai_report`), required sections, and LaTeX warnings/overfulls |
| 11 | `mcm_format_checker` | Expanded `.tex`, compiled PDF, `workflow_config.json` | `mcm_format_report.md` | Checks COMAP Summary Sheet structure, `hyperref` border suppression (`hidelinks`/`colorlinks=true`/`pdfborder={0 0 0}`), float & caption setup, first model page ($\le 7$), unknown config keys, and **gate-lowering detection** |
| 12 | `requirement_checker` | `reports/requirements.csv`, expanded `.tex`, compiled PDF | `requirement_report.md` | Ensures every requirement has `turns_on`, answer, valid section, and existing evidence labels (FAIL at `final`); warns if answer is absent from Summary Sheet or body sections are orphaned |
| 13 | `paper_hygiene_checker` | Expanded `.tex` (or PDF text), compiled PDF | `paper_hygiene_report.md` | Calibrated on **188 O papers**: team notes/tool traces & empty headings FAIL; Summary–Body claim gaps, program-log phrasing, defensive hedges, overlong/dashed titles, thin Summary numbers, dense pages, and landscape pages warn |
| 14 | `submission_checker` | Compiled PDF, `.tex` preamble, config | `submission_report.md` | Enforces COMAP pre-judging checks: control number match across Summary & every header (including AI report pages), anonymity terms (ASCII word-boundary safe), $\ge 12\text{pt}$ font, AI report placement after References & measured page count, `<control>.pdf` $\le 20\text{ MB}$ |
| 15 | `ai_use_checker` | `reports/ai_use_log.csv`, compiled PDF | `ai_use_report.md` | Confirms every logged AI tool (word-boundary matched, short IDs like `o3`/`gpt-4o` supported) appears in the printed Report on Use of AI (FAIL at `final`), with version, verification note, and reference entry checks |
| 16 | `visual_qa_packet` | Compiled PDF, critical figures (including `origin: "user"` PDFs) | `visual_qa_report.md`, `visual_qa/contact_sheet.png`, `visual_qa/page*.png` | Renders PDF pages (cleaning stale PNGs) and stitches an all-page `contact_sheet.png` for human/agent Visual QA |
| 17 | `judge_review_gate` | `reports/workflow/judge_review.md`, compiled PDF | `judge_review_gate_report.md` | Parses `PAPER_SHA256`, `RELEASE: APPROVED`, and all 6 `SCORE` keys ($\ge 4$); bound to current PDF hash (warns in `draft`, enforces in `final`) |
| 18 | `v1_gate` | Prior node statuses, expanded `.tex` | `v1_gate_report.md` | Summarizes node statuses, checks team placeholders across `\input` macros, and classifies known warnings |
| 19 | `v2_gate` | Quality node statuses, config (`release_stage`, `award_base_rate_note`) | `v2_gate_report.md` | Emits final verdict (`NO KNOWN DEFECTS` vs. `DEFECTS FOUND` in `final`; blocker checklist in `draft`), excluding redundant `v1_gate` rollup |
| 20 | `review_trajectory` | `judge_review_history.jsonl`, current `judge_review.md` | `review_trajectory_report.md` | Logs judge scores across review rounds and warns if a revision lowered the average score |

## External Data Evidence Trail

```text
reports/external_data_needs.md
  -> primary-source search (agencies, journals, open repos; blocked-host rules enforced)
  -> data/raw/external/<downloaded files>
  -> reports/data_source_manifest.csv (URL, access_date, license, local_path, sha256, role)
  -> source_checker + source_role_checker
```
