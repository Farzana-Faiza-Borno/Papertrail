"""Unit tests with a MOCK repository for the conference watchlist."""
from datetime import date
from unittest.mock import Mock

import pytest

from app.conference_service import ConferenceService
from app.models import Conference
from app.services import NotFoundError, ValidationError

TODAY = date(2026, 12, 1)


@pytest.fixture
def repo():
    r = Mock()
    r.add.side_effect = lambda c: setattr(c, "id", 1) or c
    return r


@pytest.fixture
def svc(repo):
    return ConferenceService(repo)


def test_add_conference_validation(svc):
    with pytest.raises(ValidationError):
        svc.add_conference(" ", paper_deadline=TODAY)
    with pytest.raises(ValidationError):
        svc.add_conference("X")  # no deadline at all
    with pytest.raises(ValidationError):
        svc.add_conference("X", abstract_deadline=date(2026, 12, 20), paper_deadline=date(2026, 12, 10))
    assert svc.add_conference(" ICCIT ", paper_deadline=TODAY, interested=True).name == "ICCIT"


def test_next_deadline_skips_past_dates():
    conf = Conference("C", abstract_deadline=date(2026, 11, 1), paper_deadline=date(2026, 12, 15))
    assert ConferenceService.next_deadline(conf, TODAY) == ("Full paper deadline", date(2026, 12, 15))
    conf2 = Conference("C", paper_deadline=date(2026, 1, 1))
    assert ConferenceService.next_deadline(conf2, TODAY) is None


def test_list_is_sorted_by_next_deadline_with_expired_last(svc, repo):
    repo.list_all.return_value = [
        Conference("Expired", paper_deadline=date(2026, 1, 1), id=1),
        Conference("Later", paper_deadline=date(2027, 2, 1), id=2),
        Conference("Soon", abstract_deadline=date(2026, 12, 5), id=3),
    ]
    assert [c.name for c in svc.list_conferences(TODAY)] == ["Soon", "Later", "Expired"]


def test_set_interested_and_missing(svc, repo):
    repo.get.return_value = Conference("C", paper_deadline=TODAY, id=1)
    assert svc.set_interested(1, True).interested is True
    repo.set_interested.assert_called_once_with(1, True)
    repo.get.return_value = None
    with pytest.raises(NotFoundError):
        svc.set_interested(9, True)
    with pytest.raises(NotFoundError):
        svc.delete(9)


def test_due_items_only_interested_and_within_window(svc, repo):
    repo.list_all.return_value = [
        Conference("Wanted", abstract_deadline=date(2026, 12, 3), paper_deadline=date(2026, 12, 30),
                   interested=True, id=1),
        Conference("Ignored", paper_deadline=date(2026, 12, 2), interested=False, id=2),
    ]
    items = svc.due_items(TODAY, 7)
    assert [(i.title, i.label, i.days_left) for i in items] == [("Wanted", "Abstract deadline", 2)]
    assert len(svc.due_items(TODAY, 7, only_interested=False)) == 2
