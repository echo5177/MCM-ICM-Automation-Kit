from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
import shutil

from .config import WorkflowConfig, resolve_project_path
from .judge_review_gate import run_judge_review_gate
from .orchestrator import timestamp_slug
from .source_checker import calculate_sha256
from .submission_checker import OFFICIAL_PLACEHOLDERS


@dataclass(frozen=True)
class ReleaseEntry:
    source: str
    destination: str
    artifact_type: str
    status: str
    size_bytes: int
    sha256: str = ""


@dataclass(frozen=True)
class ReleasePacket:
    release_dir: Path
    entries: list[ReleaseEntry]
    upload_pdf: str = ""

    @property
    def missing_entries(self) -> list[ReleaseEntry]:
        return [entry for entry in self.entries if entry.status == "missing"]


def _directory_size(path: Path) -> int:
    return sum(file.stat().st_size for file in path.rglob("*") if file.is_file())


def _copy_artifact(source: Path, destination: Path) -> tuple[str, str, int, str]:
    if not source.exists():
        return "missing", "missing", 0, ""
    if source.is_dir():
        shutil.copytree(source, destination)
        return "directory", "copied", _directory_size(destination), ""
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    return "file", "copied", destination.stat().st_size, calculate_sha256(destination)


def check_release_readiness(project_root: Path, config: WorkflowConfig) -> list[str]:
    """Return blocking reasons why the project is not ready for a final release packet."""
    blockers: list[str] = []
    if not config.is_final:
        blockers.append(
            f"release_stage is '{config.release_stage}', not 'final'. Switch workflow_config.json to "
            f"'final' and re-run the gate before packaging."
        )
    v2_report = resolve_project_path(project_root, config.workflow_reports_dir) / "v2_gate_report.md"
    if not v2_report.is_file():
        blockers.append(
            f"Missing {config.workflow_reports_dir}/v2_gate_report.md; run run_workflow.py first."
        )
    else:
        text = v2_report.read_text(encoding="utf-8", errors="replace")
        verdicts = [line.strip() for line in text.splitlines() if line.strip().startswith("- Verdict:")]
        if verdicts != ["- Verdict: NO KNOWN DEFECTS"]:
            blockers.append(
                "v2_gate_report.md verdict is not 'NO KNOWN DEFECTS'. Clear all blocking defects first."
            )
    if config.independent_review_file:
        # A green report may predate a rebuild or a newly opened issue.
        review = run_judge_review_gate(project_root, config)
        blockers.extend(m.message for m in review.messages if m.level == "fail")
        if config.submission_pdf:
            upload = resolve_project_path(project_root, config.submission_pdf)
            if not upload.is_file() or calculate_sha256(upload) != review.pdf_sha256:
                blockers.append("Upload PDF differs from the reviewed paper or is missing.")
    return blockers


