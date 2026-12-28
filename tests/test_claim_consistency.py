"""Regression tests for Issue #3: Claim-to-evidence numeric consistency across Summary,
body, figure captions, tables (including cross-page longtable), Conclusions, and Memo.

Covers:
- Traceability: conclusion -> key_results record -> source_entry -> compiled PDF page(s)
- All 5 planted error classes:
  1. Stale / outdated value
  2. Sign flip (numeric minus and verbal direction)
  3. Percentage point (pp) vs percent (%) / 100x scale confusion
  4. Entity / country swap
  5. Deleted figure/table leaving orphaned conclusion
- Both control cases (zero false positives):
  1. Normal rounding (Summary/Memo/Caption rounding within half-ULP, share -> %)
  2. Cross-page longtable spanning two PDF pages
- Auto-recheck after recompute or page-cutting + freshness detection
- Cross-subquestion same-value (+2.8 in R2 vs R3) cannot substitute for missing evidence
- Backward compatibility with legacy 2-column (metric, value) key_results.csv
"""

from __future__ import annotations

import os
from pathlib import Path
import time

from mcm_workflow_kit import claim_consistency as cc
from mcm_workflow_kit import requirement_checker as rc
from mcm_workflow_kit.claim_consistency import (
    build_key_results_macros_tex,
    build_key_results_table_tex,
    read_key_results,
    run_claim_consistency_checks,
    write_claim_consistency_report,
)
from mcm_workflow_kit.orchestrator import run_workflow
from mcm_workflow_kit.requirement_checker import answer_numbers, run_requirement_checks
from mcm_workflow_kit.tex_source import read_tex_expanded

from tests.fixtures.mcm_2025_c_claim_sample import (
    DEFAULT_PAPER_TEX,
    KEY_RESULTS_ROWS,
    TOC_2025C,
    build_2025c_claim_project,
    build_2025c_pdf_pages,
)


def _patch_pdf(monkeypatch, *, longtable: bool = False) -> None:
    pages = build_2025c_pdf_pages(longtable=longtable)
    monkeypatch.setattr(cc, "page_texts", lambda _pdf: pages)
    monkeypatch.setattr(rc, "page_texts", lambda _pdf: pages)
    monkeypatch.setattr(rc, "toc_entries", lambda _pdf: TOC_2025C)


# ---------------------------------------------------------------------------
# Baseline + Traceability + Controls (Normal Rounding & Cross-Page Longtable)
# ---------------------------------------------------------------------------


def test_clean_2025c_sample_passes_with_full_traceability_and_rounding_control(tmp_path: Path, monkeypatch) -> None:
    cfg = build_2025c_claim_project(tmp_path, longtable=False)
    _patch_pdf(monkeypatch, longtable=False)

    result = write_claim_consistency_report(tmp_path, cfg)

    assert result.status == "pass", [m.message for m in result.messages]
    assert result.structured_registry is True
    assert result.issues == []

    by_id = {row.result_id: row for row in result.trace_rows}
    # Summary uses 42.3 and Memo uses 42 for canonical 42.34 -> valid rounding, zero false positive
    usa = by_id["RES_USA_2028_GOLD"]
    assert usa.status in {"ok", "rounding_ok"}
    assert usa.source_entry == "scripts/run_all.py::predict_medals_2028"
    assert "fig:medal_forecast" in usa.evidence
    assert any("Summary" in loc for loc in usa.tex_locations)
    assert any("Memo" in loc for loc in usa.tex_locations)
    assert any("Caption(fig:medal_forecast)" in loc for loc in usa.tex_locations)
    assert 1 in usa.pdf_pages and 9 in usa.pdf_pages

    # Proportion 0.0452 displayed as 4.5% in Summary and 4.52% in Section 4 -> valid rounding
    host = by_id["RES_HOST_BOOST_SHARE"]
    assert host.status in {"ok", "rounding_ok"}
    assert 1 in host.pdf_pages and 7 in host.pdf_pages

    # Report markdown includes traceability matrix
    report = (tmp_path / "reports" / "workflow" / "claim_consistency_report.md").read_text(encoding="utf-8")
    assert "Claim Traceability Matrix" in report
    assert "RES_USA_2028_GOLD" in report
    assert "scripts/run_all.py::predict_medals_2028" in report


