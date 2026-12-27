from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback
from typing import Callable, Sequence

from .ai_use_checker import write_ai_use_report
from .claim_consistency import write_claim_consistency_report
from .config import KIT_ROOT, WorkflowConfig, load_config, resolve_project_path
from .data_auditor import write_data_audit_outputs
from .diagram_checker import write_diagram_qa_report
from .diagram_quality_checker import write_diagram_quality_report
from .experiment_audit import write_experiment_audit_report
from .judge_review_gate import write_judge_review_gate_report
from .mcm_format_checker import write_mcm_format_report
from .model_ladder_checker import write_model_ladder_report
from .paper_hygiene_checker import write_paper_hygiene_report
from .paper_qa import write_paper_qa_report
from .param_ledger import write_param_ledger_report
from .reporting import write_markdown_report
from .requirement_checker import write_requirement_report
from .result_checker import write_result_check_report
from .review_rounds import write_review_trajectory_report
from .source_checker import write_source_vetting_report
from .source_role_checker import write_source_role_report
from .submission_checker import write_submission_report
from .v1_gate import write_v1_gate_report
from .v2_gate import write_v2_gate_report
from .visual_qa_packet import write_visual_qa_report


@dataclass
class NodeRun:
    name: str
    status: str
    started_at: str
    finished_at: str
    duration_seconds: float
    detail: str
    stdout_log: str = ""
    stderr_log: str = ""


@dataclass
class WorkflowRun:
    mode: str
    project_root: str
    run_dir: str
    started_at: str
    finished_at: str
    status: str
    nodes: list[NodeRun]


def timestamp_slug() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _node_status_from_result(result: object) -> str:
    return str(getattr(result, "status", "pass"))


def _detail_from_result(name: str, status: str, result: object) -> str:
    messages = list(getattr(result, "messages", []) or [])
    if not messages:
        return f"{name} completed with status {status}."
    fails = [m.message for m in messages if getattr(m, "level", "").lower() == "fail"]
    warns = [m.message for m in messages if getattr(m, "level", "").lower() == "warn"]
    if fails:
        preview = fails[0].replace("|", "/").replace("\n", " ")[:120]
        extra = f" (+{len(fails) - 1} fail)" if len(fails) > 1 else ""
        return f"{len(fails)} fail, {len(warns)} warn: {preview}{extra}"
    if warns:
        preview = warns[0].replace("|", "/").replace("\n", " ")[:120]
        extra = f" (+{len(warns) - 1} warn)" if len(warns) > 1 else ""
        return f"{len(warns)} warn: {preview}{extra}"
    preview = messages[0].message.replace("|", "/").replace("\n", " ")[:120]
    return preview or f"{name} completed with status {status}."


def run_callable_node(
    name: str,
    func: Callable[[], object],
    run_dir: Path,
) -> NodeRun:
    started = _utc_now()
    start_time = time.perf_counter()
    stderr_log = run_dir / f"{name}.stderr.log"
    stdout_log = run_dir / f"{name}.stdout.log"
    try:
        result = func()
        status = _node_status_from_result(result)
        detail = _detail_from_result(name, status, result)
        stdout_log.write_text(detail + "\n", encoding="utf-8")
        stderr_log.write_text("", encoding="utf-8")
    except Exception as exc:
        status = "fail"
        detail = f"{name} raised {type(exc).__name__}: {str(exc)[:120]} (see {stderr_log.name})"
        stdout_log.write_text("", encoding="utf-8")
        stderr_log.write_text(traceback.format_exc(), encoding="utf-8")
    finished = _utc_now()
    duration = time.perf_counter() - start_time
    return NodeRun(
        name=name,
        status=status,
        started_at=started,
        finished_at=finished,
        duration_seconds=round(duration, 3),
        detail=detail,
        stdout_log=str(stdout_log),
        stderr_log=str(stderr_log),
    )


