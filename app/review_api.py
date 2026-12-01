"""Routes: import review documents, list all reviews (e.g. of rejected papers), review forms."""
from __future__ import annotations

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from app.document_reader import read_document_text
from app.models import REVIEW_STAGES, PaperStatus
from app.services import ReviewService, ValidationError

MAX_DOC_BYTES = 10 * 1024 * 1024


class ImportedReviewOut(BaseModel):
    id: int
    paper_id: int
    reviewer: str
    comment: str
    addressed: bool


class ReviewWithPaperOut(ImportedReviewOut):
    paper_title: str


async def _text_from(text: str, file: UploadFile | None, pdf_reader) -> str:
    """Use the uploaded file if there is one, otherwise the pasted text."""
    if file is not None and file.filename:
        data = await file.read()
        if len(data) > MAX_DOC_BYTES:
            raise HTTPException(status_code=413, detail="File larger than 10 MB")
        return read_document_text(file.filename, data, pdf_reader)
    return text


def register_review_routes(app: FastAPI, reviews: ReviewService, papers, pdf_reader, templates) -> None:
    # ---------- JSON API ----------
    @app.post("/api/papers/{paper_id}/reviews/import", response_model=list[ImportedReviewOut], status_code=201,
              tags=["reviews"])
    async def import_reviews(paper_id: int, text: str = Form(""), file: UploadFile | None = File(None)):
        """Paste review text or upload .txt/.docx/.pdf. One comment is created per reviewer."""
        content = await _text_from(text, file, pdf_reader)
        return [ImportedReviewOut(id=r.id, paper_id=r.paper_id, reviewer=r.reviewer, comment=r.comment, addressed=r.addressed)
                for r in reviews.import_reviews(paper_id, content)]

    @app.get("/api/reviews", response_model=list[ReviewWithPaperOut], tags=["reviews"])
    def all_reviews(paper_status: PaperStatus | None = None):
        """All review comments, optionally only for papers with a given status (e.g. rejected)."""
        rows = reviews.list_with_paper(paper_status.value if paper_status else None)
        return [ReviewWithPaperOut(id=r.id, paper_id=r.paper_id, reviewer=r.reviewer, comment=r.comment,
                                   addressed=r.addressed, paper_title=title) for title, r in rows]

    # ---------- HTML pages ----------
    @app.get("/reviews", include_in_schema=False)
    def reviews_page(request: Request, status: str = "rejected"):
        wanted = status if status in {s.value for s in PaperStatus} else ""
        rows = reviews.list_with_paper(wanted or None)
        return templates.TemplateResponse(request, "reviews.html", {
            "rows": rows, "status": wanted, "statuses": [s.value for s in PaperStatus if s in REVIEW_STAGES]})

    @app.post("/ui/papers/{paper_id}/reviews", include_in_schema=False)
    def ui_add_review(paper_id: int, reviewer: str = Form(...), comment: str = Form(...)):
        reviews.add_comment(paper_id, reviewer, comment)
        return RedirectResponse(f"/papers/{paper_id}", status_code=303)

    @app.post("/ui/papers/{paper_id}/reviews/import", include_in_schema=False)
    async def ui_import_reviews(paper_id: int, text: str = Form(""), file: UploadFile | None = File(None)):
        try:
            content = await _text_from(text, file, pdf_reader)
            reviews.import_reviews(paper_id, content)
        except ValidationError:
            pass  # nothing to import: just go back to the page
        return RedirectResponse(f"/papers/{paper_id}", status_code=303)

    @app.post("/ui/reviews/{review_id}/addressed", include_in_schema=False)
    def ui_review_addressed(review_id: int, paper_id: int = Form(...)):
        reviews.mark_addressed(review_id)
        return RedirectResponse(f"/papers/{paper_id}", status_code=303)
