import io
import zipfile
from unittest.mock import Mock

import pytest

from app.document_reader import DocumentReadError, read_document_text
from app.pdf_reader import PdfContent


def make_docx(*paragraphs: str) -> bytes:
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
    xml = ('<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
           f"<w:body>{body}</w:body></w:document>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("word/document.xml", xml)
    return buf.getvalue()


def test_reads_txt():
    assert read_document_text("r.TXT", "Reviewer 1\nGood".encode(), Mock()) == "Reviewer 1\nGood"


def test_reads_docx_paragraphs():
    assert read_document_text("r.docx", make_docx("Reviewer 1", "Add baselines"), Mock()) == "Reviewer 1\nAdd baselines"


def test_reads_pdf_through_pdf_reader():
    reader = Mock(); reader.read.return_value = PdfContent("pdf text")
    assert read_document_text("r.pdf", b"%PDF", reader) == "pdf text"
    reader.read.assert_called_once_with(b"%PDF")


@pytest.mark.parametrize("name,data", [("r.doc", b"x"), ("noextension", b"x"), ("r.docx", b"not a zip"),
                                       ("r.txt", b"   \n"), ("r.docx", make_docx(""))])
def test_bad_documents_raise(name, data):
    with pytest.raises(DocumentReadError):
        read_document_text(name, data, Mock())


def test_docx_without_document_xml():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("other.xml", "<x/>")
    with pytest.raises(DocumentReadError):
        read_document_text("r.docx", buf.getvalue(), Mock())
