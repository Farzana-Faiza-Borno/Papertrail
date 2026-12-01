"""Unit tests with MOCKS: the repository and the event bus are fake."""
from unittest.mock import Mock

import pytest

from app.events import STATUS_CHANGED
from app.models import Paper, PaperStatus
from app.services import InvalidTransitionError, NotFoundError, PaperService, ValidationError


@pytest.fixture
def repo():
    r = Mock()
    r.add.side_effect = lambda p: setattr(p, "id", 1) or p
    return r


@pytest.fixture
def bus():
    return Mock()


@pytest.fixture
def service(repo, bus):
    return PaperService(repo, bus)


def test_create_paper_saves_clean_data(service, repo):
    paper = service.create_paper("  My Paper ", "ICCIT", 2026, [" A ", "", "B"])
    assert paper.title == "My Paper" and paper.authors == ["A", "B"]
    repo.add.assert_called_once()


@pytest.mark.parametrize("title,venue,year,authors", [
    ("", "V", 2026, ["A"]), ("T", " ", 2026, ["A"]), ("T", "V", 2026, []), ("T", "V", 1900, ["A"]),
])
def test_create_paper_validation(service, repo, title, venue, year, authors):
    with pytest.raises(ValidationError):
        service.create_paper(title, venue, year, authors)
    repo.add.assert_not_called()


def test_get_missing_paper_raises(service, repo):
    repo.get.return_value = None
    with pytest.raises(NotFoundError):
        service.get_paper(99)


def test_change_status_updates_and_publishes_event(service, repo, bus):
    repo.get.return_value = Paper("T", "V", 2026, ["A"], PaperStatus.IDEA, id=1)
    paper = service.change_status(1, PaperStatus.DRAFTING)
    assert paper.status == PaperStatus.DRAFTING
    repo.update_status.assert_called_once_with(1, PaperStatus.DRAFTING)
    event = bus.publish.call_args.args[0]
    assert event.name == STATUS_CHANGED and event.payload["new_status"] == "drafting"


def test_invalid_status_change_is_rejected(service, repo, bus):
    repo.get.return_value = Paper("T", "V", 2026, ["A"], PaperStatus.IDEA, id=1)
    with pytest.raises(InvalidTransitionError):
        service.change_status(1, PaperStatus.ACCEPTED)
    repo.update_status.assert_not_called()
    bus.publish.assert_not_called()


def test_summary_counts_per_group(service, repo):
    repo.list_all.return_value = [
        Paper("a", "V", 2026, ["A"], PaperStatus.IDEA), Paper("b", "V", 2026, ["A"], PaperStatus.DRAFTING),
        Paper("c", "V", 2026, ["A"], PaperStatus.UNDER_REVIEW), Paper("d", "V", 2026, ["A"], PaperStatus.ACCEPTED),
        Paper("e", "V", 2026, ["A"], PaperStatus.REJECTED), Paper("f", "V", 2026, ["A"], PaperStatus.DROPPED),
    ]
    assert service.summary() == {"todo": 2, "progress": 1, "accepted": 1, "closed": 2, "total": 6}
    assert [p.title for p in service.list_papers("closed")] == ["e", "f"]
    assert len(service.list_papers("nonsense")) == 6  # unknown group = no filter
