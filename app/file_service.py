"""Documents saved per paper (draft, dataset, code ...) and the PDFs of screened papers."""
from __future__ import annotations

from app.file_store import ALLOWED_EXTENSIONS, FileStore, clean_name
from app.models import DOC_TYPES, StoredFile
from app.services import NotFoundError, ValidationError
from pathlib import Path

MAX_BYTES = 20 * 1024 * 1024


class FileService:
    def __init__(self, file_repo, store: FileStore, paper_repo):
        self.file_repo, self.store, self.paper_repo = file_repo, store, paper_repo

    def add_to_paper(self, paper_id: int, filename: str, data: bytes, doc_type: str = "other") -> StoredFile:
        if self.paper_repo.get(paper_id) is None:
            raise NotFoundError(f"Paper {paper_id} not found")
        if doc_type not in DOC_TYPES:
            raise ValidationError(f"Document type must be one of: {', '.join(DOC_TYPES)}")
        return self._save("paper", paper_id, filename, data, doc_type)

    def add_screened_pdf(self, lit_id: int, filename: str, data: bytes) -> StoredFile:
        return self._save("literature", lit_id, filename, data, "screened")

    def _save(self, owner_type: str, owner_id: int, filename: str, data: bytes, doc_type: str) -> StoredFile:
        name = clean_name(filename)
        if Path(name).suffix.lower() not in ALLOWED_EXTENSIONS:
            raise ValidationError("This file type is not allowed")
        if not data:
            raise ValidationError("The file is empty")
        if len(data) > MAX_BYTES:
            raise ValidationError("File larger than 20 MB")
        stored = self.store.save(name, data)
        return self.file_repo.add(StoredFile(owner_type, owner_id, name, stored, doc_type))

    def list_for_paper(self, paper_id: int) -> list[StoredFile]:
        return self.file_repo.list_for("paper", paper_id)

    def screened_pdf(self, lit_id: int) -> StoredFile | None:
        found = self.file_repo.list_for("literature", lit_id)
        return found[0] if found else None

    def get(self, file_id: int) -> StoredFile:
        f = self.file_repo.get(file_id)
        if f is None:
            raise NotFoundError(f"File {file_id} not found")
        return f

    def delete(self, file_id: int) -> StoredFile:
        f = self.get(file_id)
        self.store.delete(f.stored_name)
        self.file_repo.delete(file_id)
        return f
