# MCM Workflow Automation Kit (v2)

Local-first, deterministic **20-node quality gate** for contest-grade MCM/ICM submissions.

The Kit does not replace modeling judgment or a human's final eye. It guarantees that no *known* structural, numerical, provenance, formatting, or submission defect slips past quietly.

## Quick Start

```bash
# Run all 20 checks (prints a color-free terminal table + writes reports/workflow/*)
python MCM_Workflow_Automation_Kit/run_workflow.py --project-root . --mode check

# Fast iteration on specific nodes
python MCM_Workflow_Automation_Kit/run_workflow.py --project-root . --only submission_checker paper_hygiene_checker

# Test final-stage strictness without editing workflow_config.json
python MCM_Workflow_Automation_Kit/run_workflow.py --project-root . --stage final

# Machine-readable JSON output
python MCM_Workflow_Automation_Kit/run_workflow.py --project-root . --json

# Run your scripts/run_all.py modeling pipeline before the 20 gate checks
python MCM_Workflow_Automation_Kit/run_workflow.py --project-root . --mode full
```

When installed via `pip install -e .` (from the template repo root), the console commands `mcm-gate`, `mcm-release-packet`, and `mcm-import-flowchart` are also available directly on `PATH`.

## Companion Utilities

- **Import a teammate's flowchart** (`.pptx`, `.ppt`, `.pdf`, `.svg`) as a cropped, metadata-stripped vector PDF with a hash receipt:
  ```bash
  python MCM_Workflow_Automation_Kit/import_flowchart.py flowchart.pptx --out figures/concept/workflow.pdf
  ```
- **Generate the Report on Use of AI** from `reports/ai_use_log.csv`:
  ```bash
  python scripts/build_ai_report.py --project-root .
  ```
- **Export `booktabs` LaTeX tables** directly from `param_ledger.csv`, `model_ladder.csv`, and `requirements.csv` (preventing prose/table drift):
  ```bash
  python scripts/export_ledger_tables.py --project-root .
  ```
- **Create the final release packet** (enforces `release_stage: final` and `v2_gate: NO KNOWN DEFECTS` by default; copies `<control>.pdf` and computes SHA-256 checksums; pass `--allow-draft` to package a draft):
  ```bash
  python MCM_Workflow_Automation_Kit/scripts/create_release_packet.py --project-root .
  ```

## Architecture & Conventions

- Keep problem-specific modeling code in `src/` and `scripts/run_all.py`; keep reusable checks in this Kit.
- `--config` defaults automatically to `<project-root>/MCM_Workflow_Automation_Kit/workflow_config.json` when present (falling back to the Kit's own config).
- Deterministic reports are written under `reports/workflow/`; per-run execution logs and `state.json` are stored under `<project-root>/MCM_Workflow_Automation_Kit/runs/<timestamp>/`.
- Pure-Python `pypdf` fallbacks cover PDF page count, text extraction, metadata, and landscape checks even when Poppler (`pdftotext`/`pdfinfo`) is unavailable. `visual_qa_packet` renders pages and stitches an all-page `contact_sheet.png` via Pillow.
- All 20 nodes and their inputs/outputs are documented in `docs/Workflow_Node_Map.md`.
