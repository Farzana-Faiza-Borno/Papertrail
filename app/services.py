"""Business logic. Depends only on repositories + event bus (easy to mock)."""
from __future__ import annotations

from datetime import date

from app.events import DEADLINE_NEAR, REVIEW_ADDED, STATUS_CHANGED, Event, EventBus
from app.models import (STATUS_GROUPS, Deadline, Paper, PaperStatus, ReviewComment, Task, can_transition,
                        group_of)
from app.reminders import DueItem
from app.review_parser import parse_reviews


class NotFoundError(Exception):
    pass


class InvalidTransitionError(Exception):
    pass


class ValidationError(Exception):
    pass


class PaperService:
    def __init__(self, repo, bus: EventBus):
        self.repo, self.bus = repo, bus

    def create_paper(self, title: str, venue: str, year: int, authors: list[str]) -> Paper:
        title, venue = title.strip(), venue.strip()
        authors = [a.strip() for a in authors if a.strip()]
        if not title or not venue:
            raise ValidationError("Title and venue are required")
        if not authors:
            raise ValidationError("At least one author is required")
        if year < 2000 or year > 2100:
            raise ValidationError("Year out of range")
        return self.repo.add(Paper(title=title, venue=venue, year=year, authors=authors))

    def get_paper(self, paper_id: int) -> Paper:
        paper = self.repo.get(paper_id)
        if paper is None:
            raise NotFoundError(f"Paper {paper_id} not found")
        return paper

    def list_papers(self, group: str | None = None) -> list[Paper]:
        papers = self.repo.list_all()
        if group in STATUS_GROUPS:
            papers = [p for p in papers if group_of(p.status) == group]
        return papers

    def summary(self) -> dict[str, int]:
        """Counts per dashboard group, e.g. {'todo': 2, 'progress': 1, 'accepted': 0, 'closed': 1, 'total': 4}."""
        counts = {key: 0 for key in STATUS_GROUPS}
        papers = self.repo.list_all()
        for p in papers:
            counts[group_of(p.status)] += 1
        counts["total"] = len(papers)
        return counts

    def change_status(self, paper_id: int, new_status: PaperStatus) -> Paper:
        paper = self.get_paper(paper_id)
        if not can_transition(paper.status, new_status):
            raise InvalidTransitionError(
                f"Cannot move from {paper.status.value} to {new_status.value}"
            )
        old = paper.status
        self.repo.update_status(paper_id, new_status)
        paper.status = new_status
        self.bus.publish(Event(STATUS_CHANGED, {
            "title": paper.title, "old_status": old.value, "new_status": new_status.value,
        }))
        return paper


class DeadlineService:
    def __init__(self, deadline_repo, paper_repo, bus: EventBus):
        self.deadline_repo, self.paper_repo, self.bus = deadline_repo, paper_repo, bus

    def add_deadline(self, paper_id: int, label: str, due_date: date) -> Deadline:
        if self.paper_repo.get(paper_id) is None:
            raise NotFoundError(f"Paper {paper_id} not found")
        if not label.strip():
            raise ValidationError("Label is required")
        return self.deadline_repo.add(Deadline(paper_id=paper_id, label=label.strip(), due_date=due_date))

    def list_for_paper(self, paper_id: int) -> list[Deadline]:
        return self.deadline_repo.list_for_paper(paper_id)

    def upcoming(self, today: date, within_days: int = 14) -> list[Deadline]:
        return self.deadline_repo.upcoming(today, within_days)

    def due_items(self, today: date, within_days: int = 7) -> list[DueItem]:
        items = []
        for d in self.deadline_repo.upcoming(today, within_days):
            paper = self.paper_repo.get(d.paper_id)
            if paper is None:
                continue
            items.append(DueItem("paper", paper.title, d.label, d.due_date, (d.due_date - today).days))
        return items

    def send_reminders(self, today: date, within_days: int = 7) -> int:
        """Publish a DEADLINE_NEAR event for each upcoming deadline. Returns the count."""
        items = self.due_items(today, within_days)
        for item in items:
            self.bus.publish(item.to_event())
        return len(items)


class TaskService:
    def __init__(self, task_repo, paper_repo):
        self.task_repo, self.paper_repo = task_repo, paper_repo

    def add_task(self, paper_id: int, title: str, assignee: str) -> Task:
        if self.paper_repo.get(paper_id) is None:
            raise NotFoundError(f"Paper {paper_id} not found")
        if not title.strip() or not assignee.strip():
            raise ValidationError("Title and assignee are required")
        return self.task_repo.add(Task(paper_id=paper_id, title=title.strip(), assignee=assignee.strip()))

    def list_tasks(self, paper_id: int) -> list[Task]:
        return self.task_repo.list_for_paper(paper_id)

    def complete_task(self, task_id: int) -> Task:
        task = self.task_repo.get(task_id)
        if task is None:
            raise NotFoundError(f"Task {task_id} not found")
        self.task_repo.mark_done(task_id)
        task.done = True
        return task

    def progress(self, paper_id: int) -> float:
        tasks = self.task_repo.list_for_paper(paper_id)
        if not tasks:
            return 0.0
        return round(100 * sum(t.done for t in tasks) / len(tasks), 1)


class ReviewService:
    def __init__(self, review_repo, paper_repo, bus: EventBus):
        self.review_repo, self.paper_repo, self.bus = review_repo, paper_repo, bus

    def add_comment(self, paper_id: int, reviewer: str, comment: str) -> ReviewComment:
        paper = self.paper_repo.get(paper_id)
        if paper is None:
            raise NotFoundError(f"Paper {paper_id} not found")
        if not reviewer.strip() or not comment.strip():
            raise ValidationError("Reviewer and comment are required")
        rc = self.review_repo.add(ReviewComment(paper_id=paper_id, reviewer=reviewer.strip(), comment=comment.strip()))
        self.bus.publish(Event(REVIEW_ADDED, {"title": paper.title, "reviewer": rc.reviewer}))
        return rc

    def list_comments(self, paper_id: int) -> list[ReviewComment]:
        return self.review_repo.list_for_paper(paper_id)

    def mark_addressed(self, review_id: int) -> ReviewComment:
        rc = self.review_repo.get(review_id)
        if rc is None:
            raise NotFoundError(f"Review {review_id} not found")
        self.review_repo.mark_addressed(review_id)
        rc.addressed = True
        return rc

    def import_reviews(self, paper_id: int, text: str) -> list[ReviewComment]:
        """Split pasted/uploaded review text into one comment per reviewer and save the new ones."""
        if self.paper_repo.get(paper_id) is None:
            raise NotFoundError(f"Paper {paper_id} not found")
        parsed = parse_reviews(text)
        if not parsed:
            raise ValidationError("No review text found")
        existing = {(c.reviewer, c.comment) for c in self.review_repo.list_for_paper(paper_id)}
        added = []
        for item in parsed:
            if (item.reviewer, item.comment) in existing:
                continue  # importing the same document twice must not duplicate comments
            added.append(self.add_comment(paper_id, item.reviewer, item.comment))
        return added

    def list_with_paper(self, paper_status: str | None = None) -> list[tuple[str, ReviewComment]]:
        return self.review_repo.list_with_paper_title(paper_status)

    def unaddressed_count(self, paper_id: int) -> int:
        return sum(1 for c in self.review_repo.list_for_paper(paper_id) if not c.addressed)
