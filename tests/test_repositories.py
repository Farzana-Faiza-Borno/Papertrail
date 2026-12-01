"""Integration tests against a real in-memory SQLite database."""
from datetime import date

import pytest

from app.db import get_connection, init_db
from app.models import Deadline, Paper, PaperStatus, ReviewComment, Task
from app.repositories import DeadlineRepository, PaperRepository, ReviewRepository, TaskRepository


@pytest.fixture
def conn():
    c = get_connection(":memory:")
    init_db(c)
    return c


def _paper(conn):
    return PaperRepository(conn).add(Paper("T", "V", 2026, ["A", "B"]))


def test_paper_roundtrip_preserves_author_order(conn):
    repo = PaperRepository(conn)
    p = _paper(conn)
    assert repo.get(p.id).authors == ["A", "B"]
    assert len(repo.list_all()) == 1 and repo.get(999) is None


def test_update_status(conn):
    repo = PaperRepository(conn)
    p = _paper(conn)
    repo.update_status(p.id, PaperStatus.DRAFTING)
    assert repo.get(p.id).status == PaperStatus.DRAFTING


def test_deadline_upcoming_window(conn):
    p = _paper(conn)
    repo = DeadlineRepository(conn)
    repo.add(Deadline(p.id, "soon", date(2026, 12, 3)))
    repo.add(Deadline(p.id, "far", date(2027, 3, 1)))
    repo.add(Deadline(p.id, "past", date(2026, 11, 1)))
    labels = [d.label for d in repo.upcoming(date(2026, 12, 1), 7)]
    assert labels == ["soon"]
    assert len(repo.list_for_paper(p.id)) == 3


def test_tasks_and_reviews(conn):
    p = _paper(conn)
    tr, rr = TaskRepository(conn), ReviewRepository(conn)
    t = tr.add(Task(p.id, "Write intro", "Borno"))
    tr.mark_done(t.id)
    assert tr.get(t.id).done is True and tr.get(404) is None
    r = rr.add(ReviewComment(p.id, "R1", "Fix figures"))
    rr.mark_addressed(r.id)
    assert rr.get(r.id).addressed is True and rr.get(404) is None
    assert len(tr.list_for_paper(p.id)) == 1 and len(rr.list_for_paper(p.id)) == 1


def test_area_and_literature_repositories(conn):
    from app.models import Literature, ResearchArea
    from app.repositories import AreaRepository, LiteratureRepository
    areas, lits = AreaRepository(conn), LiteratureRepository(conn)
    a = areas.add(ResearchArea("XAI", "desc", ["hcv", "shap"]))
    assert areas.get(a.id).keywords == ["hcv", "shap"] and areas.get(99) is None and len(areas.list_all()) == 1
    low = lits.add(Literature(a.id, "Low paper", "Other", None, "unknown", "w", "r", "l", 10.0, "Low", [], "a.pdf"))
    high = lits.add(Literature(a.id, "High paper", "HCV", 2024, "journal", "w", "r", "l", 90.0, "High", ["hcv"], "b.pdf"))
    assert [x.title for x in lits.list_for_area(a.id)] == ["High paper", "Low paper"]
    assert lits.exists_filename(a.id, "a.pdf") and not lits.exists_filename(a.id, "zzz.pdf")
    lits.delete(low.id)
    assert lits.get(low.id) is None and lits.get(high.id).matched_keywords == ["hcv"]


def test_conference_repository_and_reminder_log(conn):
    from app.models import Conference
    from app.repositories import ConferenceRepository, ReminderLog
    repo, log = ConferenceRepository(conn), ReminderLog(conn)
    c = repo.add(Conference("ICCIT", "https://x.org", date(2026, 12, 1), date(2026, 12, 20), None, True))
    got = repo.get(c.id)
    assert got.paper_deadline == date(2026, 12, 20) and got.event_date is None and got.interested is True
    repo.set_interested(c.id, False)
    assert repo.get(c.id).interested is False and len(repo.list_all()) == 1 and repo.get(99) is None
    repo.delete(c.id)
    assert repo.list_all() == []
    assert log.already_sent("k") is False
    log.mark_sent("k", date(2026, 12, 1)); log.mark_sent("k", date(2026, 12, 1))  # second call is ignored
    assert log.already_sent("k") is True


def test_reviews_with_paper_title_filtered_by_status(conn):
    prepo, rrepo = PaperRepository(conn), ReviewRepository(conn)
    a = prepo.add(Paper("Rejected paper", "V", 2026, ["A"]))
    b = prepo.add(Paper("Open paper", "V", 2026, ["A"]))
    prepo.update_status(a.id, PaperStatus.REJECTED)
    rrepo.add(ReviewComment(a.id, "R1", "weak baselines"))
    rrepo.add(ReviewComment(b.id, "R2", "nice"))
    rejected = rrepo.list_with_paper_title("rejected")
    assert [(t, rc.reviewer) for t, rc in rejected] == [("Rejected paper", "R1")]
    assert len(rrepo.list_with_paper_title()) == 2
