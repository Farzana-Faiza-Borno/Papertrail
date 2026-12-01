"""Routes for saving / downloading documents of a paper."""
from __future__ import annotations

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel

from app.file_service import FileService
from app.services import ValidationError


class FileOut(BaseModel):
    id: int
    owner_type: str
    owner_id: int
    filename: str
    doc_type: str


def _out(f) -> FileOut:
    return FileOut(id=f.id, owner_type=f.owner_type, owner_id=f.owner_id, filename=f.filename, doc_type=f.doc_type)


def register_file_routes(app: FastAPI, files: FileService) -> None:
    @app.post("/api/papers/{paper_id}/files", response_model=FileOut, status_code=201, tags=["files"])
    async def upload_file(paper_id: int, file: UploadFile = File(...), doc_type: str = Form("other")):
        """Save a document (draft, dataset, code, PDF ...) for a paper."""
        return _out(files.add_to_paper(paper_id, file.filename or "file", await file.read(), doc_type))

    @app.get("/api/papers/{paper_id}/files", response_model=list[FileOut], tags=["files"])
    def list_files(paper_id: int):
        return [_out(f) for f in files.list_for_paper(paper_id)]

    @app.get("/api/files/{file_id}/download", tags=["files"])
    def download(file_id: int):
        f = files.get(file_id)
        return FileResponse(files.store.path(f.stored_name), filename=f.filename)

    @app.delete("/api/files/{file_id}", status_code=204, tags=["files"])
    def delete_file(file_id: int):
        files.delete(file_id)

    @app.post("/ui/papers/{paper_id}/files", include_in_schema=False)
    async def ui_upload(paper_id: int, file: UploadFile = File(...), doc_type: str = Form("other")):
        try:
            files.add_to_paper(paper_id, file.filename or "file", await file.read(), doc_type)
        except ValidationError:
            pass  # wrong type / empty: just go back to the page
        return RedirectResponse(f"/papers/{paper_id}", status_code=303)

    @app.post("/ui/files/{file_id}/delete", include_in_schema=False)
    def ui_delete(file_id: int, paper_id: int = Form(...)):
        files.delete(file_id)
        return RedirectResponse(f"/papers/{paper_id}", status_code=303)
