"""Console entry points for pip-installed ``mcm-workflow-kit`` commands."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from .config import KIT_ROOT, load_config
from .flowchart_import import (
    TEXT_WIDTH_CM,
    FlowchartImportError,
    import_flowchart,
    latex_snippet,
    receipt_path_for,
)
from .orchestrator import format_console_summary, run_workflow
from .release_packet import create_release_packet


def run_gate_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run MCM/ICM workflow automation checks.")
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


def release_packet_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create an MCM/ICM release packet.")
    parser.add_argument("--project-root", default=".", help="Project root directory.")
    parser.add_argument(
        "--config",
        default=None,
        help="Workflow config JSON path (defaults to <project-root>/MCM_Workflow_Automation_Kit/workflow_config.json when present).",
    )
    parser.add_argument("--timestamp", default=None, help="Optional release timestamp.")
    parser.add_argument(
        "--allow-draft",
        action="store_true",
        help="Allow packaging even if release_stage is draft or v2_gate is not green.",
    )
    args = parser.parse_args(argv)

    root = Path(args.project_root).resolve()
    if args.config:
        cfg_path = Path(args.config)
    else:
        project_cfg = root / "MCM_Workflow_Automation_Kit" / "workflow_config.json"
        cfg_path = project_cfg if project_cfg.is_file() else (KIT_ROOT / "workflow_config.json")
    config = load_config(cfg_path)
    try:
        packet = create_release_packet(
            root,
            config,
            timestamp=args.timestamp,
            require_ready=not args.allow_draft,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(packet.release_dir)
    if packet.upload_pdf:
        print(f"Upload PDF: {packet.release_dir / packet.upload_pdf}")
    return 1 if packet.missing_entries else 0


def _rel(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def import_flowchart_main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Import a teammate's flowchart (.pptx/.ppt/.pdf/.svg) as a cropped vector PDF."
    )
    parser.add_argument("source", help="flowchart source: .pptx / .ppt / .pdf / .svg")
    parser.add_argument("--out", default="figures/concept/workflow.pdf", help="output PDF relative to project root")
    parser.add_argument("--page", type=int, default=1, help="page or slide number")
    parser.add_argument("--width-cm", type=float, default=TEXT_WIDTH_CM, help="target width in the paper (cm)")
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--figure-id", default="fig:workflow")
    args = parser.parse_args(argv)

    root = Path(args.project_root).resolve()
    source = Path(args.source)
    source = source if source.is_absolute() else root / source
    out = Path(args.out)
    out = out if out.is_absolute() else root / out
    try:
        receipt = import_flowchart(source, out, page=args.page, target_width_cm=args.width_cm)
    except FlowchartImportError as exc:
        print(f"Import failed: {exc}")
        return 1
    receipt_path = receipt_path_for(out)
    receipt.write(receipt_path)

    print(
        f"Imported {_rel(out, root)} ({receipt.width_cm} x {receipt.height_cm} cm; "
        f"{receipt.final_height_cm} cm tall at {receipt.target_width_cm:g} cm wide)"
    )
    if receipt.min_font_pt_final is not None:
        print(
            f"Smallest text: {receipt.min_font_pt_source} pt in the source -> "
            f"{receipt.min_font_pt_final} pt in the paper ({receipt.font_basis})"
        )
    print(f"Raster images: {receipt.raster_images}; receipt: {_rel(receipt_path, root)}")
    for warning in receipt.warnings:
        print(f"  note: {warning}")
    print("\nIn the paper (an ordinary figure on a portrait page; the caption names the figure):\n")
    print(latex_snippet(receipt, out.name, label=args.figure_id))
    entry = {
        "figure_id": args.figure_id,
        "origin": "user",
        "source": _rel(source, root),
        "pdf": _rel(out, root),
        "receipt": _rel(receipt_path, root),
    }
    print("\nAdd to diagram_sources in workflow_config.json:\n")
    print(json.dumps(entry, ensure_ascii=False, indent=2))
    return 0
