"""Observer, Factory, Adapter and Strategy tests. smtplib is MOCKED (no real email)."""
from unittest.mock import MagicMock, Mock, patch

import pytest

from app.citation import APAFormatter, CitationExporter, IEEEFormatter, get_formatter
from app.events import STATUS_CHANGED, Event, EventBus
from app.models import Paper
from app.notifiers import (EmailAdapter, EmailNotifier, InAppNotifier, NotificationObserver, NotifierFactory)

PAPER = Paper("Deep Learning for X", "SPICSCON 2026", 2026, ["A. One", "B. Two", "C. Three"])


# --- Strategy ---
def test_ieee_format():
    assert IEEEFormatter().format(PAPER) == 'A. One, B. Two, and C. Three, "Deep Learning for X," SPICSCON 2026, 2026.'


def test_apa_format():
    assert APAFormatter().format(PAPER) == "A. One, B. Two, & C. Three (2026). Deep Learning for X. SPICSCON 2026."


def test_exporter_can_switch_strategy_at_runtime():
    exporter = CitationExporter(IEEEFormatter())
    first = exporter.export(PAPER)
    exporter.set_formatter(APAFormatter())
    assert exporter.export(PAPER) != first


def test_unknown_style_raises():
    with pytest.raises(ValueError):
        get_formatter("mla")


# --- Observer ---
def test_event_bus_notifies_all_observers_and_supports_unsubscribe():
    bus, a, b = EventBus(), Mock(), Mock()
    bus.subscribe(a); bus.subscribe(b)
    event = Event("x", {})
    bus.publish(event)
    a.update.assert_called_once_with(event); b.update.assert_called_once_with(event)
    bus.unsubscribe(a)
    bus.publish(event)
    assert a.update.call_count == 1 and b.update.call_count == 2


def test_notification_observer_sends_message():
    notifier = Mock()
    NotificationObserver(notifier, "team").update(
        Event(STATUS_CHANGED, {"title": "T", "old_status": "idea", "new_status": "drafting"}))
    args = notifier.send.call_args.args
    assert args[0] == "team" and "T" in args[1] and "drafting" in args[2]


def test_notification_observer_ignores_unknown_events():
    notifier = Mock()
    NotificationObserver(notifier).update(Event("something_else", {}))
    notifier.send.assert_not_called()


# --- Factory ---
def test_factory_creates_each_kind():
    assert isinstance(NotifierFactory.create("inapp"), InAppNotifier)
    assert isinstance(NotifierFactory.create("email"), EmailNotifier)


def test_factory_unknown_kind():
    with pytest.raises(ValueError):
        NotifierFactory.create("sms")


def test_inapp_notifier_stores_messages():
    n = InAppNotifier(); n.send("team", "s", "m")
    assert n.inbox == [{"recipient": "team", "subject": "s", "message": "m"}]


# --- Adapter (external dependency mocked) ---
def test_email_adapter_uses_smtp_without_real_network():
    with patch("app.notifiers.smtplib.SMTP") as smtp_cls:
        server = MagicMock()
        smtp_cls.return_value.__enter__.return_value = server
        EmailAdapter("mail.test", 2525, "me@test").send_mail("you@test", "Hi", "Body")
    smtp_cls.assert_called_once_with("mail.test", 2525)
    sent = server.send_message.call_args.args[0]
    assert sent["To"] == "you@test" and sent["Subject"] == "Hi"


def test_email_notifier_delegates_to_adapter():
    adapter = Mock()
    EmailNotifier(adapter).send("you@test", "S", "M")
    adapter.send_mail.assert_called_once_with("you@test", "S", "M")
