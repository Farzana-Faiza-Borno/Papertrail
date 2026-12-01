import pytest

from app.review_parser import parse_reviews

SAMPLE = """Dear authors, we regret that your paper was not accepted this time.

Reviewer 1
Dataset is too small.
Add baselines.

Reviewer 2: Figures are unclear.

Review #3 - Method is sound but no ablation study.

Meta-Reviewer
Rejected overall.
"""


def test_splits_by_reviewer_and_keeps_decision_letter():
    result = parse_reviews(SAMPLE)
    assert [r.reviewer for r in result] == ["General / decision letter", "Reviewer 1", "Reviewer 2",
                                            "Reviewer 3", "Meta-reviewer"]
    assert result[1].comment == "Dataset is too small.\nAdd baselines."
    assert result[2].comment == "Figures are unclear."
    assert result[3].comment.startswith("Method is sound")


def test_text_without_headers_is_one_comment():
    result = parse_reviews("The paper needs more experiments and a clearer abstract.")
    assert len(result) == 1 and result[0].reviewer == "Reviewer"


def test_referee_label_and_empty_input():
    assert parse_reviews("Referee 2: Please fix the notation.")[0].reviewer == "Referee 2"
    assert parse_reviews("   \n ") == [] and parse_reviews(None) == []


def test_sentence_starting_with_review_is_not_a_header():
    result = parse_reviews("Reviewer 1\nReview of the literature is incomplete and outdated.")
    assert len(result) == 1 and "Review of the literature" in result[0].comment


@pytest.mark.parametrize("header", ["Reviewer 1", "REVIEWER 1:", "Reviewer #1", "Reviewer No. 1"])
def test_header_variants(header):
    assert parse_reviews(f"{header}\nSome real comment here.")[0].reviewer == "Reviewer 1"
