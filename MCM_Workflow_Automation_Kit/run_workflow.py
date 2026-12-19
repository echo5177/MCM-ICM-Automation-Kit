from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

KIT_ROOT = Path(__file__).resolve().parent
if str(KIT_ROOT) not in sys.path:
    sys.path.insert(0, str(KIT_ROOT))

from mcm_workflow_kit.orchestrator import format_console_summary, run_workflow


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run MCM workflow automation checks.")
    parser.add_argument("--project-root", default=".", help="Project root directory.")
    parser.add_argument(
        "--config",
        default=None,
        help="Workflow config JSON path (defaults to <project-root>/MCM_Workflow_Automation_Kit/workflow_config.json when present).",
    )
    parser.add_argument(
        "--mode",
        choices=["check", "full"],
        default="check",
        help="check existing artifacts or run the full project pipeline first.",
    )
    parser.add_argument(
        "--only",
        nargs="+",
        default=None,
        help="Run only the named workflow node(s), e.g. --only submission_checker paper_hygiene_checker.",
    )
    parser.add_argument(
        "--stage",
        choices=["draft", "final"],
        default=None,
        help="Temporarily override release_stage without editing workflow_config.json.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON summary instead of the terminal table.",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress terminal output (still writes reports/workflow/*).",
    )
    args = parser.parse_args(argv)
    result = run_workflow(
        args.project_root,
        mode=args.mode,
        config_path=args.config,
        only=args.only,
        stage_override=args.stage,
    )
    if not args.quiet:
        if args.json:
            print(json.dumps(asdict(result), indent=2, ensure_ascii=False))
        else:
            print(format_console_summary(result))
    return 1 if result.status == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
