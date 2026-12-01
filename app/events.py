"""OBSERVER pattern (behavioral).

Services publish events; any number of observers react, without the
services knowing who is listening.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

STATUS_CHANGED = "status_changed"
DEADLINE_NEAR = "deadline_near"
REVIEW_ADDED = "review_added"


@dataclass(frozen=True)
class Event:
    name: str
    payload: dict = field(default_factory=dict)


class Observer(ABC):
    @abstractmethod
    def update(self, event: Event) -> None: ...


class EventBus:
    def __init__(self) -> None:
        self._observers: list[Observer] = []

    def subscribe(self, observer: Observer) -> None:
        self._observers.append(observer)

    def unsubscribe(self, observer: Observer) -> None:
        self._observers.remove(observer)

    def publish(self, event: Event) -> None:
        for observer in list(self._observers):
            observer.update(event)
