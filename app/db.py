"""SQLite connection helpers (persistent storage)."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS papers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    venue TEXT NOT NULL,
    year INTEGER NOT NULL,
    authors TEXT NOT NULL,          -- JSON list, order preserved
    status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS deadlines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paper_id INTEGER NOT NULL REFERENCES papers(id),
    label TEXT NOT NULL,
    due_date TEXT NOT NULL          -- ISO date
);
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paper_id INTEGER NOT NULL REFERENCES papers(id),
    title TEXT NOT NULL,
    assignee TEXT NOT NULL,
    done INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paper_id INTEGER NOT NULL REFERENCES papers(id),
    reviewer TEXT NOT NULL,
    comment TEXT NOT NULL,
    addressed INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS conferences (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    url TEXT NOT NULL,
    abstract_deadline TEXT,         -- ISO date or NULL
    paper_deadline TEXT,
    event_date TEXT,
    interested INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS reminder_log (
    key TEXT PRIMARY KEY,           -- one reminder per item per day
    sent_on TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS research_areas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    keywords TEXT NOT NULL          -- JSON list
);
CREATE TABLE IF NOT EXISTS literature (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    area_id INTEGER NOT NULL REFERENCES research_areas(id),
    title TEXT NOT NULL,
    topic TEXT NOT NULL,
    year INTEGER,
    pub_type TEXT NOT NULL,
    works TEXT NOT NULL,
    results TEXT NOT NULL,
    limitations TEXT NOT NULL,
    relevance REAL NOT NULL,
    verdict TEXT NOT NULL,
    matched_keywords TEXT NOT NULL, -- JSON list
    source_filename TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_type TEXT NOT NULL,       -- 'paper' or 'literature'
    owner_id INTEGER NOT NULL,
    filename TEXT NOT NULL,         -- name shown to the user
    stored_name TEXT NOT NULL,      -- name on disk
    doc_type TEXT NOT NULL          -- draft, final, dataset, code, review, other, screened
);
"""


def get_connection(path: str = "papertrail.db") -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()
