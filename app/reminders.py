"""Reminders: one list of "due soon" items (paper deadlines + conferences we want to join).

* ReminderService.due_soon  -> shown on the home page
* ReminderService.run       -> publishes events (Observer pattern) once per item per day
* reminder_loop             -> background task that calls run() regularly
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import date
from typing import Callable

from app.events import DEADLINE_NEAR, Event, EventBus

log = logging.getLogger("papertrail.reminders")


@dataclass(frozen=True)
class DueItem:
    kind: str  # "paper" or "conference"
    title: str
    label: str
    due_date: date
    days_left: int

    def to_event(self) -> Event:
        title = self.title if self.kind == "paper" else f"{self.title} (conference)"
        return Event(DEADLINE_NEAR, {"title": title, "label": self.label,
                                     "due_date": self.due_date.isoformat(), "days_left": self.days_left})


class ReminderService:
    def __init__(self, deadline_service, conference_service, bus: EventBus, reminder_log):
        self.deadlines, self.conferences = deadline_service, conference_service
        self.bus, self.log = bus, reminder_log

    def due_soon(self, today: date, within_days: int = 14) -> list[DueItem]:
        items = self.deadlines.due_items(today, within_days) + self.conferences.due_items(today, within_days)
        return sorted(items, key=lambda i: (i.due_date, i.title))

    def run(self, today: date, within_days: int = 7) -> int:
        sent = 0
        for item in self.due_soon(today, within_days):
            key = f"{item.kind}|{item.title}|{item.label}|{item.due_date.isoformat()}|{today.isoformat()}"
            if self.log.already_sent(key):
                continue
            self.bus.publish(item.to_event())
            self.log.mark_sent(key, today)
            sent += 1
        return sent


async def reminder_loop(reminders: ReminderService, interval: float, within_days: int = 7,
                        today: Callable[[], date] = date.today) -> None:
    """Runs forever (until cancelled): check immediately, then every `interval` seconds."""
    while True:
        try:
            reminders.run(today(), within_days)
        except Exception:  # never let one bad run kill the loop
            log.exception("reminder run failed")
        await asyncio.sleep(interval)
