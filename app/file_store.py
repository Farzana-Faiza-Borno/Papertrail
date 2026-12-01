"""Saves uploaded documents on disk (kept separate so tests can use a temp folder)."""
from __future__ import annotations

import re
import uuid
from pathlib import Path

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt", ".md", ".csv", ".xlsx", ".pptx", ".zip", ".png", ".jpg", ".tex"}


class FileStore:
    def __init__(self, folder: str | Path):
        self.folder = Path(folder)

    def save(self, filename: str, data: bytes) -> str:
        self.folder.mkdir(parents=True, exist_ok=True)
        ext = Path(filename).suffix.lower()
        stored = f"{uuid.uuid4().hex}{ext}"
        (self.folder / stored).write_bytes(data)
        return stored

    def path(self, stored_name: str) -> Path:
        return self.folder / stored_name

    def delete(self, stored_name: str) -> None:
        self.path(stored_name).unlink(missing_ok=True)


def clean_name(filename: str) -> str:
    """Keep only the file name (no folders) and safe characters."""
    name = Path(filename.replace("\\", "/")).name
    return re.sub(r"[^A-Za-z0-9._ \-()]", "_", name) or "file"
