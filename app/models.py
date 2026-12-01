"""Domain models and the paper status workflow."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Optional


class PaperStatus(str, Enum):
    IDEA = "idea"
    DRAFTING = "drafting"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    REVISION = "revision"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    DROPPED = "dropped"  # we stopped working on it / withdrew it


# Which status may follow which. Keeping this as data makes it easy to extend.
ALLOWED_TRANSITIONS: dict[PaperStatus, set[PaperStatus]] = {
    PaperStatus.IDEA: {PaperStatus.DRAFTING, PaperStatus.DROPPED},
    PaperStatus.DRAFTING: {PaperStatus.SUBMITTED, PaperStatus.DROPPED},
    PaperStatus.SUBMITTED: {PaperStatus.UNDER_REVIEW, PaperStatus.DROPPED},
    PaperStatus.UNDER_REVIEW: {
        PaperStatus.REVISION,
        PaperStatus.ACCEPTED,
        PaperStatus.REJECTED,
        PaperStatus.DROPPED,
    },
    PaperStatus.REVISION: {PaperStatus.SUBMITTED, PaperStatus.DROPPED},
    PaperStatus.ACCEPTED: set(),
    PaperStatus.REJECTED: {PaperStatus.DRAFTING, PaperStatus.DROPPED},  # rework or give up
    PaperStatus.DROPPED: {PaperStatus.DRAFTING},  # revive a dropped paper
}

# Dashboard groups: key -> (label, statuses)
STATUS_GROUPS: dict[str, tuple[str, set[PaperStatus]]] = {
    "todo": ("To work", {PaperStatus.IDEA, PaperStatus.DRAFTING}),
    "progress": ("In progress", {PaperStatus.SUBMITTED, PaperStatus.UNDER_REVIEW, PaperStatus.REVISION}),
    "accepted": ("Accepted", {PaperStatus.ACCEPTED}),
    "closed": ("Rejected / dropped", {PaperStatus.REJECTED, PaperStatus.DROPPED}),
}


def group_of(status: PaperStatus) -> str:
    for key, (_, statuses) in STATUS_GROUPS.items():
        if status in statuses:
            return key
    raise ValueError(status)  # pragma: no cover - every status is in a group


def can_transition(current: PaperStatus, new: PaperStatus) -> bool:
    return new in ALLOWED_TRANSITIONS[current]


@dataclass
class Paper:
    title: str
    venue: str
    year: int
    authors: list[str] = field(default_factory=list)  # order matters (1st, 2nd, ...)
    status: PaperStatus = PaperStatus.IDEA
    id: Optional[int] = None


@dataclass
class Deadline:
    paper_id: int
    label: str  # e.g. "Abstract", "Full paper", "Camera-ready"
    due_date: date
    id: Optional[int] = None


@dataclass
class Task:
    paper_id: int
    title: str
    assignee: str
    done: bool = False
    id: Optional[int] = None


@dataclass
class ReviewComment:
    paper_id: int
    reviewer: str
    comment: str
    addressed: bool = False
    id: Optional[int] = None


@dataclass
class ResearchArea:
    """The research area a team plans to work on; papers are scored against it."""
    name: str
    description: str
    keywords: list[str] = field(default_factory=list)
    id: Optional[int] = None


@dataclass
class Literature:
    """A screened paper (extracted info + relevance to a ResearchArea)."""
    area_id: int
    title: str
    topic: str
    year: Optional[int]
    pub_type: str  # "conference" | "journal" | "unknown"
    works: str
    results: str
    limitations: str
    relevance: float  # 0-100
    verdict: str  # "High" | "Medium" | "Low"
    matched_keywords: list[str] = field(default_factory=list)
    source_filename: str = ""
    id: Optional[int] = None


@dataclass
class Conference:
    """A conference the team may want to participate in."""
    name: str
    url: str = ""
    abstract_deadline: Optional[date] = None
    paper_deadline: Optional[date] = None
    event_date: Optional[date] = None
    interested: bool = False
    id: Optional[int] = None


DOC_TYPES = ["draft", "final", "dataset", "code", "review", "reference", "other"]


@dataclass
class StoredFile:
    """A document saved for a paper (draft, dataset, code ...) or a screened PDF."""
    owner_type: str  # "paper" | "literature"
    owner_id: int
    filename: str
    stored_name: str
    doc_type: str = "other"
    id: Optional[int] = None

# Reviews only exist after a decision (revision, accepted, or rejected).
REVIEW_STAGES = {PaperStatus.REVISION, PaperStatus.ACCEPTED, PaperStatus.REJECTED}
