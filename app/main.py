"""FastAPI app: JSON API (auto-documented with OpenAPI/Swagger) + simple HTML UI."""
from __future__ import annotations

import asyncio
import os
import tempfile
from contextlib import asynccontextmanager, suppress
from datetime import date
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from app.conference_api import register_conference_routes
from app.conference_service import ConferenceService
from app.document_reader import DocumentReadError
from app.citation import CitationExporter, get_formatter
from app.db import get_connection, init_db
from app.events import EventBus
from app.file_api import register_file_routes
from app.file_service import FileService
from app.file_store import FileStore
from app.models import ALLOWED_TRANSITIONS, DOC_TYPES, REVIEW_STAGES, STATUS_GROUPS, PaperStatus
from app.reminders import ReminderService, reminder_loop
from app.review_api import register_review_routes
from app.notifiers import NotificationObserver, NotifierFactory
from app.extractors import HeuristicExtractor, InfoExtractor
from app.literature_api import register_literature_routes
from app.literature_service import DuplicateError, LiteratureService
from app.pdf_reader import PdfReadError, PdfTextReader
from app.relevance import RelevanceScorer
from app.repositories import (AreaRepository, ConferenceRepository, DeadlineRepository, LiteratureRepository,
                              FileRepository, PaperRepository, ReminderLog, ReviewRepository, TaskRepository)
from app.services import (DeadlineService, InvalidTransitionError, NotFoundError, PaperService,
                          ReviewService, TaskService, ValidationError)

TEMPLATES = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


# ---------- request / response schemas (these become the OpenAPI contract) ----------
class PaperIn(BaseModel):
    title: str = Field(..., examples=["Email Threat Detection with Transformers"])
    venue: str = Field(..., examples=["SPICSCON 2026"])
    year: int = Field(..., examples=[2026])
    authors: list[str] = Field(..., examples=[["A. Author", "B. Author"]])


class PaperOut(PaperIn):
    id: int
    status: PaperStatus


class StatusIn(BaseModel):
    status: PaperStatus


class DeadlineIn(BaseModel):
    label: str = Field(..., examples=["Full paper"])
    due_date: date


class DeadlineOut(DeadlineIn):
    id: int
    paper_id: int


class TaskIn(BaseModel):
    title: str
    assignee: str


class TaskOut(TaskIn):
    id: int
    paper_id: int
    done: bool


class ReviewIn(BaseModel):
    reviewer: str
    comment: str


class ReviewOut(ReviewIn):
    id: int
    paper_id: int
    addressed: bool


class CitationOut(BaseModel):
    style: str
    citation: str


class ReminderOut(BaseModel):
    reminders_sent: int


def _paper_out(p) -> PaperOut:
    return PaperOut(id=p.id, title=p.title, venue=p.venue, year=p.year, authors=p.authors, status=p.status)


