"""Regression tests for OSS packaging, config template parity, and Skill SSOT integrity."""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
KIT_DIR = REPO_ROOT / "MCM_Workflow_Automation_Kit"
if str(KIT_DIR) not in sys.path:
    sys.path.insert(0, str(KIT_DIR))

from mcm_workflow_kit import cli
from mcm_workflow_kit.config import load_config


def test_workflow_config_and_template_stay_in_sync() -> None:
    canonical = json.loads((KIT_DIR / "workflow_config.json").read_text(encoding="utf-8"))
    template = json.loads((REPO_ROOT / "templates" / "workflow_config.template.json").read_text(encoding="utf-8"))
    assert canonical == template
    cfg = load_config(KIT_DIR / "workflow_config.json")
    assert cfg.unknown_keys == ()


def test_skill_reference_links_and_no_broken_wikilinks() -> None:
    skill_dir = REPO_ROOT / "skill"
    refs_dir = skill_dir / "references"
    skill_md = (skill_dir / "SKILL.md").read_text(encoding="utf-8")

    linked = sorted(set(re.findall(r"references/([a-z0-9_]+\.md)", skill_md)))
    actual = sorted(p.name for p in refs_dir.glob("*.md"))
    assert linked == actual

    for md_file in [skill_dir / "SKILL.md", *sorted(refs_dir.glob("*.md"))]:
        text = md_file.read_text(encoding="utf-8")
        assert not re.findall(r"\[\[[^\]]+\]\]", text), f"Broken wikilink in {md_file}"


def test_oss_files_and_pyproject_metadata() -> None:
    assert (REPO_ROOT / "LICENSE").is_file()
    assert (REPO_ROOT / ".github" / "workflows" / "ci.yml").is_file()
    pyproject_text = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'name = "mcm-icm-automation-kit"' in pyproject_text
    assert 'mcm-gate = "mcm_workflow_kit.cli:run_gate_main"' in pyproject_text
    assert 'mcm-release-packet = "mcm_workflow_kit.cli:release_packet_main"' in pyproject_text
    assert 'mcm-import-flowchart = "mcm_workflow_kit.cli:import_flowchart_main"' in pyproject_text


@pytest.mark.parametrize(
    "entry",
    [cli.run_gate_main, cli.release_packet_main, cli.import_flowchart_main],
)
def test_cli_entry_points_support_help(entry) -> None:
    with pytest.raises(SystemExit) as exc:
        entry(["--help"])
    assert exc.value.code == 0
