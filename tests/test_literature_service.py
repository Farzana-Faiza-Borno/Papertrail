"""Unit tests with MOCKS for the screening pipeline (pdf reader, repos, extractor, scorer are fake)."""
from datetime import date
from unittest.mock import Mock

import pytest

from app.extractors import ExtractedInfo
from app.literature_service import DuplicateError, LiteratureService
from app.models import ResearchArea
from app.pdf_reader import PdfContent
from app.relevance import RelevanceResult
from app.services import NotFoundError, ValidationError

TEXT = ("Deep Learning for Tuberculosis Detection\nA. One and B. Two\nProceedings of the Conference 2023\n"
        "Abstract-We propose a CNN for tuberculosis. It reaches 94% accuracy.\nI. INTRODUCTION\nTB is common.\n"
        "V. CONCLUSION\nGood results. Future work will add data.\nREFERENCES\n[1] x\n")


@pytest.fixture
def parts():
    area_repo, lit_repo = Mock(), Mock()
    area_repo.get.return_value = ResearchArea("Area", "desc", ["tuberculosis"], id=1)
    area_repo.add.side_effect = lambda a: setattr(a, "id", 1) or a
    lit_repo.exists_filename.return_value = False
    lit_repo.add.side_effect = lambda l: setattr(l, "id", 7) or l
    extractor = Mock(); extractor.extract.return_value = ExtractedInfo("W", "R", "L")
    scorer = Mock(); scorer.score.return_value = RelevanceResult(72.5, "High", ["tuberculosis"])
    pdf = Mock(); pdf.read.return_value = PdfContent(TEXT, "")
    svc = LiteratureService(area_repo, lit_repo, pdf, extractor, scorer, today=lambda: date(2026, 11, 29))
    return svc, area_repo, lit_repo, extractor, scorer, pdf


def test_create_area_cleans_keywords(parts):
    svc, area_repo, *_ = parts
    area = svc.create_area(" HCV XAI ", " d ", [" HCV ", "hcv", "", "SHAP"])
    assert area.keywords == ["hcv", "shap"] and area.name == "HCV XAI"


@pytest.mark.parametrize("name,kw", [("", ["a"]), ("n", []), ("n", ["  "])])
def test_create_area_validation(parts, name, kw):
    with pytest.raises(ValidationError):
        parts[0].create_area(name, "", kw)


def test_pipeline_fills_all_fields(parts):
    svc, _, lit_repo, extractor, scorer, pdf = parts
    lit = svc.analyze_pdf(1, "tb.pdf", b"%PDF-x")
    assert lit.title == "Deep Learning for Tuberculosis Detection"
    assert lit.year == 2023 and lit.pub_type == "conference" and lit.topic == "Tuberculosis"
    assert (lit.works, lit.results, lit.limitations) == ("W", "R", "L")
    assert lit.relevance == 72.5 and lit.verdict == "High" and lit.id == 7
    pdf.read.assert_called_once_with(b"%PDF-x")
    # only the SELECTED sections reach the extractor, never the whole paper
    sections = extractor.extract.call_args.args[0]
    assert "[1] x" not in sections.combined()


def test_duplicate_file_is_rejected(parts):
    svc, _, lit_repo, *_ = parts
    lit_repo.exists_filename.return_value = True
    with pytest.raises(DuplicateError):
        svc.analyze_text(1, "tb.pdf", TEXT)
    lit_repo.add.assert_not_called()


def test_unknown_area_fails_before_reading_pdf(parts):
    svc, area_repo, _, _, _, pdf = parts
    area_repo.get.return_value = None
    with pytest.raises(NotFoundError):
        svc.analyze_pdf(99, "x.pdf", b"%PDF")
    pdf.read.assert_not_called()


def test_delete_missing_literature(parts):
    svc, _, lit_repo, *_ = parts
    lit_repo.get.return_value = None
    with pytest.raises(NotFoundError):
        svc.delete(5)
    lit_repo.get.return_value = Mock()
    svc.delete(5)
    lit_repo.delete.assert_called_once_with(5)
