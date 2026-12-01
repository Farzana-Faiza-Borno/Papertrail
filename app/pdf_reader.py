"""ADAPTER (structural): hides the pypdf library behind one small method.

Unit tests mock `PdfReader` here, so no real PDF is needed.
"""
from __future__ import annotations

import io
from dataclasses import dataclass

from pypdf import PdfReader


class PdfReadError(Exception):
    pass


@dataclass
class PdfContent:
    text: str
    title: str = ""  # title from PDF metadata (often empty or wrong)


class PdfTextReader:
    def read(self, data: bytes) -> PdfContent:
        if not data.startswith(b"%PDF"):
            raise PdfReadError("File is not a PDF")
        try:
            reader = PdfReader(io.BytesIO(data))
            pages = [(page.extract_text() or "") for page in reader.pages]
            meta = reader.metadata
            meta_title = str(meta.title) if meta is not None and meta.title else ""
        except Exception as exc:  # pypdf raises many different error types
            raise PdfReadError(f"Could not read PDF: {exc}") from exc
        text = "\n".join(pages).strip()
        if not text:
            raise PdfReadError("No extractable text (scanned PDF? it needs OCR first)")
        return PdfContent(text=text, title=meta_title)
