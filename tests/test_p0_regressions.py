"""Regression tests for P0 gate logic bugs and template pitfalls."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

from mcm_workflow_kit import ai_use_checker as ai
from mcm_workflow_kit import submission_checker
from mcm_workflow_kit.config import WorkflowConfig
from mcm_workflow_kit.diagram_checker import run_diagram_checks
from mcm_workflow_kit.experiment_audit import audit_parameter_sweeps, audit_random_seeds
from mcm_workflow_kit.mcm_format_checker import check_hyperref, check_structure
from mcm_workflow_kit.model_ladder_checker import run_model_ladder_checks
from mcm_workflow_kit.paper_hygiene_checker import check_machine_phrases, check_team_facing
from mcm_workflow_kit.param_ledger import run_param_ledger_checks
from mcm_workflow_kit.result_checker import check_key_results_in_text, run_result_checks
from mcm_workflow_kit.source_checker import calculate_sha256, run_source_checks
from mcm_workflow_kit.submission_checker import check_anonymity, check_font_size, run_submission_checks
from mcm_workflow_kit.tex_source import read_tex_expanded

REPO_ROOT = Path(__file__).resolve().parents[1]


# ---- hyperref ----

def test_hyperref_rejects_colorlinks_false_and_accepts_colorlinks_true() -> None:
    assert [m.level for m in check_hyperref(r"\usepackage[colorlinks=false]{hyperref}")] == ["fail"]
    assert check_hyperref(r"\usepackage[colorlinks=true,linkcolor=black]{hyperref}") == []
    assert check_hyperref(r"\usepackage[colorlinks]{hyperref}") == []
    assert check_hyperref(r"\usepackage{hyperref}\hypersetup{pdfborder={0 0 0}}") == []


# ---- tex_source comments ----

def test_tex_source_strips_comment_after_table_linebreak_but_keeps_escaped_percent(tmp_path: Path) -> None:
    tex = tmp_path / "main.tex"
    tex.write_text("Row 1 & 85.2\\% \\\\% secret TODO comment\n", encoding="utf-8")
    expanded = read_tex_expanded(tex, tmp_path)
    assert r"85.2\%" in expanded
    assert r"\\" in expanded
    assert "secret TODO" not in expanded


# ---- result_checker ----

def test_key_result_checker_uses_numeric_boundaries_and_latex_percent(tmp_path: Path) -> None:
    kr = tmp_path / "key_results.csv"
    pd.DataFrame([
        {"metric": "rate", "value": 0.852},
        {"metric": "clusters", "value": 3},
        {"metric": "missing_small", "value": 7},
    ]).to_csv(kr, index=False)
    # 2027 contains '7', and 30 contains '3', neither should satisfy standalone 7 or 3;
    # meanwhile 85.2\% must match 0.852 and "3 clusters" must match 3.
    checks = check_key_results_in_text(
        kr,
        r"In 2027 we find 3 clusters with accuracy 85.2\% across 30 trials.",
    )
    by_metric = {c["metric"]: c["status"] for c in checks}
    assert by_metric == {"rate": "found", "clusters": "found", "missing_small": "not_found"}


def test_result_checker_accepts_extensionless_includegraphics_and_handles_empty_csv(tmp_path: Path) -> None:
    (tmp_path / "paper").mkdir()
    (tmp_path / "figures").mkdir()
    (tmp_path / "reports").mkdir()
    (tmp_path / "figures" / "fig1.pdf").write_bytes(b"%PDF-1.4")
    (tmp_path / "paper" / "main.tex").write_text(
        r"\includegraphics[width=\textwidth]{figures/fig1}", encoding="utf-8"
    )
    (tmp_path / "reports" / "figure_manifest.csv").write_text(
        "figure_id,path,source_script,paper_location\nFig. 1,figures/fig1.pdf,run.py,Sec 3\n",
        encoding="utf-8-sig",
    )
    (tmp_path / "reports" / "key_results.csv").write_text("", encoding="utf-8")
    result = run_result_checks(tmp_path, WorkflowConfig.from_mapping({}))
    fails = [m.message for m in result.messages if m.level == "fail"]
    assert not any("not listed in manifest" in msg for msg in fails)
    assert result.key_result_checks[0]["status"] == "unreadable"


# ---- param_ledger ----

def test_param_ledger_does_not_bypass_when_manifest_or_refs_are_empty(tmp_path: Path) -> None:
    (tmp_path / "reports").mkdir()
    (tmp_path / "paper").mkdir()
    (tmp_path / "paper" / "main.tex").write_text(r"\begin{document}No refs.\end{document}", encoding="utf-8")
    (tmp_path / "reports" / "param_ledger.csv").write_text(
        "symbol,meaning,value,unit,origin,source,used_in,sensitivity,note\n"
        "Q_max,capacity,2.0,Ah,dataset,calce_missing,tab:p,,\n"
        "P_scr,screen,1.2,W,literature,carroll2010,tab:p,,\n",
        encoding="utf-8",
    )
    result = run_param_ledger_checks(tmp_path, WorkflowConfig.from_mapping({}))
    failed = " || ".join(m.message for m in result.messages if m.level == "fail")
    assert result.status == "fail"
    assert "calce_missing" in failed and "carroll2010" in failed


# ---- submission_checker ----

def test_submission_font_size_rejects_default_10pt_article() -> None:
    msgs = check_font_size(r"\documentclass{article}\begin{document}x\end{document}")
    assert [m.level for m in msgs] == ["fail"]
    assert "defaults to 10pt" in msgs[0].message


def test_submission_anonymity_uses_word_boundaries_and_allows_university_in_summary_prose() -> None:
    pages = [
        "Problem Chosen\nF\n2027 MCM/ICM Summary Sheet\nTeam Control Number\n2712345\n"
        "AI Readiness in Higher Education\nSummary\n"
        "We model how every University and College adjusts its linear matrix curriculum.\n",
        "Team # 2712345 Page 2\nThe linear algebra and matrix formulation yields stability.\n",
    ]
    cfg = WorkflowConfig.from_mapping({"anonymity_terms": ["Li", "Ma", "He"]})
    assert check_anonymity(pages, {}, cfg) == []

    # True hit on surname as a standalone word still fails, and school name in page-1 header fails.
    leaked_pages = list(pages)
    leaked_pages[1] += "Advisor: Prof. Li.\n"
    assert any("'Li'" in m.message for m in check_anonymity(leaked_pages, {}, cfg))

    header_school = list(pages)
    header_school[0] = "MIT University\n" + header_school[0]
    assert any("school name" in m.message for m in check_anonymity(header_school, {}, cfg))


def test_submission_catches_mismatched_control_number_on_ai_report_page(tmp_path: Path, monkeypatch) -> None:
    paper = tmp_path / "paper"
    paper.mkdir()
    (paper / "main.pdf").write_bytes(b"%PDF-1.4")
    (paper / "main.tex").write_text(r"\documentclass[12pt]{article}\begin{document}x\end{document}", encoding="utf-8")
    page_list = [
        "Problem Chosen\nA\n2027 MCM/ICM Summary Sheet\nTeam Control Number\n2712345\nTitle\nSummary\nBody.\n",
        "Team # 2712345 Page 2\nReferences\n[1] Source.\n",
        "Team # 2799999 Page 3\nReport on Use of AI\n1. Tool.\n",
    ]
    monkeypatch.setattr(submission_checker, "page_texts", lambda _p: page_list)
    monkeypatch.setattr(submission_checker, "pdf_metadata", lambda _p: {})
    result = run_submission_checks(tmp_path, WorkflowConfig.from_mapping({"ai_report_pages": 1}))
    assert any("AI report header says 2799999" in m.message for m in result.messages if m.level == "fail")


# ---- experiment_audit ----

def test_experiment_audit_distinguishes_mc_averaging_and_checks_linspace_and_none_seed() -> None:
    mc_avg = "total = 0.0\nfor trial in range(n_trials):\n    total += sim() / n_trials\n"
    assert [m.level for m in audit_parameter_sweeps(mc_avg, "mc.py")] == ["warn"]

    linspace_bug = (
        "import numpy as np\n"
        "hi = 10.0\n"
        "for alpha in np.linspace(0.0, hi, 20):\n"
        "    val = hi * 2.0\n"
    )
    assert [m.level for m in audit_parameter_sweeps(linspace_bug, "sweep.py")] == ["fail"]

    none_seed = "import numpy as np\nx = np.random.normal(0, 1)\nest = Model(random_state=None)\n"
    assert [m.level for m in audit_random_seeds(none_seed, "unseeded.py")] == ["warn"]


# ---- ai_use_checker ----

def test_ai_use_checker_word_boundaries_short_models_and_midpage_refs(tmp_path: Path, monkeypatch) -> None:
    assert ai.name_tokens("OpenAI o3") == ["o3"]
    assert not ai.named_in("DeepL Translator", "The model depends deeply on temperature.")
    assert ai.named_in("DeepL Translator", "We used DeepL for translation.")

    (tmp_path / "reports").mkdir()
    (tmp_path / "paper").mkdir()
    (tmp_path / "paper" / "main.pdf").write_bytes(b"%PDF-1.4")
    (tmp_path / "reports" / "ai_use_log.csv").write_text(
        "tool,version,purpose,used_for,verified_by,query,output\n"
        "OpenAI o3,2027-01,Code review,src/,checked by hand,,\n",
        encoding="utf-8",
    )
    # AI report starts mid-page on the same page as References (without citing o3 in References).
    same_page = (
        "Team # 2712345 Page 25\nReferences\n[1] Standard textbook.\n"
        "Report on Use of AI\n1. OpenAI o3 was used for code review.\n"
    )
    monkeypatch.setattr(ai, "page_texts", lambda _p: ["Summary\n", "Body\n", same_page])
    result = ai.run_ai_use_checks(tmp_path, WorkflowConfig.from_mapping({}))
    assert result.tools[0]["in_report"] == "yes"
    assert result.tools[0]["in_references"] == "no"
    assert any("not in the reference list" in m.message for m in result.messages if m.level == "warn")


# ---- paper_hygiene_checker ----

def test_paper_hygiene_allows_domain_kit_nouns_but_catches_tool_traces() -> None:
    assert check_team_facing("We deploy an emergency First-Aid Kit and study the Kit Fox habitat.") == []
    assert [m.level for m in check_team_facing("Generated by the Kit gate.")] == ["fail"]
    assert [m.level for m in check_team_facing("Built with Automation Kit.")] == ["fail"]


def test_starter_paper_template_passes_hygiene_and_format_structure() -> None:
    template_path = REPO_ROOT / "templates" / "paper_main.template.tex"
    expanded = read_tex_expanded(template_path, REPO_ROOT)
    assert check_team_facing(expanded) == []
    assert check_machine_phrases(expanded) == []
    assert check_hyperref(expanded) == []
    assert check_font_size(expanded) == []
    assert "fail" not in [m.level for m in check_structure(expanded)]
    assert r"\setcounter{page}{1}" not in expanded
    assert r"\setlength{\headheight}{15pt}" in expanded


# ---- model_ladder_checker ----

def test_model_ladder_flags_duplicate_rungs_and_direction_conflict(tmp_path: Path) -> None:
    (tmp_path / "reports").mkdir()
    (tmp_path / "paper").mkdir()
    (tmp_path / "paper" / "main.tex").write_text("Baseline is 10.0 and model is 8.0.", encoding="utf-8")
    (tmp_path / "reports" / "model_ladder.csv").write_text(
        "req_id,rung,model,metric,value,higher_is_better,kept,note\n"
        "R1,0,naive,rmse,10.0,no,no,\n"
        "R1,1,ridge,rmse,8.0,yes,yes,\n"
        "R1,1,lasso,rmse,7.5,no,no,\n",
        encoding="utf-8",
    )
    result = run_model_ladder_checks(tmp_path, WorkflowConfig.from_mapping({}))
    failed = " || ".join(m.message for m in result.messages if m.level == "fail")
    assert "duplicate rung" in failed
    assert "disagree on `higher_is_better`" in failed


# ---- BOM + path normalization + sync_kit + new_problem year ----

def test_utf8_bom_source_manifest_and_windows_paths_in_diagram_checker(tmp_path: Path) -> None:
    (tmp_path / "data").mkdir()
    (tmp_path / "reports").mkdir()
    (tmp_path / "figures").mkdir()
    csv_file = tmp_path / "data" / "raw.csv"
    csv_file.write_text("x\n1\n", encoding="utf-8")
    digest = calculate_sha256(csv_file)
    (tmp_path / "reports" / "external_data_needs.md").write_text("# Needs\nOK\n", encoding="utf-8")
    (tmp_path / "reports" / "data_source_manifest.csv").write_text(
        "source_id,dataset_name,source_type,publisher,url,access_date,license_or_terms,"
        "retrieval_method,local_path,sha256,why_needed,paper_usage,citation_key\n"
        f"s1,Sample,official_problem,COMAP,https://comap.com/a,2027-01-30,Open,download,data/raw.csv,{digest},needed,model,c1\n",
        encoding="utf-8-sig",
    )
    src_res = run_source_checks(tmp_path, WorkflowConfig.from_mapping({"source_manifest_required": True}))
    assert src_res.status == "pass"

    png = tmp_path / "figures" / "f.png"
    png.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + (200).to_bytes(4, "big") + (120).to_bytes(4, "big"))
    (tmp_path / "figures" / "f.svg").write_text("<svg/>", encoding="utf-8")
    (tmp_path / "figures" / "f.json").write_text("{}", encoding="utf-8")
    (tmp_path / "reports" / "figure_manifest.csv").write_text(
        "figure_id,path,source_script,paper_location\nFig. 1,figures\\f.png,run.py,Intro\n",
        encoding="utf-8-sig",
    )
    diag_res = run_diagram_checks(
        tmp_path,
        WorkflowConfig.from_mapping({
            "diagram_sources": [{
                "figure_id": "Fig. 1",
                "png": "figures/f.png",
                "svg": "figures/f.svg",
                "json": "figures/f.json",
                "min_width": 100,
                "min_height": 100,
            }]
        }),
    )
    assert diag_res.status == "pass"


def test_sync_kit_copies_import_flowchart_and_build_ai_report(tmp_path: Path) -> None:
    spec = importlib.util.spec_from_file_location("sync_kit", REPO_ROOT / "scripts" / "sync_kit.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.sync(tmp_path) == 0
    assert (tmp_path / "MCM_Workflow_Automation_Kit" / "import_flowchart.py").is_file()
    assert (tmp_path / "scripts" / "build_ai_report.py").is_file()


def test_new_problem_updates_summary_sheet_year(tmp_path: Path, monkeypatch) -> None:
    spec = importlib.util.spec_from_file_location("new_problem", REPO_ROOT / "scripts" / "new_problem.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr("sys.argv", ["new_problem.py", "--name", "ProbA", "--problem-letter", "A",
                                     "--year", "2028", "--dir", str(tmp_path)])
    assert module.main() == 0
    tex = (tmp_path / "Simulation_2028MCM-ICM_ProbA" / "paper" / "main.tex").read_text(encoding="utf-8")
    assert r"2028\\ MCM/ICM" in tex
