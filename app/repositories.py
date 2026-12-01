"""Repository classes: the only place that talks SQL.

Services depend on these, so tests can replace them with mocks.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import date, timedelta
from typing import Optional

from app.models import (Conference, Deadline, Literature, Paper, PaperStatus, ResearchArea,
                        ReviewComment, StoredFile, Task)


class PaperRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    @staticmethod
    def _row(r: sqlite3.Row) -> Paper:
        return Paper(
            id=r["id"], title=r["title"], venue=r["venue"], year=r["year"],
            authors=json.loads(r["authors"]), status=PaperStatus(r["status"]),
        )

    def add(self, paper: Paper) -> Paper:
        cur = self.conn.execute(
            "INSERT INTO papers (title, venue, year, authors, status) VALUES (?,?,?,?,?)",
            (paper.title, paper.venue, paper.year, json.dumps(paper.authors), paper.status.value),
        )
        self.conn.commit()
        paper.id = cur.lastrowid
        return paper

    def get(self, paper_id: int) -> Optional[Paper]:
        r = self.conn.execute("SELECT * FROM papers WHERE id=?", (paper_id,)).fetchone()
        return self._row(r) if r else None

    def list_all(self) -> list[Paper]:
        rows = self.conn.execute("SELECT * FROM papers ORDER BY id").fetchall()
        return [self._row(r) for r in rows]

    def update_status(self, paper_id: int, status: PaperStatus) -> None:
        self.conn.execute("UPDATE papers SET status=? WHERE id=?", (status.value, paper_id))
        self.conn.commit()


class DeadlineRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    @staticmethod
    def _row(r: sqlite3.Row) -> Deadline:
        return Deadline(id=r["id"], paper_id=r["paper_id"], label=r["label"],
                        due_date=date.fromisoformat(r["due_date"]))

    def add(self, d: Deadline) -> Deadline:
        cur = self.conn.execute(
            "INSERT INTO deadlines (paper_id, label, due_date) VALUES (?,?,?)",
            (d.paper_id, d.label, d.due_date.isoformat()),
        )
        self.conn.commit()
        d.id = cur.lastrowid
        return d

    def list_for_paper(self, paper_id: int) -> list[Deadline]:
        rows = self.conn.execute(
            "SELECT * FROM deadlines WHERE paper_id=? ORDER BY due_date", (paper_id,)
        ).fetchall()
        return [self._row(r) for r in rows]

    def upcoming(self, today: date, within_days: int) -> list[Deadline]:
        end = today + timedelta(days=within_days)
        rows = self.conn.execute(
            "SELECT * FROM deadlines WHERE due_date BETWEEN ? AND ? ORDER BY due_date",
            (today.isoformat(), end.isoformat()),
        ).fetchall()
        return [self._row(r) for r in rows]


class TaskRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    @staticmethod
    def _row(r: sqlite3.Row) -> Task:
        return Task(id=r["id"], paper_id=r["paper_id"], title=r["title"],
                    assignee=r["assignee"], done=bool(r["done"]))

    def add(self, t: Task) -> Task:
        cur = self.conn.execute(
            "INSERT INTO tasks (paper_id, title, assignee, done) VALUES (?,?,?,?)",
            (t.paper_id, t.title, t.assignee, int(t.done)),
        )
        self.conn.commit()
        t.id = cur.lastrowid
        return t

    def get(self, task_id: int) -> Optional[Task]:
        r = self.conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        return self._row(r) if r else None

    def list_for_paper(self, paper_id: int) -> list[Task]:
        rows = self.conn.execute(
            "SELECT * FROM tasks WHERE paper_id=? ORDER BY id", (paper_id,)
        ).fetchall()
        return [self._row(r) for r in rows]

    def mark_done(self, task_id: int) -> None:
        self.conn.execute("UPDATE tasks SET done=1 WHERE id=?", (task_id,))
        self.conn.commit()


class ReviewRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    @staticmethod
    def _row(r: sqlite3.Row) -> ReviewComment:
        return ReviewComment(id=r["id"], paper_id=r["paper_id"], reviewer=r["reviewer"],
                             comment=r["comment"], addressed=bool(r["addressed"]))

    def add(self, rc: ReviewComment) -> ReviewComment:
        cur = self.conn.execute(
            "INSERT INTO reviews (paper_id, reviewer, comment, addressed) VALUES (?,?,?,?)",
            (rc.paper_id, rc.reviewer, rc.comment, int(rc.addressed)),
        )
        self.conn.commit()
        rc.id = cur.lastrowid
        return rc

    def get(self, review_id: int) -> Optional[ReviewComment]:
        r = self.conn.execute("SELECT * FROM reviews WHERE id=?", (review_id,)).fetchone()
        return self._row(r) if r else None

    def list_for_paper(self, paper_id: int) -> list[ReviewComment]:
        rows = self.conn.execute(
            "SELECT * FROM reviews WHERE paper_id=? ORDER BY id", (paper_id,)
        ).fetchall()
        return [self._row(r) for r in rows]

    def mark_addressed(self, review_id: int) -> None:
        self.conn.execute("UPDATE reviews SET addressed=1 WHERE id=?", (review_id,))
        self.conn.commit()

    def list_with_paper_title(self, paper_status: Optional[str] = None) -> list[tuple[str, ReviewComment]]:
        """Reviews of ALL papers (or only papers with the given status), with the paper title."""
        sql = "SELECT r.*, p.title AS paper_title FROM reviews r JOIN papers p ON p.id = r.paper_id"
        params: tuple = ()
        if paper_status:
            sql += " WHERE p.status = ?"
            params = (paper_status,)
        rows = self.conn.execute(sql + " ORDER BY p.id, r.id", params).fetchall()
        return [(r["paper_title"], self._row(r)) for r in rows]


class AreaRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    @staticmethod
    def _row(r: sqlite3.Row) -> ResearchArea:
        return ResearchArea(id=r["id"], name=r["name"], description=r["description"],
                            keywords=json.loads(r["keywords"]))

    def add(self, area: ResearchArea) -> ResearchArea:
        cur = self.conn.execute(
            "INSERT INTO research_areas (name, description, keywords) VALUES (?,?,?)",
            (area.name, area.description, json.dumps(area.keywords)),
        )
        self.conn.commit()
        area.id = cur.lastrowid
        return area

    def get(self, area_id: int) -> Optional[ResearchArea]:
        r = self.conn.execute("SELECT * FROM research_areas WHERE id=?", (area_id,)).fetchone()
        return self._row(r) if r else None

    def list_all(self) -> list[ResearchArea]:
        rows = self.conn.execute("SELECT * FROM research_areas ORDER BY id").fetchall()
        return [self._row(r) for r in rows]


class LiteratureRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    @staticmethod
    def _row(r: sqlite3.Row) -> Literature:
        return Literature(
            id=r["id"], area_id=r["area_id"], title=r["title"], topic=r["topic"], year=r["year"],
            pub_type=r["pub_type"], works=r["works"], results=r["results"],
            limitations=r["limitations"], relevance=r["relevance"], verdict=r["verdict"],
            matched_keywords=json.loads(r["matched_keywords"]), source_filename=r["source_filename"],
        )

    def add(self, lit: Literature) -> Literature:
        cur = self.conn.execute(
            """INSERT INTO literature (area_id, title, topic, year, pub_type, works, results,
               limitations, relevance, verdict, matched_keywords, source_filename)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (lit.area_id, lit.title, lit.topic, lit.year, lit.pub_type, lit.works, lit.results,
             lit.limitations, lit.relevance, lit.verdict, json.dumps(lit.matched_keywords),
             lit.source_filename),
        )
        self.conn.commit()
        lit.id = cur.lastrowid
        return lit

    def get(self, lit_id: int) -> Optional[Literature]:
        r = self.conn.execute("SELECT * FROM literature WHERE id=?", (lit_id,)).fetchone()
        return self._row(r) if r else None

    def list_for_area(self, area_id: int) -> list[Literature]:
        rows = self.conn.execute(
            "SELECT * FROM literature WHERE area_id=? ORDER BY relevance DESC, id", (area_id,)
        ).fetchall()
        return [self._row(r) for r in rows]

    def exists_filename(self, area_id: int, filename: str) -> bool:
        r = self.conn.execute(
            "SELECT 1 FROM literature WHERE area_id=? AND source_filename=?", (area_id, filename)
        ).fetchone()
        return r is not None

    def delete(self, lit_id: int) -> None:
        self.conn.execute("DELETE FROM literature WHERE id=?", (lit_id,))
        self.conn.commit()


