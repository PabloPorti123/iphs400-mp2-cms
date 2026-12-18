"""Storage: one SQLite file, opened per request."""
from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    display_name  TEXT    NOT NULL,
    email         TEXT    NOT NULL UNIQUE,
    role          TEXT    NOT NULL CHECK (role IN ('admin', 'editor')),
    active        INTEGER NOT NULL DEFAULT 1,
    password_hash TEXT    NOT NULL
);

-- Times are ISO 8601 in UTC. first_published_at is set once, and it is what locks
-- the web address (slug) for good, even after the post is unpublished.
CREATE TABLE IF NOT EXISTS posts (
    id                 INTEGER PRIMARY KEY,
    title              TEXT    NOT NULL,
    slug               TEXT    NOT NULL UNIQUE,
    body               TEXT    NOT NULL DEFAULT '',
    status             TEXT    NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'published')),
    author_id          INTEGER NOT NULL REFERENCES users (id),
    last_edited_by     INTEGER NOT NULL REFERENCES users (id),
    created_at         TEXT    NOT NULL,
    updated_at         TEXT    NOT NULL,
    first_published_at TEXT
);
"""


def connect(path: Path) -> sqlite3.Connection:
    # check_same_thread=False: FastAPI may open and use a connection in different
    # worker threads of the same request. A connection is never shared across requests.
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init(path: Path) -> None:
    conn = connect(path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()
