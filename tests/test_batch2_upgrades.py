"""Tests for Batch 2 upgrades: CLI, config validation, pypdf fallback, contact sheet,
release closure, multi-format data auditor, paper URL vetting, and ledger table export.
"""

from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest
from PIL import Image
from pypdf import PdfWriter

from mcm_workflow_kit import paper_hygiene_checker as hygiene
from mcm_workflow_kit import paper_qa, pdf_text
from mcm_workflow_kit.config import WorkflowConfig
from mcm_workflow_kit.data_auditor import build_data_audit
from mcm_workflow_kit.mcm_format_checker import check_gate_config
from mcm_workflow_kit.orchestrator import format_console_summary, run_workflow
from mcm_workflow_kit.release_packet import create_release_packet
from mcm_workflow_kit.source_checker import run_source_checks
from mcm_workflow_kit.v2_gate import QUALITY_NODES, run_v2_gate
from mcm_workflow_kit.visual_qa_packet import build_contact_sheet, run_visual_qa

REPO_ROOT = Path(__file__).resolve().parents[1]


def _make_blank_pdf(path: Path, pages: list[tuple[float, float]]) -> None:
    writer = PdfWriter()
    for w, h in pages:
        writer.add_blank_page(width=w, height=h)
    writer.add_metadata({"/Author": "TestBot", "/Title": "UnitTest"})
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as fh:
        writer.write(fh)


# ---- config validation ----

def test_config_flags_unknown_keys_and_invalid_release_stage() -> None:
    cfg = WorkflowConfig.from_mapping({
        "_comment": "ignored",
        "relase_stage": "draft",
        "release_stage": "almost_final",
    })
    assert cfg.unknown_keys == ("relase_stage",)
    msgs = check_gate_config(cfg)
    assert any(m.level == "warn" and "relase_stage" in m.message for m in msgs)
    assert any(m.level == "fail" and "almost_final" in m.message for m in msgs)


# ---- pypdf fallbacks when Poppler is missing ----

def test_pypdf_fallback_for_page_count_metadata_and_landscape(tmp_path: Path, monkeypatch) -> None:
    pdf = tmp_path / "sample.pdf"
    _make_blank_pdf(pdf, [(612, 792), (792, 612)])  # page 1 portrait, page 2 landscape

    def no_poppler(*_a, **_k):
        raise FileNotFoundError("poppler missing")

    monkeypatch.setattr(pdf_text.subprocess, "run", no_poppler)
    monkeypatch.setattr(paper_qa.subprocess, "run", no_poppler)
    monkeypatch.setattr(hygiene.subprocess, "run", no_poppler)
    pdf_text._PAGES_CACHE.clear()
    pdf_text._META_CACHE.clear()

    pages, _ = paper_qa.run_pdfinfo(pdf)
    assert pages == 2
    meta = pdf_text.pdf_metadata(pdf)
    assert meta.get("Author") == "TestBot"
    msgs = hygiene.check_landscape(pdf)
    assert len(msgs) == 1 and "Landscape page(s): 2" in msgs[0].message


# ---- v2_gate excludes v1_gate noise ----

def test_v2_gate_does_not_list_v1_gate_as_other_failed(tmp_path: Path) -> None:
    class _N:
        def __init__(self, name, status):
            self.name, self.status, self.detail = name, status, status

    nodes = [_N(name, "pass") for name in QUALITY_NODES]
    nodes[0] = _N(QUALITY_NODES[0], "fail")
    nodes.append(_N("v1_gate", "fail"))
    res = run_v2_gate(tmp_path, WorkflowConfig.from_mapping({}), nodes)
    joined = " || ".join(m.message for m in res.messages)
    assert "Other nodes failed: v1_gate" not in joined


# ---- orchestrator --only, --stage, console summary, project-local runs ----