def create_release_packet(
    project_root: str | Path,
    config: WorkflowConfig,
    timestamp: str | None = None,
    *,
    require_ready: bool = False,
) -> ReleasePacket:
    root = Path(project_root).resolve()
    if require_ready:
        blockers = check_release_readiness(root, config)
        if blockers:
            raise RuntimeError("Release packet blocked:\n- " + "\n- ".join(blockers))

    release_dir = root / "release" / (timestamp or timestamp_slug())
    if release_dir.exists():
        raise FileExistsError(f"Release directory already exists: {release_dir}")
    release_dir.mkdir(parents=True)

    entries: list[ReleaseEntry] = []
    for artifact in config.release_artifacts:
        source = resolve_project_path(root, artifact)
        destination = release_dir / artifact
        artifact_type, status, size_bytes, digest = _copy_artifact(source, destination)
        entries.append(
            ReleaseEntry(
                source=artifact,
                destination=destination.relative_to(release_dir).as_posix(),
                artifact_type=artifact_type,
                status=status,
                size_bytes=size_bytes,
                sha256=digest,
            )
        )

    # Export or copy the COMAP upload PDF (<control>.pdf) at the top of the release packet.
    upload_name = ""
    placeholders = set(config.team_control_number_placeholders) | OFFICIAL_PLACEHOLDERS
    if config.submission_pdf:
        src_upload = resolve_project_path(root, config.submission_pdf)
        if src_upload.is_file():
            dst_upload = release_dir / src_upload.name
            if not dst_upload.exists():
                shutil.copy2(src_upload, dst_upload)
                entries.append(
                    ReleaseEntry(
                        source=config.submission_pdf,
                        destination=src_upload.name,
                        artifact_type="file",
                        status="copied",
                        size_bytes=dst_upload.stat().st_size,
                        sha256=calculate_sha256(dst_upload),
                    )
                )
            upload_name = src_upload.name
    elif config.team_control_number and config.team_control_number not in placeholders:
        paper_pdf = resolve_project_path(root, config.paper_pdf)
        if paper_pdf.is_file():
            upload_name = f"{config.team_control_number}.pdf"
            dst_upload = release_dir / upload_name
            shutil.copy2(paper_pdf, dst_upload)
            entries.append(
                ReleaseEntry(
                    source=config.paper_pdf,
                    destination=upload_name,
                    artifact_type="file",
                    status="copied",
                    size_bytes=dst_upload.stat().st_size,
                    sha256=calculate_sha256(dst_upload),
                )
            )

    write_release_manifest(release_dir, entries)
    write_final_checklist(release_dir, entries, upload_name=upload_name, config=config)
    return ReleasePacket(release_dir=release_dir, entries=entries, upload_pdf=upload_name)


def write_release_manifest(release_dir: Path, entries: list[ReleaseEntry]) -> Path:
    manifest_path = release_dir / "release_manifest.csv"
    with manifest_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "source",
                "destination",
                "artifact_type",
                "status",
                "size_bytes",
                "sha256",
            ],
        )
        writer.writeheader()
        for entry in entries:
            writer.writerow(
                {
                    "source": entry.source,
                    "destination": entry.destination,
                    "artifact_type": entry.artifact_type,
                    "status": entry.status,
                    "size_bytes": entry.size_bytes,
                    "sha256": entry.sha256,
                }
            )
    return manifest_path


def write_final_checklist(
    release_dir: Path,
    entries: list[ReleaseEntry],
    *,
    upload_name: str = "",
    config: WorkflowConfig | None = None,
) -> Path:
    missing = [entry.source for entry in entries if entry.status == "missing"]
    stage = config.release_stage if config else "unknown"
    lines = [
        "# Final Release Checklist (Kit v2)",
        "",
        f"- Release stage: `{stage}`",
        f"- Upload PDF: `{upload_name or '<control number>.pdf (not generated)'}`",
        "",
        "- [ ] `v2_gate_report.md` verdict is `NO KNOWN DEFECTS` at `release_stage: final`",
        "- [ ] Control number on Summary Sheet, every body header, and AI report header match (not 1111111)",
        "- [ ] Counted pages <= 25 (AI Use Report after References, excluded from count); upload PDF < 20 MB",
        "- [ ] Four ledgers complete: `requirements.csv`, `model_ladder.csv`, `param_ledger.csv`, `ai_use_log.csv`",
        "- [ ] Judge review bound to current `PAPER_SHA256`, every category >= 4, `RELEASE: APPROVED`",
        "- [ ] Full-page contact sheet (`reports/workflow/visual_qa/contact_sheet.png`) eyeballed; no half-empty page",
        "- [ ] Human read the final `<control>.pdf` end to end (anonymity, physical sanity, prose)",
        "",
        "## Artifact Status",
        "",
    ]
    if missing:
        lines.append("Missing artifacts:")
        lines.extend(f"- {item}" for item in missing)
    else:
        lines.append("All configured artifacts were copied.")
    checklist_path = release_dir / "final_checklist.md"
    checklist_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return checklist_path
