"""Corpus discovery must work on a machine without the local paper library."""
import sys

import pytest

from scripts import measure_award_corpus as corpus


def pdf(root, name):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.touch()
    return p


def test_mixed_layout_uses_one_finished_copy_per_team(tmp_path, monkeypatch):
    new = pdf(tmp_path, "another name/A题/2600001/2600001可编辑.pdf")
    pdf(tmp_path, "another name/A题/2600001/2600002.pdf")
    pdf(tmp_path, "another name/A题/2600001/样页.pdf")
    pdf(tmp_path, "another name/B题/2600002/源码/figure.pdf")
    pdf(tmp_path, "美赛A题原稿/2600001.pdf")
    pdf(tmp_path, "美赛F题/2600003.pdf")
    pdf(tmp_path, "新生成后的文件夹/2600001.pdf")
    legacy = pdf(tmp_path, "新生成后的文件夹/finished/2600003.pdf")
    pdf(tmp_path, "新生成后的文件夹/2600099.pdf")
    assert corpus.papers_2026(tmp_path) == [(new, "2600001", "A"), (legacy, "2600003", "F")]
    assert corpus.papers_2026(tmp_path / "another name") == [(new, "2600001", "A")]
    monkeypatch.setattr(corpus, "measure", lambda p: {})
    rows, skipped = corpus.collect(tmp_path, rebuilt=True, min_year=2018)
    assert [row["problem"] for row in rows] == ["A", "F"]
    assert {reason for _, reason in skipped} == {
        "duplicate team", "file/team mismatch", "no finished PDF", "unknown team/track", "working file"
    }


def test_bad_first_copy_does_not_hide_good_one(tmp_path, monkeypatch):
    pdf(tmp_path, "B题/2600002/可编辑.pdf")
    good = pdf(tmp_path, "B题/2600002/final.pdf")
    monkeypatch.setattr(corpus, "measure", lambda p: {} if p == good else None)
    rows, skipped = corpus.collect(tmp_path, rebuilt=True, min_year=2018)
    assert len(rows) == 1 and rows[0]["file"].endswith("final.pdf")
    assert len(skipped) == 1 and "unreadable" in skipped[0][1]


@pytest.mark.parametrize("blank", [True, False])
def test_empty_or_missing_text_layer_cannot_replace_baseline(tmp_path, monkeypatch, capsys, blank):
    out = tmp_path / "baseline.md"
    audit = tmp_path / "audit.csv"
    out.write_text("keep", encoding="utf-8")
    if blank:
        pdf(tmp_path, "C题/2600003/final.pdf")
    monkeypatch.delenv("MCM_CORPUS_ROOT", raising=False)
    monkeypatch.setattr(corpus, "page_texts", lambda p: [""] * 25)
    monkeypatch.setattr(sys, "argv", ["measure", "--root-2026", str(tmp_path),
                                     "--audit", str(audit), "--out", str(out)])
    assert corpus.main() == 1
    assert "No usable papers" in capsys.readouterr().err
    assert out.read_text(encoding="utf-8") == "keep"
    if blank:
        assert "unreadable" in audit.read_text(encoding="utf-8")


def test_history_disambiguates_ranges_and_team_numbers(tmp_path, monkeypatch):
    assert corpus.classify("1995-2024/2019年/2020134.pdf") == (2019, "?")
    assert corpus.classify("1995-2024/2020134.pdf") == (None, "?")
    assert corpus.classify("2025_C_O/2500759.pdf") == (2025, "C")
    assert corpus.classify("2023年/D.pdf") == (2023, "D")
    pdf(tmp_path, "1995-2024/2018年/A/A76082.pdf")
    pdf(tmp_path, "1995-2024/2018年/A/76082.pdf")
    pdf(tmp_path, "1995-2024/2019年/A/76082.pdf")
    monkeypatch.setattr(corpus, "measure", lambda p: {})
    rows, skipped = corpus.collect(tmp_path, rebuilt=False, min_year=2018)
    assert [row["year"] for row in rows] == [2018, 2019]
    assert skipped[0][1] == "duplicate team"