def run_external_command_node(
    name: str,
    command: list[str],
    cwd: str | Path,
    run_dir: Path,
) -> NodeRun:
    started = _utc_now()
    start_time = time.perf_counter()
    stdout_log = run_dir / f"{name}.stdout.log"
    stderr_log = run_dir / f"{name}.stderr.log"
    resolved_cmd = list(command)
    if resolved_cmd and resolved_cmd[0] in {"python", "python3"}:
        resolved_cmd[0] = sys.executable
    completed = subprocess.run(
        resolved_cmd,
        cwd=Path(cwd),
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    stdout_log.write_text(completed.stdout or "", encoding="utf-8")
    stderr_log.write_text(completed.stderr or "", encoding="utf-8")
    status = "pass" if completed.returncode == 0 else "fail"
    finished = _utc_now()
    duration = time.perf_counter() - start_time
    return NodeRun(
        name=name,
        status=status,
        started_at=started,
        finished_at=finished,
        duration_seconds=round(duration, 3),
        detail=f"Command exited with code {completed.returncode}.",
        stdout_log=str(stdout_log),
        stderr_log=str(stderr_log),
    )


def render_workflow_summary(run: WorkflowRun) -> list[str]:
    lines = [
        f"- Status: {run.status}",
        f"- Mode: {run.mode}",
        f"- Project root: {run.project_root}",
        f"- Run directory: {run.run_dir}",
        f"- Started: {run.started_at}",
        f"- Finished: {run.finished_at}",
        "",
        "## Nodes",
        "",
        "| Node | Status | Duration | Detail |",
        "| --- | --- | ---: | --- |",
    ]
    for node in run.nodes:
        lines.append(
            f"| {node.name} | {node.status} | {node.duration_seconds:.3f}s | {node.detail} |"
        )
    return lines


def format_console_summary(run: WorkflowRun) -> str:
    """Compact human-readable terminal table + blocking items."""
    tag = {"pass": "PASS", "warn": "WARN", "fail": "FAIL"}
    lines = [
        f"MCM Gate [{run.status.upper()}]  mode={run.mode}  project={run.project_root}",
        "-" * 78,
    ]
    for node in run.nodes:
        badge = tag.get(node.status.lower(), node.status.upper())
        lines.append(f"  [{badge:<4}] {node.name:<24} {node.duration_seconds:6.2f}s  {node.detail}")
    fails = [n for n in run.nodes if n.status == "fail"]
    warns = [n for n in run.nodes if n.status == "warn"]
    lines.append("-" * 78)
    lines.append(
        f"Summary: {len(run.nodes)} node(s) | {len(fails)} fail | {len(warns)} warn | "
        f"reports -> reports/workflow/"
    )
    return "\n".join(lines)


def _allocate_run_dir(project_root: Path) -> Path:
    project_kit = project_root / "MCM_Workflow_Automation_Kit"
    base = (project_kit / "runs") if project_kit.is_dir() else (KIT_ROOT / "runs")
    slug = timestamp_slug()
    candidate = base / slug
    suffix = 1
    while candidate.exists():
        candidate = base / f"{slug}-{suffix}"
        suffix += 1
    candidate.mkdir(parents=True, exist_ok=True)
    return candidate


def run_workflow(
    project_root: str | Path,
    mode: str = "check",
    config_path: str | Path | None = None,
    only: Sequence[str] | None = None,
    stage_override: str | None = None,
) -> WorkflowRun:
    if mode not in {"check", "full"}:
        raise ValueError(f"Unsupported workflow mode: {mode}")

    root = Path(project_root).resolve()
    if config_path is None:
        project_cfg = root / "MCM_Workflow_Automation_Kit" / "workflow_config.json"
        resolved_cfg = project_cfg if project_cfg.is_file() else (KIT_ROOT / "workflow_config.json")
    else:
        resolved_cfg = Path(config_path)
    config = load_config(resolved_cfg)
    if stage_override:
        config = config.with_overrides(release_stage=stage_override.strip().lower())

    run_dir = _allocate_run_dir(root)
    reports_dir = resolve_project_path(root, config.workflow_reports_dir)
    reports_dir.mkdir(parents=True, exist_ok=True)

    started = _utc_now()
    nodes: list[NodeRun] = []

    check_specs: list[tuple[str, Callable[[], object]]] = [
        ("source_checker", lambda: write_source_vetting_report(root, config)),
        ("source_role_checker", lambda: write_source_role_report(root, config)),
        ("data_auditor", lambda: write_data_audit_outputs(root, config)),
        ("param_ledger", lambda: write_param_ledger_report(root, config)),
        ("result_checker", lambda: write_result_check_report(root, config)),
        ("claim_consistency_checker", lambda: write_claim_consistency_report(root, config)),
        ("experiment_audit", lambda: write_experiment_audit_report(root, config)),
        ("model_ladder", lambda: write_model_ladder_report(root, config)),
        ("diagram_checker", lambda: write_diagram_qa_report(root, config)),
        ("diagram_quality_checker", lambda: write_diagram_quality_report(root, config)),
        ("paper_qa", lambda: write_paper_qa_report(root, config)),
        ("mcm_format_checker", lambda: write_mcm_format_report(root, config)),
        ("requirement_checker", lambda: write_requirement_report(root, config)),
        ("paper_hygiene_checker", lambda: write_paper_hygiene_report(root, config)),
        ("submission_checker", lambda: write_submission_report(root, config)),
        ("ai_use_checker", lambda: write_ai_use_report(root, config)),
        ("visual_qa_packet", lambda: write_visual_qa_report(root, config)),
        ("judge_review_gate", lambda: write_judge_review_gate_report(root, config)),
    ]
    all_known = {name for name, _ in check_specs} | {
        "project_pipeline", "v1_gate", "v2_gate", "review_trajectory"
    }
    selected = set(only) if only else None
    if selected is not None:
        unknown = sorted(selected - all_known)
        if unknown:
            raise ValueError(f"Unknown workflow node(s): {', '.join(unknown)}")

    if mode == "full" and (selected is None or "project_pipeline" in selected):
        nodes.append(
            run_external_command_node(
                "project_pipeline",
                config.project_pipeline_command,
                root,
                run_dir,
            )
        )

    for name, fn in check_specs:
        if selected is None or name in selected:
            nodes.append(run_callable_node(name, fn, run_dir))

    if selected is None or "v1_gate" in selected:
        nodes.append(
            run_callable_node(
                "v1_gate",
                lambda: write_v1_gate_report(root, config, nodes),
                run_dir,
            )
        )
    if selected is None or "v2_gate" in selected:
        nodes.append(
            run_callable_node(
                "v2_gate",
                lambda: write_v2_gate_report(root, config, list(nodes)),
                run_dir,
            )
        )
    # Observability only: records the judge-review round and reports the score
    # trajectory. Appended after the gates so it can never change a verdict; it
    # never emits `fail`.
    if selected is None or "review_trajectory" in selected:
        nodes.append(
            run_callable_node(
                "review_trajectory",
                lambda: write_review_trajectory_report(root, config),
                run_dir,
            )
        )

    finished = _utc_now()
    status = "fail" if any(node.status == "fail" for node in nodes) else "pass"
    run = WorkflowRun(
        mode=mode,
        project_root=str(root),
        run_dir=str(run_dir),
        started_at=started,
        finished_at=finished,
        status=status,
        nodes=nodes,
    )

    (run_dir / "state.json").write_text(
        json.dumps(asdict(run), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    write_markdown_report(
        reports_dir / "workflow_run_summary.md",
        "Workflow Run Summary",
        render_workflow_summary(run),
    )
    return run
