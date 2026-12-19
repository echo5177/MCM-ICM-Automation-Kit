"""Where the AI report starts, on the heading forms the 26 O papers of 2026 actually use."""

from __future__ import annotations

import pytest

from mcm_workflow_kit.submission_checker import ai_report_location, pages_before_ai_report


def paper(last_pages: list[str], body_pages: int = 22) -> list[str]:
    head = ["Summary Sheet\nTeam Control Number 2612345\n",
            "Team # 2612345 Page 2 of 25\nContents\n1 Introduction . . . . . . . . . 3\n"]
    body = [f"Team # 2612345 Page {i} of 25\nThe model explains the use of AI in the arts.\n"
            for i in range(3, 3 + body_pages)]
    return head + body + last_pages


REFS = "Team # 2612345 Page 25 of 25\nReferences\n[1] A source.\n"


@pytest.mark.parametrize("heading", [
    "Report on Use of AI", "Report on Use of AI Tools", "A AI Use Report", "A Use of AI",
    "Report of Use on AI", "Appendix B: Use of AI Tools", "AI Usage Report",
])
def test_heading_forms_from_2026_o_papers(heading):
    pages = paper([REFS, f"Team # 2612345 Page 26\n{heading}\nWe used Claude for code.\n"])
    assert ai_report_location(pages) == (26, True)
    assert pages_before_ai_report(pages) == 25


def test_a_sentence_about_ai_is_not_the_report():
    # 2026 Problem F is about generative AI: body lines mention the use of AI constantly.
    pages = paper([REFS])
    assert ai_report_location(pages) is None
    assert pages_before_ai_report(pages) == len(pages)


def test_report_starting_mid_page_counts_that_page():
    # 2614188: the AI report begins below the references on the same page.
    pages = paper([REFS + "A Use of AI\nQuestion: compare LMM and random forests.\n",
                   "Team # 2612345 Page 26\nAI Response: use a mixed model.\n"])
    assert ai_report_location(pages) == (25, False)
    assert pages_before_ai_report(pages) == 25


def test_a_body_heading_before_the_references_is_not_taken():
    # A section titled "Use of AI" inside an F paper, and the real report after the references.
    pages = paper([REFS, "Team # 2612345 Page 26\nReport on Use of AI\nTools listed.\n"])
    pages[10] = "Team # 2612345 Page 11 of 25\n5 Use of AI\nIn the arts, the use of AI grows.\n"
    assert ai_report_location(pages) == (26, True)
