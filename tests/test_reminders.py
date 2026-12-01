"""Reminder logic with mocks + the background loop."""
import asyncio
from datetime import date
from unittest.mock import Mock

from app.events import DEADLINE_NEAR
from app.reminders import DueItem, ReminderService, reminder_loop

TODAY = date(2026, 12, 1)
PAPER_ITEM = DueItem("paper", "My Paper", "Full paper", date(2026, 12, 5), 4)
CONF_ITEM = DueItem("conference", "ICCIT", "Abstract deadline", date(2026, 12, 3), 2)


def make(sent_before=False):
    deadlines, conferences, bus, log = Mock(), Mock(), Mock(), Mock()
    deadlines.due_items.return_value = [PAPER_ITEM]
    conferences.due_items.return_value = [CONF_ITEM]
    log.already_sent.return_value = sent_before
    return ReminderService(deadlines, conferences, bus, log), bus, log


def test_event_titles():
    assert PAPER_ITEM.to_event().payload["title"] == "My Paper"
    event = CONF_ITEM.to_event()
    assert event.name == DEADLINE_NEAR and event.payload["title"] == "ICCIT (conference)"


def test_due_soon_merges_and_sorts_by_date():
    svc, _, _ = make()
    assert [i.title for i in svc.due_soon(TODAY)] == ["ICCIT", "My Paper"]


def test_run_publishes_and_logs_each_item():
    svc, bus, log = make()
    assert svc.run(TODAY) == 2
    assert bus.publish.call_count == 2 and log.mark_sent.call_count == 2


def test_run_never_repeats_a_reminder_sent_today():
    svc, bus, log = make(sent_before=True)
    assert svc.run(TODAY) == 0
    bus.publish.assert_not_called()


def test_loop_runs_immediately_and_survives_errors():
    reminders = Mock()
    reminders.run.side_effect = [RuntimeError("boom"), 1, 1, 1, 1, 1]

    async def go():
        task = asyncio.create_task(reminder_loop(reminders, 0.01, today=lambda: TODAY))
        await asyncio.sleep(0.1)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    asyncio.run(go())
    assert reminders.run.call_count >= 2  # first call failed, loop kept going
    reminders.run.assert_called_with(TODAY, 7)