def test_cross_page_longtable_control_has_no_false_positives(tmp_path: Path, monkeypatch) -> None:
    cfg = build_2025c_claim_project(tmp_path, longtable=True)
    _patch_pdf(monkeypatch, longtable=True)

    table_tex = (tmp_path / "tables" / "key_results_table.tex").read_text(encoding="utf-8")
    assert r"\begin{longtable}" in table_tex
    assert r"\endfirsthead" in table_tex

    result = run_claim_consistency_checks(tmp_path, cfg)
    assert result.status == "pass", [m.message for m in result.messages]
    assert result.issues == []

    # Requirement checker also accepts longtable label without false positives
    req_res = run_requirement_checks(tmp_path, cfg)
    assert req_res.status == "pass", [m.message for m in req_res.messages]


# ---------------------------------------------------------------------------
# Five Planted Error Classes (each must be caught AND pinpointed)
# ---------------------------------------------------------------------------


def test_error_1_stale_value_in_memo_is_detected_and_pinpointed(tmp_path: Path, monkeypatch) -> None:
    # Plant old model value 39.1 in the Memo while registry has 42.34
    mutated = DEFAULT_PAPER_TEX.replace(
        r"USA leads the 2028 baseline at \claimval{RES_USA_2028_GOLD}{42} gold medals.",
        r"USA leads the 2028 baseline at \claimval{RES_USA_2028_GOLD}{39.1} gold medals.",
    )
    cfg = build_2025c_claim_project(tmp_path, paper_tex=mutated)
    _patch_pdf(monkeypatch)

    result = run_claim_consistency_checks(tmp_path, cfg)
    assert result.status == "fail"
    stale = [i for i in result.issues if i.kind == "stale_value"]
    assert len(stale) == 1
    assert stale[0].result_id == "RES_USA_2028_GOLD"
    assert "Memo" in stale[0].location
    assert "39.1" in stale[0].detail


def test_error_2_sign_flip_numeric_and_verbal_are_detected(tmp_path: Path, monkeypatch) -> None:
    # Case 2a: numeric sign flip (+2.8 -> -2.8) in Conclusion
    mutated_num = DEFAULT_PAPER_TEX.replace(
        r"China volleyball gains \claimval{RES_COACH_VOLLEY_MEDALS}{+2.8} medals under a Great Coach",
        r"China volleyball gains \claimval{RES_COACH_VOLLEY_MEDALS}{-2.8} medals under a Great Coach",
    )
    cfg = build_2025c_claim_project(tmp_path, paper_tex=mutated_num)
    _patch_pdf(monkeypatch)
    res_num = run_claim_consistency_checks(tmp_path, cfg)
    assert res_num.status == "fail"
    flips = [i for i in res_num.issues if i.kind == "sign_flip"]
    assert len(flips) == 1
    assert flips[0].result_id == "RES_COACH_VOLLEY_MEDALS"
    assert "Conclusions" in flips[0].location

    # Case 2b: verbal direction inversion ("decreases by 2.8" when canonical is +2.8) in Memo
    mutated_verbal = DEFAULT_PAPER_TEX.replace(
        r"our China volleyball case shows a gain of" "\n" r"\claimval{RES_COACH_VOLLEY_MEDALS}{+2.8} medals",
        r"our China volleyball case shows a decrease of" "\n" r"\claimval{RES_COACH_VOLLEY_MEDALS}{2.8} medals",
    )
    cfg2 = build_2025c_claim_project(tmp_path, paper_tex=mutated_verbal)
    res_verbal = run_claim_consistency_checks(tmp_path, cfg2)
    assert res_verbal.status == "fail"
    flips2 = [i for i in res_verbal.issues if i.kind == "sign_flip"]
    assert len(flips2) == 1
    assert "Memo" in flips2[0].location


