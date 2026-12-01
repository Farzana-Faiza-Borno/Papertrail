"""Unit tests (mocked repositories) for deadlines, tasks and reviews."""
from datetime import date
from unittest.mock import Mock

import pytest

from app.events import DEADLINE_NEAR, REVIEW_ADDED
from app.models import Deadline, Paper, ReviewComment, Task
from app.services import (DeadlineService, NotFoundError, ReviewService, TaskService, ValidationError)

TODAY = date(2026, 12, 1)


def test_add_deadline_requires_existing_paper():
    paper_repo = Mock(); paper_repo.get.return_value = None
    svc = DeadlineService(Mock(), paper_repo, Mock())
    with pytest.raises(NotFoundError):
        svc.add_deadline(1, "Full paper", TODAY)


def test_add_deadline_rejects_blank_label():
    paper_repo = Mock(); paper_repo.get.return_value = Paper("T", "V", 2026, ["A"], id=1)
    with pytest.raises(ValidationError):
        DeadlineService(Mock(), paper_repo, Mock()).add_deadline(1, "  ", TODAY)


def test_send_reminders_publishes_one_event_per_deadline():
    d_repo, p_repo, bus = Mock(), Mock(), Mock()
    d_repo.upcoming.return_value = [Deadline(1, "Abstract", date(2026, 12, 3), id=1),
                                    Deadline(1, "Full", date(2026, 12, 5), id=2)]
    p_repo.get.return_value = Paper("My Paper", "V", 2026, ["A"], id=1)
    sent = DeadlineService(d_repo, p_repo, bus).send_reminders(TODAY, 7)
    assert sent == 2 and bus.publish.call_count == 2
    first = bus.publish.call_args_list[0].args[0]
    assert first.name == DEADLINE_NEAR and first.payload["days_left"] == 2


def test_send_reminders_skips_orphan_deadlines():
    d_repo, p_repo, bus = Mock(), Mock(), Mock()
    d_repo.upcoming.return_value = [Deadline(9, "X", date(2026, 12, 2), id=1)]
    p_repo.get.return_value = None
    assert DeadlineService(d_repo, p_repo, bus).send_reminders(TODAY, 7) == 0
    bus.publish.assert_not_called()


def test_task_progress_percentage():
    t_repo = Mock()
    t_repo.list_for_paper.return_value = [Task(1, "a", "x", True), Task(1, "b", "x", False),
                                          Task(1, "c", "x", True), Task(1, "d", "x", False)]
    assert TaskService(t_repo, Mock()).progress(1) == 50.0


def test_task_progress_no_tasks_is_zero():
    t_repo = Mock(); t_repo.list_for_paper.return_value = []
    assert TaskService(t_repo, Mock()).progress(1) == 0.0


def test_complete_missing_task_raises():
    t_repo = Mock(); t_repo.get.return_value = None
    with pytest.raises(NotFoundError):
        TaskService(t_repo, Mock()).complete_task(5)


def test_review_comment_publishes_event_and_counts_unaddressed():
    r_repo, p_repo, bus = Mock(), Mock(), Mock()
    p_repo.get.return_value = Paper("T", "V", 2026, ["A"], id=1)
    r_repo.add.side_effect = lambda rc: setattr(rc, "id", 1) or rc
    svc = ReviewService(r_repo, p_repo, bus)
    svc.add_comment(1, "Reviewer 2", "Add more baselines")
    assert bus.publish.call_args.args[0].name == REVIEW_ADDED

    r_repo.list_for_paper.return_value = [ReviewComment(1, "R", "c", True), ReviewComment(1, "R", "d", False)]
    assert svc.unaddressed_count(1) == 1


def test_import_reviews_splits_and_skips_duplicates():
    r_repo, p_repo, bus = Mock(), Mock(), Mock()
    p_repo.get.return_value = Paper("T", "V", 2026, ["A"], id=1)
    r_repo.list_for_paper.return_value = [ReviewComment(1, "Reviewer 2", "Fix figures.", id=5)]
    r_repo.add.side_effect = lambda rc: setattr(rc, "id", 9) or rc
    svc = ReviewService(r_repo, p_repo, bus)
    added = svc.import_reviews(1, "Reviewer 1\nAdd baselines.\nReviewer 2\nFix figures.")
    assert [c.reviewer for c in added] == ["Reviewer 1"]  # Reviewer 2 already existed
    assert bus.publish.call_count == 1


def test_import_reviews_errors():
    r_repo, p_repo = Mock(), Mock()
    svc = ReviewService(r_repo, p_repo, Mock())
    p_repo.get.return_value = None
    with pytest.raises(NotFoundError):
        svc.import_reviews(1, "Reviewer 1\ntext here")
    p_repo.get.return_value = Paper("T", "V", 2026, ["A"], id=1)
    with pytest.raises(ValidationError):
        svc.import_reviews(1, "   ")


def test_list_with_paper_delegates_to_repository():
    r_repo = Mock(); r_repo.list_with_paper_title.return_value = [("Title", ReviewComment(1, "R", "c"))]
    assert ReviewService(r_repo, Mock(), Mock()).list_with_paper("rejected")[0][0] == "Title"
    r_repo.list_with_paper_title.assert_called_once_with("rejected")
