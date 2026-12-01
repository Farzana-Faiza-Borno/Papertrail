"""Routes for the Literature Screener module (JSON API + HTML pages + CSV export)."""
from __future__ import annotations

import csv
import io

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse, Response
from pydantic import BaseModel, Field

from app.literature_service import DuplicateError, LiteratureService
from app.pdf_reader import PdfReadError
from app.services import NotFoundError, ValidationError

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
CSV_COLUMNS = ["Paper Title", "Topic", "Year", "Type", "Works", "Results", "Limitations/Future Works",
               "Relevance", "Verdict", "Matched Keywords", "File"]


class AreaIn(BaseModel):
    name: str = Field(..., examples=["Explainable AI for HCV prediction"])
    description: str = Field("", examples=["Interpretable machine learning for hepatitis C diagnosis from blood tests"])
    keywords: list[str] = Field(..., examples=[["hcv", "hepatitis c", "explainable", "shap"]])


class AreaOut(AreaIn):
    id: int


class LiteratureOut(BaseModel):
    id: int
    area_id: int
    title: str
    topic: str
    year: int | None
    pub_type: str
    works: str
    results: str
    limitations: str
    relevance: float
    verdict: str
    matched_keywords: list[str]
    source_filename: str


def _area_out(a) -> AreaOut:
    return AreaOut(id=a.id, name=a.name, description=a.description, keywords=a.keywords)


def _lit_out(x) -> LiteratureOut:
    return LiteratureOut(**x.__dict__)


async def _screen_uploads(service: LiteratureService, area_id: int, files: list[UploadFile], file_service=None):
    done, errors = [], []
    for f in files:
        data = await f.read()
        name = f.filename or "upload.pdf"
        if len(data) > MAX_UPLOAD_BYTES:
            errors.append(f"{name}: file larger than 20 MB")
            continue
        try:
            lit = service.analyze_pdf(area_id, name, data)
            done.append(lit)
            if file_service is not None:
                file_service.add_screened_pdf(lit.id, name, data)  # keep the PDF to reopen later
        except (PdfReadError, DuplicateError) as exc:
            errors.append(f"{name}: {exc}")
    return done, errors


def _pdf_map(file_service, papers) -> dict:
    """lit_id -> saved PDF id (so the page can show an 'Open PDF' link)."""
    if file_service is None:
        return {}
    return {p.id: f.id for p in papers if (f := file_service.screened_pdf(p.id))}


def register_literature_routes(app: FastAPI, service: LiteratureService, templates, file_service=None) -> None:
    # ---------- JSON API ----------
    @app.post("/api/areas", response_model=AreaOut, status_code=201, tags=["literature"])
    def create_area(body: AreaIn):
        return _area_out(service.create_area(body.name, body.description, body.keywords))

    @app.get("/api/areas", response_model=list[AreaOut], tags=["literature"])
    def list_areas():
        return [_area_out(a) for a in service.list_areas()]

    @app.post("/api/areas/{area_id}/papers", response_model=LiteratureOut, status_code=201, tags=["literature"])
    async def upload_paper(area_id: int, file: UploadFile = File(...)):
        data = await file.read()
        if len(data) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="File larger than 20 MB")
        return _lit_out(service.analyze_pdf(area_id, file.filename or "upload.pdf", data))

    @app.get("/api/areas/{area_id}/papers", response_model=list[LiteratureOut], tags=["literature"])
    def ranked_papers(area_id: int):
        return [_lit_out(x) for x in service.ranked(area_id)]

    @app.get("/api/areas/{area_id}/papers.csv", tags=["literature"])
    def export_csv(area_id: int):
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(CSV_COLUMNS)
        for x in service.ranked(area_id):
            writer.writerow([x.title, x.topic, x.year or "", x.pub_type, x.works, x.results, x.limitations,
                             x.relevance, x.verdict, "; ".join(x.matched_keywords), x.source_filename])
        # utf-8-sig so Excel shows non-English characters correctly
        return Response(buf.getvalue().encode("utf-8-sig"), media_type="text/csv",
                        headers={"Content-Disposition": f'attachment; filename="screened_papers_{area_id}.csv"'})

    @app.delete("/api/literature/{lit_id}", status_code=204, tags=["literature"])
    def delete_literature(lit_id: int):
        service.delete(lit_id)

    # ---------- HTML pages ----------
    @app.get("/areas", include_in_schema=False)
    def areas_page(request: Request):
        return templates.TemplateResponse(request, "areas.html", {"areas": service.list_areas(), "error": None})

    @app.post("/ui/areas", include_in_schema=False)
    def ui_create_area(request: Request, name: str = Form(...), description: str = Form(""),
                       keywords: str = Form(...)):
        try:
            area = service.create_area(name, description, keywords.split(","))
        except ValidationError as exc:
            return templates.TemplateResponse(
                request, "areas.html", {"areas": service.list_areas(), "error": str(exc)}, status_code=422)
        return RedirectResponse(f"/areas/{area.id}", status_code=303)

    @app.get("/areas/{area_id}", include_in_schema=False)
    def area_page(request: Request, area_id: int):
        return templates.TemplateResponse(request, "area.html", {
            "area": service.get_area(area_id), "papers": service.ranked(area_id), "errors": [], "added": 0,
            "pdfs": _pdf_map(file_service, service.ranked(area_id))})

    @app.post("/ui/areas/{area_id}/upload", include_in_schema=False)
    async def ui_upload(request: Request, area_id: int, files: list[UploadFile] = File(...)):
        area = service.get_area(area_id)
        done, errors = await _screen_uploads(service, area_id, files, file_service)
        return templates.TemplateResponse(request, "area.html", {
            "area": area, "papers": service.ranked(area_id), "errors": errors, "added": len(done),
            "pdfs": _pdf_map(file_service, service.ranked(area_id))})

    @app.post("/ui/literature/{lit_id}/delete", include_in_schema=False)
    def ui_delete(lit_id: int, area_id: int = Form(...)):
        service.delete(lit_id)
        return RedirectResponse(f"/areas/{area_id}", status_code=303)
