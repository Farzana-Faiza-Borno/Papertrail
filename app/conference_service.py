"""Conference watchlist: conferences we might join, with their deadlines."""
from __future__ import annotations

from datetime import date
from typing import Optional

from app.models import Conference
from app.reminders import DueItem
from app.services import NotFoundError, ValidationError


class ConferenceService:
    def __init__(self, repo):
        self.repo = repo

    def add_conference(self, name: str, url: str = "", abstract_deadline: Optional[date] = None,
                       paper_deadline: Optional[date] = None, event_date: Optional[date] = None,
                       interested: bool = False) -> Conference:
        name = name.strip()
        if not name:
            raise ValidationError("Conference name is required")
        if abstract_deadline is None and paper_deadline is None:
            raise ValidationError("Give at least one deadline (abstract or full paper)")
        if abstract_deadline and paper_deadline and abstract_deadline > paper_deadline:
            raise ValidationError("Abstract deadline cannot be after the full-paper deadline")
        return self.repo.add(Conference(name=name, url=url.strip(), abstract_deadline=abstract_deadline,
                                        paper_deadline=paper_deadline, event_date=event_date,
                                        interested=interested))

    def get(self, conf_id: int) -> Conference:
        conf = self.repo.get(conf_id)
        if conf is None:
            raise NotFoundError(f"Conference {conf_id} not found")
        return conf

    @staticmethod
    def next_deadline(conf: Conference, today: date) -> Optional[tuple[str, date]]:
        options = [("Abstract deadline", conf.abstract_deadline), ("Full paper deadline", conf.paper_deadline)]
        future = [(label, d) for label, d in options if d is not None and d >= today]
        return min(future, key=lambda t: t[1]) if future else None

    def list_conferences(self, today: date) -> list[Conference]:
        """Soonest next deadline first; conferences with no upcoming deadline go last."""
        def key(c: Conference):
            nxt = self.next_deadline(c, today)
            return (nxt is None, nxt[1] if nxt else date.max, c.name.lower())
        return sorted(self.repo.list_all(), key=key)

    def set_interested(self, conf_id: int, interested: bool) -> Conference:
        conf = self.get(conf_id)
        self.repo.set_interested(conf_id, interested)
        conf.interested = interested
        return conf

    def delete(self, conf_id: int) -> None:
        self.get(conf_id)
        self.repo.delete(conf_id)

    def due_items(self, today: date, within_days: int, only_interested: bool = True) -> list[DueItem]:
        items = []
        for conf in self.repo.list_all():
            if only_interested and not conf.interested:
                continue
            for label, due in (("Abstract deadline", conf.abstract_deadline),
                               ("Full paper deadline", conf.paper_deadline)):
                if due is not None and 0 <= (due - today).days <= within_days:
                    items.append(DueItem("conference", conf.name, label, due, (due - today).days))
        return items
