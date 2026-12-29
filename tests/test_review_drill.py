"""Check the published reproduction recipe without installing PyMuPDF in the gate."""
import pytest

fitz = pytest.importorskip("pymupdf")
from scripts.build_review_drill import CASES, build


def test_fixed_cases_preserve_observations_and_restore_visible_label(tmp_path):
    initial = tmp_path / "initial"
    revised = tmp_path / "revised"
    build(initial)
    build(revised, repaired=True)
    with pytest.raises(FileExistsError):
        build(initial)
    for label in CASES:
        for file in ("problem.txt", "ledger.csv"):
            assert (initial / label / file).read_bytes() == (revised / label / file).read_bytes()

    def text(root, label):
        with fitz.open(root / label / "paper.pdf") as doc:
            return " ".join(doc[0].get_text().split())

    assert "Reserve 11" in text(revised, "M17") and "retrospective" in text(revised, "M17")
    assert "8.50" in text(revised, "M63")
    assert "19%" not in text(revised, "M72")
    assert "Reserve 3" in text(revised, "M91")
    # Ink alone is not evidence of visibility: the legend itself contains text.
    crop = fitz.Rect(423, 102, 442, 116)
    with fitz.open() as reference:
        page = reference.new_page(width=540, height=440)
        page.insert_text((425, 113), "47", fontsize=12)
        glyphs = page.get_pixmap(clip=crop).samples
    for root in (initial, revised):
        with fitz.open(root / "M42" / "paper.pdf") as doc:
            assert "47" in doc[1].get_text()
            label = doc[1].get_pixmap(clip=crop)
            assert (label.samples == glyphs) == (root == revised)