def create_app(db_path: str | None = None, extractor: InfoExtractor | None = None,
               pdf_reader=None, reminder_interval: float | None = None) -> FastAPI:
    db_path = db_path or os.getenv("PAPERTRAIL_DB", "papertrail.db")
    conn = get_connection(db_path)
    init_db(conn)

    # --- wiring (composition root) ---
    bus = EventBus()
    notifier = NotifierFactory.create("inapp")
    bus.subscribe(NotificationObserver(notifier))
    paper_repo = PaperRepository(conn)
    papers = PaperService(paper_repo, bus)
    deadlines = DeadlineService(DeadlineRepository(conn), paper_repo, bus)
    conferences = ConferenceService(ConferenceRepository(conn))
    reminders = ReminderService(deadlines, conferences, bus, ReminderLog(conn))
    tasks = TaskService(TaskRepository(conn), paper_repo)
    reviews = ReviewService(ReviewRepository(conn), paper_repo, bus)
    literature = LiteratureService(AreaRepository(conn), LiteratureRepository(conn), pdf_reader or PdfTextReader(),
                                   extractor or HeuristicExtractor(), RelevanceScorer())

    files_dir = os.getenv("PAPERTRAIL_FILES") or (
        tempfile.mkdtemp(prefix="papertrail_") if db_path == ":memory:" else f"{db_path}.files")
    files = FileService(FileRepository(conn), FileStore(files_dir), paper_repo)

    interval = reminder_interval if reminder_interval is not None else float(os.getenv("PAPERTRAIL_REMIND_EVERY", "3600"))

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        task = asyncio.create_task(reminder_loop(reminders, interval)) if interval > 0 else None
        yield
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    app = FastAPI(
        lifespan=lifespan,
        title="PaperTrail API",
        version="1.0.0",
        description="Research paper and deadline manager for student research teams.",
    )

    @app.exception_handler(NotFoundError)
    async def _nf(_, exc):
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(ValidationError)
    async def _ve(_, exc):
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @app.exception_handler(DuplicateError)
    async def _dup(_, exc):
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(DocumentReadError)
    async def _doc(_, exc):
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @app.exception_handler(PdfReadError)
    async def _pdf(_, exc):
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @app.exception_handler(InvalidTransitionError)
    async def _it(_, exc):
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    # ---------------- JSON API ----------------
    @app.post("/api/papers", response_model=PaperOut, status_code=201, tags=["papers"])
    def create_paper(body: PaperIn):
        return _paper_out(papers.create_paper(body.title, body.venue, body.year, body.authors))

    @app.get("/api/papers", response_model=list[PaperOut], tags=["papers"])
    def list_papers(group: str | None = None, status: PaperStatus | None = None):
        """All papers. Filter by dashboard group (todo, progress, accepted, closed) or exact status."""
        found = papers.list_papers(group)
        if status is not None:
            found = [p for p in found if p.status == status]
        return [_paper_out(p) for p in found]

    @app.get("/api/papers/summary", response_model=dict[str, int], tags=["papers"])
    def paper_summary():
        """Counts per group: todo, progress, accepted, closed (rejected/dropped) and total."""
        return papers.summary()

    @app.get("/api/papers/{paper_id}", response_model=PaperOut, tags=["papers"])
    def get_paper(paper_id: int):
        return _paper_out(papers.get_paper(paper_id))

    @app.patch("/api/papers/{paper_id}/status", response_model=PaperOut, tags=["papers"])
    def change_status(paper_id: int, body: StatusIn):
        return _paper_out(papers.change_status(paper_id, body.status))

    @app.get("/api/papers/{paper_id}/citation", response_model=CitationOut, tags=["papers"])
    def citation(paper_id: int, style: str = "ieee"):
        try:
            formatter = get_formatter(style)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        text = CitationExporter(formatter).export(papers.get_paper(paper_id))
        return CitationOut(style=style.lower(), citation=text)

    @app.post("/api/papers/{paper_id}/deadlines", response_model=DeadlineOut, status_code=201, tags=["deadlines"])
    def add_deadline(paper_id: int, body: DeadlineIn):
        d = deadlines.add_deadline(paper_id, body.label, body.due_date)
        return DeadlineOut(id=d.id, paper_id=d.paper_id, label=d.label, due_date=d.due_date)

    @app.get("/api/papers/{paper_id}/deadlines", response_model=list[DeadlineOut], tags=["deadlines"])
    def list_deadlines(paper_id: int):
        papers.get_paper(paper_id)
        return [DeadlineOut(id=d.id, paper_id=d.paper_id, label=d.label, due_date=d.due_date)
                for d in deadlines.list_for_paper(paper_id)]

    @app.get("/api/deadlines/upcoming", response_model=list[DeadlineOut], tags=["deadlines"])
    def upcoming(days: int = 14):
        return [DeadlineOut(id=d.id, paper_id=d.paper_id, label=d.label, due_date=d.due_date)
                for d in deadlines.upcoming(date.today(), days)]

    @app.post("/api/deadlines/remind", response_model=ReminderOut, tags=["deadlines"])
    def send_reminders(days: int = 7):
        return ReminderOut(reminders_sent=deadlines.send_reminders(date.today(), days))

    @app.post("/api/papers/{paper_id}/tasks", response_model=TaskOut, status_code=201, tags=["tasks"])
    def add_task(paper_id: int, body: TaskIn):
        t = tasks.add_task(paper_id, body.title, body.assignee)
        return TaskOut(id=t.id, paper_id=t.paper_id, title=t.title, assignee=t.assignee, done=t.done)

    @app.get("/api/papers/{paper_id}/tasks", response_model=list[TaskOut], tags=["tasks"])
    def list_tasks(paper_id: int):
        papers.get_paper(paper_id)
        return [TaskOut(id=t.id, paper_id=t.paper_id, title=t.title, assignee=t.assignee, done=t.done)
                for t in tasks.list_tasks(paper_id)]

    @app.post("/api/tasks/{task_id}/done", response_model=TaskOut, tags=["tasks"])
    def complete_task(task_id: int):
        t = tasks.complete_task(task_id)
        return TaskOut(id=t.id, paper_id=t.paper_id, title=t.title, assignee=t.assignee, done=t.done)

    @app.post("/api/papers/{paper_id}/reviews", response_model=ReviewOut, status_code=201, tags=["reviews"])
    def add_review(paper_id: int, body: ReviewIn):
        r = reviews.add_comment(paper_id, body.reviewer, body.comment)
        return ReviewOut(id=r.id, paper_id=r.paper_id, reviewer=r.reviewer, comment=r.comment, addressed=r.addressed)

    @app.get("/api/papers/{paper_id}/reviews", response_model=list[ReviewOut], tags=["reviews"])
    def list_reviews(paper_id: int):
        papers.get_paper(paper_id)
        return [ReviewOut(id=r.id, paper_id=r.paper_id, reviewer=r.reviewer, comment=r.comment, addressed=r.addressed)
                for r in reviews.list_comments(paper_id)]

    @app.post("/api/reviews/{review_id}/addressed", response_model=ReviewOut, tags=["reviews"])
    def address_review(review_id: int):
        r = reviews.mark_addressed(review_id)
        return ReviewOut(id=r.id, paper_id=r.paper_id, reviewer=r.reviewer, comment=r.comment, addressed=r.addressed)

    @app.get("/api/notifications", tags=["notifications"])
    def list_notifications() -> list[dict]:
        return notifier.inbox

    # ---------------- HTML UI ----------------
    def _index(request: Request, group: str | None = None, error: str | None = None, status_code: int = 200):
        listed = papers.list_papers(group)
        file_counts = {p.id: len(files.list_for_paper(p.id)) for p in listed if p.id is not None}
        ctx = {
            "papers": listed, "file_counts": file_counts, "error": error, "summary": papers.summary(),
            "groups": STATUS_GROUPS, "group": group if group in STATUS_GROUPS else None,
            "due": reminders.due_soon(date.today(), 14), "notifications": notifier.inbox[-5:][::-1],
        }
        return TEMPLATES.TemplateResponse(request, "index.html", ctx, status_code=status_code)

    @app.get("/", include_in_schema=False)
    def index(request: Request, group: str | None = None):
        return _index(request, group)

    @app.post("/ui/papers", include_in_schema=False)
    def ui_create_paper(request: Request, title: str = Form(...), venue: str = Form(...),
                        year: int = Form(...), authors: str = Form(...)):
        try:
            papers.create_paper(title, venue, year, authors.split(","))
        except ValidationError as e:
            return _index(request, error=str(e), status_code=422)
        return RedirectResponse("/", status_code=303)

    @app.get("/papers/{paper_id}", include_in_schema=False)
    def paper_page(request: Request, paper_id: int):
        paper = papers.get_paper(paper_id)
        ctx = {
            "paper": paper,
            "next_statuses": sorted(s.value for s in ALLOWED_TRANSITIONS[paper.status]),
            "deadlines": deadlines.list_for_paper(paper_id),
            "tasks": tasks.list_tasks(paper_id),
            "progress": tasks.progress(paper_id),
            "reviews": reviews.list_comments(paper_id),
            "files": files.list_for_paper(paper_id), "doc_types": DOC_TYPES,
            "reviews_open": paper.status in REVIEW_STAGES,
            "unaddressed": reviews.unaddressed_count(paper_id),
            "notifications": notifier.inbox[-5:],
        }
        return TEMPLATES.TemplateResponse(request, "paper.html", ctx)

    @app.post("/ui/papers/{paper_id}/status", include_in_schema=False)
    def ui_status(paper_id: int, status: str = Form(...)):
        papers.change_status(paper_id, PaperStatus(status))
        return RedirectResponse(f"/papers/{paper_id}", status_code=303)

    @app.post("/ui/papers/{paper_id}/deadlines", include_in_schema=False)
    def ui_deadline(paper_id: int, label: str = Form(...), due_date: date = Form(...)):
        deadlines.add_deadline(paper_id, label, due_date)
        return RedirectResponse(f"/papers/{paper_id}", status_code=303)

    @app.post("/ui/papers/{paper_id}/tasks", include_in_schema=False)
    def ui_task(paper_id: int, title: str = Form(...), assignee: str = Form(...)):
        tasks.add_task(paper_id, title, assignee)
        return RedirectResponse(f"/papers/{paper_id}", status_code=303)

    @app.post("/ui/tasks/{task_id}/done", include_in_schema=False)
    def ui_task_done(task_id: int, paper_id: int = Form(...)):
        tasks.complete_task(task_id)
        return RedirectResponse(f"/papers/{paper_id}", status_code=303)

    register_file_routes(app, files)
    register_literature_routes(app, literature, TEMPLATES, files)
    register_conference_routes(app, conferences, reminders, TEMPLATES)
    register_review_routes(app, reviews, papers, pdf_reader or literature.pdf_reader, TEMPLATES)
    return app


app = create_app()
