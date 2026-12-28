from __future__ import annotations

from dataclasses import dataclass, field, fields, replace
import json
from pathlib import Path
from typing import Any


KIT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = KIT_ROOT / "workflow_config.json"


@dataclass(frozen=True)
class WorkflowConfig:
    project_pipeline_command: list[str]
    raw_data_files: list[str]
    paper_tex: str
    paper_pdf: str
    latex_log: str
    key_results: str
    figure_manifest: str
    figures_dirs: list[str]
    tables_dir: str
    workflow_reports_dir: str
    page_target: int
    page_hard_limit: int
    placeholder_patterns: list[str]
    release_artifacts: list[str]
    # The official template ships 1111111; COMAP's file-name example is 0000000.pdf.
    team_control_number_placeholders: list[str] = field(
        default_factory=lambda: ["1111111", "0000000"]
    )
    diagram_sources: list[dict[str, Any]] = field(default_factory=list)
    data_source_manifest: str = "reports/data_source_manifest.csv"
    external_data_needs: str = "reports/external_data_needs.md"
    external_data_dir: str = "data/raw/external"
    external_data_required: bool = False
    source_manifest_required: bool = False
    # --- v2 gate: contest-quality thresholds ---
    contest_page_limit: int = 25
    min_page_target: int = 20
    # Total pages under the 25-page rule, 70 O papers (2021+): min 22, 51 exactly 25.
    min_serious_pages: int = 20
    ai_report_pages: int = 0  # pages of AI Use Report, excluded from the contest page count
    judge_review_file: str = "reports/workflow/judge_review.md"
    judge_history_file: str = "reports/workflow/judge_review_history.jsonl"
    judge_min_score: int = 4
    judge_required_categories: int = 6
    diagram_min_nodes: int = 8
    diagram_min_bands: int = 3
    diagram_min_content_fraction: float = 0.6
    diagram_min_categories: int = 4
    visual_qa_dir: str = "reports/workflow/visual_qa"
    visual_qa_pages: int = 4
    # --- prose-structure checks (adapted from MathModelAgent writing_check) ---
    max_list_blocks: int = 12
    min_section_chars: int = 400
    stacked_float_gap_chars: int = 200
    # --- experiment integrity audit ---
    code_globs: list[str] = field(
        default_factory=lambda: ["scripts/**/*.py", "src/**/*.py"]
    )
    figure_source_globs: list[str] = field(
        default_factory=lambda: ["figures/**/*.svg", "figures/**/*.json"]
    )
    template_pollution_terms: list[str] = field(default_factory=list)
    # --- award patterns (measured on the O corpus; reports/award_corpus_measurements.md) ---
    # Numbered figures per counted page, 113 O papers: median 0.58, P25 0.42, P10 0.29.
    # The earlier 0.60 "floor" came from six papers counted by embedded images; by numbered
    # figures, which is what the gate counts, 59 of 113 O papers fall under it.
    min_figures_per_page: float = 0.30
    # Page the first model section starts on, 107 O papers: median 4, P90 6, P95 7, max 9.
    max_first_model_page: int = 7
    # --- draft vs final ---
    # The judge review is bound to the SHA-256 of the compiled PDF, so every rebuild voids
    # it. Most drafts never become the submission; redoing the review on each one buys
    # nothing (the CUMCM 2026 run rebuilt eight versions and redid its sign-offs on all
    # of them). `draft`: a missing, stale or unapproved review only warns and v2 gives no
    # verdict. `final`: all of it is enforced. Anything other than "draft"
    # counts as final, and the default is final so an old config stays strict.
    release_stage: str = "final"
    # --- submission integrity (submission_checker) ---
    # The real control number; empty until registration assigns it. The Summary Sheet and
    # every page header must carry it.
    team_control_number: str = ""
    # Student, advisor and school names. None may appear anywhere in the PDF or its properties.
    anonymity_terms: list[str] = field(default_factory=list)
    # The file you will upload, named <control number>.pdf. The 2027 instructions say under
    # 25 MB; COMAP's "Procedures and Tips" (V20240912) says under 20 MB. Take the smaller.
    submission_pdf: str = ""
    max_pdf_mb: float = 20.0
    # --- requirement table (requirement_checker) ---
    # One row per requirement of the problem statement: what it turns on, the answer, the
    # section that holds it. COMAP's award levels are defined by how completely and how
    # clearly the requirements are addressed.
    requirements_file: str = "reports/requirements.csv"
    # --- executive deliverables (deliverable_checker) ---
    # Optional explicit rules for prompt-mandated letters/memos (page caps, audience,
    # XOR recipient choices, required key_results IDs). Empty list still auto-triggers
    # from any `kind=deliverable` row in reports/requirements.csv, and skips cleanly
    # when the problem asks for no special deliverable.
    deliverables: list[dict[str, Any]] = field(default_factory=list)
    # --- model ladder (model_ladder_checker) ---
    # The naive baseline and each added component on one metric; a component stays only if
    # it wins. Written by the pipeline.
    model_ladder_file: str = "reports/model_ladder.csv"
    # --- parameter ledger (param_ledger) ---
    # Every number the model takes as given: unit, origin, source, where it is used. Set
    # param_ledger_required to false only when the model takes no given parameters.
    param_ledger_file: str = "reports/param_ledger.csv"
    param_ledger_required: bool = True
    # --- AI use (ai_use_checker) ---
    # The log kept while working; the paper's Report on Use of AI is built from it and
    # checked against it. ai_tools_used is false only for a paper made without any AI tool.
    ai_use_log_file: str = "reports/ai_use_log.csv"
    ai_tools_used: bool = True
    # Hosts added to source_checker's list of contest-discussion platforms.
    blocked_source_hosts: list[str] = field(default_factory=list)
    # --- calibration ---
    # Free text printed in the v2 gate report, e.g. "School, MCM 2026: 121 teams, 43% Honorable
    # Mention or above". An award expectation starts from this, never from the gate or the
    # internal review score.
    award_base_rate_note: str = ""
    # --- paper hygiene (paper_hygiene_checker); lines from reports/award_corpus_measurements.md ---
    # Defensive disclaimers: O papers 110/147 use none, max 6.1 per 10k words, 0/147 reach
    # 5 hits at over 3 per 10k. Titles: median 8 words, P90 13. Words per body page (median
    # per paper): corpus median 298, max 484.
    hedge_min_count: int = 5
    hedge_warn_per_10k: float = 3.0
    title_max_words: int = 20
    max_words_per_page: int = 490
    # --- data auditor & visual QA extensions ---
    audit_group_columns: list[str] = field(default_factory=list)
    visual_qa_contact_sheet: bool = True
    # Populated by from_mapping when workflow_config.json contains unrecognized non-comment keys.
    unknown_keys: tuple[str, ...] = ()

    @property
    def is_final(self) -> bool:
        return self.release_stage != "draft"

    def with_overrides(self, **kwargs: Any) -> "WorkflowConfig":
        return replace(self, **kwargs)

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> "WorkflowConfig":
        known = {f.name for f in fields(cls)} - {"unknown_keys"}
        unknown = tuple(sorted(k for k in data if not str(k).startswith("_") and k not in known))
        return cls(
            project_pipeline_command=list(data.get("project_pipeline_command", [])),
            raw_data_files=list(data.get("raw_data_files", [])),
            paper_tex=str(data.get("paper_tex", "paper/main.tex")),
            paper_pdf=str(data.get("paper_pdf", "paper/main.pdf")),
            latex_log=str(data.get("latex_log", "paper/main.log")),
            key_results=str(data.get("key_results", "reports/key_results.csv")),
            figure_manifest=str(
                data.get("figure_manifest", "reports/figure_manifest.csv")
            ),
            figures_dirs=list(data.get("figures_dirs", ["figures"])),
            tables_dir=str(data.get("tables_dir", "tables")),
            workflow_reports_dir=str(
                data.get("workflow_reports_dir", "reports/workflow")
            ),
            page_target=int(data.get("page_target", 25)),
            page_hard_limit=int(data.get("page_hard_limit", 25)),
            placeholder_patterns=list(data.get("placeholder_patterns", [])),
            release_artifacts=list(data.get("release_artifacts", [])),
            team_control_number_placeholders=list(
                data.get("team_control_number_placeholders", ["1111111", "0000000"])
            ),
            diagram_sources=list(data.get("diagram_sources", [])),
            data_source_manifest=str(
                data.get("data_source_manifest", "reports/data_source_manifest.csv")
            ),
            external_data_needs=str(
                data.get("external_data_needs", "reports/external_data_needs.md")
            ),
            external_data_dir=str(data.get("external_data_dir", "data/raw/external")),
            external_data_required=bool(data.get("external_data_required", False)),
            source_manifest_required=bool(data.get("source_manifest_required", False)),
            contest_page_limit=int(data.get("contest_page_limit", 25)),
            min_page_target=int(data.get("min_page_target", 20)),
            min_serious_pages=int(data.get("min_serious_pages", 20)),
            ai_report_pages=int(data.get("ai_report_pages", 0)),
            judge_review_file=str(
                data.get("judge_review_file", "reports/workflow/judge_review.md")
            ),
            judge_history_file=str(
                data.get(
                    "judge_history_file",
                    "reports/workflow/judge_review_history.jsonl",
                )
            ),
            judge_min_score=int(data.get("judge_min_score", 4)),
            judge_required_categories=int(data.get("judge_required_categories", 6)),
            diagram_min_nodes=int(data.get("diagram_min_nodes", 8)),
            diagram_min_bands=int(data.get("diagram_min_bands", 3)),
            diagram_min_content_fraction=float(
                data.get("diagram_min_content_fraction", 0.6)
            ),
            diagram_min_categories=int(data.get("diagram_min_categories", 4)),
            visual_qa_dir=str(data.get("visual_qa_dir", "reports/workflow/visual_qa")),
            visual_qa_pages=int(data.get("visual_qa_pages", 4)),
            max_list_blocks=int(data.get("max_list_blocks", 12)),
            min_section_chars=int(data.get("min_section_chars", 400)),
            stacked_float_gap_chars=int(data.get("stacked_float_gap_chars", 200)),
            code_globs=list(
                data.get("code_globs", ["scripts/**/*.py", "src/**/*.py"])
            ),
            figure_source_globs=list(
                data.get(
                    "figure_source_globs",
                    ["figures/**/*.svg", "figures/**/*.json"],
                )
            ),
            template_pollution_terms=list(data.get("template_pollution_terms", [])),
            min_figures_per_page=float(data.get("min_figures_per_page", 0.30)),
            max_first_model_page=int(data.get("max_first_model_page", 7)),
            release_stage=str(data.get("release_stage", "final")).strip().lower(),
            team_control_number=str(data.get("team_control_number", "")).strip(),
            anonymity_terms=list(data.get("anonymity_terms", [])),
            submission_pdf=str(data.get("submission_pdf", "")),
            max_pdf_mb=float(data.get("max_pdf_mb", 20.0)),
            requirements_file=str(data.get("requirements_file", "reports/requirements.csv")),
            deliverables=list(data.get("deliverables", [])),
            model_ladder_file=str(data.get("model_ladder_file", "reports/model_ladder.csv")),
            param_ledger_file=str(data.get("param_ledger_file", "reports/param_ledger.csv")),
            param_ledger_required=bool(data.get("param_ledger_required", True)),
            ai_use_log_file=str(data.get("ai_use_log_file", "reports/ai_use_log.csv")),
            ai_tools_used=bool(data.get("ai_tools_used", True)),
            blocked_source_hosts=list(data.get("blocked_source_hosts", [])),
            award_base_rate_note=str(data.get("award_base_rate_note", "")).strip(),
            hedge_min_count=int(data.get("hedge_min_count", 5)),
            hedge_warn_per_10k=float(data.get("hedge_warn_per_10k", 3.0)),
            title_max_words=int(data.get("title_max_words", 20)),
            max_words_per_page=int(data.get("max_words_per_page", 490)),
            audit_group_columns=list(data.get("audit_group_columns", [])),
            visual_qa_contact_sheet=bool(data.get("visual_qa_contact_sheet", True)),
            unknown_keys=unknown,
        )


def load_config(path: str | Path = DEFAULT_CONFIG_PATH) -> WorkflowConfig:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return WorkflowConfig.from_mapping(data)


def resolve_project_path(project_root: str | Path, relative_path: str | Path) -> Path:
    return Path(project_root).resolve() / Path(relative_path)
