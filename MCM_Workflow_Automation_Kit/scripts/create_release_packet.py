from __future__ import annotations

import argparse
from pathlib import Path
import sys


KIT_ROOT = Path(__file__).resolve().parents[1]
if str(KIT_ROOT) not in sys.path:
    sys.path.insert(0, str(KIT_ROOT))

from mcm_workflow_kit.config import load_config
from mcm_workflow_kit.release_packet import create_release_packet


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create an MCM release packet.")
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


if __name__ == "__main__":
    raise SystemExit(main())
