"""An excellent score cannot override evidence or be carried to another artifact."""
from dataclasses import replace
import hashlib
import json

from pypdf import PdfWriter
import pytest

from mcm_workflow_kit.config import WorkflowConfig, load_config
from mcm_workflow_kit.judge_review_gate import CATEGORIES, run_judge_review_gate
from mcm_workflow_kit.release_packet import check_release_readiness, create_release_packet
from mcm_workflow_kit.review_evidence import ROLES
from mcm_workflow_kit.review_rounds import record_review_round
from scripts.new_problem import scaffold


CFG = WorkflowConfig.from_mapping({"independent_review_file": "reports/workflow/independent_review.json",
                                   "paper_pdf": "paper/main.pdf", "release_stage": "final"})


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sign(root, packet):
    evidence = root / CFG.independent_review_file
    evidence.write_text(json.dumps(packet), encoding="utf-8")
    text = (f"PAPER_SHA256: {sha(root / CFG.paper_pdf)}\nEVIDENCE_SHA256: {sha(evidence)}\n"
            "RELEASE: APPROVED\n" + "".join(f"SCORE {key}: 5\n" for key in sorted(CATEGORIES)))
    (root / CFG.judge_review_file).write_text(text, encoding="utf-8")
    return run_judge_review_gate(root, CFG)


@pytest.fixture
def case(tmp_path):
    pdf = tmp_path / CFG.paper_pdf
    pdf.parent.mkdir(parents=True)
    (tmp_path / CFG.workflow_reports_dir).mkdir(parents=True)
    writer = PdfWriter()
    writer.add_blank_page(width=420, height=600)
    writer.write(str(pdf))
    digest = sha(pdf)
    roles = {role: dict(session=f"fresh-{role}", evidence=f"p.1 {role} checked the pilot",
                        finding_ids=["F1"] if role == "judge" else []) for role in ROLES}
    for role in ROLES[1:]:
        roles[role]["paper_sha256"] = digest
    finding = dict(page=1, evidence="table mean disagrees with p.1", fix="use recomputed mean",
                   state="fixed", disputed=False, severity="major",
                   retest=dict(reviewer="second reader", result="p.1 now agrees at 8.5",
                               passed=True, paper_sha256=digest))
    return dict(roles=roles, findings={"F1": finding})


def test_approved_unchanged_packet_and_legacy_compatibility(tmp_path, case):
    assert sign(tmp_path, case).status == "pass"
    assert run_judge_review_gate(tmp_path, replace(CFG, independent_review_file="")).status == "pass"
    assert record_review_round(tmp_path, CFG)["serious_ids"] == ["F1"]
    assert record_review_round(tmp_path, CFG) is None
    case["findings"]["F1"]["state"] = "open"
    assert sign(tmp_path, case).status == "fail"
    assert record_review_round(tmp_path, CFG)["round"] == 2  # same scores, different evidence
    assert run_judge_review_gate(tmp_path, replace(CFG, release_stage="draft")).status == "warn"
    case["findings"].clear()
    case["roles"]["judge"]["finding_ids"] = []
    assert any("historical" in m.message for m in sign(tmp_path, case).messages)


@pytest.mark.parametrize("change", [
    {"page": 2}, {"page": True}, {"page": 0}, {"evidence": ""}, {"fix": "[write later]"},
    {"state": "open"}, {"state": "dismissed"}, {"retest": {}}, {"disputed": True},
    {"severity": "severe"}, {"severity": "critical", "state": "open"},
])
def test_incomplete_or_open_findings_block_even_perfect_scores(tmp_path, case, change):
    case["findings"]["F1"].update(change)
    assert sign(tmp_path, case).status == "fail"


def test_dispute_needs_attested_peer_ruling_and_current_retest(tmp_path, case):
    finding = case["findings"]["F1"]
    finding.update(state="dismissed", disputed=True,
                   ruling=dict(teammate="fixture reviewer", reason="different cohorts", independent=True))
    assert sign(tmp_path, case).status == "pass"
    finding["retest"]["passed"] = False
    assert sign(tmp_path, case).status == "fail"
    finding["retest"].update(passed=True, paper_sha256="0"*64)
    assert sign(tmp_path, case).status == "fail"


def test_unlinked_issue_reused_context_or_missing_pass(tmp_path, case):
    case["roles"]["verifier"]["session"] = " FRESH-judge "
    assert sign(tmp_path, case).status == "fail"
    case["roles"]["verifier"]["session"] = "fresh-verifier"
    case["roles"]["judge"]["finding_ids"] = ["F2"]
    assert sign(tmp_path, case).status == "fail"
    case["roles"]["judge"]["finding_ids"] = ["F1"]
    del case["roles"]["reader"]
    assert sign(tmp_path, case).status == "fail"


@pytest.mark.parametrize("extra", ["RELEASE: BLOCKED", "SCORE problem_fit: 0", "SCORE data_evidence: 4.9"])
def test_shadow_headers_rejected(tmp_path, case, extra):
    sign(tmp_path, case)
    with (tmp_path / CFG.judge_review_file).open("a", encoding="utf-8") as handle:
        handle.write(extra + "\n")
    assert run_judge_review_gate(tmp_path, CFG).status == "fail"


def test_green_report_cannot_package_replaced_evidence_pdf_or_upload(tmp_path, case):
    sign(tmp_path, case)
    (tmp_path / CFG.workflow_reports_dir / "v2_gate_report.md").write_text(
        "- Verdict: NO KNOWN DEFECTS\n", encoding="utf-8")
    assert not check_release_readiness(tmp_path, CFG)
    upload = tmp_path / "candidate.pdf"
    upload.write_bytes(b"substituted")
    assert check_release_readiness(tmp_path, replace(CFG, submission_pdf=upload.name))
    (tmp_path / CFG.independent_review_file).write_text("{}", encoding="utf-8")
    assert check_release_readiness(tmp_path, CFG)
    sign(tmp_path, case)
    with (tmp_path / CFG.paper_pdf).open("ab") as handle:
        handle.write(b"\n% rebuilt\n")
    with pytest.raises(RuntimeError, match="different PDF"):
        create_release_packet(tmp_path, CFG, require_ready=True)
    # Changing just the summary's PDF hash cannot refresh the isolated passes.
    assert any("pass is not bound" in m.message for m in sign(tmp_path, case).messages)


def test_fresh_scaffold_starts_unapproved(tmp_path):
    root = tmp_path / "fresh"
    assert scaffold(root, "B", False, 2027) == 0
    cfg = load_config(root / "MCM_Workflow_Automation_Kit/workflow_config.json")
    assert cfg.independent_review_file == CFG.independent_review_file
    assert (root / cfg.independent_review_file).exists()
    assert run_judge_review_gate(root, cfg).status == "warn"
    assert run_judge_review_gate(root, replace(cfg, release_stage="final")).status == "fail"