def test_error_3_percentage_point_vs_percent_confusion_is_detected(tmp_path: Path, monkeypatch) -> None:
    # Case 3a: canonical is +3.2 pp, Memo writes +3.2%
    mutated = DEFAULT_PAPER_TEX.replace(
        r"\claimval{RES_COACH_WIN_SHARE_PP}{+3.2 pp}",
        r"\claimval{RES_COACH_WIN_SHARE_PP}{+3.2\%}",
        1,
    )
    cfg = build_2025c_claim_project(tmp_path, paper_tex=mutated)
    _patch_pdf(monkeypatch)

    result = run_claim_consistency_checks(tmp_path, cfg)
    assert result.status == "fail"
    pp_issues = [i for i in result.issues if i.kind == "unit_pp_confusion"]
    assert len(pp_issues) == 1
    assert pp_issues[0].result_id == "RES_COACH_WIN_SHARE_PP"
    assert "Summary" in pp_issues[0].location

    # Case 3b: canonical is proportion 0.0452 (4.52%), Section 4 writes 0.0452% (100x error)
    mutated_100x = DEFAULT_PAPER_TEX.replace(
        r"\claimval{RES_HOST_BOOST_SHARE}{4.52\%}",
        r"\claimval{RES_HOST_BOOST_SHARE}{0.0452\%}",
    )
    cfg2 = build_2025c_claim_project(tmp_path, paper_tex=mutated_100x)
    res2 = run_claim_consistency_checks(tmp_path, cfg2)
    assert res2.status == "fail"
    assert any(i.kind == "unit_pp_confusion" and i.result_id == "RES_HOST_BOOST_SHARE" for i in res2.issues)


def test_error_4_country_entity_swap_is_detected_and_pinpointed(tmp_path: Path, monkeypatch) -> None:
    # Swap USA and China in the Summary sentence
    mutated = DEFAULT_PAPER_TEX.replace(
        r"For Los Angeles 2028, USA is projected to win \claimval{RES_USA_2028_GOLD}{42.3} gold medals",
        r"For Los Angeles 2028, China is projected to win \claimval{RES_USA_2028_GOLD}{42.3} gold medals",
    )
    cfg = build_2025c_claim_project(tmp_path, paper_tex=mutated)
    _patch_pdf(monkeypatch)

    result = run_claim_consistency_checks(tmp_path, cfg)
    assert result.status == "fail"
    swaps = [i for i in result.issues if i.kind == "entity_swap"]
    assert len(swaps) >= 1
    assert swaps[0].result_id == "RES_USA_2028_GOLD"
    assert "Summary" in swaps[0].location
    assert "China" in swaps[0].detail


def test_error_5_deleted_figure_leaving_orphaned_conclusion_is_detected(tmp_path: Path, monkeypatch) -> None:
    # Delete the entire fig:coach_effect figure environment during page-cutting, leaving conclusions/refs intact
    start = DEFAULT_PAPER_TEX.index(r"\begin{figure}[htbp]" "\n  \\centering\n  \\includegraphics[width=0.85\\textwidth]{figures/generated/fig_coach_effect.png}")
    end = DEFAULT_PAPER_TEX.index(r"\end{figure}", start) + len(r"\end{figure}")
    mutated = DEFAULT_PAPER_TEX[:start] + DEFAULT_PAPER_TEX[end:]

    cfg = build_2025c_claim_project(tmp_path, paper_tex=mutated)
    _patch_pdf(monkeypatch)

    result = run_claim_consistency_checks(tmp_path, cfg)
    assert result.status == "fail"
    deleted = [i for i in result.issues if i.kind == "deleted_evidence"]
    assert any("fig:coach_effect" in i.detail for i in deleted)
    assert any("Conclusions" in i.location for i in deleted)


# ---------------------------------------------------------------------------
# Cross-subquestion same-value cannot substitute for missing evidence
# ---------------------------------------------------------------------------


