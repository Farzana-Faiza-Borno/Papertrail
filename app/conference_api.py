"""Routes: conference watchlist, due-soon dashboard data and reminder runs."""
from __future__ import annotations

from datetime import date

from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from app.conference_service import ConferenceService
from app.reminders import ReminderService
from app.services import ValidationError


class ConferenceIn(BaseModel):
    name: str = Field(..., examples=["SPICSCON 2027"])
    url: str = ""
    abstract_deadline: date | None = None
    paper_deadline: date | None = None
    event_date: date | None = None
    interested: bool = False


class ConferenceOut(ConferenceIn):
    id: int
    next_deadline: str | None = None
    days_left: int | None = None


class InterestIn(BaseModel):
    interested: bool


class DueItemOut(BaseModel):
    kind: str
    title: str
    label: str
    due_date: date
    days_left: int


class RunOut(BaseModel):
    reminders_sent: int


def _opt_date(text: str) -> date | None:
    text = (text or "").strip()
    return date.fromisoformat(text) if text else None


def _conf_out(conf, service: ConferenceService) -> ConferenceOut:
    nxt = service.next_deadline(conf, date.today())
    return ConferenceOut(
        id=conf.id, name=conf.name, url=conf.url, abstract_deadline=conf.abstract_deadline,
        paper_deadline=conf.paper_deadline, event_date=conf.event_date, interested=conf.interested,
        next_deadline=nxt[0] if nxt else None, days_left=(nxt[1] - date.today()).days if nxt else None)


def register_conference_routes(app: FastAPI, conferences: ConferenceService, reminders: ReminderService,
                               templates) -> None:
    # ---------- JSON API ----------
    @app.post("/api/conferences", response_model=ConferenceOut, status_code=201, tags=["conferences"])
    def add_conference(body: ConferenceIn):
        conf = conferences.add_conference(body.name, body.url, body.abstract_deadline, body.paper_deadline,
                                          body.event_date, body.interested)
        return _conf_out(conf, conferences)

    @app.get("/api/conferences", response_model=list[ConferenceOut], tags=["conferences"])
    def list_conferences():
        return [_conf_out(c, conferences) for c in conferences.list_conferences(date.today())]

    @app.post("/api/conferences/{conf_id}/interest", response_model=ConferenceOut, tags=["conferences"])
    def set_interest(conf_id: int, body: InterestIn):
        return _conf_out(conferences.set_interested(conf_id, body.interested), conferences)

    @app.delete("/api/conferences/{conf_id}", status_code=204, tags=["conferences"])
    def delete_conference(conf_id: int):
        conferences.delete(conf_id)

    @app.get("/api/due-soon", response_model=list[DueItemOut], tags=["reminders"])
    def due_soon(days: int = 14):
        return [DueItemOut(kind=i.kind, title=i.title, label=i.label, due_date=i.due_date, days_left=i.days_left)
                for i in reminders.due_soon(date.today(), days)]

    @app.post("/api/reminders/run", response_model=RunOut, tags=["reminders"])
    def run_reminders(days: int = 7):
        """Send today's reminders (never twice for the same item on the same day)."""
        return RunOut(reminders_sent=reminders.run(date.today(), days))

    # ---------- HTML pages ----------
    def _page(request: Request, error: str | None = None, status_code: int = 200):
        ctx = {"conferences": [(c, conferences.next_deadline(c, date.today()), date.today())
                               for c in conferences.list_conferences(date.today())], "error": error}
        return templates.TemplateResponse(request, "conferences.html", ctx, status_code=status_code)

    @app.get("/conferences", include_in_schema=False)
    def conferences_page(request: Request):
        return _page(request)

    @app.post("/ui/conferences", include_in_schema=False)
    def ui_add_conference(request: Request, name: str = Form(...), url: str = Form(""),
                          abstract_deadline: str = Form(""), paper_deadline: str = Form(""),
                          event_date: str = Form(""), interested: str = Form("")):
        try:
            conferences.add_conference(name, url, _opt_date(abstract_deadline), _opt_date(paper_deadline),
                                       _opt_date(event_date), bool(interested))
        except (ValidationError, ValueError) as exc:
            return _page(request, f"Invalid input: {exc}", 422)
        return RedirectResponse("/conferences", status_code=303)

    @app.post("/ui/conferences/{conf_id}/interest", include_in_schema=False)
    def ui_interest(conf_id: int, interested: str = Form(...)):
        conferences.set_interested(conf_id, interested == "1")
        return RedirectResponse("/conferences", status_code=303)

    @app.post("/ui/conferences/{conf_id}/delete", include_in_schema=False)
    def ui_delete(conf_id: int):
        conferences.delete(conf_id)
        return RedirectResponse("/conferences", status_code=303)
