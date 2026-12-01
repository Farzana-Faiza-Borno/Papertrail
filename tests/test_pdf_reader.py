from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.pdf_reader import PdfReadError, PdfTextReader

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def test_rejects_non_pdf_bytes():
    with pytest.raises(PdfReadError):
        PdfTextReader().read(b"hello world")


def test_reads_text_with_mocked_pypdf():
    page1, page2 = MagicMock(), MagicMock()
    page1.extract_text.return_value, page2.extract_text.return_value = "Page one", "Page two"
    with patch("app.pdf_reader.PdfReader") as reader_cls:
        reader_cls.return_value.pages = [page1, page2]
        reader_cls.return_value.metadata.title = "Meta Title"
        content = PdfTextReader().read(b"%PDF-fake")
    assert content.text == "Page one\nPage two" and content.title == "Meta Title"


def test_scanned_pdf_without_text_is_reported():
    page = MagicMock(); page.extract_text.return_value = ""
    with patch("app.pdf_reader.PdfReader") as reader_cls:
        reader_cls.return_value.pages = [page]
        reader_cls.return_value.metadata = None
        with pytest.raises(PdfReadError, match="OCR"):
            PdfTextReader().read(b"%PDF-fake")


def test_library_errors_become_pdf_read_error():
    with patch("app.pdf_reader.PdfReader", side_effect=ValueError("broken")):
        with pytest.raises(PdfReadError, match="broken"):
            PdfTextReader().read(b"%PDF-fake")


def test_reads_real_sample_pdf():
    content = PdfTextReader().read((SAMPLES / "sample_hcv_xai.pdf").read_bytes())
    assert "Hepatitis C" in content.text
