from datetime import date

from app.metadata import guess_title, guess_type, guess_year
from app.topics import count_keyword, detect_topic


def test_title_prefers_good_pdf_metadata():
    assert guess_title("whatever", "A Real Paper Title Here") == "A Real Paper Title Here"


def test_title_ignores_bad_metadata_and_skips_headers():
    text = "Journal of Things, Vol. 3\nDeep Learning for Tuberculosis Detection\nA. One and B. Two\nAbstract-x"
    assert guess_title(text, "paper.pdf") == "Deep Learning for Tuberculosis Detection"


def test_title_joins_wrapped_line_but_not_authors():
    wrapped = "Explainable Machine Learning for Hepatitis C\nPrediction Using Blood Tests\nA. One and B. Two"
    assert guess_title(wrapped) == "Explainable Machine Learning for Hepatitis C Prediction Using Blood Tests"
    not_wrapped = "Deep Learning for Tuberculosis Detection\nA. One and B. Two"
    assert guess_title(not_wrapped) == "Deep Learning for Tuberculosis Detection"


def test_title_fallback():
    assert guess_title("a\nb") == "Untitled paper"


def test_year_picks_latest_plausible():
    assert guess_year("Received 2022, accepted 2023. Copyright 2024", date(2026, 11, 29)) == 2024
    assert guess_year("Published 2031", date(2026, 11, 29)) is None
    assert guess_year("no year") is None


def test_type_detection():
    assert guess_type("IEEE Transactions on X, Vol. 3") == "journal"
    assert guess_type("Proceedings of the International Conference on Y") == "conference"
    assert guess_type("nothing useful") == "unknown"


def test_topic_detection_and_word_boundaries():
    assert detect_topic("We detect tuberculosis in chest x-ray images") == "Tuberculosis"
    assert detect_topic("hcv and hepatitis c prediction") == "Hepatitis C (HCV)"
    assert detect_topic("completely unrelated cooking recipe") == "Other"
    assert count_keyword("attack tbd", "tb") == 0  # 'tb' only counts as a whole word
    assert count_keyword("TB cases and tb tests", "tb") == 2