def _iso(d):
    return d.isoformat() if d else None


def _date(text):
    return date.fromisoformat(text) if text else None


class ConferenceRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    @staticmethod
    def _row(r: sqlite3.Row) -> Conference:
        return Conference(
            id=r["id"], name=r["name"], url=r["url"], abstract_deadline=_date(r["abstract_deadline"]),
            paper_deadline=_date(r["paper_deadline"]), event_date=_date(r["event_date"]),
            interested=bool(r["interested"]),
        )

    def add(self, c: Conference) -> Conference:
        cur = self.conn.execute(
            """INSERT INTO conferences (name, url, abstract_deadline, paper_deadline, event_date, interested)
               VALUES (?,?,?,?,?,?)""",
            (c.name, c.url, _iso(c.abstract_deadline), _iso(c.paper_deadline), _iso(c.event_date), int(c.interested)),
        )
        self.conn.commit()
        c.id = cur.lastrowid
        return c

    def get(self, conf_id: int) -> Optional[Conference]:
        r = self.conn.execute("SELECT * FROM conferences WHERE id=?", (conf_id,)).fetchone()
        return self._row(r) if r else None

    def list_all(self) -> list[Conference]:
        return [self._row(r) for r in self.conn.execute("SELECT * FROM conferences ORDER BY id").fetchall()]

    def set_interested(self, conf_id: int, interested: bool) -> None:
        self.conn.execute("UPDATE conferences SET interested=? WHERE id=?", (int(interested), conf_id))
        self.conn.commit()

    def delete(self, conf_id: int) -> None:
        self.conn.execute("DELETE FROM conferences WHERE id=?", (conf_id,))
        self.conn.commit()


