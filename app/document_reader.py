"""Read plain text out of .txt / .md / .docx / .pdf uploads (used to import review documents)."""
from __future__ import annotations

import io
import re
import zipfile
import xml.etree.ElementTree as ET

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class DocumentReadError(Exception):
    pass


def _docx_text(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            root = ET.fromstring(zf.read("word/document.xml"))
    except (zipfile.BadZipFile, KeyError, ET.ParseError) as exc:
        raise DocumentReadError("Could not read this .docx file") from exc
    paragraphs = []
    for para in root.iter(f"{_W}p"):
        parts = []
        for node in para.iter():
            if node.tag == f"{_W}t":
                parts.append(node.text or "")
            elif node.tag == f"{_W}tab":
                parts.append("\t")
            elif node.tag == f"{_W}br":
                parts.append("\n")
        paragraphs.append("".join(parts))
    return "\n".join(paragraphs)


def read_document_text(filename: str, data: bytes, pdf_reader) -> str:
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext in ("txt", "md", "text"):
        text = data.decode("utf-8", errors="replace")
    elif ext == "docx":
        text = _docx_text(data)
    elif ext == "pdf":
        text = pdf_reader.read(data).text
    else:
        raise DocumentReadError("Unsupported file type. Use .txt, .docx or .pdf (save old .doc files as .docx).")
    if not re.search(r"\S", text):
        raise DocumentReadError("The document contains no text")
    return text