def test_cross_subquestion_same_value_cannot_substitute_missing_evidence(tmp_path: Path, monkeypatch) -> None:
    # Remove Brazil's RES_BRA_GYM_COACH (+2.8) from paper text & table, while R2's China (+2.8) remains
    mutated = DEFAULT_PAPER_TEX.replace(
        r", and Brazil" "\n" r"gymnastics gains \claimval{RES_BRA_GYM_COACH}{+2.8} medals.",
        ".",
    ).replace(
        r", while targeted" "\n" r"coaching in Brazil gymnastics adds \claimval{RES_BRA_GYM_COACH}{\resval{RES_BRA_GYM_COACH}} medals.",
        ".",
    )
    cfg = build_2025c_claim_project(tmp_path, paper_tex=mutated)
    # Remove RES_BRA_GYM_COACH from the generated table too so it is genuinely absent from the paper
    tbl_path = tmp_path / "tables" / "key_results_table.tex"
    tbl_text = "\n".join(
        line for line in tbl_path.read_text(encoding="utf-8").splitlines()
        if "RES_BRA_GYM_COACH" not in line
    )
    tbl_path.write_text(tbl_text + "\n", encoding="utf-8")
    _patch_pdf(monkeypatch)

    # Even though "+2.8" still appears in R2, both claim_consistency and requirement_checker must flag R3!
    claim_res = run_claim_consistency_checks(tmp_path, cfg)
    assert claim_res.status == "fail"
    assert any(
        i.kind == "missing_claim_evidence" and i.result_id == "RES_BRA_GYM_COACH"
        for i in claim_res.issues
    )

    req_res = run_requirement_checks(tmp_path, cfg)
    assert req_res.status == "fail"
    assert any("RES_BRA_GYM_COACH" in m.message for m in req_res.messages if m.level == "fail")


def test_requirement_answer_numbers_ignores_shared_calendar_year() -> None:
    # A shared year like 2028 must not mask a missing headline number in Summary
    nums = answer_numbers("In 2028, China volleyball gains 2.8 medals.")
    assert "2028" not in nums
    assert "2.8" in nums


# ---------------------------------------------------------------------------
# Recompute / Page-cut Auto-Recheck + Workflow Integration + Legacy Compat
# ---------------------------------------------------------------------------


def test_recompute_updates_macros_and_flags_stale_hardcoded_claims(tmp_path: Path, monkeypatch) -> None:
    cfg = build_2025c_claim_project(tmp_path)
    _patch_pdf(monkeypatch)
    assert run_claim_consistency_checks(tmp_path, cfg).status == "pass"

    # Simulate model recompute: USA gold changes from 42.34 -> 45.10 in key_results.csv
    updated_rows = [
        ({**r, "value": "45.10"} if r["result_id"] == "RES_USA_2028_GOLD" else r)
        for r in KEY_RESULTS_ROWS
    ]
    kr_path = tmp_path / "reports" / "key_results.csv"
    import csv
    with kr_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(updated_rows[0].keys()))
        w.writeheader()
        w.writerows(updated_rows)

    # Bump mtime so key_results.csv is strictly newer than macros and PDF
    future = time.time() + 10
    os.utime(kr_path, (future, future))

    # Auto-recheck immediately catches BOTH stale artifacts AND hardcoded old values (42.3 / 42)
    res_after = run_claim_consistency_checks(tmp_path, cfg)
    assert res_after.status == "fail"
    assert any(i.kind == "stale_artifact" for i in res_after.issues)
    assert any(i.kind == "stale_value" and i.result_id == "RES_USA_2028_GOLD" for i in res_after.issues)

    # Re-exporting macros updates \resval{RES_USA_2028_GOLD} automatically in expanded TeX
    recs, errs, _ = read_key_results(kr_path)
    assert not errs
    (tmp_path / "tables" / "key_results_macros.tex").write_text(
        build_key_results_macros_tex(recs), encoding="utf-8"
    )
    expanded = read_tex_expanded(tmp_path / "paper" / "main.tex", tmp_path)
    assert "45.10" in expanded


