from app.models import ResearchArea
from app.relevance import RelevanceScorer, cosine, tokenize
from collections import Counter

AREA = ResearchArea("XAI for HCV", "Explainable machine learning for hepatitis c diagnosis",
                    ["hcv", "hepatitis c", "explainable", "shap"])


def test_relevant_paper_scores_high():
    text = "We predict hepatitis C (HCV) using explainable machine learning and SHAP values."
    r = RelevanceScorer().score(AREA, text, "Explainable HCV prediction")
    assert r.verdict == "High" and r.score >= 60
    assert set(r.matched_keywords) == {"hcv", "hepatitis c", "explainable", "shap"}


def test_irrelevant_paper_scores_low():
    r = RelevanceScorer().score(AREA, "Blockchain consensus protocols for supply chains.", "Blockchain survey")
    assert r.verdict == "Low" and r.score < 30 and r.matched_keywords == []


def test_partial_match_is_medium():
    r = RelevanceScorer().score(AREA, "A study of hepatitis c and explainable models.", "Other title")
    assert r.verdict in ("Medium", "High") and 0 < r.score < 100


def test_score_is_capped_and_thresholds_configurable():
    scorer = RelevanceScorer(high=90, medium=50)
    assert scorer.verdict(95) == "High" and scorer.verdict(60) == "Medium" and scorer.verdict(10) == "Low"
    assert scorer.score(AREA, "hcv hepatitis c explainable shap " * 5, "hcv shap").score <= 100


def test_no_keywords_gives_zero_coverage():
    area = ResearchArea("x", "something", [])
    assert RelevanceScorer().score(area, "anything at all", "").matched_keywords == []


def test_helpers():
    assert "the" not in tokenize("the cat and the hat")
    assert cosine(Counter(), Counter(["a"])) == 0.0
    assert round(cosine(Counter(["a", "b"]), Counter(["a", "b"])), 5) == 1.0