class ReminderLog:
    """Remembers which reminders were already sent today, so we never send duplicates."""

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def already_sent(self, key: str) -> bool:
        return self.conn.execute("SELECT 1 FROM reminder_log WHERE key=?", (key,)).fetchone() is not None

    def mark_sent(self, key: str, sent_on: date) -> None:
        self.conn.execute("INSERT OR IGNORE INTO reminder_log (key, sent_on) VALUES (?,?)", (key, sent_on.isoformat()))
        self.conn.commit()


class FileRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    @staticmethod
    def _row(r: sqlite3.Row) -> StoredFile:
        return StoredFile(id=r["id"], owner_type=r["owner_type"], owner_id=r["owner_id"],
                          filename=r["filename"], stored_name=r["stored_name"], doc_type=r["doc_type"])

    def add(self, f: StoredFile) -> StoredFile:
        cur = self.conn.execute(
            "INSERT INTO files (owner_type, owner_id, filename, stored_name, doc_type) VALUES (?,?,?,?,?)",
            (f.owner_type, f.owner_id, f.filename, f.stored_name, f.doc_type))
        self.conn.commit()
        f.id = cur.lastrowid
        return f

    def get(self, file_id: int) -> Optional[StoredFile]:
        r = self.conn.execute("SELECT * FROM files WHERE id=?", (file_id,)).fetchone()
        return self._row(r) if r else None

    def list_for(self, owner_type: str, owner_id: int) -> list[StoredFile]:
        rows = self.conn.execute("SELECT * FROM files WHERE owner_type=? AND owner_id=? ORDER BY id",
                                 (owner_type, owner_id)).fetchall()
        return [self._row(r) for r in rows]

    def delete(self, file_id: int) -> None:
        self.conn.execute("DELETE FROM files WHERE id=?", (file_id,))
        self.conn.commit()
