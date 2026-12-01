"""FACTORY (creational) + ADAPTER (structural) patterns for notifications."""
from __future__ import annotations

import smtplib
from abc import ABC, abstractmethod
from email.message import EmailMessage

from app.events import DEADLINE_NEAR, REVIEW_ADDED, STATUS_CHANGED, Event, Observer


class Notifier(ABC):
    @abstractmethod
    def send(self, recipient: str, subject: str, message: str) -> None: ...


class InAppNotifier(Notifier):
    """Stores notifications in memory; shown on the /api/notifications endpoint."""

    def __init__(self) -> None:
        self.inbox: list[dict] = []

    def send(self, recipient: str, subject: str, message: str) -> None:
        self.inbox.append({"recipient": recipient, "subject": subject, "message": message})


class EmailAdapter:
    """ADAPTER: hides the smtplib API behind one simple method.

    This is the external dependency we MOCK in unit tests.
    """

    def __init__(self, host: str = "localhost", port: int = 25, sender: str = "papertrail@localhost"):
        self.host, self.port, self.sender = host, port, sender

    def send_mail(self, to: str, subject: str, body: str) -> None:
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = self.sender, to, subject
        msg.set_content(body)
        with smtplib.SMTP(self.host, self.port) as server:
            server.send_message(msg)


class EmailNotifier(Notifier):
    def __init__(self, adapter: EmailAdapter):
        self.adapter = adapter

    def send(self, recipient: str, subject: str, message: str) -> None:
        self.adapter.send_mail(recipient, subject, message)


class NotifierFactory:
    """FACTORY: callers ask for a kind; they never construct classes directly."""

    @staticmethod
    def create(kind: str, **kwargs) -> Notifier:
        if kind == "inapp":
            return InAppNotifier()
        if kind == "email":
            return EmailNotifier(kwargs.get("adapter") or EmailAdapter())
        raise ValueError(f"Unknown notifier kind: {kind}")


class NotificationObserver(Observer):
    """Turns domain events into notifications."""

    def __init__(self, notifier: Notifier, recipient: str = "team"):
        self.notifier = notifier
        self.recipient = recipient

    def update(self, event: Event) -> None:
        p = event.payload
        if event.name == STATUS_CHANGED:
            subject = f"Status changed: {p['title']}"
            message = f"'{p['title']}' moved from {p['old_status']} to {p['new_status']}."
        elif event.name == DEADLINE_NEAR:
            subject = f"Deadline in {p['days_left']} day(s): {p['title']}"
            message = f"{p['label']} for '{p['title']}' is due on {p['due_date']}."
        elif event.name == REVIEW_ADDED:
            subject = f"New review comment: {p['title']}"
            message = f"{p['reviewer']} commented on '{p['title']}'."
        else:
            return
        self.notifier.send(self.recipient, subject, message)