def test_orchestrator_only_stage_and_console_summary(tmp_path: Path) -> None:
    (tmp_path / "MCM_Workflow_Automation_Kit").mkdir()
    (tmp_path / "MCM_Workflow_Automation_Kit" / "workflow_config.json").write_text(
        json.dumps({"release_stage": "final", "param_ledger_required": True}),
        encoding="utf-8",
    )
    run = run_workflow(tmp_path, mode="check", only=["param_ledger"], stage_override="draft")
    assert len(run.nodes) == 1
    assert run.nodes[0].name == "param_ledger"
    assert run.nodes[0].status == "warn"
    assert Path(run.run_dir).parent == tmp_path / "MCM_Workflow_Automation_Kit" / "runs"
    summary = format_console_summary(run)
    assert "[WARN]" in summary and "param_ledger" in summary

    with pytest.raises(ValueError, match="Unknown workflow node"):
        run_workflow(tmp_path, mode="check", only=["nonexistent_node"])


# ---- visual_qa_packet contact sheet & user diagrams ----

def test_visual_qa_contact_sheet_and_user_diagram_listing(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "figures").mkdir()
    (tmp_path / "figures" / "flow.pdf").write_bytes(b"%PDF-1.4")
    (tmp_path / "paper").mkdir()
    (tmp_path / "paper" / "main.pdf").write_bytes(b"%PDF-1.4")

    img_dir = tmp_path / "reports" / "workflow" / "visual_qa"
    img_dir.mkdir(parents=True)
    # Create a stale image that should be cleaned, plus synthetic rendered pages.
    (img_dir / "page-99.png").write_bytes(b"stale")
    p1 = img_dir / "page-01.png"
    p2 = img_dir / "page-02.png"
    Image.new("RGB", (200, 260), (255, 255, 255)).save(p1)
    Image.new("RGB", (200, 260), (230, 240, 250)).save(p2)

    sheet = build_contact_sheet([p1, p2], img_dir / "contact_sheet.png", cols=2, thumb_width=100)
    assert sheet is not None and sheet.is_file()
    with Image.open(sheet) as im:
        assert im.width > 200 and im.height > 120

    cfg = WorkflowConfig.from_mapping({
        "diagram_sources": [{"figure_id": "fig:workflow", "origin": "user", "pdf": "figures/flow.pdf"}],
    })
    monkeypatch.setattr("mcm_workflow_kit.visual_qa_packet.shutil.which", lambda _cmd: None)
    res = run_visual_qa(tmp_path, cfg)
    assert "figures/flow.pdf" in res.critical_figures


# ---- release_packet closure ----

