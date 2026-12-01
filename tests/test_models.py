import pytest

from app.models import PaperStatus, can_transition


@pytest.mark.parametrize("cur,new", [
    (PaperStatus.IDEA, PaperStatus.DRAFTING),
    (PaperStatus.DRAFTING, PaperStatus.SUBMITTED),
    (PaperStatus.SUBMITTED, PaperStatus.UNDER_REVIEW),
    (PaperStatus.UNDER_REVIEW, PaperStatus.REVISION),
    (PaperStatus.REVISION, PaperStatus.SUBMITTED),
    (PaperStatus.UNDER_REVIEW, PaperStatus.ACCEPTED),
])
def test_valid_transitions(cur, new):
    assert can_transition(cur, new)


@pytest.mark.parametrize("cur,new", [
    (PaperStatus.IDEA, PaperStatus.ACCEPTED),
    (PaperStatus.DRAFTING, PaperStatus.UNDER_REVIEW),
    (PaperStatus.ACCEPTED, PaperStatus.DRAFTING),
])
def test_invalid_transitions(cur, new):
    assert not can_transition(cur, new)


def test_dropped_status_rules():
    from app.models import STATUS_GROUPS, group_of
    for status in (PaperStatus.IDEA, PaperStatus.DRAFTING, PaperStatus.SUBMITTED,
                   PaperStatus.UNDER_REVIEW, PaperStatus.REVISION, PaperStatus.REJECTED):
        assert can_transition(status, PaperStatus.DROPPED)
    assert not can_transition(PaperStatus.ACCEPTED, PaperStatus.DROPPED)  # accepted is final
    assert can_transition(PaperStatus.DROPPED, PaperStatus.DRAFTING)  # can be revived
    assert group_of(PaperStatus.DROPPED) == group_of(PaperStatus.REJECTED) == "closed"
    assert set().union(*(s for _, s in STATUS_GROUPS.values())) == set(PaperStatus)  # every status is grouped