def test_orchestrator_runs_claim_consistency_node(tmp_path: Path, monkeypatch) -> None:
    cfg = build_2025c_claim_project(tmp_path)
    _patch_pdf(monkeypatch)
    cfg_path = tmp_path / "MCM_Workflow_Automation_Kit" / "workflow_config.json"
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    import json
    cfg_path.write_text(
        json.dumps({
            "paper_tex": cfg.paper_tex,
            "paper_pdf": cfg.paper_pdf,
            "key_results": cfg.key_results,
            "figure_manifest": cfg.figure_manifest,
            "requirements_file": cfg.requirements_file,
            "tables_dir": cfg.tables_dir,
            "workflow_reports_dir": cfg.workflow_reports_dir,
            "release_stage": "final",
        }),
        encoding="utf-8",
    )

    run = run_workflow(tmp_path, mode="check", config_path=cfg_path, only=["claim_consistency_checker"])
    assert run.status == "pass"
    assert len(run.nodes) == 1
    assert run.nodes[0].name == "claim_consistency_checker"
    assert (tmp_path / "reports" / "workflow" / "claim_consistency_report.md").is_file()


def test_legacy_two_column_key_results_remains_backward_compatible(tmp_path: Path) -> None:
    (tmp_path / "reports").mkdir()
    (tmp_path / "paper").mkdir()
    (tmp_path / "reports" / "key_results.csv").write_text("metric,value\nrmse,0.42\n", encoding="utf-8")
    (tmp_path / "paper" / "main.tex").write_text(r"\section{Results} RMSE is 0.42.", encoding="utf-8")

    from mcm_workflow_kit.config import WorkflowConfig
    result = run_claim_consistency_checks(tmp_path, WorkflowConfig.from_mapping({}))
    assert result.status == "pass"
    assert result.structured_registry is False


def test_multiline_entity_name_does_not_false_trigger_entity_swap(tmp_path: Path, monkeypatch) -> None:
    # Multi-word entity wrapped across a line break ("Great\nBritain") must still match cleanly.
    wrapped = DEFAULT_PAPER_TEX.replace(
        r"Great Britain to win",
        "Great\nBritain to win",
    )
    cfg = build_2025c_claim_project(tmp_path, paper_tex=wrapped)
    _patch_pdf(monkeypatch)
    res = run_claim_consistency_checks(tmp_path, cfg)
    assert res.status == "pass", [m.message for m in res.messages]


def test_generated_table_places_caption_above_tabular_and_stale_pdf_fails_at_final(tmp_path: Path, monkeypatch) -> None:
    cfg = build_2025c_claim_project(tmp_path, longtable=False)
    _patch_pdf(monkeypatch)

    table_tex = (tmp_path / "tables" / "key_results_table.tex").read_text(encoding="utf-8")
    assert table_tex.index(r"\caption{") < table_tex.index(r"\begin{tabular}")

    kr_path = tmp_path / "reports" / "key_results.csv"
    future = time.time() + 15
    os.utime(kr_path, (future, future))

    final_res = run_claim_consistency_checks(tmp_path, cfg.with_overrides(release_stage="final"))
    assert final_res.status == "fail"
    assert any(i.kind == "stale_artifact" and i.level == "fail" for i in final_res.issues)

    draft_res = run_claim_consistency_checks(tmp_path, cfg.with_overrides(release_stage="draft"))
    assert draft_res.status == "warn"
    assert any(i.kind == "stale_artifact" and i.level == "warn" for i in draft_res.issues)


def test_clean_context_claim_audit_prompt_and_experiment_report_exist() -> None:
    repo = Path(__file__).resolve().parents[1]
    prompt = repo / "MCM_Workflow_Automation_Kit" / "nodes" / "paper_reviewer" / "prompt_claim_audit.md"
    exp = repo / "reports" / "claim_audit_subagent_experiment.md"
    assert prompt.is_file()
    prompt_text = prompt.read_text(encoding="utf-8")
    assert "Anti-False-Positive Rules" in prompt_text
    assert "half_stale_interval" in prompt_text
    assert "unit_pp_confusion" in prompt_text
    assert exp.is_file()
    assert "8 / 8" in exp.read_text(encoding="utf-8")