def test_release_packet_enforces_readiness_and_exports_control_pdf(tmp_path: Path) -> None:
    (tmp_path / "paper").mkdir()
    (tmp_path / "paper" / "main.pdf").write_bytes(b"%PDF-1.4 final")
    cfg_draft = WorkflowConfig.from_mapping({
        "release_stage": "draft",
        "team_control_number": "2712345",
        "release_artifacts": ["paper/main.pdf"],
    })
    with pytest.raises(RuntimeError, match="release_stage is 'draft'"):
        create_release_packet(tmp_path, cfg_draft, timestamp="blocked", require_ready=True)

    # Now mark final and green v2 gate report.
    wf = tmp_path / "reports" / "workflow"
    wf.mkdir(parents=True)
    (wf / "v2_gate_report.md").write_text("# Kit v2.0 Gate Report\n\n- Verdict: NO KNOWN DEFECTS\n", encoding="utf-8")
    cfg_final = cfg_draft.with_overrides(release_stage="final")
    packet = create_release_packet(tmp_path, cfg_final, timestamp="ready", require_ready=True)
    assert packet.upload_pdf == "2712345.pdf"
    assert (packet.release_dir / "2712345.pdf").is_file()
    with (packet.release_dir / "release_manifest.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert all(row["sha256"] for row in rows if row["artifact_type"] == "file")
    assert "Kit v2" in (packet.release_dir / "final_checklist.md").read_text(encoding="utf-8")


# ---- data_auditor multi-format & graceful missing ----

def test_data_auditor_supports_tsv_json_auto_groups_and_missing_files(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    pd.DataFrame([
        {"region": "North", "load": 12.0},
        {"region": "South", "load": 18.0},
        {"region": "North", "load": 15.0},
    ]).to_csv(data_dir / "grid.tsv", sep="\t", index=False)
    (data_dir / "records.json").write_text('[{"tier": "A", "val": 1}, {"tier": "B", "val": 2}]', encoding="utf-8")

    ok = build_data_audit(tmp_path, ["data/grid.tsv", "data/records.json"])
    assert ok.status == "pass"
    assert "region" in ok.files[0]["group_counts"]
    assert "tier" in ok.files[1]["group_counts"]

    missing = build_data_audit(tmp_path, ["data/missing.csv"])
    assert missing.status == "fail"
    assert any("missing" in m.message.lower() for m in missing.messages)


# ---- source_checker scans paper TeX & .bib URLs ----

def test_source_checker_flags_blocked_urls_in_paper_tex_and_bib(tmp_path: Path) -> None:
    (tmp_path / "paper").mkdir()
    (tmp_path / "paper" / "main.tex").write_text(
        r"\begin{document}See \url{https://www.reddit.com/r/math/comments/abc}.\end{document}",
        encoding="utf-8",
    )
    (tmp_path / "paper" / "refs.bib").write_text(
        "@misc{blog, url={https://blog.csdn.net/user/article/details/123}}\n",
        encoding="utf-8",
    )
    res = run_source_checks(tmp_path, WorkflowConfig.from_mapping({}))
    fails = " || ".join(m.message for m in res.messages if m.level == "fail")
    assert "reddit.com" in fails and "csdn.net" in fails


# ---- ledger LaTeX export + new_problem starter files ----

def test_export_ledger_tables_builds_booktabs_tex(tmp_path: Path) -> None:
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports" / "param_ledger.csv").write_text(
        "symbol,meaning,value,unit,origin,source,used_in,sensitivity,note\n"
        "R_0,internal resistance,0.08,Ohm,literature,carroll2010,Sec 3,,\n",
        encoding="utf-8",
    )
    (tmp_path / "reports" / "model_ladder.csv").write_text(
        "req_id,rung,model,metric,value,higher_is_better,kept,note\n"
        "R1,0,linear baseline,RMSE,1.20,no,no,\n"
        "R1,1,thermal RC,RMSE,0.60,no,yes,\n",
        encoding="utf-8",
    )
    spec = importlib.util.spec_from_file_location("export_ledger_tables", REPO_ROOT / "scripts" / "export_ledger_tables.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.main(["--project-root", str(tmp_path)]) == 0
    param_tex = (tmp_path / "tables" / "param_ledger_table.tex").read_text(encoding="utf-8")
    ladder_tex = (tmp_path / "tables" / "model_ladder_table.tex").read_text(encoding="utf-8")
    assert r"\toprule" in param_tex and r"$R_0$" in param_tex and r"\cite{carroll2010}" in param_tex
    assert r"-50.0\%" in ladder_tex and r"\textbf{thermal RC}" in ladder_tex


def test_new_problem_scaffolds_data_templates_and_figure_style(tmp_path: Path, monkeypatch) -> None:
    spec = importlib.util.spec_from_file_location("new_problem", REPO_ROOT / "scripts" / "new_problem.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr("sys.argv", ["new_problem.py", "--name", "ProbE", "--problem-letter", "E",
                                     "--year", "2027", "--dir", str(tmp_path)])
    assert mod.main() == 0
    repo = tmp_path / "Simulation_2027MCM-ICM_ProbE"
    assert (repo / "reports" / "data_source_manifest.csv").is_file()
    assert (repo / "reports" / "external_data_needs.md").is_file()
    assert (repo / "scripts" / "export_ledger_tables.py").is_file()
    assert (repo / "src" / "figure_style.py").is_file()
